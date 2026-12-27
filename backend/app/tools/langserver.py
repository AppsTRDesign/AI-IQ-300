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
from . import code_links, syntax
from .editing import _walk

log = logging.getLogger("aiiq.langserver")

PY, TS, PHP, JAVA, KT, DART, CS = {".py"}, {".js", ".jsx", ".mjs", ".cjs", ".ts", ".tsx"}, {".php"}, {".java"}, {".kt"}, {".dart"}, {".cs"}
FAMILY = {"python": PY, "ts": TS, "php": PHP, "java": JAVA, "kotlin": KT, "dart": DART, "csharp": CS}
BATCH = ("php", "java", "kotlin", "dart", "csharp")  # checkers run per check (no process stays): PHPStan, javac, kotlinc, dart analyze, csc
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
_fetching: dict[str, asyncio.Task] = {}  # checkers being downloaded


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
    def version(self) -> int:
        self.opened = getattr(self, "opened", 0) + 1
        return self.opened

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
                "uri": p.as_uri(), "languageId": LANG_ID.get(p.suffix.lower(), "javascript"), "version": self.version(),
                "text": "// @ts-check\n" * shift[p] + text}})
            if p in given:
                # Opened with other text than on disk, pyright looks at this file again but not at those that import it: a name
                # taken away counted as missing before the change too, and nothing was said (2026-12-26). A change reaches them.
                self.tell("textDocument/didChange", {"textDocument": {"uri": p.as_uri(), "version": self.version()},
                                                     "contentChanges": [{"text": "// @ts-check\n" * shift[p] + text}]})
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
                "uri": p.as_uri(), "languageId": LANG_ID.get(p.suffix.lower(), "javascript"), "version": self.version(),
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
                "uri": p.as_uri(), "languageId": LANG_ID.get(p.suffix.lower(), "javascript"), "version": self.version(),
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
    beside: tuple[str, ...] = ()  # files that are not of the language but that its checker reads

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
                for at in {p.parent for p in mine} | {self.root}:
                    for d in (at, *at.parents):
                        for name in self.beside:
                            if (d / name).is_file() and not (dst := tmp / d.relative_to(self.root) / name).exists():
                                dst.parent.mkdir(parents=True, exist_ok=True)
                                shutil.copyfile(d / name, dst)
                        if d == self.root:
                            break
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
    """PHP: PHPStan level 5 with only certain error kinds kept (see _judge); its own result cache keeps a repeat run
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
        neon = (f"parameters:\n  level: 5\n  tmpDir: {q(home / 'tmp')}\n  reportUnmatchedIgnoredErrors: false\n"
                f"  scanDirectories:\n    - {q(root)}\n")
        if skip:
            neon += "  excludePaths:\n    analyseAndScan:\n" + "".join(f"      - {q(root / d)}\n" for d in skip)
        (cfg := home / "phpstan.neon").write_text(neon, encoding="utf-8")
        return cfg

    async def _run(self, root: Path, paths: list[Path], until: float) -> dict[Path, list[dict]] | None:
        cfg = await asyncio.to_thread(self._config, root)
        # asked about one file that does not parse, PHPStan says nothing about all the others
        paths = await asyncio.to_thread(lambda: [p for p in paths if not syntax.check_syntax(p, 3.0)])
        if not paths:
            return {}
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
            for m in re.finditer(r"(?m)^([^\s:][^:\n]*?):(\d+):(\d+): compiler\.err\.([\w.]+)(?:: ?(.*))?$", out.replace("\r", "")):
                if (p := names.get(Path(m[1]).name)) is not None:
                    found.setdefault(p, []).append({"line": int(m[2]), "code": m[4], "message": m[5] or "", "at": int(m[3]) - 1})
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


class _Dart(_Batch):
    """Dart and Flutter: the analyzer that comes with them; only what it calls an error."""

    kind = "dart"
    min_time = 40.0  # the first run reads all of Flutter (17 s measured), later ones take 5
    beside = ("pubspec.yaml", "analysis_options.yaml", ".dart_tool/package_config.json")

    def __init__(self, root: Path, dart: str):
        super().__init__(root)
        self.dart = dart

    async def _run(self, root: Path, paths: list[Path], until: float) -> dict[Path, list[dict]] | None:
        homes = {next((d for d in p.parents if (d / "pubspec.yaml").is_file()), p.parent) for p in paths}
        by_name = {str(p).lower(): p for p in paths}
        found: dict[Path, list[dict]] = {}
        for home in sorted(homes):
            look = [str(home / d) for d in ("lib", "bin", "test", "integration_test") if (home / d).is_dir()] if (home / "pubspec.yaml").is_file() else []
            for spot in look or [str(home)]:  # not the folder itself: build/ and the packages' examples are in it
                if not any(str(p).lower().startswith(spot.lower()) for p in paths):
                    continue
                out = await self._proc([self.dart, "--suppress-analytics", "analyze", "--format=machine", spot], home, until)
                if out is None:
                    return None
                for m in re.finditer(r"(?m)^ERROR\|\w+\|(\w+)\|((?:[^|\\]|\\.)*)\|(\d+)\|(\d+)\|\d+\|(.*)$", out.replace("\r", "")):
                    if (p := by_name.get(m[2].replace("\\\\", "\\").lower())) is not None:
                        found.setdefault(p, []).append({"line": int(m[3]), "code": m[1].lower(), "message": re.sub(r"\\(.)", r"\1", m[5]), "at": int(m[4]) - 1})
        return found


# the global usings an SDK-style project gets with <ImplicitUsings>enable</ImplicitUsings> (and a file-based app always)
CS_USINGS = ("System", "System.Collections.Generic", "System.IO", "System.Linq", "System.Net.Http", "System.Threading",
             "System.Threading.Tasks")
CS_WEB_USINGS = ("System.Net.Http.Json", "Microsoft.AspNetCore.Builder", "Microsoft.AspNetCore.Hosting", "Microsoft.AspNetCore.Http",
                 "Microsoft.AspNetCore.Routing", "Microsoft.Extensions.Configuration", "Microsoft.Extensions.DependencyInjection",
                 "Microsoft.Extensions.Hosting", "Microsoft.Extensions.Logging")


def _tfm(spec: str) -> str:
    """The one target framework of a project ("net10.0"; "" for several or none)."""
    m = re.findall(r"<TargetFramework>\s*([\w.]+)\s*<", spec)
    return m[-1].split("-")[0] if m and "<TargetFrameworks>" not in spec else ""


class _Csc(_Batch):
    """C#: Roslyn's compiler from the .NET SDK on every .cs file of a project (its .csproj folder, without bin/ and
    obj/) against the framework's reference assemblies: no NuGet restore, no network, 0.4 s for a small project. A
    package the project uses is not here, so only errors about the project's own names count (see _judge)."""

    kind = "csharp"

    def __init__(self, root: Path, dotnet: str):
        super().__init__(root)
        base = Path(os.path.realpath(dotnet)).parent
        self.dotnet = dotnet
        self.csc = max(base.glob("sdk/*/Roslyn/bincore/csc.dll"), key=lambda p: [int(x) if x.isdigit() else 0 for x in p.parts[-4].replace("-", ".").split(".")])
        self.packs = base / "packs"

    def _refs(self, pack: str) -> list[Path]:
        found = sorted(self.packs.glob(f"{pack}/*/ref/net*"), key=lambda p: [int(x) if x.isdigit() else 0 for x in p.parts[-3].split(".")])
        return sorted(found[-1].glob("*.dll")) if found else []

    async def _run(self, root: Path, paths: list[Path], until: float) -> dict[Path, list[dict]] | None:
        import tempfile
        homes: dict[Path, list[Path]] = {}
        built = None
        for p in paths:
            home = next((d for d in p.parents if any(d.glob("*.csproj")) and d.is_relative_to(root)), None)
            if home is None:
                # outside every project of a folder that has projects: not built (a "dotnet new" template, a script)
                if built is None:
                    built = await asyncio.to_thread(lambda: next((True for f in _walk(root) if f.suffix == ".csproj"), False))
                if built:
                    continue
                home = root
            homes.setdefault(home, []).append(p)
        found: dict[Path, list[dict]] = {}
        for home in homes:
            proj = next(iter(sorted(home.glob("*.csproj"))), None)
            spec = (syntax._read(proj) or b"").decode("utf-8", errors="replace") if proj else ""
            web = bool(re.search(r'Sdk="Microsoft\.NET\.Sdk\.(?:Web|Razor|BlazorWebAssembly)"', spec))
            # the projects it references come along: their classes and extension methods are used here (a solution
            # of 13 projects gave "has no ..." for every extension method of the next project)
            linked, todo = [], [proj] if proj else []
            while todo and len(linked) < 40:
                cur = todo.pop()
                if cur in linked or not cur.is_file():
                    continue
                linked.append(cur)
                text = (syntax._read(cur) or b"").decode("utf-8", errors="replace")
                spec += text if cur != proj else ""
                todo += [(cur.parent / ref.replace("\\", "/")).resolve() for ref in re.findall(r'<ProjectReference\s+Include="([^"]+)"', text)]
            # MSBuild also reads the nearest Directory.Build.props / .targets above the project: ImplicitUsings, packages
            # and <Using> items often stand there (eShop: "Task could not be found" in every file without it)
            near: dict[str, Path] = {}
            for d in [home, *home.parents][:12]:
                for n in ("Directory.Build.props", "Directory.Build.targets"):
                    if n not in near and (d / n).is_file():
                        near[n] = d / n
            spec += "".join((syntax._read(f) or b"").decode("utf-8", errors="replace") for f in near.values())
            web = web or bool(re.search(r'Sdk="Microsoft\.NET\.Sdk\.(?:Web|Razor|BlazorWebAssembly)"', spec))

            def gather() -> list[Path]:
                out = []
                for d in [home, *(c.parent for c in linked if c.parent != home)]:
                    out += [f for f in (Path(x) for x in (_project(d, CS) or {})) if not ({"bin", "obj"} & set(f.relative_to(d).parts[:-1]))]
                return list(dict.fromkeys(out))
            files = await asyncio.to_thread(gather)
            refs = self._refs("Microsoft.NETCore.App.Ref")
            if web:
                refs += self._refs("Microsoft.AspNetCore.App.Ref")
            if re.search(r"<Use(?:WPF|WindowsForms)>\s*true", spec, re.I):
                refs += self._refs("Microsoft.WindowsDesktop.App.Ref")
            if not refs:
                return {}
            usings = re.search(r"<ImplicitUsings>\s*(?:enable|true)\s*<", spec, re.I) or not proj
            # A plain project with no package or other reference: every name is in the reference pack or in the project
            # itself, so an unknown type or namespace is a certain fault (System.KeyNotFoundException went unreported,
            # dotnet build failed on it, 2026-12-27). Razor, Blazor, Worker... make code of their own: not this.
            alone = bool(proj) and set(re.findall(r'Sdk="([^"]+)"', spec)) <= {"Microsoft.NET.Sdk"} \
                and not re.search(r"<(?:PackageReference|Reference|FrameworkReference|Analyzer|COMReference|Sdk)\b", spec) \
                and refs and _tfm(spec) == refs[0].parent.name  # net11.0 checked with the 10.0 pack lacks the newer types
            with tempfile.TemporaryDirectory(prefix="aiiq-csc-") as tmp:
                extra = []
                if usings:
                    g = Path(tmp) / "ImplicitUsings.g.cs"
                    extra.append(g)
                    g.write_text("".join(f"global using global::{u};\n" for u in CS_USINGS + (CS_WEB_USINGS if web else ())), encoding="utf-8")
                if own := re.findall(r'<Using\s+Include="([\w.]+)"\s*(?:Static="(true)"\s*)?(?:Alias="(\w+)"\s*)?/>', spec):
                    g = Path(tmp) / "Usings.g.cs"  # <Using Include="..."/> items of the project
                    g.write_text("".join(f"global using {'static ' if st else ''}{f'{al} = ' if al else ''}global::{u};\n" for u, st, al in own),
                                 encoding="utf-8")
                    extra.append(g)
                rsp = Path(tmp) / "csc.rsp"
                # a library has no Main ("CS5001" for every class library); the source generators of the packs run like
                # in dotnet build ([GeneratedRegex], [LoggerMessage], [JsonSerializable] fill partial members)
                kind = "exe" if re.search(r"<OutputType>\s*(?:Exe|WinExe)\s*<", spec, re.I) or not proj else "library"
                gens = [f for r in {x.parent for x in refs} for f in sorted((r.parents[1] / "analyzers" / "dotnet" / "cs").glob("*.dll"))
                        if alone and re.search(r"Generat", f.name)]  # only where every error is said: they double the time
                rsp.write_text("\n".join(["-nostdlib+", f"-t:{kind}", "-warn:0", *(f'-analyzer:"{g}"' for g in gens), "-langversion:latest", "-nullable:disable",
                                           "-unsafe+", f'-out:"{Path(tmp) / "check.dll"}"', *(f'-r:"{r}"' for r in refs),
                                           *(f'"{f}"' for f in [*files, *extra])]), encoding="utf-8")
                out = await self._proc([self.dotnet, "exec", str(self.csc), "-noconfig", "-nologo", "-preferreduilang:en", f"@{rsp}"],
                                       home, until, {**os.environ, "DOTNET_CLI_UI_LANGUAGE": "en", "DOTNET_NOLOGO": "1"})
            if out is None:
                return None
            by_name = {str(p).lower(): p for p in homes[home]}
            for m in re.finditer(r"(?m)^(.+?)\((\d+),(\d+)\): error (CS\d+): (.*)$", out.replace("\r", "")):
                at = Path(m[1]) if Path(m[1]).is_absolute() else home / m[1]  # csc names files inside its folder by their relative path
                if (p := by_name.get(str(at).lower())) is not None:
                    found.setdefault(p, []).append({"line": int(m[2]), "code": m[4], "message": m[5].strip(), "at": int(m[3]) - 1,
                                                    "alone": alone})
        return found


def dart_bin() -> str | None:
    """The dart program itself, without the .bat in front of it (that one looks for updates first)."""
    import shutil
    from .mobile import flutter_bin
    name = "dart.exe" if sys.platform == "win32" else "dart"
    if fl := flutter_bin():
        if (p := Path(os.path.realpath(fl)).parent / "cache" / "dart-sdk" / "bin" / name).is_file():
            return str(p)
    return shutil.which(name)


def _batch(kind: str, root: Path) -> "_Batch | None":
    import shutil
    from ..toolchain import BIN, dotnet_exe, kotlin_home
    if kind == "csharp":
        return _Csc(root, exe) if (exe := dotnet_exe()) else None
    if kind == "dart":
        return _Dart(root, dart) if (dart := dart_bin()) else None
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
    kotlin = kotlin_home()
    return _Kotlinc(root, home, kotlin) if kotlin else None


async def _server(kind: str, root: Path) -> "_Server | _Batch | None":
    """The running server of this folder, or a new one; None when it cannot run here."""
    key = (kind, str(root))
    if kind in BATCH:
        if (s := _servers.get(key)) is None:
            if (s := _batch(kind, root)) is None:
                if kind not in _missing:
                    _missing.add(kind)
                    log.warning("no %s checker here (PHP + phpstan.phar, a JDK 17+, data/bin/kotlinc, Flutter or Dart, the .NET SDK): its changes are "
                                "not checked", kind)
                    _fetch(kind)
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
    if kind_of(path) in ("java", "kotlin", "csharp"):
        return {m[1] for m in re.finditer(r"(?m)^\s*(?:(?:public|protected|private|internal|static|final|override|"
                                          r"lateinit|const|open|readonly|virtual|required|sealed|abstract|new)\s+)*(?:val|var|[\w<>\[\],.? ]+?)\s+(\w+)\s*(?:[=;:]|$)", text)
                if m[1] not in ("return", "new", "throw", "else")}
    if kind_of(path) == "dart":
        return {m[1] for m in re.finditer(r"(?m)^\s*(?:(?:static|final|const|late|var|external|covariant)\s+)*(?:[\w<>?,. ]+?\s+)?(\w+)\s*(?:=(?!=)|;|=>)", text)
                if m[1] not in ("return", "break", "continue", "this", "super", "rethrow")}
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
        self._framework: bool | None = None
        self._half: dict[Path, bool] = {}

    def half_read(self, name: str) -> bool:
        """Does a file that does not parse define this name? Then the checker did not see it, and nothing is said about it: one
        wrong bracket in functions.php gave some thirty "h() is not defined anywhere", and the model took the one right line
        among them for a mistake of the checker too (120B, 2026-12-26)."""
        n = re.escape(name.encode())
        rx = re.compile(rb"(?<![\w$])(?:function|class|interface|trait|enum|record|struct|object|type|def|fun|func|fn|const|let|var|val|static|void|"
                        rb"int|long|double|float|bool|boolean|string|String|public|private|protected)\s+[&*?]?\$?" + n + rb"(?![\w$])|"
                        rb"[>\]]\s+" + n + rb"\s*\(|(?m:^)\s*(?:async\s+)?" + n + rb"\s*\([^()\n]*\)\s*\{|\bdefine\s*\(\s*['\"]" + n + rb"['\"]")
        for p, src in zip(self.files, syntax.read_many(self.files)):
            if src and rx.search(src):
                if p not in self._half:
                    self._half[p] = bool(syntax.check_syntax(p, 3.0))
                if self._half[p]:
                    return True
        return False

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
                            rb"(?:setattr|defineProperty)\([^\n]*['\"]" + n + rb"['\"]|__dict__[^\n]*['\"]" + n + rb"['\"]|"
                            # a, x.name = ... and [this.name, b] = ...
                            rb"(?m:^[^=\n(]*\." + n + rb"\s*[,\]][^=\n(]*=(?!=))|(?m:^[^=\n(]*,\s*[\w.]+\." + n + rb"\s*\]?\s*=(?!=))")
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
        if kind_of(p) == "csharp" and re.search(r"\bpartial\b|\bdynamic\b", head):  # its other parts may be generated
            return False
        head = re.sub(r"\bclass\s+\w+(?:<[^>]*>)?(?:\s*\([^)]*\))?", " ", re.sub(r"(?s)/\*.*?\*/|//[^\n]*", " ", head), count=1)
        parents = re.findall(r"\b(?:extends|implements)\s+([\w\\.<>, ]+?)(?=\s+(?:implements|extends|permits)\b|\s*$)", head)
        names = [x.strip() for g in parents for x in re.sub(r"<[^>]*>", "", g).split(",") if x.strip()]
        if kind_of(p) in ("kotlin", "csharp") and ":" in head:  # class A(..) : B(), C
            names += [x.strip() for x in re.sub(r"<[^>]*>|\([^)]*\)", "", head.split(":", 1)[1]).split(",") if x.strip()]
        names += re.findall(r"(?m)^\s*use\s+\\?([\w\\]+)\s*[;{,]", body) if kind_of(p) == "php" else []
        return all(self.closed(re.split(r"[\\.]", n)[-1].split()[0], seen | {cls}) for n in names)

    def framework(self) -> bool:
        """Do functions and classes come from outside the folder: WordPress, a Composer project without its vendor folder?"""
        if self._framework is None:
            srcs = syntax.read_many(self.files)
            self._framework = ((self.root / "composer.json").is_file() and not (self.root / "vendor").is_dir()) or any(
                s and re.search(rb"(?m)\bABSPATH\b|^\s*\*?\s*(?:Plugin|Theme) Name:|\badd_action\(|\bget_header\(|\bwp_head\(|\bJFactory\b|\beval\(", s)
                for s in srcs)
        return self._framework

    def sets_variable(self, name: str) -> bool:
        """Does any file of the project give this PHP variable a value? An included file shares the variables of the one
        that includes it, which PHPStan does not follow."""
        n = rb"\$" + re.escape(name.encode()) + rb"\b"
        rx = re.compile(n + rb"\s*(?:\[[^\]\n]*\]\s*)*(?:=(?!=)|\.=|\?\?=|\+=|\+\+)|\bas\s[^)\n]*" + n + rb"|\b(?:global|static|catch|function|fn|list|use)\b[^;{\n]*"
                        + n + rb"|\[[^\]\n]*" + n + rb"|&\s*" + n + rb"|\bextract\(|\$\$")
        return name in ("this", "argv", "argc") or any(s and rx.search(s) for s in syntax.read_many(self.files))

    def asks_for(self, module: str) -> bool:
        """Does the project keep a list of its packages? Then that list decides, not what is installed here (a package is
        often called otherwise than its module: PIL is pillow)."""
        for n in ("requirements.txt", "requirements-dev.txt", "pyproject.toml", "setup.py", "setup.cfg", "Pipfile", "environment.yml"):
            if (self.root / n).is_file() and (syntax._read(self.root / n) or b"").strip():
                return True
        return False

    def js_name(self, name: str) -> bool:
        n = re.escape(name.encode())
        rx = re.compile(rb"\b(?:function\*?|class|const|let|var|enum|namespace|type|interface|declare)\s+[^=;\n]*(?<![\w$])" + n + rb"(?![\w$])|"
                        rb"(?:window|globalThis|self)(?:\.|\[['\"])" + n + rb"(?![\w$])|(?<![\w$.])" + n + rb"\s*=(?!=)")
        if any(s and rx.search(s) for s in syntax.read_many(self.files)):
            return True
        # a script from the web can bring any name to the page
        return any(re.search(rb"<script[^>]+src=[\"']?(?:https?:)?//", s or b"") or re.search(rb"(?<![\w$])(?:function|var|let|const|class)\s+" + n + rb"(?![\w$])", s or b"")
                   for p in [*self.root.glob("*.html"), *self.root.glob("*.php"), *self.root.glob("*/*.html"), *self.root.glob("*/*.php")][:200]
                   for s in (syntax._read(p),))

    def takes(self, fn: str, param: str) -> bool:
        """Does a definition of fn in the project, not an override of a library's, name this parameter? (Gradle's
        apply(plugin=...) was taken for the project's `override fun apply(target: Project)`: 51 wrong alarms, 2026-12-21)"""
        rx = re.compile(rb"\b" + re.escape(param.encode()) + rb"\s*:")
        given = re.compile(rb"\b" + re.escape(param.encode()) + rb"\s*:[^,)]*=")  # with a default an override inherits
        if any(src and fn.encode() in src and any(given.search(h.encode()) for h in _signatures(p, src).get(fn, ()))
               for p, src in zip(self.files, syntax.read_many(self.files))):
            return False
        for p, src in zip(self.files, syntax.read_many(self.files)):
            if src and fn.encode() in src:
                # an override implements a library's function of the same name, which calls may mean instead
                if any(rx.search(h.encode()) and not re.search(r"\boverride\b", h) for h in _signatures(p, src).get(fn, ())):
                    return True
        return False

    def fills_itself(self, cls: str) -> bool:
        """Object.assign(this, {...}) gives a class members the checker does not see (74 wrong alarms on the app's own
        screens, 2026-12-24)."""
        rx = re.compile(rb"\bclass\s+" + re.escape(cls.encode()) + rb"\b")
        return any(s and rx.search(s) and re.search(rb"(?:Object\.)?assign\(\s*this\b|this\s*\[", s) for s in syntax.read_many(self.files))

    def lacks(self, cls: str, name: str) -> bool:
        return self.is_type(cls) and not self.fills_itself(cls) and not self.set_outside(name) and not self.in_subclass(cls, name)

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


_php_own: dict[str, tuple[str, dict]] = {}


def _php_has(name: str, cls: str = "") -> str:
    """For a name PHP does not have: what the installed PHP has instead, asked of PHP itself. A model that is sure of
    PDO::ATTR_ERRMODE_EXCEPTION believes the checker only when it sees the right name next to it."""
    import difflib
    import shutil
    import subprocess
    php = shutil.which("php")
    if not php:
        return ""
    if cls not in _php_own:
        ask = ("$c=" + json.dumps(cls) + ";$o=['v'=>PHP_VERSION,'n'=>[]];if($c===''){$o['n']=get_defined_functions()['internal'];}"
               "elseif(class_exists($c)||interface_exists($c)){$r=new ReflectionClass($c);$o['n']=array_merge(array_keys($r->getConstants()),"
               "array_map(fn($m)=>$m->getName(),$r->getMethods()));}echo json_encode($o);")
        try:
            out = subprocess.run([php, "-r", ask], capture_output=True, timeout=10, stdin=subprocess.DEVNULL,
                                 creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)).stdout.decode("utf-8", "replace")
            got = json.loads(out[out.index("{"):])
        except (OSError, ValueError, subprocess.SubprocessError):
            got = {"v": "", "n": []}
        _php_own[cls] = got
    got = _php_own[cls]
    low = {n.lower(): n for n in got["n"]}
    near = [low[n] for n in difflib.get_close_matches(name.lower(), list(low), 2, 0.8)]
    # ATTR_ERRMODE_EXCEPTION is ATTR_ERRMODE and ERRMODE_EXCEPTION in one: with only the second named, a model wrote
    # setAttribute(ERRMODE_EXCEPTION, ERRMODE_EXCEPTION), which runs and does nothing (2026-12-26)
    if (begin := max((n for n in low if len(n) > 5 and name.lower().startswith(n + "_")), key=len, default="")) and low[begin] not in near:
        near.insert(0, low[begin])
    if not near:
        return ""
    way = f"{cls}::" if cls else ""
    return f" in PHP {got['v']}, looked up in the installed PHP; it has {' and '.join(way + n for n in near)}"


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
        # PHP's own classes and functions, which the checker knows whole: PDO::ATTR_ERRMODE_EXCEPTION does not exist, and
        # a model looked for that for twelve turns in its database code (120B, 2026-12-24)
        own = lambda c: not proj.kinds(last(c)) and not proj.framework() and not (proj.root / "vendor").is_dir()  # noqa: E731
        if code == "classConstant.notFound" and (m := re.search(r"undefined constant ([\w\\]+)::(\w+)", msg)) and (own(m[1]) or proj.closed(last(m[1]))):
            return f"{last(m[1])}::{m[2]} does not exist{_php_has(m[2], last(m[1]))}", False
        if code in ("method.notFound", "staticMethod.notFound") and (m := re.search(r"undefined (?:static )?method ([\w\\]+)::(\w+)\(", msg)) and own(m[1]):
            return f'{last(m[1])} has no "{m[2]}"{_php_has(m[2], last(m[1]))}', False
        if code == "arguments.count" and (m := re.match(r"(?:Function|Method|Static method|Class) ([\w\\]+)", msg)) and own(m[1]):
            return msg.rstrip("."), False
        # $db->prepare(..)->execute([..])->fetch(): the site stood still with it on nine lines, and nothing had been said (2026-12-26)
        if code in ("method.nonObject", "property.nonObject") and (m := re.match(r"Cannot (?:call method|access property) (\$?\w+)(?:\(\))? on (.+)\.$", msg)) \
                and (kinds := re.sub(r"<[^<>]*>|\{[^{}]*\}", "", re.sub(r"<[^<>]*>|\{[^{}]*\}", "", m[2])).split("|")) \
                and all(re.fullmatch(r"(?:non-empty-)?(?:bool|int|float|string|null|void|true|false|array|list|\S+-string)", k.strip("() ")) for k in kinds):
            got = "/".join(dict.fromkeys(k.strip("() ") for k in kinds if k != "null")) or "null"
            what = f"->{m[1].lstrip('$')}" + ("" if m[1].startswith("$") else "()")
            return f"{what} is called on a value of type {got}, which has no methods: what stands before it returns {got}, not an object" + \
                (" (execute() only says whether it worked: keep the statement in a variable, run it, then fetch from the variable)" if got == "bool" and m[1].startswith("fetch") else ""), False
        if code == "argument.type" and (m := re.match(r"Parameter #\d+ (\$\w+) of (?:function|method|static method|class) ([\w\\:]+?)(?:\(\))?(?: constructor)? expects ([^,]+), (.+) given\.$", msg)) \
                and proj.kinds(last(m[2].split("::")[-1])) | proj.kinds(last(m[2].split("::")[0])):
            want, got = m[3], re.sub(r"[<{(].*", "", m[4])
            scalar = {"int", "string", "bool", "float"}
            strict = re.search(r"(?i)\bdeclare\s*\(\s*strict_types\s*=\s*1", text)
            if "|" not in m[4] and want in scalar and (got in ("array", "null") or strict and got in scalar and got != want and (got, want) != ("int", "float")) \
                    and any(s and re.search(rb"function\s+&?" + (b"__construct" if "constructor" in msg else last(m[2]).split("::")[-1].encode()) + rb"\s*\([^{;]*?\w\s+&?(?:\.\.\.)?" + re.escape(m[1].encode()) + rb"\b", s) for s in syntax.read_many(proj.files)):  # a type that stands only in the comment stops nothing
                return f"{last(m[2])}(): {m[1]} has to be {want}, {got} is given: PHP stops with a TypeError", False
        if code == "constant.notFound" and (m := re.search(r"[Cc]onstant ([\w\\]+)", msg)) and "\\" not in m[1] and not proj.framework() \
                and not any(s and re.search(rb"\b(?:define\s*\(\s*['\"]|const\s+)" + m[1].encode() + rb"\b", s) for s in syntax.read_many(proj.files)):
            return f"the constant {m[1]} {NOWHERE}", True
        if code in ("function.notFound", "class.notFound") and (m := re.search(r"(?:[Ff]unction|class) ([\w\\]+)", msg)) \
                and "\\" not in m[1] and not proj.framework():
            return f"{'function' if code[0] == 'f' else 'class'} {m[1]}{'()' if code[0] == 'f' else ''} {NOWHERE}{_php_has(m[1]) if code[0] == 'f' else ''}", True
        if code == "variable.undefined" and (m := re.search(r"[Vv]ariable:? \$(\w+)", msg)) and not proj.sets_variable(m[1]):
            return f"${m[1]} is never given a value", False
        if code.endswith(".fileNotFound") and (m := re.search(r'"([^"]+)"', msg)):
            return f"there is no file {m[1]}", True
        return None
    if kind == "java":
        args = [x.strip() for x in re.split(r",(?![^(]*\))", msg)]
        simple = lambda s: re.sub(r"<.*", "", s).rsplit(".", 1)[-1]  # noqa: E731 - shop.core.Cart -> Cart
        if code in ("cant.resolve.location.args", "cant.resolve.location") and len(args) >= 5:
            name = args[1]
            where = re.search(r"location(?:\.1)?: kindname\.\w+, [^,]*?,? ?([\w.$<>]+)\)?\s*$", args[-1]) \
                if "location.1" in args[-1] else re.search(r"location: kindname\.(?:class|interface|enum), ([\w.$<>]+)", args[-1])
            line = text.split("\n")[e["line"] - 1] if 0 < e["line"] <= text.count("\n") + 1 else ""
            line = line.expandtabs(8)  # javac counts a tab as up to eight columns
            fetched = re.search(rf"(?m)^\s*import\s+(?:static\s+)?[\w.]+\.(?:{re.escape(name)}|\*)\s*;", text)
            if fetched and name not in proj.gone and not proj.kinds(name):
                return None  # a library that is not here
            member = "location.1" in args[-1] or line[:e["at"]].rstrip().endswith(".") or line[e["at"]:].startswith(".")  # x.name / Type.name, not a bare name
            if member and where and proj.closed(cls := simple(where[1])) and args[0] in ("kindname.method", "kindname.variable"):
                return f'{cls} has no "{name}"', False
            if args[0] in ("kindname.class", "kindname.method", "kindname.variable") and name in proj.gone:
                return f'"{name}" is used but it no longer exists', False
            if not member and args[0] in ("kindname.method", "kindname.variable") and where and proj.closed(cls := simple(where[1])) \
                    and not re.search(r"(?m)^\s*import\s+static\b[^;]*\*", text):
                return f'"{name}" {NOWHERE} (used in {cls})', False
            if args[0] == "kindname.class":
                return f"class {name} {NOWHERE} and is not imported", True
        if code == "cant.resolve" and len(args) >= 2 and args[1] in proj.gone:
            return f'"{args[1]}" is used but it no longer exists', False
        # Cart::total where Cart has no total any more
        if code == "invalid.mref" and (m := re.search(r"cant\.resolve\.location(?:\.args)?: kindname\.(?:method|variable), (\w+),.*"
                                                      r"location: kindname\.(?:class|interface|enum|record), ([\w.$]+)", msg)) \
                and proj.closed(cls := simple(m[2])):
            return f'{cls} has no "{m[1]}"', False
        if code in JAVA_SURE:
            return f"{TYPED}{JAVA_SURE[code]}{' (' + msg[:120] + ')' if msg else ''}", False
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
        elif m and not line.lstrip().startswith("import ") and m[1] not in ("R", "BuildConfig", "databinding") \
                and not re.search(r"(?m)^package\s+(?:androidx?|kotlinx?|org\.jetbrains)\.", text):
            return f'"{m[1]}" {NOWHERE} and is not imported', True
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
    if kind == "csharp":
        simple = lambda t: re.sub(r"<.*", "", t).rsplit(".", 1)[-1]  # noqa: E731 - Shop.Cart<T> -> Cart
        if code in CS_SYNTAX:
            return f"does not parse: {msg[:160]}", False
        if code in ("CS1061", "CS0117") and (m := re.match(r"'([\w.<>,\s]+)' does not contain a definition for '(\w+)'", msg)) \
                and proj.closed(cls := simple(m[1])):
            return f'{cls} has no "{m[2]}"', False
        if code == "CS7036" and (m := re.search(r"required parameter '(\w+)' of '([\w.<>]+)\.(\w+)\(", msg)) and proj.kinds(simple(m[2])):
            return f"{simple(m[2])}.{m[3]}(): parameter {m[1]} is not given", False
        if code == "CS1501" and (m := re.match(r"No overload for method '(\w+)' takes (\d+) arguments", msg)) and m[1] in proj.gone:
            return f"{m[1]}(): wrong number of arguments", False
        if code == "CS0029" and (m := re.match(r"Cannot implicitly convert type '([\w.?\[\]]+)' to '([\w.?\[\]]+)'", msg)) \
                and all(t.rstrip("?[]") in CS_BUILTIN or proj.closed(simple(t)) for t in (m[1], m[2])):
            return f"{TYPED}{msg[:160]}", False
        if code == "CS0535" and (m := re.search(r"'([\w.<>]+)' does not implement interface member '([\w.<>]+)\.(\w+)\(", msg)) \
                and "interface" in proj.kinds(simple(m[2])) and proj.closed(simple(m[1])):  # a base class of a package may have it
            return f"{TYPED}{msg[:160]}", False
        if code in ("CS0103", "CS0246") and (m := re.search(r"name '(\w+)'", msg)) and m[1] in proj.gone:
            return f'"{m[1]}" is used but it no longer exists', False
        if e.get("alone"):  # a project with nothing from outside: what the compiler says is what dotnet build says
            return f"{TYPED}{msg[:160]}", False
        return None
    if kind == "dart":
        if code in ("uri_does_not_exist", "uri_does_not_exist_in_doc_import"):
            m = re.search(r"'([^']+)'", msg)
            return (f"there is no file {m[1]}", True) if m and ":" not in m[1] and not re.search(r"\.(?:g|freezed|gr|config|mocks)\.dart$", m[1]) else None
        if code.startswith(("undefined_", "non_type_", "not_a_type", "creation_with_non_type", "extends_non_class", "cast_to_non_type")):
            names = re.findall(r"'([^']+)'", msg)
            if not names or names[0].startswith("_$"):  # written by build_runner
                return None
            if proj.kinds(names[0]) - {"method"} and not re.search(r"for the (?:type|class|extension)", msg):
                return f'"{names[0]}" is used but not imported', False
            on = re.search(r"for the (?:type|class|extension|mixin) '([\w$]+)", msg)
            # a bare name inside a class is also reported as missing in that class: Home() in _MainState
            line = text.split("\n")[e["line"] - 1] if 0 < e["line"] <= text.count("\n") + 1 else ""
            if on and line[:e["at"]].rstrip().endswith((".", "?", "!")):
                return f'{on[1]} has no "{names[0]}"', False
            if proj.kinds(names[0]) - {"method"}:
                return f'"{names[0]}" is used but not imported', False
            return f'"{names[0]}" {NOWHERE} and is not imported', True
        return TYPED + msg[:260].rstrip("."), False
    if kind == "python":
        if code == "reportMissingImports":
            m = re.match(r'Import "([^"]+)"', msg)
            if m and proj.local_module(m[1]) and not proj.has_module(m[1]) and not _guarded(text, e["line"]):
                return f'there is no module "{m[1]}" in the project', True
            if m and not proj.local_module(m[1]) and not _guarded(text, e["line"]) and not proj.asks_for(m[1]):
                return f'the package "{m[1]}" is not installed here and no requirements file names it', True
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
        if m and m[1] not in OUTSIDE_JS and not m[1].startswith("__") and not proj.js_name(m[1]):
            return f'"{m[1]}" {NOWHERE}', True
    if code == "2588" and (m := re.match(r"Cannot assign to '([\w$]+)'", msg)):
        return f'"{m[1]}" is a const and gets a new value', False
    if code in TS_TYPE and path.suffix.lower() in (".ts", ".tsx"):
        return TYPED + msg[:240], False
    return None


NOWHERE = "is not defined anywhere in the project"
# C# errors of the parser: certain in any project, with or without its packages
CS_SYNTAX = {"CS1001", "CS1002", "CS1003", "CS1009", "CS1010", "CS1011", "CS1012", "CS1013", "CS1014", "CS1015", "CS1018", "CS1019",
             "CS1022", "CS1024", "CS1026", "CS1031", "CS1032", "CS1035", "CS1037", "CS1039", "CS1040", "CS1056", "CS1513", "CS1514",
             "CS1519", "CS1520", "CS1525", "CS1526", "CS1529", "CS1733", "CS8124", "CS8641"}
CS_BUILTIN = {"string", "int", "long", "short", "byte", "sbyte", "uint", "ulong", "ushort", "double", "float", "decimal", "bool",
              "char", "object", "System.String", "System.Int32", "System.Int64", "System.Double", "System.Boolean", "System.Decimal"}
# javac's errors about the flow of one method: it looks for them only when every name was found
JAVA_SURE = {"missing.ret.stmt": "a path of this method returns nothing", "var.might.not.have.been.initialized": "a variable is read before it has a value",
             "unreported.exception.need.to.catch.or.throw": "an exception is neither caught nor declared",
             "unreachable.stmt": "this line can never run", "cant.assign.val.to.var": "a final value is assigned again",
             "does.not.override.abstract": "an abstract method is not written", "already.defined": "this name is defined twice"}
TS_TYPE = {"2322", "2345", "2741", "2739", "2365", "2769"}
# Names that the page, the test runner or a script loaded from the web gives
OUTSIDE_JS = set("process require module exports __dirname __filename Buffer global describe it test expect beforeEach afterEach beforeAll "
                 "afterAll jest vi chrome browser google React ReactDOM Vue jQuery $ _ L THREE gsap Chart d3 axios moment bootstrap Swal Deno Bun "
                 "FontFace define cy Cypress wp Alpine htmx Stripe firebase YT fbq gtag dataLayer JSX NodeJS".split())


# A type error is certain only when every name in its file resolves: a missing library makes unknown types, and those
# give type errors that are not real. _certain keeps them only for such files.
TYPED = "this does not compile: "
JAVA_TYPE = ("prob.found.req", "incomparable.types", "operator.cant.be.applied", "operator.cant.be.applied.1")
KT_TYPE = re.compile(r"(?i)(none of the following candidates is applicable|(argument|return|initializer|assignment)? ?type mismatch)")
UNRESOLVED = re.compile(r"(?i)^(cant\.resolve|doesnt\.exist|cant\.access|not\.def\.public|unresolved reference|cannot access|"
                        r"missing dependency|cannot find (?:module|name)|.*not found)")


def _guarded(text: str, line: int) -> bool:
    """An import inside try: the file itself is ready for it to fail."""
    try:
        return any(isinstance(n, (ast.Try, ast.If)) and n.lineno < line <= (n.end_lineno or 0) for n in ast.walk(ast.parse(text)))
    except (SyntaxError, ValueError):
        return True


_NAMED = re.compile(r'(?:\b(?:function|class|constant|module) |"\$?|::|member \')([A-Za-z_]\w*)')


def _certain(kind: str, found: dict[Path, list[dict]], proj: _Project, was: dict[Path, str | None] | None = None) -> dict[Path, list[dict]]:
    """was: the text of files that were checked as they had been, not as they are on disk."""
    out = {}
    for p, errs in found.items():
        text = ((was or {}).get(p) or (syntax._read(p) or b"").decode("utf-8", errors="replace")) if errs else ""
        rows = [{"line": e["line"], "say": v[0], "later": v[1]} for e in errs if (v := _judge(kind, p, text, e, proj))]
        if any(UNRESOLVED.match(e["code"] if kind == "java" else e["message"]) for e in errs):
            rows = [r for r in rows if not r["say"].startswith(TYPED) or any(x in r["say"] for x in JAVA_SURE.values())]
        # C#: a type or namespace of a package that is not here makes overloads and conversions go wrong around it
        if kind == "csharp" and any(e["code"] in ("CS0246", "CS0234", "CS0103", "CS0012") and not e.get("alone") for e in errs):
            rows = [r for r in rows if not r["say"].startswith(TYPED)]
        # Kotlin: an import that is not found (a library this computer has not) leaves every name of it unknown
        lines = text.split("\n")
        if kind == "kotlin" and any("nresolved reference" in e["message"] and lines[e["line"] - 1:e["line"]] and lines[e["line"] - 1].lstrip().startswith("import ") for e in errs):
            rows = [r for r in rows if not r["later"]]
        # Dart: a package that is not fetched yet leaves every name of it unknown, and so do files a generator writes
        if kind == "dart" and any(e["code"] in ("uri_does_not_exist", "uri_has_not_been_generated") and re.search(r"'\w+:|\.(?:g|freezed|gr|config|mocks)\.dart'", e["message"]) for e in errs):
            rows = [r for r in rows if r["say"].startswith("there is no file ")]
        hidden = {n: proj.half_read(n) for n in {n for r in rows for n in _NAMED.findall(r["say"])}}
        rows = [r for r in rows if not any(hidden[n] for n in _NAMED.findall(r["say"]))]
        if len({r["say"] for r in rows if NOWHERE in r["say"]}) > 8:  # that many unknown names come from somewhere else
            rows = [r for r in rows if NOWHERE not in r["say"]]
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
        self.taken: set[str] = set()  # files written just before this one whose check it takes along
        self.pending: list[tuple[str, dict]] = []  # names the file uses that nothing defines yet
        self.later = False  # one of several files of a reply: looked at together with them (together())
        fresh = ctx.__dict__.setdefault("made_new", set())
        if new is not None and not self.target.exists():
            fresh.add(str(self.target))
        self.had = str(self.target) not in fresh  # it was there before this task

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
        if self.server is not None:
            try:
                if et is None:
                    await self._after()
            except Exception as e:  # noqa: BLE001
                log.info("not checked: %s: %s", type(e).__name__, e)
            finally:
                self._release()
        if et is None and self.later:
            self.ctx.check_links[str(self.target)] = True
        elif et is None:
            try:
                await self._links()
            except Exception as e:  # noqa: BLE001
                log.info("links not checked: %s: %s", type(e).__name__, e)
        return False

    async def _links(self) -> None:
        """What is still open after this write: names the project does not define yet, tables and columns its SQL asks for,
        ids, packages, linked pages (code_links.py). Each is said once; what is left at the end is said again."""
        root = Path(self.ctx.root).resolve()
        rows = [(rel, r["line"], r["say"]) for rel, r in self.pending]
        links = []
        if self.new is not None and self.target.is_relative_to(root) and not await asyncio.to_thread(syntax.check_syntax, self.target, 3.0):
            more, links = await asyncio.to_thread(code_links.look, root, [self.target])
            rows += more
        told = self.ctx.open_told
        rows = [r for r in rows if (r[0], r[2]) not in told]
        links = [r for r in links if ("", r[2]) not in told]
        told |= {(r[0], r[2]) for r in rows} | {("", r[2]) for r in links}
        if rows:
            self.note += ("\nDoes not fit yet. Correct the line, or write what is missing with the next files:\n"
                          + "\n".join(f"- {rel} line {ln}: {say}" for rel, ln, say in rows[:SHOWN])
                          + (f"\n- ... {len(rows) - SHOWN} more" if len(rows) > SHOWN else ""))
        if links:
            self.note += "\nLinked here, not made yet: " + ", ".join(dict.fromkeys(r[2] for r in links))[:300]
        kind = kind_of(self.target)
        if kind in _missing and kind not in told:
            told.add(kind)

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
        if self.kind is None and self.ctx.check_together and self.new is not None and self.target.is_relative_to(self.root):
            self.later = True
        if self.kind is None or not self.target.is_relative_to(self.root) or self.root == Path(self.root.anchor) or self.root == Path.home():
            return
        self.family = FAMILY[self.kind]
        files = await asyncio.to_thread(_project, self.root, self.family)
        if files is None:
            return
        self.old = await asyncio.to_thread(syntax._read, self.target) if self.target.is_file() else None
        new = None if self.new is None else self.new.encode("utf-8", errors="replace")
        near = await asyncio.to_thread(_dependents, self.target, files, self.old, new)
        if self.ctx.check_together and self.new is not None:
            had = self.ctx.check_waiting.setdefault(self._rel(self.target), {"old": self.old, "near": set()})
            had["near"] |= {self._rel(p) for p in near}
            self.later = True
            return
        if not near and self.new is None:
            return
        server = await _server(self.kind, self.root)
        if server is None:
            return
        self.ctx.checks_ahead = getattr(self.ctx, "checks_ahead", 0) + 1  # writes of this task that still come after this one
        try:
            await asyncio.wait_for(server.lock.acquire(), FIRST)
        finally:
            self.ctx.checks_ahead -= 1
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
            # Several new files in one reply: each run looks at the project once more (2.6 s for PHP), seven files took 12 s.
            # Whoever comes next takes this one along, the last one looks at all of them.
            wait = self.ctx.__dict__.setdefault("checks_later", set())
            known = all(self._rel(p) in self.ctx.uses_base for p in (self.target, *self.near))  # how they were before the task is known
            if getattr(self.ctx, "checks_ahead", 0) and not gone and (known or self.old is None):
                wait |= {self._rel(self.target), *(self._rel(p) for p in self.near)}
                return
            look += [p for r in sorted(wait) if (p := self.root / r).is_file() and p not in look and kind_of(p) == self.kind]
            self.taken = wait & {self._rel(p) for p in look}
            wait -= self.taken
            await self._base_after(look, files)
        rows = await _broken(self.server, look, files, self.ctx, time.monotonic() + WARM)
        before = {(rel, r["say"]) for rel, rs in open_now.items() for r in rs}
        for rel in rows:
            open_now.pop(rel, None)
        fresh = []
        self.pending = [(rel, r) for rel in (self._rel(self.target), *sorted(self.taken)) for r in rows.get(rel, []) if r["later"]] if self.new is not None else []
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
            self.ctx.uses_told = True
            self.note = ("\nThis change does not fit the code around it (checked by the language server). Fix these lines, "
                         "or go on if changing them is your next step:\n" + _lines(fresh))
        if unsure:
            self.note += (f"\nThese lines use a name that is gone from {self._rel(self.target)} now, and the code does not say what kind "
                          "of object they use it on. Look at them: if it comes from there, change them too:\n"
                          + "\n".join(f"- {self._rel(p)} line {ln}: .{n}" for p, ln, n in unsure[:SHOWN]))
        if self.note and self.had:  # a change in code that was there: a weak model fixed these lines and forgot the second half
            # of the request (2 of 6 runs even with a general "go on" line, 2026-12-20). Not for a file that is new
            goal = re.sub(r"\s+", " ", str(getattr(self.ctx, "goal", "") or "")).strip()
            self.note += ("\nThen go on with the user's request: parts of it that are not done yet stay to do."
                          + (f' The request: "{goal[:600]}{"…" if len(goal) > 600 else ""}"' if goal else ""))
        await _trim(self.server)


NAMES = {"python": "Python", "ts": "JavaScript / TypeScript", "php": "PHP", "java": "Java", "kotlin": "Kotlin", "dart": "Dart", "csharp": "C#"}


def _missing_why(kind: str) -> str:
    """Why this language is not checked here, and what the app does about it."""
    import shutil
    if kind == "php":
        return "PHP is not installed." if not shutil.which("php") else "its checker (PHPStan) is being downloaded."
    if kind == "java":
        return "there is no JDK."
    if kind == "dart":
        return "Flutter is not installed (mobile_env action=setup brings it)."
    if kind == "kotlin":
        from .mobile import java_home
        return "its compiler is being downloaded." if java_home() else "there is no JDK."
    if kind == "csharp":
        return "the .NET SDK is being downloaded."
    return "its checker is not installed (Node.js or the npm package is missing)."


def _fetch(kind: str) -> None:
    """A checker that is missing here is fetched once in the background: the next file of that language is checked."""
    from .. import toolchain
    if kind in toolchain.CHECKERS and kind not in _fetching:
        async def get():
            try:
                state = await toolchain.CHECKERS[kind]()
                log.info("%s checker: %s", kind, state)
                if state in ("phpstan.phar", "kotlinc", "dotnet"):
                    _missing.discard(kind)
            except Exception as e:  # noqa: BLE001 - said to the model as missing
                log.warning("%s checker not fetched: %s", kind, e)
        _fetching[kind] = asyncio.create_task(get())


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


def _lines(rows: list[tuple[str, dict]], shown: int = SHOWN) -> str:
    """One line for each thing that is wrong, with all the places it stands at."""
    at: dict[str, dict[str, set[int]]] = {}
    for rel, r in rows:
        at.setdefault(r["say"], {}).setdefault(rel, set()).add(r["line"])
    more = f"\n- ... {len(at) - shown} more" if len(at) > shown else ""
    spot = lambda rel, n: f"{rel} line{'s' if len(n) > 1 else ''} {', '.join(map(str, sorted(n)[:6]))}{' ...' if len(n) > 6 else ''}"  # noqa: E731
    return "\n".join(f"- {'; '.join(spot(rel, n) for rel, n in list(where.items())[:12])}{f' and {len(where) - 12} more files' if len(where) > 12 else ''}: {say}"
                     for say, where in list(at.items())[:shown]) + more


async def together(ctx) -> tuple[str, bool]:
    """Several files written in one reply, looked at once when all of them are there: (what the model is told, whether all is
    well). Each file by itself was judged against the half-written rest, and what was wrong stood in the result of another
    file, seven results further on: the model read "created db.php" and went on (2026-12-26)."""
    waiting, links = ctx.check_waiting, list(ctx.check_links)
    ctx.check_waiting, ctx.check_links = {}, {}
    root = Path(ctx.root).resolve()
    links = [p for x in links if (p := Path(x)).is_file()]
    if not links:
        return "", False
    broken = [(p.relative_to(root).as_posix(), {"line": ln, "say": say}) for p in links
              for ln, say in (await asyncio.to_thread(syntax.check_syntax, p, 3.0) or [])]
    unread = {rel for rel, _ in broken}
    sure: list[tuple[str, dict]] = []
    open_: list[tuple[str, dict]] = []
    looked, unchecked = 0, set()
    for kind, family in FAMILY.items():
        mine = [root / r for r in waiting if kind_of(root / r) == kind and (root / r).is_file() and r not in unread]
        if not mine:
            continue
        try:
            files = await asyncio.to_thread(_project, root, family) or {}
            for p in mine:  # names this reply took away or gave other arguments: who still uses them is told
                if (old := waiting[p.relative_to(root).as_posix()]["old"]) is not None:
                    ctx.uses_gone |= await asyncio.to_thread(_gone, p, old, syntax._read(p))
            server = await _server(kind, root)
            if server is None:
                unchecked.add(kind)
                continue
            near = {root / r for m in mine for r in waiting[m.relative_to(root).as_posix()]["near"]} | {root / r for r in ctx.broken_uses}
            look = [*mine, *sorted(p for p in near if p not in mine and p.is_file() and kind_of(p) == kind)][:max(MAX_OPEN, len(mine))]
            rel = {p: p.relative_to(root).as_posix() for p in look}
            async with server.lock:
                await asyncio.wait_for(asyncio.shield(server.ready), FIRST)
                server.sync(files)
                base = ctx.uses_base
                for p in mine:
                    if waiting[rel[p]]["old"] is None:
                        base.setdefault(rel[p], Counter())
                until = time.monotonic() + max(FIRST, server.min_time if kind in BATCH else 0) + (0 if kind in BATCH else len(look))
                found = await server.errors(look, until)
                rows = await asyncio.to_thread(_certain, kind, found, _Project(root, files, ctx.uses_gone))
                unknown = [p for p in found if rel[p] not in base]
                if any(rows.get(p) for p in unknown):  # how these files were before the reply: their own faults are not the task's
                    was = {root / r: None if w["old"] is None else w["old"].decode("utf-8", errors="replace") for r, w in waiting.items() if kind_of(root / r) == kind}
                    if kind not in BATCH:
                        was = {p: s for p, s in was.items() if s is not None}
                    before = await asyncio.to_thread(_certain, kind, await server.errors(unknown, time.monotonic() + FIRST, was), _Project(root, files), was)
                    base.update({rel[p]: Counter(r["say"] for r in (before[p] if p in before else rows.get(p, []))) for p in unknown})
                else:
                    base.update({rel[p]: Counter() for p in unknown})
                server.used = time.monotonic()
            looked += len([p for p in mine if p in found])
            for p in found:
                ctx.broken_uses.pop(rel[p], None)
                if rel[p] in unread:
                    continue
                now = _new(base[rel[p]], rows.get(p, []))
                if hard := [r for r in now if not r["later"]]:
                    ctx.broken_uses[rel[p]] = hard
                sure += [(rel[p], r) for r in hard]
                open_ += [(rel[p], r) for r in now if r["later"]]
        except Exception as e:  # noqa: BLE001 - not checked: nothing is claimed
            log.info("not checked: %s: %s", type(e).__name__, e)
    made: list[tuple] = []
    try:
        said = {(rel, r["line"]) for rel, r in [*sure, *open_]}
        rows, made = await asyncio.to_thread(code_links.look, root, [p for p in links if p.relative_to(root).as_posix() not in unread])
        more = [(rel, {"line": ln, "say": say}) for rel, ln, say in rows if (rel, ln) not in said]
        sure += [x for x in more if code_links.stops(x[1]["say"])]
        open_ += [x for x in more if not code_links.stops(x[1]["say"])]
    except Exception as e:  # noqa: BLE001
        log.info("links not checked: %s: %s", type(e).__name__, e)
    told = ctx.open_told
    made = [r for r in made if ("", r[2]) not in told]
    told |= {(rel, r["say"]) for rel, r in open_} | {("", r[2]) for r in made}
    ctx.uses_seen = (len(ctx.files_changed), len(ctx.commands))
    out = ""
    if broken:
        out += "\nDoes not parse - put this right first; what these files define is not judged until then:\n" + _lines(broken, 20)
    if sure:
        out += "\nWrong for certain, the program stops or fails there:\n" + _lines(sure, 30)
    if open_:
        out += "\nUsed but not there (yet): write it next, or correct the line:\n" + _lines(open_, 20)
    if made:
        out += "\nLinked, not made yet: " + ", ".join(dict.fromkeys(r[2] for r in made))[:300]
    told |= unchecked
    clean = not (broken or sure or open_)
    if clean and looked:
        out = f"\nThe {looked} code files parse and fit each other; no lint run over them is needed." + out
    elif broken or sure:
        out += "\nPut these right in your next reply, before you start or test anything."
    ctx.uses_told = bool(broken or sure)
    return ("\n[App] All files of this reply, checked together as they are on disk now:" + out if out else ""), clean


async def reminder(ctx) -> str:
    """What the task's changes broke and nobody has put right yet, said again with the next results (three times at most)."""
    if ctx.__dict__.pop("uses_told", False) or not ctx.broken_uses:
        return ""
    if len(ctx.commands) != (ctx.uses_seen or (0, 0))[1]:
        await still_broken(ctx)  # a command may have changed the files
    rows = [(rel, r) for rel, rs in ctx.broken_uses.items() for r in rs if not r["later"]]
    key = tuple(sorted({(rel, r["say"]) for rel, r in rows}))
    times = ctx.__dict__.setdefault("uses_reminded", {})
    if not rows or times.get(key, 0) >= 3:
        return ""
    times[key] = times.get(key, 0) + 1
    return "\n[App] Still wrong in the files, checked with the installed compiler or checker:\n" + _lines(rows, 12) + "\nPut this right before you go on."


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
    try:
        mine = [p for r in dict.fromkeys(Path(r).as_posix() for r in ctx.files_changed) if (p := root / r).is_file()][-60:]
        open_now, _ = await asyncio.to_thread(code_links.look, root, mine)
        said = {(rel, r["line"]) for rel, r in out}
        out += [(rel, {"line": ln, "say": say}) for rel, ln, say in open_now if (rel, ln) not in said]
    except Exception as e:  # noqa: BLE001
        log.info("links not checked: %s: %s", type(e).__name__, e)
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


UNPARSED = "does not parse: "


def _alone(p: Path) -> list[tuple[int, str]]:
    """What is wrong in one file by itself: it does not parse, or (Python) a name it uses is not there."""
    if errs := syntax.check_syntax(p, 3.0):
        return [(ln, UNPARSED + say) for ln, say in errs]
    if p.suffix.lower() != ".py":
        return []
    from .registry import SOFT_CODES, _ruff
    return [(ln, say) for ln, code, say in _ruff(p) if code not in SOFT_CODES]


def _alone_text(text: str, suffix: str) -> Counter:
    import tempfile
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / f"old{suffix}"
        p.write_text(text, encoding="utf-8")
        return Counter(say for _, say in _alone(p))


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
    try:
        open_now, _ = await asyncio.to_thread(code_links.look, root, [root / r for r in olds if (root / r).is_file()])
        out += [(rel, {"line": ln, "say": say}) for rel, ln, say in open_now]
    except Exception as e:  # noqa: BLE001
        log.info("links not checked: %s: %s", type(e).__name__, e)
    broken: list[tuple[str, dict]] = []  # a file that does not parse comes first: nothing else in it can be judged
    for r, old in olds.items():
        if not (root / r).is_file():
            continue
        found = await asyncio.to_thread(_alone, root / r)
        before = await asyncio.to_thread(_alone_text, old, Path(r).suffix) if found and old is not None else Counter()
        said = {x["line"] for rel, x in out if rel == r}
        broken += [(r, {"line": ln, "say": say}) for ln, say in found if not before[say] and ln not in said]
    bad = {rel for rel, x in broken if x["say"].startswith(UNPARSED)}
    return _lines(broken + [x for x in out if x[0] not in bad])
