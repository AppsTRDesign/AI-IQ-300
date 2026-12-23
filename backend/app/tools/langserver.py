"""Language servers run by the app: after a file is written, the code that uses it is checked and what no longer fits is
said in the same tool result (a renamed method, a missing import, a new parameter). Weak models forget who calls the
function they change; the file they wrote parses and looks fine, and another one stops working.

- Python: pyright; JavaScript / TypeScript: TypeScript's own server. Both are npm packages of the app (frontend/
  package.json) and need Node. Without them, or with little free memory, nothing is checked and nothing is said.
- Only what the task itself broke is said: the errors a file had before the task touched it are its own business (a
  sound code base has thousands by a type checker's book).
- Only errors about the project's own code count (its classes, functions, modules): what a checker thinks of a library
  or of missing types is a guess, and a wrong alarm sends a model the wrong way.
- A server starts with the first change, stops after IDLE seconds and never holds a write up for long.
"""
from __future__ import annotations

import ast
import asyncio
import json
import logging
import os
import re
import subprocess
import sys
import time
from collections import Counter
from pathlib import Path
from urllib.parse import unquote, urlparse

from ..process_manager import kill_tree
from . import syntax
from .editing import _walk

log = logging.getLogger("aiiq.langserver")

PY, TS, PHP, JAVA, KT = {".py"}, {".js", ".jsx", ".mjs", ".cjs", ".ts", ".tsx"}, {".php"}, {".java"}, {".kt"}
FAMILY = {"python": PY, "ts": TS, "php": PHP, "java": JAVA, "kotlin": KT}
BATCH = ("php", "java", "kotlin")  # checkers run per check (no process stays): PHPStan, javac, kotlinc
LANG_ID = {".py": "python", ".jsx": "javascriptreact", ".ts": "typescript", ".tsx": "typescriptreact"}
IDLE = 300  # seconds without a check before a server stops
FIRST, WARM = 10.0, 4.0  # seconds one step may take: the first check of a server (it reads the project), later ones
MAX_FILES = 2000  # larger projects: not checked (reading them all at every write would be felt)
PER_FILE = 5.0  # one file that takes longer is left out from then on (a checker can get lost in one: 27 s, 2026-12-20)
MAX_OPEN = 25  # files looked at per change
MIN_FREE = 1_200_000_000  # bytes of free memory below which no server is started
MAX_RSS = 1_500_000_000  # a server that grew beyond this is stopped after its check; the next change starts a new one
MAX_SERVERS = 3
SHOWN = 8  # lines in a tool result

_servers: dict[tuple[str, str], "_Server"] = {}
_hard: dict[str, tuple[float, int]] = {}  # files that took too long: {path: (left out until, how often)}
_missing: set[str] = set()  # kinds said to be missing in the log already


def _too_hard(path: Path) -> bool:
    return _hard.get(str(path), (0.0, 0))[0] > time.monotonic()


def _leave_out(path: Path) -> None:
    """A file that held the checker up is left out for 10 minutes, then 40, then 160. For good was wrong: the first slow
    start of a busy computer took a file out of every later check until the app was started again."""
    often = _hard.get(str(path), (0.0, 0))[1]
    _hard[str(path)] = (time.monotonic() + 600 * 4 ** min(often, 3), often + 1)


def kind_of(path: Path) -> str | None:
    ext = path.suffix.lower()
    return next((k for k, fam in FAMILY.items() if ext in fam), None)


def _command(kind: str) -> list[str] | None:
    from ..toolchain import NODE_MODULES
    from .jscheck import node
    exe = node()
    if kind == "python":
        js = NODE_MODULES / "pyright" / "langserver.index.js"
        return [exe, "--max-old-space-size=1400", str(js), "--stdio"] if exe and js.is_file() else None
    for p in sorted((NODE_MODULES / "@typescript").glob("typescript-*/lib/tsc*")):  # the program itself, without Node in between
        if p.name in ("tsc.exe", "tsc") and p.is_file():
            return [str(p), "--lsp", "--stdio"]
    return None


def _settings(root: Path) -> dict:
    venv = next((p for d in (".venv", "venv", "env") for p in (root / d / "Scripts/python.exe", root / d / "bin/python")
                 if p.is_file()), None)
    rules = ("reportAttributeAccessIssue", "reportCallIssue", "reportMissingImports")
    return {"python": {"pythonPath": str(venv or sys.executable), "analysis": {
        "typeCheckingMode": "off", "diagnosticMode": "openFilesOnly", "indexing": False, "autoImportCompletions": False,
        "diagnosticSeverityOverrides": dict.fromkeys(rules, "error")}}}


class _Server:
    """One language server process for one folder, spoken to over stdio (LSP)."""

    def __init__(self, kind: str, root: Path):
        self.kind, self.root = kind, root
        self.proc: asyncio.subprocess.Process | None = None
        self.loop = asyncio.get_running_loop()
        self.lock = asyncio.Lock()  # one change at a time: before -> write -> after
        self.waiting: dict[int, asyncio.Future] = {}
        self.seq, self.used, self.checks, self.ended = 0, time.monotonic(), 0, False
        self.stamps: dict[str, tuple] = {}  # files as the server last heard of them
        self.tasks: list[asyncio.Task] = []
        self.settings = _settings(root)
        self.ready: asyncio.Task | None = None

    @property
    def alive(self) -> bool:
        return self.proc is not None and self.proc.returncode is None and not self.ended and self.loop is asyncio.get_running_loop()

    async def start(self, cmd: list[str]) -> None:
        self.proc = await asyncio.create_subprocess_exec(
            *cmd, cwd=str(self.root), stdin=asyncio.subprocess.PIPE, stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.DEVNULL, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        self.tasks = [asyncio.create_task(self._read()), asyncio.create_task(self._idle())]
        uri = self.root.as_uri()
        self.ready = asyncio.create_task(self._hello(uri))

    async def _hello(self, uri: str) -> None:
        await self.ask("initialize", {
            "processId": os.getpid(), "rootUri": uri, "workspaceFolders": [{"uri": uri, "name": self.root.name or "root"}],
            "capabilities": {"workspace": {"configuration": True, "workspaceFolders": True,
                                           "didChangeWatchedFiles": {"dynamicRegistration": True}},
                             "textDocument": {"diagnostic": {"dynamicRegistration": False}, "synchronization": {}}}}, 60)
        self.tell("initialized", {})
        self.tell("workspace/didChangeConfiguration", {"settings": self.settings})

    def _send(self, msg: dict) -> None:
        if not self.alive:
            raise ConnectionError("the language server is gone")
        raw = json.dumps({"jsonrpc": "2.0", **msg}).encode()
        self.proc.stdin.write(b"Content-Length: %d\r\n\r\n" % len(raw) + raw)

    def tell(self, method: str, params: dict) -> None:
        self._send({"method": method, "params": params})

    async def ask(self, method: str, params: dict, timeout: float):
        self.seq += 1
        fut = self.waiting[self.seq] = self.loop.create_future()
        rid = self.seq
        try:
            self._send({"id": rid, "method": method, "params": params})
            end = time.monotonic() + timeout  # the pipe too: a server that stopped reading held the file write for good
            await asyncio.wait_for(self.proc.stdin.drain(), timeout)
            return await asyncio.wait_for(fut, max(0.05, end - time.monotonic()))
        finally:
            self.waiting.pop(rid, None)

    async def _read(self) -> None:
        out = self.proc.stdout
        try:
            while True:
                size = 0
                while line := (await out.readline()).strip():
                    if line.lower().startswith(b"content-length:"):
                        size = int(line.split(b":")[1])
                if not size:
                    break  # end of the stream
                msg = json.loads(await out.readexactly(size))
                if "method" in msg:
                    if "id" in msg:
                        self._send({"id": msg["id"], "result": self._answer(msg)})
                elif (fut := self.waiting.get(msg.get("id"))) and not fut.done():
                    if "error" in msg:
                        fut.set_exception(RuntimeError(str(msg["error"].get("message"))[:200]))
                    else:
                        fut.set_result(msg.get("result"))
        except (OSError, ValueError, ConnectionError, asyncio.IncompleteReadError):
            pass
        self.ended = True
        for fut in self.waiting.values():
            if not fut.done():
                fut.set_exception(ConnectionError("the language server ended"))

    def _answer(self, msg: dict):
        if msg["method"] != "workspace/configuration":
            return None
        rows = []
        for item in (msg.get("params") or {}).get("items") or []:
            v = self.settings
            for key in (item.get("section") or "").split("."):
                v = v.get(key, {}) if key and isinstance(v, dict) else v
            rows.append(v)
        return rows

    async def _idle(self) -> None:
        while True:
            await asyncio.sleep(30)
            if time.monotonic() - self.used > IDLE and not self.lock.locked():
                return await self.stop()

    async def stop(self) -> None:
        _servers.pop((self.kind, str(self.root)), None)
        if self.proc and self.proc.returncode is None:
            try:
                await asyncio.to_thread(kill_tree, self.proc.pid)
                await asyncio.wait_for(self.proc.wait(), 5)
            except (ProcessLookupError, OSError, asyncio.TimeoutError):
                pass
        me = asyncio.current_task()
        for t in [*self.tasks, self.ready]:
            if t and t is not me:
                t.cancel()

    # ---- the files ----
    def sync(self, files: dict[str, tuple]) -> None:
        """Tell the server what changed on disk since it last heard (a command, an undo, another program)."""
        if self.stamps:
            rows = [{"uri": Path(p).as_uri(), "type": 1 if p not in self.stamps else 2}
                    for p, st in files.items() if self.stamps.get(p) != st]
            rows += [{"uri": Path(p).as_uri(), "type": 3} for p in self.stamps if p not in files]
            if rows:
                self.tell("workspace/didChangeWatchedFiles", {"changes": rows})
        self.stamps = files

    async def errors(self, paths: list[Path], until: float, given: dict[Path, str] | None = None) -> dict[Path, list[dict]]:
        """What the server says of these files as they are on disk: {path: [{line, code, message, at}]}; a file it did not
        get to in time is not in the answer."""
        given = given or {}
        texts = {p: given[p] if p in given else src.decode("utf-8", errors="replace") for p in paths
                 if not _too_hard(p) and (p in given or (src := syntax._read(p)) is not None)}
        texts |= {p: s for p, s in given.items() if p not in texts}  # a file as it was: the others are read against it
        asked = [p for p in texts if p in paths]
        # JavaScript is only looked at when asked for, in the file itself or in the project's settings
        shift = {p: int(self.kind == "ts" and p.suffix.lower() not in (".ts", ".tsx")) for p in texts}
        for p, text in texts.items():
            self.tell("textDocument/didOpen", {"textDocument": {
                "uri": p.as_uri(), "languageId": LANG_ID.get(p.suffix.lower(), "javascript"), "version": 1,
                "text": "// @ts-check\n" * shift[p] + text}})
        out: dict[Path, list[dict]] = {}
        try:
            for p in asked:
                if (left := until - time.monotonic()) <= 0:
                    break
                began = time.monotonic()
                try:
                    res = await self.ask("textDocument/diagnostic", {"textDocument": {"uri": p.as_uri()}},
                                         left if not self.checks else min(left, PER_FILE))
                except asyncio.TimeoutError:
                    if time.monotonic() - began >= min(PER_FILE, left):
                        _leave_out(p)
                        log.info("%s takes the %s language server too long; it is left out", p.name, self.kind)
                    await self.stop()  # it goes on with that file: a new one is ready sooner
                    break
                self.checks += 1
                out[p] = [{"line": d["range"]["start"]["line"] + 1 - shift[p], "code": str(d.get("code") or ""),
                           "message": str(d.get("message") or "").replace("\xa0", " ").strip(),
                           "at": d["range"]["start"]["character"]} for d in (res or {}).get("items") or []]
        finally:
            for p in texts:
                if self.alive:
                    self.tell("textDocument/didClose", {"textDocument": {"uri": p.as_uri()}})
        return out

    async def users(self, spots: list[tuple[Path, int, int, str]], near: list[Path], until: float) -> dict:
        """{(path, line, name): {path: [lines]}}: the real uses of the definitions at (path, line, column)."""
        files = list(dict.fromkeys([p for p, *_ in spots] + near))
        for p in files:
            self.tell("textDocument/didOpen", {"textDocument": {
                "uri": p.as_uri(), "languageId": LANG_ID.get(p.suffix.lower(), "javascript"), "version": 1,
                "text": (syntax._read(p) or b"").decode("utf-8", errors="replace")}})
        out = {}
        try:
            for p, line, col, name in spots:
                res = await self.ask("textDocument/references", {
                    "textDocument": {"uri": p.as_uri()}, "position": {"line": line - 1, "character": col},
                    "context": {"includeDeclaration": False}}, max(0.05, until - time.monotonic()))
                rows: dict[Path, list[int]] = {}
                for r in res or []:
                    rows.setdefault(_path_of(r["uri"]), []).append(r["range"]["start"]["line"] + 1)
                out[(p, line, name)] = {f: sorted(set(ls)) for f, ls in rows.items()}
        finally:
            for p in files:
                if self.alive:
                    self.tell("textDocument/didClose", {"textDocument": {"uri": p.as_uri()}})
        return out

    async def unknown(self, spots: list[tuple[Path, int, int, str]], until: float) -> list[tuple[Path, int, str]]:
        """Those of these uses whose definition the server does not know (nobody says what the object is)."""
        files = list(dict.fromkeys(p for p, *_ in spots))
        for p in files:
            self.tell("textDocument/didOpen", {"textDocument": {
                "uri": p.as_uri(), "languageId": LANG_ID.get(p.suffix.lower(), "javascript"), "version": 1,
                "text": (syntax._read(p) or b"").decode("utf-8", errors="replace")}})
        out = []
        try:
            for p, line, col, name in spots:
                if not await self.ask("textDocument/definition", {
                        "textDocument": {"uri": p.as_uri()}, "position": {"line": line - 1, "character": col}},
                        max(0.05, until - time.monotonic())):
                    out.append((p, line, name))
        finally:
            for p in files:
                if self.alive:
                    self.tell("textDocument/didClose", {"textDocument": {"uri": p.as_uri()}})
        return out


def _path_of(uri: str) -> Path:
    p = unquote(urlparse(uri).path)
    return Path(p[1:] if re.match(r"/[A-Za-z]:", p) else p).resolve()


class _Batch:
    """A checker that runs once per check and exits (PHPStan, javac, kotlinc), answering like a language server, so the
    check around a write is the same for every language. Files asked for as they were (a program's own edits) are
    checked in a copy of the project's files of that language."""

    kind = ""
    min_time = 8.0  # seconds one run may take whatever the caller's budget (a JVM or PHP start is part of it)

    def __init__(self, root: Path):
        self.root = root
        self.lock = asyncio.Lock()
        self.ready = asyncio.get_running_loop().create_future()
        self.ready.set_result(None)
        self.checks, self.used, self.alive = 0, time.monotonic(), True
        self.last: dict[Path, list[dict]] | None = None  # the answer just given for the files as they are now

    def sync(self, files: dict[str, tuple]) -> None:  # it reads the disk itself
        pass

    async def stop(self) -> None:
        pass

    async def unknown(self, spots, until) -> list:
        return []

    async def _run(self, root: Path, paths: list[Path], until: float) -> dict[Path, list[dict]] | None:
        raise NotImplementedError

    async def _proc(self, argv: list[str], cwd: Path, until: float, env: dict | None = None) -> str | None:
        """The checker's output (stdout + stderr), None when it ran out of time."""
        env = {k: v for k, v in (env or os.environ).items() if k not in ("AI_AGENT", "CLAUDECODE", "CLAUDE_CODE_ENTRYPOINT")}
        proc = await asyncio.create_subprocess_exec(
            *argv, cwd=str(cwd), env=env, stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.STDOUT,
            creationflags=0x08000000 if sys.platform == "win32" else 0)
        try:
            out, _ = await asyncio.wait_for(proc.communicate(), max(self.min_time, until - time.monotonic()))
        except asyncio.TimeoutError:
            await asyncio.to_thread(kill_tree, proc.pid)  # with what it started, or that runs on
            await proc.wait()
            return None
        self.checks += 1
        return out.decode("utf-8", errors="replace")

    async def errors(self, paths: list[Path], until: float, given: dict[Path, str | None] | None = None) -> dict[Path, list[dict]]:
        """given: files as they were ({path: text}, None for one that did not exist)."""
        paths = [p for p in paths if not _too_hard(p)]
        if not paths:
            return {}
        root, where, tmp = self.root, {p: p for p in paths}, None
        if given:
            import hashlib
            import shutil
            import tempfile
            # always the same place, so the checker's own cache of the last such run helps (one at a time: self.lock)
            tmp = Path(tempfile.gettempdir()).resolve() / f"aiiq-{self.kind}-{os.getpid()}-{hashlib.sha1(str(self.root).encode()).hexdigest()[:10]}"
            await asyncio.to_thread(shutil.rmtree, tmp, True)
            tmp.mkdir(parents=True)
            mine = await asyncio.to_thread(lambda: [Path(x) for x in (_project(self.root, FAMILY[self.kind]) or {})])

            def copy() -> None:  # up to 2000 files: not on the event loop
                for p in dict.fromkeys(mine + list(given)):
                    dst = tmp / p.relative_to(self.root)
                    dst.parent.mkdir(parents=True, exist_ok=True)
                    if p in given:
                        if given[p] is not None:
                            dst.write_text(given[p], encoding="utf-8")
                    elif p.is_file():
                        shutil.copyfile(p, dst)
            await asyncio.to_thread(copy)
            root, where = tmp, {tmp / p.relative_to(self.root): p for p in paths if given.get(p, "") is not None}
        try:
            found = await self._run(root, list(where), until)
        finally:
            if tmp is not None:
                import shutil
                await asyncio.to_thread(shutil.rmtree, tmp, True)
        if found is None:
            log.info("the %s check ran out of time", self.kind)
            if len(paths) == 1:
                _leave_out(paths[0])
            return {}
        out: dict[Path, list[dict]] = {p: [] for p in paths}
        for p, rows in found.items():
            if (orig := where.get(p)) is not None:
                out[orig] += rows
        return out


class _Stan(_Batch):
    """PHP: PHPStan level 2 with only certain error kinds kept (see _judge); its own result cache keeps a repeat run
    under a second. Phpactor would be a language server but needs PHP's posix extension, which Windows lacks."""

    kind = "php"

    def __init__(self, root: Path, php: str, phar: Path):
        super().__init__(root)
        self.php, self.phar = php, phar

    def _config(self, root: Path) -> Path:
        import hashlib
        from ..config import DATA_DIR
        home = DATA_DIR / "cache" / "phpstan" / hashlib.sha1(str(root).encode()).hexdigest()[:12]
        home.mkdir(parents=True, exist_ok=True)
        skip = [d for d in ("vendor", "node_modules") if (root / d).is_dir()]
        q = lambda p: "'" + Path(p).as_posix().replace("'", "''") + "'"  # noqa: E731
        neon = (f"parameters:\n  level: 2\n  tmpDir: {q(home / 'tmp')}\n  reportUnmatchedIgnoredErrors: false\n"
                f"  scanDirectories:\n    - {q(root)}\n")
        if skip:
            neon += "  excludePaths:\n    analyseAndScan:\n" + "".join(f"      - {q(root / d)}\n" for d in skip)
        (cfg := home / "phpstan.neon").write_text(neon, encoding="utf-8")
        return cfg

    async def _run(self, root: Path, paths: list[Path], until: float) -> dict[Path, list[dict]] | None:
        cfg = await asyncio.to_thread(self._config, root)
        out = await self._proc([self.php, "-d", "memory_limit=1G", str(self.phar), "analyse", "-c", str(cfg), "--no-progress",
                                "--error-format=json", *map(str, paths)], root, until)
        if out is None:
            return None
        if (at := out.find('{"totals"')) < 0:  # a PHP or configuration error, no result
            log.info("PHPStan gave no result: %s", out.strip()[-300:])
            return {}
        data, _ = json.JSONDecoder().raw_decode(out[at:])
        by_name = {str(p).lower(): p for p in paths}
        found: dict[Path, list[dict]] = {}
        for name, rows in (data.get("files") or {}).items():
            if (p := by_name.get(str(Path(re.sub(r" \(in context of .*\)$", "", name))).lower())) is not None:
                found.setdefault(p, []).extend(
                    {"line": int(m.get("line") or 0), "code": str(m.get("identifier") or ""),
                     "message": str(m.get("message") or ""), "at": 0} for m in rows.get("messages") or [])
        return found


def _java_roots(root: Path) -> list[Path]:
    """Source roots of a Java project: each file's folder less its package path."""
    roots: set[Path] = set()
    for p in (_project(root, JAVA) or {}):
        p = Path(p)
        try:
            head = p.read_bytes()[:4000].decode("utf-8", errors="replace")
        except OSError:
            continue
        m = re.search(r"(?m)^\s*package\s+([\w.]+)\s*;", head)
        depth = len(m[1].split(".")) if m else 0
        roots.add(p.parents[depth] if depth < len(p.parents) else p.parent)
    return sorted(roots)


class _Javac(_Batch):
    """Java: javac on the files asked for, the project's sources on -sourcepath, nothing written that stays (classes go
    to a temporary folder). Machine-readable messages (-XDrawDiagnostics); libraries the project lacks here only give
    errors about themselves, which are not the project's own and are left out (see _judge)."""

    kind = "java"

    def __init__(self, root: Path, home: Path):
        super().__init__(root)
        self.javac = str(home / "bin" / ("javac.exe" if sys.platform == "win32" else "javac"))

    async def _run(self, root: Path, paths: list[Path], until: float) -> dict[Path, list[dict]] | None:
        import tempfile
        src = os.pathsep.join(map(str, await asyncio.to_thread(_java_roots, root)))
        found: dict[Path, list[dict]] = {}
        # the messages name a file only by its name: files of the same name go in separate runs
        groups: list[list[Path]] = []
        for p in paths:
            g = next((g for g in groups if all(x.name != p.name for x in g)), None)
            g.append(p) if g is not None else groups.append([p])
        for g in groups:
            with tempfile.TemporaryDirectory(prefix="aiiq-javac-") as out_dir:
                out = await self._proc([self.javac, "-XDrawDiagnostics", "-proc:none", "-implicit:none", "-nowarn",
                                        "-Xmaxerrs", "100000", "-encoding", "UTF-8", "-sourcepath", src, "-d", out_dir,
                                        *map(str, g)], root, until)
            if out is None:
                return None
            names = {p.name: p for p in g}
            for m in re.finditer(r"(?m)^([^\s:][^:\n]*?):(\d+):(\d+): compiler\.err\.([\w.]+): ?(.*)$", out):
                if (p := names.get(Path(m[1]).name)) is not None:
                    found.setdefault(p, []).append({"line": int(m[2]), "code": m[4], "message": m[5], "at": int(m[3]) - 1})
        return found


class _Kotlinc(_Batch):
    """Kotlin: kotlinc (JetBrains' compiler, data/bin/kotlinc) on every .kt file of the project at once - it has no
    source path - with the app's JDK; classes go to a temporary folder."""

    kind = "kotlin"
    min_time = 25.0  # the compiler's JVM start is most of its 2.5-5 s

    def __init__(self, root: Path, home: Path, kotlin: Path):
        super().__init__(root)
        self.java = str(home / "bin" / ("java.exe" if sys.platform == "win32" else "java"))
        self.kotlin = kotlin
        self.making: asyncio.Task | None = None

    def _archive(self) -> Path:
        """The compiler's classes as Java keeps them ready to use (class data sharing): 2.9 s -> 1.0 s a run. One file per
        Java and compiler version; Java itself ignores one that does not fit."""
        import hashlib
        from ..config import DATA_DIR
        parts = []
        for p in (Path(self.java), self.kotlin / "lib" / "kotlin-compiler.jar"):
            st = p.stat()
            parts.append(f"{p}|{st.st_size}|{st.st_mtime_ns}")
        return DATA_DIR / "cache" / f"kotlinc-{hashlib.sha1('|'.join(parts).encode()).hexdigest()[:12]}.jsa"

    async def _make_archive(self, ready: Path, argv: list[str], start: list[str]) -> None:
        """Once, in the background, on a small file of its own."""
        import tempfile
        try:
            ready.parent.mkdir(parents=True, exist_ok=True)
            with tempfile.TemporaryDirectory(prefix="aiiq-kotlinc-") as d:
                src, new = Path(d) / "A.kt", ready.with_suffix(f".{os.getpid()}.tmp")
                src.write_text("class A(val x: List<Int>) {\n    fun f(): Int = x.map { it + 1 }.sum()\n}\nfun g() = A(listOf(1)).h()\n",
                               encoding="utf-8")
                await self._proc([*argv, f"-XX:ArchiveClassesAtExit={new}", *start, "-d", str(Path(d) / "out"), str(src)],
                                 Path(d), time.monotonic() + 60)
            if new.is_file():
                for old in ready.parent.glob("kotlinc-*.jsa"):
                    old.unlink(missing_ok=True)
                os.replace(new, ready)
        except OSError as e:  # the check works without it
            log.info("no shared archive for kotlinc: %s", e)

    async def _run(self, root: Path, paths: list[Path], until: float) -> dict[Path, list[dict]] | None:
        import tempfile
        every = [Path(p) for p in (await asyncio.to_thread(_project, root, KT) or {})]
        if len(every) > 80:  # 310 files took 20 s a run: a big project gets only the files asked for (the changed one and
            every = list(dict.fromkeys(paths))  # its users), the same set before and after, so the comparison holds
        lib = self.kotlin / "lib"
        jars = [lib / "kotlin-compiler.jar", *(p for n in ("kotlin-stdlib*.jar", "kotlin-script-runtime.jar", "kotlin-reflect.jar",
                "kotlinx-coroutines-core-jvm.jar", "trove4j.jar", "annotations-*.jar", "kotlin-daemon-client.jar") for p in sorted(lib.glob(n)))]
        argv = [self.java, "-Xmx1g", "-Xss4m", "-XX:TieredStopAtLevel=1", f"-Dkotlin.home={self.kotlin}"]
        start = ["-cp", os.pathsep.join(map(str, jars)), "org.jetbrains.kotlin.cli.jvm.K2JVMCompiler", "-nowarn", "-no-reflect"]
        ready = self._archive()
        with tempfile.TemporaryDirectory(prefix="aiiq-kotlinc-") as out_dir:
            args = Path(out_dir) / "files.txt"  # hundreds of paths do not fit a Windows command line (32K)
            args.write_text("\n".join('"' + str(p).replace("\\", "/") + '"' for p in every or paths), encoding="utf-8")
            shared = [f"-XX:SharedArchiveFile={ready}", "-Xshare:auto", "-Xlog:disable", "-Xlog:all=off"] if ready.is_file() else []
            out = await self._proc([*argv, *shared, *start, "-d", str(Path(out_dir) / "out"), f"@{args}"], root, until)
        if out is None:
            return None
        if not shared and self.making is None:
            self.making = asyncio.create_task(self._make_archive(ready, argv, start))
        want = {os.path.normcase(str(p)): p for p in paths}
        found: dict[Path, list[dict]] = {}
        # a message runs to the next "file.kt:line:col:" header (candidates and their mismatches follow on more lines)
        for m in re.finditer(r"(?ms)^(.+?\.kt):(\d+):(\d+): error: (.*?)(?=^\S[^\n]*?\.kt:\d+:\d+: |\Z)", out):
            full = m[1] if os.path.isabs(m[1]) else str(root / m[1])
            if (p := want.get(os.path.normcase(os.path.abspath(full)))) is not None:
                found.setdefault(p, []).append({"line": int(m[2]), "code": "error", "message": m[4].strip().replace("\r", ""),
                                                "at": int(m[3]) - 1})
        return found


def _batch(kind: str, root: Path) -> "_Batch | None":
    import shutil
    from ..toolchain import BIN
    if kind == "php":
        php, phar = shutil.which("php"), BIN / "phpstan.phar"
        return _Stan(root, php, phar) if php and phar.is_file() else None
    from .mobile import java_home
    home = java_home()
    if not home and (javac := shutil.which("javac")):  # a system JDK on PATH without JAVA_HOME (Linux, macOS)
        home = Path(os.path.realpath(javac)).parents[1]
    if not home or not (home / "bin" / ("javac.exe" if sys.platform == "win32" else "javac")).is_file():
        return None
    if kind == "java":
        return _Javac(root, home)
    kotlin = BIN / "kotlinc"
    return _Kotlinc(root, home, kotlin) if (kotlin / "lib" / "kotlin-compiler.jar").is_file() else None


async def _server(kind: str, root: Path) -> "_Server | _Batch | None":
    """The running server of this folder, or a new one; None when it cannot run here."""
    key = (kind, str(root))
    if kind in BATCH:
        if (s := _servers.get(key)) is None:
            if (s := _batch(kind, root)) is None:
                if kind not in _missing:
                    _missing.add(kind)
                    log.warning("no %s checker here (PHP + phpstan.phar, a JDK 17+, data/bin/kotlinc): its changes are "
                                "not checked", kind)
                return None
            _servers[key] = s
        return s
    if (s := _servers.get(key)) and s.alive:
        return s
    _servers.pop(key, None)
    cmd = _command(kind)
    if not cmd:
        if kind not in _missing:
            _missing.add(kind)
            log.warning("no %s language server (npm package or Node missing): changes are not checked against their users", kind)
        return None
    import psutil
    if psutil.virtual_memory().available < MIN_FREE:
        return None
    for k in [k for k, o in _servers.items() if not o.alive]:
        _servers.pop(k, None)
    while len([o for o in _servers.values() if o.kind not in BATCH]) >= MAX_SERVERS:
        old = min((o for o in _servers.values() if not o.lock.locked() and o.kind not in BATCH), key=lambda o: o.used,
                  default=None)
        if old is None:
            return None
        await old.stop()
    s = _servers[key] = _Server(kind, root)
    try:
        await s.start(cmd)
    except OSError as e:
        _servers.pop(key, None)
        log.warning("the %s language server did not start: %s", kind, e)
        return None
    return s


async def shutdown() -> None:
    for s in list(_servers.values()):
        if s.alive:
            await s.stop()


async def release(folder: Path) -> None:
    """Stops the servers working in this folder or below it: a running one keeps the folder locked on Windows, so a
    deleted chat's empty folder stayed until the server had been idle for five minutes."""
    base = Path(folder).resolve()
    for key, s in list(_servers.items()):
        root = Path(key[1]).resolve()
        if root == base or base in root.parents:
            _servers.pop(key, None)
            await s.stop()


# ---------- which files a change can break ----------
def _project(root: Path, family: set[str]) -> dict[str, tuple] | None:
    """{path: stamp} of the project's files of this language; None for a project that is too big."""
    out = {}
    for i, p in enumerate(_walk(root)):
        if i > MAX_FILES * 5 or len(out) > MAX_FILES:
            return None
        if p.suffix.lower() in family and (st := syntax._stamp(p)):
            out[str(p)] = st
    return out


def _signatures(path: Path, src: bytes | None) -> dict[str, set[str]]:
    """{name: {how each definition of it begins}}: a name whose line differs was renamed, removed or takes other arguments."""
    if not src:
        return {}
    rows = src.decode("utf-8", errors="replace").split("\n")
    out: dict[str, set[str]] = {}
    for start, _, _, name in syntax.definitions_of(path, src) or []:
        head = ""
        for ln in rows[start - 1:start + 7]:
            head += ln.strip()
            if ")" in ln or "{" in ln:
                break
        out.setdefault(name, set()).add(head)
    return out


_JS_NAMES = re.compile(r"""(?m)^[ \t]*export\s+(?:declare\s+)?(?:const|let|var)\s+([\w$]+)|\bthis\.([\w$]+)\s*=(?!=)|"""
                       r"""^[ \t]+(?:(?:static|public|readonly)\s+)*([\w$]+)\??\s*(?:=(?!=)|:\s)""")


def _other_names(path: Path, src: bytes | None) -> set[str]:
    """Names other files can use that are no function or class: top-level values, imported names, attributes."""
    text = (src or b"").decode("utf-8", errors="replace")
    if kind_of(path) in ("java", "kotlin"):
        return {m[1] for m in re.finditer(r"(?m)^\s*(?:(?:public|protected|private|internal|static|final|override|"
                                          r"lateinit|const|open)\s+)*(?:val|var|[\w<>\[\],.? ]+?)\s+(\w+)\s*(?:[=;:]|$)", text)
                if m[1] not in ("return", "new", "throw", "else")}
    if kind_of(path) == "php":
        return {m[1] for m in re.finditer(r"(?m)^\s*(?:(?:public|protected|private|static|readonly|var)\s+)+(?:\??[\w\\|]+\s+)?\$(\w+)", text)}
    if kind_of(path) == "ts":
        out = {next(filter(None, m.groups())) for m in _JS_NAMES.finditer(text)}
        for m in re.finditer(r"export\s*\{([^}]*)\}", text):
            out |= {part.split(" as ")[-1].strip() for part in m[1].split(",") if part.strip()}
        return out
    try:
        tree = ast.parse(text)
    except (SyntaxError, ValueError):
        return set()
    out = set()
    for n in ast.walk(tree):
        if isinstance(n, (ast.Import, ast.ImportFrom)):
            out |= {(a.asname or a.name).split(".")[0] for a in n.names}
        elif isinstance(n, ast.Attribute) and isinstance(n.ctx, ast.Store):
            out.add(n.attr)
    blocks = [tree.body]
    while blocks:
        for n in blocks.pop():
            for part in ("body", "orelse", "finalbody"):
                if isinstance(n, (ast.ClassDef, ast.If, ast.Try, ast.With)) and getattr(n, part, None):
                    blocks.append(getattr(n, part))
            goals = n.targets if isinstance(n, ast.Assign) else [n.target] if isinstance(n, ast.AnnAssign) else []
            out |= {x.id for g in goals for x in ast.walk(g) if isinstance(x, ast.Name)}
    return out


def _imports(target: Path) -> re.Pattern:
    """Finds an import of this file in another one."""
    s = re.escape((target.stem if target.stem not in ("__init__", "index") else target.parent.name).encode())
    return re.compile(rb"(?m)^[ \t]*(?:from|import)\b[^\n]*\b" + s + rb"\b") if kind_of(target) == "python" else \
        re.compile(rb"""['"](?:[^'"\n]*/)?""" + s + rb"""(?:\.\w+)?['"]""")


def _gone(target: Path, old: bytes | None, new: bytes | None) -> set[str]:
    """The names this change takes away from the file."""
    gone = (set(_signatures(target, old)) | _other_names(target, old)) - set(_signatures(target, new)) - _other_names(target, new)
    return {n for n in gone if not n.startswith("__")}


def _old_uses(target: Path, near: list[Path], gone: set[str]) -> list[tuple[Path, int, int, str]]:
    """(file, line, column, name) of every `.name` of these, in the files that import the target."""
    imports, out = _imports(target), []
    for p, src in zip(near, syntax.read_many(near)) if gone else ():
        if not src or not imports.search(src) or (parser := syntax.parser(p.suffix.lower(), 3)) is None:
            continue
        rows, root = src.decode("utf-8", errors="replace").split("\n"), parser.parse(src).root_node
        for n in gone:
            lines: list[int] = []
            if n.encode() in src:
                syntax._idents(root, src, n.encode(), lines)  # code only, no comment or string
            for ln in sorted(set(lines)):
                for m in re.finditer(rf"\.{re.escape(n)}(?![\w$])", rows[ln - 1]):
                    out.append((p, ln, len(rows[ln - 1][:m.start() + 1].encode("utf-16-le")) // 2, n))
    return sorted(out)[:40]


def _dependents(target: Path, files: dict[str, tuple], old: bytes | None, new: bytes | None) -> list[Path]:
    """The files this change can break: those that hold a name which is gone or takes other arguments now. A change
    inside a function breaks no other file, so nothing is looked at then (a big project took 4 to 10 s per edit when
    every importer was). For a file that comes or goes: also those that import it."""
    was, now = _signatures(target, old), _signatures(target, new)
    changed = {n for n, heads in was.items() if now.get(n) != heads and not n.startswith("__")}
    changed |= _other_names(target, old) - _other_names(target, new) - set(now)
    moved, imports = old is None or new is None, _imports(target)
    if not changed and not moved:
        return []
    names = re.compile(rb"(?<![\w$])(?:" + b"|".join(re.escape(n.encode()) for n in sorted(changed)) + rb")(?![\w$])") if changed else None
    paths = [Path(p) for p in files if Path(p) != target]
    hits = []
    for p, src in zip(paths, syntax.read_many(paths)):
        named = bool(src and names and names.search(src))
        if src and (named or moved) and ((by_import := bool(imports.search(src))) or named):
            hits.append((not by_import, len(p.parts), str(p)))  # a common name is in many files: those that import it first
    return [Path(p) for *_, p in sorted(hits)[:MAX_OPEN]]


# ---------- which errors are certain ----------
class _Project:
    """What the project itself defines, looked up only when there is an error to judge."""

    def __init__(self, root: Path, files: dict[str, tuple], gone: set[str] = frozenset()):
        self.gone = gone  # names this task took away somewhere
        self.root, self.files = root, [Path(p) for p in files]
        self._kinds: dict[str, set[str]] | None = None
        self._mods: set[str] | None = None
        self._outside: dict[str, bool] = {}

    def kinds(self, name: str) -> set[str]:
        if self._kinds is None:
            self._kinds = {}
            for p in self.files:
                for _, _, k, n in syntax.definitions(p, 15) or []:
                    self._kinds.setdefault(n, set()).add(k)
        return self._kinds.get(name, set())

    def set_outside(self, name: str) -> bool:
        """Does code anywhere give an object this attribute from outside (p.log_path = ..., setattr)? Then a class that
        does not name it says nothing: 35 of 41 wrong alarms on the app's own code were this (2026-12-20)."""
        if name not in self._outside:
            n = re.escape(name.encode())
            rx = re.compile(rb"(?<!self)(?<!this)(?<!cls)\." + n + rb"[ \t]*(?::[^=\n]+)?=(?!=)|"
                            rb"(?:setattr|defineProperty)\([^\n]*['\"]" + n + rb"['\"]|__dict__[^\n]*['\"]" + n + rb"['\"]")
            self._outside[name] = any(src and rx.search(src) for src in syntax.read_many(self.files))
        return self._outside[name]

    def in_subclass(self, cls: str, name: str) -> bool:
        """Does a class built on this one have it? A value typed as the base class is often one of those."""
        c, a = re.escape(cls.encode()), re.escape(name.encode())
        sub = re.compile(rb"\bclass\s+\w+\s*(?:\([^)]*\b" + c + rb"\b|(?:<[^>]*>\s*)?extends\s+" + c + rb"\b)")
        has = re.compile(rb"(?<![\w$])" + a + rb"\s*(?:\(|:|=(?!=))")
        return any(src and sub.search(src) and has.search(src) for src in syntax.read_many(self.files))

    def closed(self, cls: str, seen: frozenset = frozenset()) -> bool:
        """A class whose every member the checker can see: defined once in the project, no magic member lookup
        (__call / __get), and whatever it extends, implements or takes traits from is the project's too. A WordPress
        widget extends WP_Widget, which is not in the project: its inherited methods looked missing (3 wrong alarms in
        a real theme, 2026-12-20); an old copy of a plugin in a subfolder defined the same classes twice (82)."""
        if cls in seen:
            return False
        spots = []
        for p, src in zip(self.files, syntax.read_many(self.files)):
            if src and cls.encode() in src:
                spots += [(p, src, s, e) for s, e, k, n in syntax.definitions(p, 15) or []
                          if n == cls and k in ("class", "trait", "interface", "enum", "object", "struct")]
        if len(spots) != 1:
            return False
        p, src, start, end = spots[0]
        rows = src.decode("utf-8", errors="replace").split("\n")
        body = "\n".join(rows[start - 1:end])
        head = body[:body.find("{")] if "{" in body else body
        if re.search(r"function\s+__(?:call|callStatic|get)\b", body):
            return False
        head = re.sub(r"\bclass\s+\w+(?:<[^>]*>)?(?:\s*\([^)]*\))?", " ", re.sub(r"(?s)/\*.*?\*/|//[^\n]*", " ", head), count=1)
        parents = re.findall(r"\b(?:extends|implements)\s+([\w\\.<>, ]+?)(?=\s+(?:implements|extends|permits)\b|\s*$)", head)
        names = [x.strip() for g in parents for x in re.sub(r"<[^>]*>", "", g).split(",") if x.strip()]
        if kind_of(p) == "kotlin" and ":" in head:  # class A(..) : B(), C
            names += [x.strip() for x in re.sub(r"<[^>]*>|\([^)]*\)", "", head.split(":", 1)[1]).split(",") if x.strip()]
        names += re.findall(r"(?m)^\s*use\s+\\?([\w\\]+)\s*[;{,]", body) if kind_of(p) == "php" else []
        return all(self.closed(re.split(r"[\\.]", n)[-1].split()[0], seen | {cls}) for n in names)

    def takes(self, fn: str, param: str) -> bool:
        """Does a definition of fn in the project, not an override of a library's, name this parameter? (Gradle's
        apply(plugin=...) was taken for the project's `override fun apply(target: Project)`: 51 wrong alarms, 2026-12-21)"""
        rx = re.compile(rb"\b" + re.escape(param.encode()) + rb"\s*:")
        for p, src in zip(self.files, syntax.read_many(self.files)):
            if src and fn.encode() in src:
                # an override implements a library's function of the same name, which calls may mean instead
                if any(rx.search(h.encode()) and not re.search(r"\boverride\b", h) for h in _signatures(p, src).get(fn, ())):
                    return True
        return False

    def lacks(self, cls: str, name: str) -> bool:
        return self.is_type(cls) and not self.set_outside(name) and not self.in_subclass(cls, name)

    def is_type(self, name: str) -> bool:
        return bool(self.kinds(name) & {"class", "interface", "enum", "type"})

    def local_module(self, dotted: str) -> bool:
        """Does `import a.b` mean a file of this project (a.py or the folder a/)?"""
        if self._mods is None:
            self._mods = {p.stem for p in self.files}
            for p in self.files:
                self._mods.update(p.relative_to(self.root).parts[:-1])
        return dotted.startswith(".") or dotted.split(".")[0] in self._mods

    def has_module(self, dotted: str) -> bool:
        tail = dotted.strip(".").replace(".", "/")
        return not tail or any(("/" + p.relative_to(self.root).as_posix()).endswith((f"/{tail}.py", f"/{tail}/__init__.py"))
                               or f"/{tail}/" in "/" + p.relative_to(self.root).as_posix() for p in self.files)


def _py_source(text: str, line: int, at: int) -> tuple[str, str]:
    """(module a `from x import` on this line takes from, name of the function called around this place)."""
    try:
        tree = ast.parse(text)
    except (SyntaxError, ValueError):
        return "", ""
    module, call, width = "", "", 10 ** 9
    for n in ast.walk(tree):
        if not hasattr(n, "lineno") or not (n.lineno <= line <= (n.end_lineno or n.lineno)):
            continue
        if isinstance(n, ast.ImportFrom):
            module = "." * n.level + (n.module or "")
        elif isinstance(n, ast.Call):
            size = ((n.end_lineno or n.lineno) - n.lineno) * 1000 + (n.end_col_offset or 0) - n.col_offset
            inside = (n.lineno, n.col_offset) <= (line, at) <= (n.end_lineno, n.end_col_offset)
            if inside and size < width:
                width, call = size, n.func.attr if isinstance(n.func, ast.Attribute) else getattr(n.func, "id", "")
                if any(isinstance(a, ast.Starred) for a in n.args) or any(k.arg is None for k in n.keywords):
                    call = ""  # f(*row): how many arguments that makes is a guess
    return module, call


def _judge(kind: str, path: Path, text: str, e: dict, proj: _Project) -> tuple[str, bool] | None:
    """(what to say, may come later) of an error that is certain and about the project's own code, else None. May come
    later: a module that is not there yet - the model may write it next, so it counts only when the task ends."""
    code, msg = e["code"], e["message"].split("\n")[0]
    if kind == "php":  # PHPStan: only errors about the project's own names, which a change can cause
        last = lambda s: s.rsplit("\\", 1)[-1]  # noqa: E731 - App\Cart -> Cart
        if code in ("method.notFound", "staticMethod.notFound") and \
                (m := re.search(r"undefined (?:static )?method ([\w\\]+)::(\w+)\(", msg)) and proj.closed(last(m[1])):
            return f'{last(m[1])} has no "{m[2]}"', False
        if code == "property.notFound" and (m := re.search(r"undefined property ([\w\\]+)::\$(\w+)", msg)) and proj.closed(last(m[1])):
            return f'{last(m[1])} has no "${m[2]}"', False
        if code == "arguments.count" and (m := re.match(r"(?:Function|Method|Static method|Class) ([\w\\:]+)", msg)) \
                and proj.kinds(last(m[1].split("::")[-1]).removesuffix("()")) | proj.kinds(last(m[1].split("::")[0])):
            return msg.rstrip("."), False
        if code in ("function.notFound", "class.notFound", "staticMethod.notFound") and \
                (m := re.search(r"(?:[Ff]unction|class) ([\w\\]+)", msg)) and last(m[1]) in proj.gone:
            return f'"{last(m[1])}" is used but it no longer exists', False
        return None
    if kind == "java":
        args = [x.strip() for x in re.split(r",(?![^(]*\))", msg)]
        simple = lambda s: re.sub(r"<.*", "", s).rsplit(".", 1)[-1]  # noqa: E731 - shop.core.Cart -> Cart
        if code in ("cant.resolve.location.args", "cant.resolve.location") and len(args) >= 5:
            name = args[1]
            where = re.search(r"location(?:\.1)?: kindname\.\w+, [^,]*?,? ?([\w.$<>]+)\)?\s*$", args[-1]) \
                if "location.1" in args[-1] else re.search(r"location: kindname\.(?:class|interface|enum), ([\w.$<>]+)", args[-1])
            line = text.split("\n")[e["line"] - 1] if 0 < e["line"] <= text.count("\n") + 1 else ""
            member = "location.1" in args[-1] or line[:e["at"]].rstrip().endswith(".")  # x.name / Type.name, not a bare name
            if member and where and proj.closed(cls := simple(where[1])) and args[0] in ("kindname.method", "kindname.variable"):
                return f'{cls} has no "{name}"', False
            if args[0] in ("kindname.class", "kindname.method", "kindname.variable") and name in proj.gone:
                return f'"{name}" is used but it no longer exists', False
        if code == "cant.resolve" and len(args) >= 2 and args[1] in proj.gone:
            return f'"{args[1]}" is used but it no longer exists', False
        # Cart::total where Cart has no total any more
        if code == "invalid.mref" and (m := re.search(r"cant\.resolve\.location(?:\.args)?: kindname\.(?:method|variable), (\w+),.*"
                                                      r"location: kindname\.(?:class|interface|enum|record), ([\w.$]+)", msg)) \
                and proj.closed(cls := simple(m[2])):
            return f'{cls} has no "{m[1]}"', False
        if code in JAVA_TYPE:
            return f"{TYPED}incompatible types ({msg[:160]})", False
        # kindname.method, of, double,int,java.lang.String, double,int, kindname.class, shop.core.Price, (reason)
        if code == "cant.apply.symbol" and (m := re.match(r"kindname\.\w+, (\w+), .*kindname\.(?:class|interface|enum|record), "
                                                          r"([\w.$]+), \((?:compiler\.misc\.)?([\w.]+)", msg)) \
                and proj.kinds(cls := simple(m[2])):
            why = "wrong number of arguments" if "length" in m[3] else "the arguments do not match its parameters"
            return f"{cls}.{m[1]}(): {why}", False
        return None
    if kind == "kotlin":
        line = (text.split("\n")[e["line"] - 1] if 0 < e["line"] <= text.count("\n") + 1 else "")
        if m := re.match(r"[Uu]nresolved reference '(\w+)' on receiver of type '([\w.]+)", msg):
            if proj.closed(cls := m[2].rsplit(".", 1)[-1]):
                return f'{cls} has no "{m[1]}"', False
        elif (m := re.match(r"[Uu]nresolved reference '(\w+)'", msg)) and m[1] in proj.gone:
            return f'"{m[1]}" is used but it no longer exists', False
        elif m := re.match(r"[Nn]o value passed for parameter '(\w+)'", msg):
            called = re.match(r"\w+", line[e["at"]:])
            if called and proj.kinds(called[0]) and proj.takes(called[0], m[1]):
                return f"{called[0]}(): no value for parameter '{m[1]}'", False
        elif m := re.match(r"[Tt]oo many arguments for '(?:fun )?(?:[\w.]+\.)?(\w+)\(", msg):
            if proj.kinds(m[1]):
                return f"{m[1]}(): too many arguments", False
        elif KT_TYPE.match(msg):
            why = next((x.strip() for x in e["message"].split("\n")[1:] if "mismatch" in x), "")
            return f"{TYPED}{msg.rstrip(':')}{' - ' + why if why else ''}"[:300], False
        return None
    if kind == "python":
        if code == "reportMissingImports":
            m = re.match(r'Import "([^"]+)"', msg)
            if m and proj.local_module(m[1]) and not proj.has_module(m[1]) and not _guarded(text, e["line"]):
                return f'there is no module "{m[1]}" in the project', True
        elif code == "reportAttributeAccessIssue":
            if m := re.match(r'"([^"]+)" is unknown import symbol', msg):
                module = _py_source(text, e["line"], e["at"])[0]
                if module and proj.local_module(module) and not _guarded(text, e["line"]):
                    return f'"{m[1]}" is not in {module}', False
            elif m := re.match(r'"([^"]+)" is not a known attribute of module "([^"]+)"', msg):
                if proj.local_module(m[2]) and proj.has_module(m[2]):
                    return f'"{m[1]}" is not in {m[2]}', False
            elif (m := re.match(r'Cannot (?:access|assign to) attribute "([^"]+)" for class "(?:type\[)?(\w+)', msg)) \
                    and proj.lacks(m[2], m[1]):
                return f'{m[2]} has no "{m[1]}"', False
        elif code == "reportCallIssue" and re.match(r"(Arguments? missing|Expected \d+ positional|No parameter named)", msg):
            called = _py_source(text, e["line"], e["at"])[1]
            if called and proj.kinds(called):
                return f"{called}(): {msg[0].lower()}{msg[1:]}", False
        return None
    if code in ("2305", "2614", "2613", "1192", "2724"):
        m = re.search(r"""Module '?"(\.[^"]*)"'?""", msg) or re.search(r"""'"(\.[^"]*)"'""", msg)
        return (msg, False) if m else None
    if code == "2307":
        m = re.match(r"Cannot find module '(\.[^']*)'", msg)
        if m and re.search(r"(?:/[\w$-]+|\.(?:jsx?|tsx?|mjs|cjs))$", m[1]):
            return f"there is no file {m[1]}", True
    if code in ("2339", "2551"):
        m = re.match(r"Property '([^']+)' does not exist on type '(?:typeof )?([\w$]+)(?:<[^']*>)?'", msg)
        if m and proj.lacks(m[2], m[1]):
            return f'{m[2]} has no "{m[1]}"', False
    if code in ("2554", "2555") and path.suffix.lower() in (".ts", ".tsx"):
        return msg, False
    if code in ("2304", "2552"):
        m = re.match(r"Cannot find name '([\w$]+)'", msg)
        # scripts of a page share their names without importing them: only a file that imports or exports is meant
        if m and proj.kinds(m[1]) - {"method"} and re.search(r"(?m)^\s*(?:import|export)\b", text):
            return f'"{m[1]}" is used but not imported', False
        if m and m[1] in proj.gone:
            return f'"{m[1]}" is used but it no longer exists', False
    return None


# A type error is certain only when every name in its file resolves: a missing library makes unknown types, and those
# give type errors that are not real. _certain keeps them only for such files.
TYPED = "this does not compile: "
JAVA_TYPE = ("prob.found.req", "incomparable.types", "operator.cant.be.applied", "operator.cant.be.applied.1")
KT_TYPE = re.compile(r"(?i)(none of the following candidates is applicable|(argument|return|initializer|assignment)? ?type mismatch)")
UNRESOLVED = re.compile(r"(?i)^(cant\.resolve|doesnt\.exist|cant\.access|not\.def\.public|unresolved reference|cannot access|"
                        r"missing dependency|.*not found)")


def _guarded(text: str, line: int) -> bool:
    """An import inside try: the file itself is ready for it to fail."""
    try:
        return any(isinstance(n, (ast.Try, ast.If)) and n.lineno < line <= (n.end_lineno or 0) for n in ast.walk(ast.parse(text)))
    except (SyntaxError, ValueError):
        return True


def _certain(kind: str, found: dict[Path, list[dict]], proj: _Project, was: dict[Path, str | None] | None = None) -> dict[Path, list[dict]]:
    """was: the text of files that were checked as they had been, not as they are on disk."""
    out = {}
    for p, errs in found.items():
        text = ((was or {}).get(p) or (syntax._read(p) or b"").decode("utf-8", errors="replace")) if errs else ""
        rows = [{"line": e["line"], "say": v[0], "later": v[1]} for e in errs if (v := _judge(kind, p, text, e, proj))]
        if any(UNRESOLVED.match(e["code"] if kind == "java" else e["message"]) for e in errs):
            rows = [r for r in rows if not r["say"].startswith(TYPED)]
        out[p] = [r for i, r in enumerate(rows) if r not in rows[:i]]
    return out


def _new(base: Counter, rows: list[dict]) -> list[dict]:
    """The rows beyond those the file had already (line numbers move, so they are told apart by what they say)."""
    left, out = Counter(base), []
    for r in rows:
        if left[r["say"]] > 0:
            left[r["say"]] -= 1
        else:
            out.append(r)
    return out


# ---------- the check around a write ----------
class watch:
    """async with watch(ctx, target, new text or None for a deletion) as w: <write the file>; then w.note is what the
    change broke ("" when nothing, or when it was not checked)."""

    def __init__(self, ctx, target: Path, new: str | None):
        self.ctx, self.target, self.new = ctx, Path(target).resolve(), new
        self.note, self.server, self.near = "", None, []

    async def __aenter__(self) -> "watch":
        try:
            await self._before()
        except Exception as e:  # noqa: BLE001 - a check never stops a write
            log.info("not checked: %s: %s", type(e).__name__, e)
            self._release()
        except BaseException:  # the task was stopped: the server is free for the next one
            self._release()
            raise
        return self

    async def __aexit__(self, et, ev, tb) -> bool:
        if self.server is None:
            return False
        try:
            if et is None:
                await self._after()
        except Exception as e:  # noqa: BLE001
            log.info("not checked: %s: %s", type(e).__name__, e)
        finally:
            self._release()
        return False

    def _release(self) -> None:
        if self.server is not None:
            self.server.used = time.monotonic()
            if self.server.lock.locked():
                self.server.lock.release()
            self.server = None

    def _rel(self, p: Path) -> str:
        return p.relative_to(self.root).as_posix()

    async def _before(self) -> None:
        self.root = Path(self.ctx.root).resolve()
        self.kind = kind_of(self.target)
        if self.kind is None or not self.target.is_relative_to(self.root) or self.root == Path(self.root.anchor) or self.root == Path.home():
            return
        self.family = FAMILY[self.kind]
        files = await asyncio.to_thread(_project, self.root, self.family)
        if files is None:
            return
        self.old = await asyncio.to_thread(syntax._read, self.target) if self.target.is_file() else None
        new = None if self.new is None else self.new.encode("utf-8", errors="replace")
        near = await asyncio.to_thread(_dependents, self.target, files, self.old, new)
        if not near and self.new is None:
            return
        server = await _server(self.kind, self.root)
        if server is None:
            return
        await asyncio.wait_for(server.lock.acquire(), FIRST)
        self.server = server
        self.near = near
        until = time.monotonic() + (WARM if server.checks else FIRST)
        await asyncio.wait_for(asyncio.shield(server.ready), FIRST)
        server.sync(files)
        # what these files say before the change, once per task: errors they had already are not this task's
        base = self.ctx.uses_base
        ask = [p for p in [*near, *([self.target] if self.old is not None else [])] if self._rel(p) not in base]
        if self.kind in BATCH:  # one run is seconds here: how the files were is looked at only if there are errors after
            if self.old is None:
                base.setdefault(self._rel(self.target), Counter())
            return
        found = await asyncio.to_thread(_certain, self.kind, await server.errors(ask, until), _Project(self.root, files))
        for p, rows in found.items():
            base[self._rel(p)] = Counter(r["say"] for r in rows)
        if self.old is None:
            base.setdefault(self._rel(self.target), Counter())  # a file this task makes: all its errors are the task's

    async def _base_after(self, look: list[Path], files: dict) -> None:
        """For a checker that runs per check: the files as they are now; only when something is wrong in one whose state
        before the task is not known yet, a second run on how they were. An edit that breaks nothing (most of them)
        cost two runs, 5-7 s for PHP and Kotlin (2026-12-23)."""
        base, server = self.ctx.uses_base, self.server
        server.last = found = await server.errors(look, time.monotonic() + WARM)
        rows = await asyncio.to_thread(_certain, self.kind, found, _Project(self.root, files, self.ctx.uses_gone))
        unknown = [p for p in found if self._rel(p) not in base]
        if any(rows.get(p) for p in unknown):
            was = {self.target: None if self.old is None else self.old.decode("utf-8", errors="replace")}
            before = await asyncio.to_thread(_certain, self.kind, await server.errors(look, time.monotonic() + FIRST, was),
                                             _Project(self.root, files), was)
            for p in unknown:
                if p in before:
                    base[self._rel(p)] = Counter(r["say"] for r in before[p])
                else:  # not known how it was: nothing is said about it
                    base[self._rel(p)] = Counter(r["say"] for r in rows.get(p, []))
        else:
            base.update({self._rel(p): Counter() for p in unknown})

    async def _after(self) -> None:
        if self.target.is_file() and await asyncio.to_thread(syntax.check_syntax, self.target, 3.0):
            return  # it does not even parse: that is said already, and everything it defines would look gone
        files = await asyncio.to_thread(_project, self.root, self.family) or {}
        self.server.sync(files)
        open_now = self.ctx.broken_uses
        look = [p for p in dict.fromkeys([self.target, *self.near, *(self.root / r for r in open_now)])
                if p.is_file() and kind_of(p) == self.kind]
        new = None if self.new is None else self.new.encode("utf-8", errors="replace")
        gone = await asyncio.to_thread(_gone, self.target, self.old, new) if self.old is not None else set()
        self.ctx.uses_gone |= gone
        if self.kind in BATCH:
            await self._base_after(look, files)
        rows = await _broken(self.server, look, files, self.ctx, time.monotonic() + WARM)
        before = {(rel, r["say"]) for rel, rs in open_now.items() for r in rs}
        for rel in rows:
            open_now.pop(rel, None)
        fresh = []
        for rel, rs in rows.items():
            if now := [r for r in rs if not r["later"] or self.new is None]:
                open_now[rel] = now
                fresh += [(rel, r) for r in now if (rel, r["say"]) not in before]
        unsure = []
        if gone and self.new is not None:
            told = {(rel, r["line"]) for rel, rs in rows.items() for r in rs}
            spots = await asyncio.to_thread(_old_uses, self.target, self.near, gone)
            spots = [s for s in spots if (self._rel(s[0]), s[1]) not in told]
            if spots and self.server.alive:
                unsure = await self.server.unknown(spots, time.monotonic() + WARM)
        if fresh:
            self.note = ("\nThis change does not fit the code around it (checked by the language server). Fix these lines, "
                         "or go on if changing them is your next step:\n" + _lines(fresh))
        if unsure:
            self.note += (f"\nThese lines use a name that is gone from {self._rel(self.target)} now, and the code does not say what kind "
                          "of object they use it on. Look at them: if it comes from there, change them too:\n"
                          + "\n".join(f"- {self._rel(p)} line {ln}: .{n}" for p, ln, n in unsure[:SHOWN]))
        if self.note:  # a weak model fixed these lines and forgot the second half of the request (2 of 6 runs even with a
            # general "go on" line, 2026-12-20): the request itself is quoted, so every part of it is in front of the model
            goal = re.sub(r"\s+", " ", str(getattr(self.ctx, "goal", "") or "")).strip()
            self.note += ("\nThen go on with the user's request: parts of it that are not done yet stay to do."
                          + (f' The request: "{goal[:600]}{"…" if len(goal) > 600 else ""}"' if goal else ""))
        await _trim(self.server)


async def _broken(server: _Server, look: list[Path], files: dict, ctx, until: float) -> dict[str, list[dict]]:
    """{relative path: what the task broke there, [] when nothing} of the files the server got to."""
    found = getattr(server, "last", None) or await server.errors(look, until)
    server.last = None
    certain = await asyncio.to_thread(_certain, server.kind, found, _Project(server.root, files, ctx.uses_gone))
    out = {}
    for p, rows in certain.items():
        rel = p.relative_to(server.root).as_posix()
        out[rel] = _new(ctx.uses_base.get(rel, Counter()), rows)
    return out


def _lines(rows: list[tuple[str, dict]]) -> str:
    more = f"\n- ... {len(rows) - SHOWN} more" if len(rows) > SHOWN else ""
    return "\n".join(f"- {rel} line {r['line']}: {r['say']}" for rel, r in rows[:SHOWN]) + more


async def _trim(server: _Server) -> None:
    import psutil
    try:
        if server.kind not in BATCH and psutil.Process(server.proc.pid).memory_info().rss > MAX_RSS:
            await server.stop()
    except (psutil.Error, OSError):
        pass


async def still_broken(ctx) -> str:
    """Before the final answer: what this task's changes left broken, looked at again as the files are now (a command may
    have fixed it), modules that were never written included. "" when all fits or nothing could be checked."""
    root = Path(ctx.root).resolve()
    ctx.uses_seen = (len(ctx.files_changed), len(ctx.commands))
    out: list[tuple[str, dict]] = []
    for kind, family in FAMILY.items():
        rels = dict.fromkeys([*ctx.broken_uses, *(Path(r).as_posix() for r in reversed(ctx.files_changed))])
        look = [p for r in rels if kind_of(p := root / r) == kind and p.is_file() and r in ctx.uses_base][:MAX_OPEN]
        if not look:
            continue
        try:
            files = await asyncio.to_thread(_project, root, family)
            server = await _server(kind, root) if files else None
            if server is None:
                continue
            async with server.lock:
                await asyncio.wait_for(asyncio.shield(server.ready), FIRST)
                server.sync(files)
                rows = await _broken(server, look, files, ctx, time.monotonic() + FIRST)
                server.used = time.monotonic()
        except Exception as e:  # noqa: BLE001 - not checked: nothing is claimed
            log.info("not checked: %s: %s", type(e).__name__, e)
            for p in look:
                ctx.broken_uses.pop(p.relative_to(root).as_posix(), None)
            continue
        for p in look:
            ctx.broken_uses.pop(p.relative_to(root).as_posix(), None)
        ctx.broken_uses.update({rel: rs for rel, rs in rows.items() if rs})
        out += [(rel, r) for rel, rs in rows.items() for r in rs]
    return _lines(out)


async def real_users(root: Path, spots: list[tuple[str, int, str]], near: list[str]) -> dict | None:
    """For `impact`: {(relative path, line, name): {relative path: [lines]}} of the definitions at these places, told
    apart by what they are, not by how they are called. near: files that hold the names. None when not available."""
    root = Path(root).resolve()
    kinds = {kind_of(Path(rel)) for rel, _, _ in spots}
    if len(kinds) != 1 or None in kinds or len(near) > MAX_OPEN or len(spots) > 60:
        return None
    kind = kinds.pop()
    try:
        places = []
        for rel, line, name in spots:
            rows = (syntax._read(root / rel) or b"").decode("utf-8", errors="replace").split("\n")
            for ln in range(line, min(line + 5, len(rows) + 1)):  # a decorator can stand above the name
                if m := re.search(rf"(?<![\w$]){re.escape(name)}(?![\w$])", rows[ln - 1]):
                    places.append((root / rel, ln, len(rows[ln - 1][:m.start()].encode("utf-16-le")) // 2, name, line))
                    break
        files = await asyncio.to_thread(_project, root, PY if kind == "python" else TS)
        server = await _server(kind, root) if files and places else None
        if server is None:
            return None
        async with server.lock:
            await asyncio.wait_for(asyncio.shield(server.ready), FIRST)
            server.sync(files)
            res = await server.users([pl[:4] for pl in places], [root / n for n in near if kind_of(Path(n)) == kind],
                                     time.monotonic() + FIRST)
            server.used = time.monotonic()
        out = {}
        for p, ln, _, name, line in places:
            out[(p.relative_to(root).as_posix(), line, name)] = {
                f.relative_to(root).as_posix(): ls for f, ls in res.get((p, ln, name), {}).items() if f.is_relative_to(root)}
        return out
    except Exception as e:  # noqa: BLE001 - impact answers by name then
        log.debug("no real users: %s: %s", type(e).__name__, e)
        return None


async def check_changed(root: Path, olds: dict[str, str | None]) -> str:
    """For a coding program (Codex, Claude Code...) that wrote files with its own tools: {relative path: the text it had
    before the task, None for a file the task made}. What these changes broke in the files that use them, compared
    the same way as around the app's own writes ("" when nothing, or when it could not be checked)."""
    root = Path(root).resolve()
    out: list[tuple[str, dict]] = []
    for kind, family in FAMILY.items():
        mine = {root / r: o for r, o in olds.items() if kind_of(root / r) == kind}
        if not mine:
            continue
        try:
            files = await asyncio.to_thread(_project, root, family)
            server = await _server(kind, root) if files else None
            if server is None:
                continue
            async with server.lock:
                await asyncio.wait_for(asyncio.shield(server.ready), FIRST)
                near: list[Path] = []
                for p, old in mine.items():
                    new = syntax._read(p) if p.is_file() else None
                    near += await asyncio.to_thread(_dependents, p, files, None if old is None else old.encode("utf-8", "replace"), new)
                near = [p for p in dict.fromkeys(near) if p not in mine][:MAX_OPEN]
                look = near + [p for p, old in mine.items() if old is not None]
                # before: the changed files opened as they were (deleted ones too), the rest as on disk; closing them
                # puts the server back on the disk's version
                server.sync(files)
                proj = _Project(root, files, set().union(*(_gone(p, None if o is None else o.encode("utf-8", "replace"),
                                                                 syntax._read(p) if p.is_file() else None) for p, o in mine.items())))
                was = await server.errors(look, time.monotonic() + FIRST, {p: o for p, o in mine.items() if o is not None})
                base = {p: Counter(r["say"] for r in rows) for p, rows in (await asyncio.to_thread(_certain, kind, was, proj)).items()}
                now = await server.errors([p for p in dict.fromkeys(near + list(mine)) if p.is_file()], time.monotonic() + FIRST)
                rows = await asyncio.to_thread(_certain, kind, now, proj)
                server.used = time.monotonic()
            out += [(p.relative_to(root).as_posix(), r) for p, rs in rows.items() for r in _new(base.get(p, Counter()), rs)]
        except Exception as e:  # noqa: BLE001 - not checked: nothing is claimed
            log.info("program changes not checked: %s: %s", type(e).__name__, e)
    return _lines(out)
