"""Where the MCP programs work: <workspace>/<program>/<conversation>/ (2026-12-19: one shared folder for every program and
every conversation had filled up with site folders, test folders, screenshots and reports side by side).

The protocol does not say which conversation a call belongs to, and one program may use one MCP session for several
chats. So the caller names the conversation's folder: open_folder at its start, or folder= in any file tool. The session
remembers the last one. A call that writes without either gets a folder of its own, named after the time.

The tools' own memory (which files were read, what was refused once) lives as long as the conversation's folder is in use.
Each MCP call used to begin with none: write_file said "send the same call again and it will be written" and refused it
for ever, and make_doc saved every rebuild of a document as report-2.pdf."""
from __future__ import annotations

import json
import os
import re
import secrets
import threading
import time
from pathlib import Path
from urllib.parse import unquote

from .config import DATA_DIR

STATE = DATA_DIR / "mcp-folders.json"
KEEP_SESSIONS = 300
IDLE_HOURS = 12  # a session silent for longer is taken as another conversation
HIDDEN = {".aiiq", ".git", "node_modules", "__pycache__", ".venv", ".session"}
# tools that take folder=: everything that reads or writes files there
FILE_TOOLS = {"read_file", "write_file", "edit_file", "delete_file", "list_dir", "search_code", "symbols", "impact",
              "read_document", "run", "start", "browser_batch", "browser_screenshot", "web_screenshot", "browser_check",
              "stock_photo", "make_doc", "render_diagram", "inspect_media", "generate_image", "edit_video",
              "animate_image", "generate_video", "speech_to_text", "text_to_speech", "sound_effect", "external_agent", "send_file", "google", "social",
              "ask_model", "ask_models", "team"}
# of these, the ones that only look: they never make a folder
LOOKING = {"read_file", "list_dir", "search_code", "symbols", "impact", "read_document", "inspect_media", "send_file",
           "browser_check"}
# arguments that name an existing file; "path" only for tools that do not create it
INPUTS = ("source", "reference", "file", "image", "video", "audio", "input", "cwd", "logo")
PATH_IS_INPUT = LOOKING | {"edit_file", "delete_file", "speech_to_text"}

# what one call leaves for the next one in the same conversation (attributes of ToolContext)
MEMORY = ("read_seen", "seen_sha", "unread_refused", "stale_tries", "shrink_seen", "same_writes", "noop_edits",
          "edit_format_fails", "data_guard", "data_noted", "read_snapshots", "package_gaps", "start_counts",
          "build_failures", "salvaged", "mobile_target", "installed_apk", "installed_serial", "installed_version",
          "gh_reads", "doc_results", "doc_sources", "started")
_memory: dict[tuple[str, str], dict] = {}
_state: dict[str, dict] | None = None
_one = threading.RLock()  # calls sent together: each made a folder of its own, and their writes of the file below met


def clean(name: str) -> str:
    """A folder name Windows, macOS and Linux all take; letters of every language stay."""
    n = re.sub(r'[<>:"/\\|?*\x00-\x1f]+', " ", str(name or ""))
    n = re.sub(r"\s+", " ", n).strip(" .")[:60].strip(" .")
    return f"{n} _" if re.fullmatch(r"(?i)(con|prn|aux|nul|com\d|lpt\d)", n) else n


def claude_account(name: str) -> bool:
    """The parts of a Claude account (chat, Duet, Toolbox...) as they name themselves over the internet address."""
    return bool(re.match(r"(?i)(anthropic|claude)\b", name or ""))


def service(label: str, via: str = "") -> str:
    name = label.split(" (")[0] if label else ""
    if via and claude_account(name):
        return "Claude"
    return clean(name) if name not in ("", "?", via) else "Other programs"


def _load() -> dict:
    global _state
    if _state is None:
        try:
            _state = json.loads(STATE.read_text(encoding="utf-8"))
            assert isinstance(_state, dict)
        except (OSError, ValueError, AssertionError):
            _state = {}
    return _state


def _bind(session: str, folder: str) -> None:
    if not session:
        return
    st, now = _load(), time.time()
    old = st.get(session) or {}
    st[session] = {**old, "folder": folder, "at": now}
    if old.get("folder") == folder and now - old.get("at", 0) < 300:
        return  # only the time moved: not worth a write per call
    _save(st)


def _save(st: dict) -> None:
    while len(st) > KEEP_SESSIONS:
        st.pop(min(st, key=lambda k: st[k].get("at", 0)))
    tmp = STATE.with_suffix(f".{secrets.token_hex(4)}.tmp")
    try:
        with _one:
            tmp.write_text(json.dumps(st, ensure_ascii=False), encoding="utf-8")
            os.replace(tmp, STATE)
    except OSError:
        tmp.unlink(missing_ok=True)


def know(session: str, client: str) -> None:
    """The program's name is kept with its session: after a restart of the app it goes on under the same name, in the
    same folder, without starting again."""
    st = _load()
    st[session] = {**(st.get(session) or {}), "client": client, "at": time.time()}
    _save(st)


def carded(session: str, on: bool | None = None) -> bool:
    """The program read the list in which asking a model brings its own card (kept, as its name is)."""
    st = _load()
    if on is not None and st.get(session) and bool(st[session].get("carded")) != on:
        st[session]["carded"] = on
        _save(st)
    return bool((st.get(session) or {}).get("carded"))


def known(session: str) -> str:
    return str((_load().get(session) or {}).get("client") or "")


def bound(session: str) -> str:
    s = _load().get(session) or {}
    return s.get("folder", "") if time.time() - s.get("at", 0) < IDLE_HOURS * 3600 else ""


def named(root: Path, svc: str, session: str, wanted: str, title: str = "") -> str:
    """The folder name in what the caller gave. VS Code gives the path of the open project (2026-12-20:
    C:\\...\\Desktop\\Deneme became a folder "C" that every conversation shared): the conversation then keeps the folder it
    has, and a new one is named after its task."""
    w = str(wanted or "").strip()
    if w.lower().startswith("file:"):
        w = re.sub(r"^/(?=[A-Za-z]:)", "", "/" + unquote(w[5:]).lstrip("/"))
    parts = [p for p in re.split(r"[\\/]+", w) if p.strip(" .")]
    if not re.match(r"[A-Za-z]:([\\/]|$)", w) and not (w[:1] in "/\\" and len(parts) > 1 and parts[0].casefold() != svc.casefold()):
        return w
    base = [p for p in re.split(r"[\\/]+", str(root)) if p]
    if [p.casefold() for p in parts[:len(base)]] == [p.casefold() for p in base]:
        return "/".join(parts[len(base):])  # a folder of ours, given with its full path
    return bound(session) or clean(title) or (parts[-1] if len(parts) > 1 else "")


def space(root: Path, svc: str, session: str, wanted: str, tool: str, can_write: bool, title: str = "") -> Path:
    """The folder this call works in. title: the task's name, for a folder that has none yet."""
    with _one:
        return _space(root, svc, session, wanted, tool, can_write, title)


def _space(root: Path, svc: str, session: str, wanted: str, tool: str, can_write: bool, title: str) -> Path:
    home = root / svc
    wanted = named(root, svc, "" if tool == "open_folder" else session, wanted, title)
    parts = [c for p in re.split(r"[\\/]+", str(wanted or "")) if (c := clean(p))]
    if parts and parts[0].casefold() == svc.casefold():
        parts = parts[1:]
    name = parts[0] if parts else bound(session)
    if name:
        d = home / name
        if d.is_dir() or (can_write and tool not in LOOKING):  # a mistyped folder= of a reading call made that folder and moved the chat into it
            d.mkdir(parents=True, exist_ok=True)
            _bind(session, name)
            return d
    if can_write and tool in FILE_TOOLS and tool not in LOOKING:
        base = name = time.strftime("%Y-%m-%d %H.%M")
        n = 2
        while (home / name).exists():
            name, n = f"{base} ({n})", n + 1
        d = home / name
        d.mkdir(parents=True)
        _bind(session, name)
        return d
    return home if home.is_dir() else root


def find_inputs(args: dict, tool: str, here: Path, root: Path, svc: str) -> dict:
    """A file named as it was before (telegram-page/index.php, made when every program shared one folder) or with the
    conversation's own folder in front is found where it is."""
    def one(v):
        if not isinstance(v, str) or not v.strip() or "://" in v or Path(v).is_absolute() or ".." in v:
            return v
        rel = v.replace("\\", "/")
        if (here / rel).exists():
            return v
        for pre in (f"{here.name}/", f"{svc}/{here.name}/"):
            if rel.casefold().startswith(pre.casefold()):
                return rel[len(pre):] or "."
        for base in (root / svc, root):
            if base != here and (base / rel).exists():
                return str(base / rel)
        return v

    def own(v):  # a file to be made: only the doubled folder name goes
        rel = str(v).replace("\\", "/")
        pre = f"{here.name}/"
        return rel[len(pre):] if here != root and rel.casefold().startswith(pre.casefold()) and len(rel) > len(pre) \
            and not (here / here.name).is_dir() else v

    out = dict(args)
    for k in INPUTS:
        if k in out:
            out[k] = one(out[k])
    if isinstance(out.get("path"), str):
        out["path"] = one(out["path"]) if tool in PATH_IS_INPUT else own(out["path"])
    if isinstance(out.get("paths"), list):
        out["paths"] = [one(x) for x in out["paths"]]
    return out


def remember(ctx, session: str, here: Path) -> dict:
    """Gives the call what earlier ones in this conversation noted; keep() takes back what it added."""
    key = (session, str(here))
    mem = _memory.pop(key, None)
    if mem is None:
        try:
            began = here.stat().st_ctime
        except OSError:
            began = time.time()
        mem = {"started": began if session else time.time()}
    _memory[key] = mem  # newest last
    while len(_memory) > 100:
        _memory.pop(next(iter(_memory)))
    for k, v in mem.items():
        setattr(ctx, k, v)
    return mem


def keep(ctx, mem: dict) -> None:
    mem.setdefault("own_files", set()).update(str(f) for f in ctx.files_changed)
    for k in MEMORY:
        if k in ctx.__dict__:
            mem[k] = ctx.__dict__[k]


def _stats(d: Path) -> tuple[int, int, float]:
    files = size = 0
    last = 0.0
    end = time.monotonic() + 0.4
    for base, dirs, names in os.walk(d):
        dirs[:] = [x for x in dirs if x not in HIDDEN and not x.startswith(".")]
        for n in names:
            if n.startswith("."):
                continue
            try:
                s = os.stat(os.path.join(base, n))
            except OSError:
                continue
            files, size, last = files + 1, size + s.st_size, max(last, s.st_mtime)
        if time.monotonic() > end:
            break
    return files, size, last


def folders(root: Path, svc: str) -> list[dict]:
    out = []
    home = root / svc
    for d in home.iterdir() if home.is_dir() else []:
        if d.is_dir() and d.name not in HIDDEN and not d.name.startswith("."):
            files, size, last = _stats(d)
            out.append({"name": d.name, "path": f"{svc}/{d.name}", "files": files, "size": size,
                        "mtime": last or d.stat().st_mtime})
    return sorted(out, key=lambda x: -x["mtime"])


def overview(root: Path, services: set[str]) -> dict:
    """Files > AI programs: every program's conversations, and what lies outside them (the time before the folders)."""
    known = {"Claude", "Claude Desktop", "Claude Code", "Codex", "Cursor", "VS Code", "Windsurf", "Gemini CLI",
             "Antigravity CLI", "Other programs"} | services | set((_load().get("services") or {}).get("names") or [])
    rows, loose = [], []
    for p in root.iterdir() if root.is_dir() else []:
        if p.name in HIDDEN or p.name.startswith("."):
            continue
        if p.is_dir() and p.name in known:
            fs = folders(root, p.name)
            rows.append({"name": p.name, "folders": fs, "mtime": max((f["mtime"] for f in fs), default=0)})
        else:
            st = p.stat()
            files, size, last = _stats(p) if p.is_dir() else (1, st.st_size, st.st_mtime)
            loose.append({"name": p.name, "path": p.name, "dir": p.is_dir(), "files": files, "size": size,
                          "mtime": last or st.st_mtime, "ext": "" if p.is_dir() else p.suffix.lstrip(".").lower()})
    rows.sort(key=lambda r: -r["mtime"])
    loose.sort(key=lambda r: (not r["dir"], -r["mtime"]))
    return {"root": str(root), "services": rows, "loose": loose}


def note_service(name: str) -> None:
    """A program with a name of its own keeps being shown as a program after a restart."""
    st = _load()
    names = (st.get("services") or {}).get("names") or []
    if name not in names:
        st["services"] = {"names": [*names, name][-100:], "at": 1e12}
