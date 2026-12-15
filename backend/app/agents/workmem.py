"""Working memory: what the model needs to keep in mind about the files of this chat, rebuilt by the app from the disk
on every turn of every task, plus the live event notes it saves to memory while a task runs.

Why: the conversation keeps only a short form of files written earlier (whole bodies cost minutes per turn), and the
chat's ledger and memory notes were written at the END of a task. Within one long task (an App Factory build, a site
with twenty files) models then forgot which files existed, what each defined and how they fit: they included files
that were never written, used tables no schema made and translation keys no language file held, copied the app's
"shortened step" note into files, and edited from memory. The view below is exact (read from disk now) and goes
with the latest message of every turn, so it never grows the stored conversation and prompt caches stay valid."""
from __future__ import annotations

import re
from pathlib import Path

WORKMEM_TAG = "[Working memory - the app's live map of this chat's files, read from disk now (exact, refreshed every turn)]"

CODE_EXT = {".php", ".phtml", ".html", ".htm", ".js", ".mjs", ".jsx", ".ts", ".tsx", ".vue", ".py", ".sql", ".css",
            ".scss", ".json", ".twig", ".blade.php"}
ASSET_EXT = {".php", ".html", ".htm", ".css", ".js", ".mjs", ".png", ".jpg", ".jpeg", ".gif", ".svg", ".webp", ".ico",
             ".json", ".woff", ".woff2", ".ttf", ".mp4", ".webm", ".mp3", ".pdf"}
PLAN_NAMES = ("docs/ARCHITECTURE.md", "ARCHITECTURE.md", "docs/PLAN.md", "PLAN.md", "plan.md", "docs/plan.md")
MAX_FILE = 300_000
CHARS = {False: 4200, True: 2000}

_PHP_INC = re.compile(r"\b(?:require|include)(?:_once)?\s*\(?\s*(?:(?:__DIR__|dirname\(__FILE__\))\s*\.\s*)?['\"]([^'\"$]+)['\"]")
_ATTR = re.compile(r"\b(?:src|href|action)\s*=\s*[\"']([^\"'#?{}<>$\s]+)")
_LOCATION = re.compile(r"Location:\s*([^'\"?#\s]+\.php)")
_JS_IMPORT = re.compile(r"(?:\bimport\s+(?:[^'\";]+?\s+from\s+)?|\brequire\(\s*|\bimport\(\s*)['\"](\.{1,2}/[^'\"]+)['\"]")
_CREATE = re.compile(r"(?i)\bCREATE\s+TABLE\s+(?:IF\s+NOT\s+EXISTS\s+)?[`\"\[]?(\w+)")
_USE_TABLE = re.compile(r"\b(?:FROM|INTO|UPDATE|JOIN)\s+[`\"\[]?([A-Za-z_]\w*)")
_NOT_TABLES = {"SELECT", "DUAL", "information_schema", "WHERE", "SET", "VALUES", "the", "a", "an", "this", "that"}
_KEY_DEF = re.compile(r"['\"]([A-Za-z_][\w.\-]{1,60})['\"]\s*(?:=>|:)")
_KEY_USE = (re.compile(r"(?<![\w$>.])(?:__|_e|_t|t|trans|lang|__t|translate|tr)\(\s*['\"]([A-Za-z_][\w.\-]{1,60})['\"]"),
            re.compile(r"\$(?:lang|L|t|tr|translations|texts|strings)\[\s*['\"]([A-Za-z_][\w.\-]{1,60})['\"]\s*\]"),
            re.compile(r"\bdata-i18n\s*=\s*[\"']([A-Za-z_][\w.\-]{1,60})[\"']"))
_LANG_DIRS = re.compile(r"(?i)(^|/)(lang|langs|locale|locales|i18n|languages|translations)(/|$)")

_CACHE: dict[str, tuple] = {}  # path -> (mtime_ns, size, facts)


def _rel(root: Path, p: Path) -> str:
    try:
        return p.resolve().relative_to(root.resolve()).as_posix()
    except (ValueError, OSError):
        return p.as_posix()


def _abs(root: Path, path: str) -> Path:
    p = Path(path)
    return p if p.is_absolute() else root / path


def touched(run, root: Path, session_id: str) -> list[str]:
    """The chat's files, oldest first: the ledger's (earlier tasks) then this task's writes and edits."""
    out: dict[str, None] = {}
    try:
        from . import ledger
        for rel in (ledger.load(session_id).get("files") or {}):
            out[str(rel).replace("\\", "/")] = None
    except Exception:  # noqa: BLE001
        pass
    for st in getattr(run, "steps", []) or []:
        d = st.get("data") or {}
        if d.get("tool") in ("write_file", "edit_file", "make_doc", "append_file") and st.get("status") == "done" and d.get("changed") is not False:
            p = str(d.get("path") or (d.get("args") or {}).get("path") or "")
            if p:
                rel = _rel(root, _abs(root, p))
                out.pop(rel, None)
                out[rel] = None
    return [r for r in out if ".session" not in r]


def _read(p: Path) -> str | None:
    try:
        if p.stat().st_size > MAX_FILE:
            return None
        return p.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return None


def _find(root: Path, base: Path, ref: str, js: bool = False) -> Path | None:
    """The file a reference points at (relative to the file, or to the site root for '/...'), or None."""
    ref = ref.strip()
    cands = [base / ref.lstrip("/"), root / ref.lstrip("/")] if ref.startswith("/") else [base / ref]
    if js and not Path(ref).suffix:
        cands = [c.with_name(c.name + ext) for c in cands for ext in (".js", ".jsx", ".ts", ".tsx", ".mjs")] + \
                [c / "index.js" for c in cands]
    return next((c for c in cands if c.exists()), None)


def _facts(root: Path, rel: str) -> dict | None:
    """Per file: lines, defined names, the local files it uses (missing ones marked), tables made / used, i18n keys."""
    p = _abs(root, rel)
    try:
        st = p.stat()
    except OSError:
        return None
    key = str(p)
    hit = _CACHE.get(key)
    if hit and hit[0] == st.st_mtime_ns and hit[1] == st.st_size:
        return _resolve_refs(root, p, hit[2], hit[3])
    text = _read(p) if p.suffix.lower() in CODE_EXT or p.name.endswith(".blade.php") else None
    facts = {"lines": 0, "size": st.st_size, "names": [], "uses": [], "missing": [], "tables": [], "used_tables": [],
             "keys_def": [], "keys_use": []}
    refs: list[tuple[str, bool]] = []
    if text is not None:
        facts["lines"] = text.count("\n") + 1
        try:
            from ..tools.symbols import file_symbols
            syms = [s for s in file_symbols(p) if s[1] not in ("selector", "id")]
            facts["names"] = list(dict.fromkeys(f"{n}()" if k in ("def", "function", "func", "fn", "method") else n
                                                for _, k, n in syms))[:14]
        except Exception:  # noqa: BLE001
            pass
        ext = p.suffix.lower()
        if ext in (".php", ".phtml", ".html", ".htm", ".twig"):
            refs += [(r, False) for r in _PHP_INC.findall(text)]
            refs += [(r, False) for r in _LOCATION.findall(text)]
            for r in _ATTR.findall(text):
                if re.match(r"(?i)^(https?:|//|mailto:|tel:|javascript:|data:)", r) or Path(r).suffix.lower() not in ASSET_EXT:
                    continue
                refs.append((r, False))
        if ext in (".js", ".mjs", ".jsx", ".ts", ".tsx", ".vue"):
            refs += [(r, True) for r in _JS_IMPORT.findall(text)]
        facts["tables"] = list(dict.fromkeys(_CREATE.findall(text)))
        if ext != ".sql":
            facts["used_tables"] = [t for t in dict.fromkeys(_USE_TABLE.findall(text)) if t not in _NOT_TABLES]
        if _LANG_DIRS.search(rel):
            facts["keys_def"] = list(dict.fromkeys(_KEY_DEF.findall(text)))
        else:
            facts["keys_use"] = list(dict.fromkeys(k for rx in _KEY_USE for k in rx.findall(text)))
    _CACHE[key] = (st.st_mtime_ns, st.st_size, facts, tuple(dict.fromkeys(refs)))
    if len(_CACHE) > 4000:
        _CACHE.pop(next(iter(_CACHE)))
    return _resolve_refs(root, p, facts, _CACHE[key][3])


def _resolve_refs(root, path, facts, refs):
    uses, missing = [], []
    for ref, js in refs:
        found = _find(root, path.parent, ref, js)
        if found is None:
            missing.append(ref)
        else:
            uses.append(_rel(root, found))
    return {**facts, "uses": list(dict.fromkeys(uses)), "missing": missing}


def _plan(root: Path, files: list[str], n: int) -> str:
    for name in list(PLAN_NAMES) + [f for f in files if re.search(r"(?i)(architecture|plan)\.md$", f)]:
        p = root / name
        if p.is_file() and (text := _read(p)):
            body = "\n".join(ln.rstrip() for ln in text.splitlines() if ln.strip())
            return f"Plan ({name}, first part - follow it; read_file it for the rest):\n{body[:n]}" + ("…" if len(body) > n else "")
    return ""


SKIP_DIRS = {".git", "node_modules", "vendor", ".venv", "venv", "__pycache__", ".aiiq", ".session", "dist", "build",
             ".next", ".cache", ".pytest_cache", ".mypy_cache", ".ruff_cache", ".idea", ".vscode", "target", "coverage"}
WALK_MAX = 4000


def project_index(root: Path, written: list[str], since: float) -> dict:
    """Every file of the working folder (bounded walk, tool/vendor folders skipped) split into: written by the agent
    in this chat, created or changed by a command in this task (newer than the task start, not written by a tool:
    npm init, a generator, a build), and files that were there before. A file a command made was invisible to the
    model - it was not in the tree of the first turn and no write of the agent named it."""
    import os
    wrote = set(written)
    made, before, total, seen = [], 0, 0, 0
    stack = [root]
    while stack and seen < WALK_MAX:
        d = stack.pop()
        try:
            entries = list(os.scandir(d))
        except OSError:
            continue
        for e in entries:
            if seen >= WALK_MAX:
                break
            seen += 1
            try:
                if e.is_dir(follow_symlinks=False):
                    if e.name not in SKIP_DIRS and not e.name.startswith("."):
                        stack.append(Path(e.path))
                    continue
                if not e.is_file(follow_symlinks=False):
                    continue
                total += 1
                rel = Path(e.path).relative_to(root).as_posix()
                if rel in wrote:
                    continue
                if since and e.stat().st_mtime >= since:
                    made.append(rel)
                else:
                    before += 1
            except OSError:
                continue
    return {"total": total, "made": sorted(made), "before": before, "partial": seen >= WALK_MAX}


def _index_line(idx: dict, room: int) -> str:
    if not idx["made"] and not idx["total"]:
        return ""
    line = (f"Project folder: {idx['total']}{'+' if idx['partial'] else ''} files - {idx['before']} were there before "
            f"this task")
    if idx["made"]:
        names, used = [], 0
        for rel in idx["made"]:
            if used + len(rel) + 2 > room:
                names.append(f"… +{len(idx['made']) - len(names)} more")
                break
            names.append(rel)
            used += len(rel) + 2
        line += (f"; {len(idx['made'])} new or modified since this task began (observed on disk outside the file tool "
                 "record): " + ", ".join(names))
    return line


def view(run, root: Path | None, session_id: str, lean: bool = False) -> str:
    """The block for the latest message ('' when the chat has no files yet). Never raises."""
    try:
        if root is None:
            return ""
        files = touched(run, root, session_id)
        docs = dict(getattr(getattr(run, "live_ctx", None), "doc_results", None) or {})
        files += [d for d in docs if d not in files]
        idx = project_index(root, files, float(getattr(run, "started", 0) or 0))
        if not files and not idx["made"]:
            return ""
        cap = CHARS[bool(lean)]
        try:  # this chat's running background processes, by the command line they were started with
            from ..process_manager import manager as _pm
            writers = {pr.id: (pr.label or " ".join(pr.argv)) for pr in _pm.procs.values()
                       if pr.state == "running" and pr.owner.split(":")[0] == session_id}
        except Exception:  # noqa: BLE001
            writers = {}
        rows, gone, missing, made, used, kdef, kuse = [], [], {}, {}, {}, set(), {}
        for rel in files[-80:]:
            f = _facts(root, rel)
            if f is None:
                gone.append(rel)
                continue
            for r in f["missing"]:
                missing.setdefault(r, []).append(rel)
            for t in f["tables"]:
                made.setdefault(t.lower(), rel)
            for t in f["used_tables"]:
                used.setdefault(t.lower(), []).append(rel)
            kdef.update(f["keys_def"])
            for k in f["keys_use"]:
                kuse.setdefault(k, []).append(rel)
            line = f"- {rel} ({f['lines']} lines)" if f["lines"] else f"- {rel} ({f['size']} B)"
            if writer := next((pid for pid, cmd in writers.items() if Path(rel).name in cmd), None):
                # a download / build still writing it: listed as a file, it was taken for the finished result
                # ("GGUF downloaded (4.12 GB)" at 1.2 GB, then `ollama create` on a growing file)
                line += f" - STILL BEING WRITTEN by running process {writer} (incomplete; process id={writer} wait=600)"
            if f["names"]:
                line += ": " + ", ".join(f["names"][:10 if lean else 14])
            if f["uses"]:
                line += " | uses " + ", ".join(f["uses"][:6])
            if f["used_tables"]:
                line += " | tables " + ", ".join(f["used_tables"][:6])
            rows.append(line)
        out = [WORKMEM_TAG]
        problems = []
        if missing:
            problems.append("Referenced but NOT on disk (write them or fix the reference): " + "; ".join(
                f"{r} (in {', '.join(sorted(set(b))[:3])})" for r, b in list(missing.items())[:12]))
        if made:
            no_table = {t: b for t, b in used.items() if t not in made}
            if no_table:
                problems.append("Tables used in code but created in no SQL file here: " + "; ".join(
                    f"{t} (in {', '.join(sorted(set(b))[:3])})" for t, b in list(no_table.items())[:10]))
        if kdef:
            no_key = {k: b for k, b in kuse.items() if k not in kdef and k.split(".")[-1] not in kdef}
            if no_key:
                problems.append(f"Translation keys used but missing from the language files ({len(no_key)}; the page "
                                "shows the raw key): " + ", ".join(list(no_key)[:20]))
        if gone:
            # Said as a fact, not as a problem to fix: read as "missing", a model wrote a deliberately deleted stray
            # copy again (2026-12-09).
            problems.append("Deleted earlier (on purpose or by a command) - do not write them again unless the user "
                            "asks: " + ", ".join(gone[-8:]))
        # No STALE lines (T1, 2026-12-09): a document whose source changed later is rebuilt by its next make_doc; the
        # tool result already says so once. Repeating it every turn sent models back to rebuild finished documents.
        from ..verification.core import made
        open_docs = {d: r for d, r in docs.items() if not made(r.get("status"))}  # measured failures only (plan 29)
        if open_docs:  # doc_check verdicts of this task: such a document is not done
            problems.append("Documents with open verification findings: " + "; ".join(
                f"{d} {r.get('status')} - {str(r.get('why') or '')[:160]}" for d, r in list(open_docs.items())[:6]))
        from ..verification.engine import open_checks
        if checks := open_checks(getattr(run, "live_ctx", None)):  # the other tools' verification of this task
            problems.append("Not confirmed by the app's verification: " + "; ".join(
                f"{k} {r.get('status')} - {'; '.join(r.get('problems') or [])[:160]}"
                for k, r in list(checks.items())[:6]))
        out += problems
        if line := _index_line(idx, 300 if lean else 700):
            out.append(line)
        if plan := _plan(root, files, 500 if lean else 1100):
            out.append(plan)
        out.append(f"Files ({len(rows)}; names defined in each, local files it uses, tables it queries):")
        head = "\n".join(out)
        tail = ("Use exactly these paths and names (functions, tables, keys) when one file uses another; a file not "
                "listed here may be outside this partial view. Check its parent with list_dir before relying on it. File bodies are "
                "not in the conversation: read_file before editing or describing one, never from memory.")
        room = cap - len(head) - len(tail) - 2
        shown = []
        for line in reversed(rows):  # newest first fit, shown in order
            if room - len(line) - 1 < 0:
                shown.append(f"- … {len(rows) - len(shown)} older files (list_dir / symbols show them)")
                break
            shown.append(line)
            room -= len(line) + 1
        return head + "\n" + "\n".join(reversed(shown)) + "\n" + tail
    except Exception:  # noqa: BLE001 - the working memory never breaks a turn
        return ""


def attach(msgs: list[dict], note: str) -> list[dict]:
    """The outgoing request with the note added to its latest user / tool message (a copy: nothing is stored)."""
    if not note or not msgs:
        return msgs
    last = msgs[-1]
    if last.get("role") not in ("user", "tool"):
        return msgs
    c = last.get("content")
    if isinstance(c, str):
        new = {**last, "content": c + "\n\n" + note}
    elif isinstance(c, list):
        new = {**last, "content": list(c) + [{"type": "text", "text": note}]}
    else:
        return msgs
    return msgs[:-1] + [new]


def task_note(request: str, answer: str, files: list[str], lang: str) -> str:
    """The memory line of a finished task: what came out (the answer's first sentence), not the user's raw request
    (FINDINGS5 E12: the chat history kept "…kaldırabilir misin" instead of what was removed). The request is used only
    when the answer has no text."""
    from .checks import ui_text
    text = re.sub(r"```.*?```", " ", answer or "", flags=re.S)
    text = re.sub(r"!?\[([^\]]*)\]\([^)]*\)", r"\1", text)  # links -> their text
    first = ""
    for line in text.splitlines():
        line = re.sub(r"^[#>*\-\s\d.|]+", "", line).replace("**", "").replace("`", "").strip()
        if len(line) >= 12:
            first = re.split(r"(?<=[.!?])\s", line, maxsplit=1)[0]
            break
    head = " ".join((first or request).split())[:160]
    if not files:
        return head
    return head + " → " + ui_text(lang, "ai_mem_files", "{n} files: {list}", n=len(files), list=", ".join(files[:5]))


_URL = re.compile(r"https?://(?:localhost|127\.0\.0\.1)(?::\d+)?[^\s'\"<>)\]]*")


def note_events(run, session_id: str, project: dict | None, lang: str, root: Path | None = None) -> int:
    """Important events of the running task go to memory at once (not at its end): a site served, a database made,
    a server started, the plan written, a to-do stage finished. A project keeps them in its history note, a chat
    without a project in its own (scope chat:<id>); both are in the Environment panel > Memory and in the next
    prompts. Returns how many lines were saved. Never raises."""
    try:
        from .. import environment, memory
        from .checks import ui_text
        if not environment.auto_memory():
            return 0
        noted = run.__dict__.setdefault("_mem_noted", set())
        lines = []
        for st in run.steps:
            sid = st.get("id")
            d = st.get("data") or {}
            if not sid or sid in noted or st.get("status") not in ("done", "error"):
                continue
            noted.add(sid)
            if st.get("status") != "done":
                continue
            tool, args, out = d.get("tool"), d.get("args") or {}, str(d.get("output") or "")
            url = next(iter(_URL.findall(out)), "")
            if tool == "wsl_env" and str(args.get("action")) == "site" and url:
                lines.append(ui_text(lang, "ai_mem_site", "Site served: {url} ({path})", url=url,
                                     path=str(args.get("path") or "")[:120]))
            elif tool == "wsl_env" and str(args.get("action")) == "db":
                lines.append(ui_text(lang, "ai_mem_db", "Database created: {name}",
                                     name=str(args.get("name") or args.get("database") or "")[:60]))
            elif tool == "start" and url:
                lines.append(ui_text(lang, "ai_mem_server", "Server started: {cmd} -> {url}",
                                     cmd=str(args.get("command") or "")[:100], url=url))
            elif tool in ("write_file", "make_doc") and re.search(r"(?i)(architecture|plan)\.md$", str(d.get("path") or "")):
                lines.append(ui_text(lang, "ai_mem_plan", "Plan written: {path}", path=str(d.get("path"))[:120]))
        todos = getattr(run, "todos", None) or []
        done_todos = run.__dict__.setdefault("_mem_todos", set())
        if len(todos) >= 3:
            for t in todos:
                c = str(t.get("content") or "")[:120]
                # One plain "step done" line (T1, 2026-12-09): no verified / claimed labels in the working memory.
                if t.get("status") == "completed" and c and c not in done_todos:
                    done_todos.add(c)
                    lines.append(ui_text(lang, "ai_mem_stage", "Step done: {step}", step=c))
        for ln in lines:
            memory.log_event(project["id"] if project else None, ln, lang, session_id=None if project else session_id)
        return len(lines)
    except Exception:  # noqa: BLE001 - memory never breaks a task
        return 0

