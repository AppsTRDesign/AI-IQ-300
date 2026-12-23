"""The Environment panel's data: the folder a chat works in, its instructions (the project's AIIQ.md and the global
rules), every remembered rule as a list (with the date the model saved it), and per-project environment variables
that the run / start / wsl_env tools get.

Environment variables live in data/project_env.json, never in the project folder: secrets (API keys, passwords)
must not end up in a git repository with the code."""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import threading
import time
from pathlib import Path

from . import workspace
from .config import DATA_DIR, atomic_write, load_settings, read_to_save, save_settings

ENV_FILE = DATA_DIR / "project_env.json"
MEMORY_LOG = DATA_DIR / "memory_log.json"
KEY_RX = re.compile(r"[A-Za-z_][A-Za-z0-9_]{0,63}")
SECRET_RX = re.compile(r"KEY|TOKEN|SECRET|PASS|PWD|AUTH|CREDENTIAL|PRIVATE", re.I)
MAX_VARS = 100
MAX_VALUE = 4000
# Never overridable from the panel: the app's own tools need them as they are.
RESERVED = {"PATH", "PATHEXT", "SYSTEMROOT", "COMSPEC", "PYTHONIOENCODING", "HOME", "USERPROFILE", "TEMP", "TMP"}
_LOCK = threading.Lock()
BULLET = re.compile(r"^\s*[-*]\s+(.*\S)\s*$")


def owner_key(project: dict | None, sid: str | None) -> str:
    """Variables belong to a project; a chat without a project has its own."""
    if project:
        return f"p:{project['id']}"
    return f"s:{sid}" if sid else ""


def _read(path: Path) -> dict:
    """For showing and using; what is written back is read with config.read_to_save."""
    try:
        data = json.loads(path.read_text(encoding="utf-8-sig"))
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def _write(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    atomic_write(path, json.dumps(data, ensure_ascii=False, indent=1))


# --- environment variables ------------------------------------------------------------------------------------
def is_secret(key: str) -> bool:
    return bool(SECRET_RX.search(key))


def get_env(key: str) -> dict[str, str]:
    """The variables as they are given to commands (raw values)."""
    if not key:
        return {}
    with _LOCK:
        v = _read(ENV_FILE).get(key) or {}
    return {k: str(x) for k, x in v.items() if KEY_RX.fullmatch(k) and k.upper() not in RESERVED}


def masked(env: dict[str, str]) -> list[dict]:
    """For the panel: secrets are never sent back, only that they are set."""
    return [{"key": k, "value": "" if is_secret(k) else v, "secret": is_secret(k), "set": bool(v)}
            for k, v in sorted(env.items())]


def set_env(key: str, items: list[dict]) -> dict[str, str]:
    """items: [{key, value}] - value None keeps the stored value (a masked secret the user did not retype)."""
    if not key:
        raise ValueError("no project or chat")
    with _LOCK:  # a masked secret that was not typed again is taken from here: it must not count as empty
        old = read_to_save(ENV_FILE).get(key) or {}
    new: dict[str, str] = {}
    for it in items[:MAX_VARS]:
        k = str(it.get("key") or "").strip()
        if not k:
            continue
        if not KEY_RX.fullmatch(k):
            raise ValueError(f"invalid name: {k} (letters, digits and _; not starting with a digit)")
        if k.upper() in RESERVED:
            raise ValueError(f"{k} is reserved")
        v = it.get("value")
        v = str(old.get(k, "")) if v is None else str(v)
        if len(v) > MAX_VALUE:
            raise ValueError(f"{k}: value longer than {MAX_VALUE} characters")
        new[k] = v
    with _LOCK:
        data = read_to_save(ENV_FILE)
        if new:
            data[key] = new
        else:
            data.pop(key, None)
        _write(ENV_FILE, data)
    return new


def wsl_exports(env: dict[str, str]) -> str:
    """The same variables for a bash script inside WSL (single-quoted, so nothing in a value is run)."""
    return "".join(f"export {k}='" + v.replace("'", "'\\''") + "'\n" for k, v in env.items())


# --- memory: remembered rules as a list ------------------------------------------------------------------------
def _log_key(scope: str, pid: str, text: str) -> str:
    return f"{scope}|{pid}|{' '.join(text.lower().split())}"


def log_memory(scope: str, pid: str, rule: str) -> None:
    """When the model saved a rule (remember tool): the panel shows the date next to it."""
    with _LOCK:
        data = read_to_save(MEMORY_LOG)
        data[_log_key(scope, pid, rule)] = time.time()
        if len(data) > 2000:  # oldest first out
            data = dict(sorted(data.items(), key=lambda kv: kv[1])[-2000:])
        _write(MEMORY_LOG, data)


def _bullets(text: str) -> list[str]:
    return [m.group(1) for ln in text.splitlines() if (m := BULLET.match(ln))]


def memory_items(project: dict | None) -> list[dict]:
    log = _read(MEMORY_LOG)
    out = []
    sources = [("global", "", load_settings().get("rules") or "")]
    if project:
        sources.insert(0, ("project", project["id"], workspace.read_rules(project)))
    for scope, pid, text in sources:
        for rule in _bullets(text):
            out.append({"scope": scope, "text": rule, "ts": log.get(_log_key(scope, pid, rule)),
                        "auto": _log_key(scope, pid, rule) in log})
    return out


def _edit_bullet(text: str, old: str, new: str | None) -> str:
    """Replace (or with new=None drop) the bullet whose text is `old`; other lines stay exactly as they were."""
    lines = text.splitlines()
    want = " ".join(old.split()).lower()
    for i, ln in enumerate(lines):
        m = BULLET.match(ln)
        if m and " ".join(m.group(1).split()).lower() == want:
            if new is None:
                del lines[i]
            else:
                lines[i] = ln[:m.start(1)] + " ".join(new.split())
            return "\n".join(lines).strip() + "\n" if any(x.strip() for x in lines) else ""
    raise KeyError(old)


def edit_memory(project: dict | None, scope: str, old: str, new: str | None) -> None:
    if new is not None and not new.strip():
        new = None
    if scope == "project":
        if not project:
            raise KeyError(old)
        after = _edit_bullet(workspace.read_rules(project), old, new)
        workspace.write_rules(project, after)
        pid = project["id"]
    else:
        after = _edit_bullet(load_settings().get("rules") or "", old, new)
        save_settings({"rules": after.strip()})
        pid = ""
    with _LOCK:  # the date follows an edited rule; a deleted one leaves the log
        data = read_to_save(MEMORY_LOG)
        ts = data.pop(_log_key(scope, pid, old), None)
        if ts and new:
            data[_log_key(scope, pid, new)] = ts
        _write(MEMORY_LOG, data)


def auto_memory() -> bool:
    return bool(load_settings().get("agent", {}).get("auto_memory", True))


# --- the folder -------------------------------------------------------------------------------------------------
FOLDERS_FILE = DATA_DIR / "env_folders.json"
MAX_FOLDERS = 10


def extra_folders(key: str) -> list[str]:
    """More folders of one environment (Edit environment > Folders > Add): the model may read and change files in
    them like in the main folder. Folders that no longer exist are left out."""
    if not key:
        return []
    return [p for p in (_read(FOLDERS_FILE).get(key) or []) if isinstance(p, str) and Path(p).is_dir()]


def set_extra_folders(key: str, paths: list[str]) -> list[str]:
    if not key:
        raise ValueError("no environment")
    out: list[str] = []
    for p in paths:
        p = str(p or "").strip()
        if not p:
            continue
        path = Path(p).expanduser()
        if not path.is_absolute() or not path.is_dir():
            raise ValueError(f"not a folder: {p}")
        r = str(path.resolve())
        if r not in out:
            out.append(r)
    if len(out) > MAX_FOLDERS:
        raise ValueError(f"at most {MAX_FOLDERS} folders")
    with _LOCK:
        data = read_to_save(FOLDERS_FILE)
        if out:
            data[key] = out
        else:
            data.pop(key, None)
        _write(FOLDERS_FILE, data)
    return out


def forget(key: str) -> None:
    """A deleted chat ("s:<id>") or project ("p:<id>"): its variables, its extra folders, the dates of its rules."""
    with _LOCK:
        for f in (ENV_FILE, FOLDERS_FILE):
            data = read_to_save(f)
            if data.pop(key, None) is not None:
                _write(f, data)
        if key.startswith("p:"):
            data = read_to_save(MEMORY_LOG)
            kept = {k: v for k, v in data.items() if not k.startswith(f"project|{key[2:]}|")}
            if len(kept) != len(data):
                _write(MEMORY_LOG, kept)


def orphans(chats: set[str], projects: set[str]) -> list[str]:
    """Keys whose chat or project no longer exists."""
    keys = {*_read(ENV_FILE), *_read(FOLDERS_FILE)} | {"p:" + k.split("|")[1] for k in _read(MEMORY_LOG) if k.startswith("project|")}
    return sorted(k for k in keys if k[:2] in ("s:", "p:") and k[2:] not in (chats if k[0] == "s" else projects))


def folder_info(path: str) -> dict:
    p = Path(path)
    return {"path": str(p), "name": p.name or str(p), "git": (p / ".git").exists(),
            "rules": (p / workspace.RULES_FILE).is_file()}


def folder(project: dict | None, sid: str | None) -> Path:
    from . import db
    sess = None
    if sid:
        rows = db.query("SELECT * FROM sessions WHERE id=?", (sid,))
        sess = rows[0] if rows else None
    return workspace.session_root(sess, (project or {}).get("id"))


def reveal(path: Path, select: bool = False) -> None:
    """The file manager of the computer the app runs on: opens a folder, or (select) shows a file or folder marked in
    the folder it is in. Windows Explorer, macOS Finder, and on Linux the desktop's own file manager."""
    quiet = {"stdout": subprocess.DEVNULL, "stderr": subprocess.DEVNULL}
    if sys.platform == "win32":
        if select:  # one string: Explorer reads the quotes itself, and a Windows file name cannot hold one
            subprocess.Popen(f'explorer /select,"{path}"')
        else:
            os.startfile(str(path))  # noqa: S606 - Explorer on the local machine
        return
    if sys.platform == "darwin":
        subprocess.Popen(["open", *(["-R"] if select else []), str(path)], **quiet)
        return
    if not (os.environ.get("DISPLAY") or os.environ.get("WAYLAND_DISPLAY")):
        raise OSError("This computer has no desktop session to open a file manager in")
    if select:  # GNOME Files, Dolphin, Nemo, Caja, Thunar: the common "show this item" call; else the folder opens
        try:
            if subprocess.run(["dbus-send", "--session", "--print-reply", "--reply-timeout=3000",
                               "--dest=org.freedesktop.FileManager1", "/org/freedesktop/FileManager1",
                               "org.freedesktop.FileManager1.ShowItems", f"array:string:{path.as_uri()}", "string:"],
                              timeout=5, **quiet).returncode == 0:
                return
        except (OSError, subprocess.TimeoutExpired):
            pass
        path = path.parent
    subprocess.Popen(["xdg-open", str(path)], **quiet)


def browse(url: str) -> bool:
    """Opens a page of this app in the user's browser."""
    if sys.platform == "win32":
        os.startfile(url)  # noqa: S606 - the caller passes addresses of this app only
    else:
        try:
            subprocess.Popen(["open" if sys.platform == "darwin" else "xdg-open", url], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        except OSError:  # a Linux without a desktop has no xdg-open
            return False
    return True


def small_window(url: str) -> bool:
    """A page of this app in a small window of its own (Chrome or Edge without address bar), for the browsers inside other
    programs, which open none. Without such a browser: a normal page."""
    import shutil
    if sys.platform == "win32":
        bases = [os.environ.get(k, "") for k in ("ProgramFiles", "ProgramFiles(x86)", "LOCALAPPDATA")]
        found = [Path(b) / rest for rest in (r"Google\Chrome\Application\chrome.exe", r"Microsoft\Edge\Application\msedge.exe") for b in bases if b]
    elif sys.platform == "darwin":
        found = [Path("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"), Path("/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge")]
    else:
        found = [Path(p) for n in ("google-chrome", "chromium", "chromium-browser", "microsoft-edge") if (p := shutil.which(n))]
    for exe in found:
        if exe.is_file():
            try:
                subprocess.Popen([str(exe), f"--app={url}", "--window-size=430,660"], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                                 stderr=subprocess.DEVNULL)
                return True
            except OSError:
                continue
    return browse(url)


def open_terminal(path: Path) -> str:
    """A terminal window in the folder, on the computer the app runs on."""
    import shutil
    if sys.platform == "win32":
        if wt := shutil.which("wt"):
            subprocess.Popen([wt, "-d", str(path)])
            return "wt"
        subprocess.Popen('start "" cmd /k', cwd=str(path), shell=True)  # noqa: S602 - fixed command line
        return "cmd"
    if sys.platform == "darwin":
        subprocess.Popen(["open", "-a", "Terminal", str(path)])
        return "Terminal"
    for term in ("x-terminal-emulator", "gnome-terminal", "konsole", "xterm"):
        if exe := shutil.which(term):
            subprocess.Popen([exe], cwd=str(path))
            return term
    raise OSError("no terminal program found")


# --- "draft it for me": a first AIIQ.md from what is in the folder ------------------------------------------------
FACT_FILES = ("README.md", "README.tr.md", "package.json", "composer.json", "pyproject.toml", "requirements.txt",
              "Cargo.toml", "go.mod", "pubspec.yaml", "build.gradle", "build.gradle.kts", ".env.example", "Dockerfile",
              "docker-compose.yml", "tsconfig.json", "vite.config.js", "vite.config.ts", "next.config.js")
SKIP_DIRS = {".git", "node_modules", "vendor", ".venv", "venv", "__pycache__", "dist", "build", ".next", ".idea"}


def overview(path: Path, limit: int = 9000) -> str:
    """What a model needs to write project rules: the top of the tree and the manifest files."""
    lines = []
    try:
        entries = sorted(path.iterdir(), key=lambda p: (p.is_file(), p.name.lower()))
    except OSError:
        entries = []
    for p in entries[:80]:
        if p.name in SKIP_DIRS or p.name == workspace.RULES_FILE:
            continue
        if p.is_dir():
            try:
                kids = sorted(x.name + ("/" if x.is_dir() else "") for x in p.iterdir() if x.name not in SKIP_DIRS)
            except OSError:
                kids = []
            lines.append(f"{p.name}/  " + ", ".join(kids[:15]) + (" ..." if len(kids) > 15 else ""))
        else:
            lines.append(p.name)
    out = "Files:\n" + "\n".join(lines)
    for name in FACT_FILES:
        f = path / name
        if f.is_file():
            try:
                out += f"\n\n--- {name} ---\n" + f.read_text(encoding="utf-8", errors="replace")[:1500]
            except OSError:
                pass
        if len(out) > limit:
            break
    return out[:limit]


DRAFT_PROMPT = """You write AIIQ.md: the lasting instructions an AI coding assistant reads before every task in this \
project folder. Use only facts visible in the folder overview; never invent a framework, command or rule.
Write in LANG. Markdown, at most about 25 short lines:
- a heading line "# TITLE"
- what the project is (one line)
- stack and versions you can see
- how to install, run, build and test it (exact commands from the manifest files)
- conventions worth keeping (folders, code style, language of comments / UI) when they are visible
Every rule is a "- " bullet. No preamble, no closing remark, no code fences around the whole answer."""
DRAFT_TITLE = {"tr": "Proje kuralları", "en": "Project rules"}


def draft_messages(path: Path, lang: str, current: str) -> list[dict]:
    lang_name = {"tr": "Turkish", "en": "English"}.get(lang, lang)
    sysmsg = DRAFT_PROMPT.replace("LANG", lang_name).replace("TITLE", DRAFT_TITLE.get(lang, DRAFT_TITLE["en"]))
    user = overview(path)
    if current.strip():
        user += "\n\n--- the current AIIQ.md (keep its rules, add what is missing) ---\n" + current[:3000]
    return [{"role": "system", "content": sysmsg}, {"role": "user", "content": user}]


def clean_draft(text: str) -> str:
    text = re.sub(r"<think>.*?</think>", "", text or "", flags=re.S).strip()
    m = re.fullmatch(r"```(?:markdown|md)?\s*\n(.*?)\n```", text, re.S)
    return (m.group(1) if m else text).strip()[:workspace.RULES_MAX]
