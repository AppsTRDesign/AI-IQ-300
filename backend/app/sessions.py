"""Per-chat folders: chat/<session_id>/ is the chat's working folder (its files, downloads, outputs) and
chat/<session_id>/.session/ (hidden in the file view) is the session record:

  session.json       metadata (title, project, model, compression stats)
  messages.jsonl     append-only transcript archive
  summary.md         every context compression (what was summarized, when, token savings)
  PROJECT_STATE.md   the chat's working state (last task, changed files, commands, tree)
  uploads/ scripts/ screenshots/

The SQLite DB stays the query index; these files are the durable, human-readable session record.
Deleting a chat deletes its folder completely."""
from __future__ import annotations

import json
import re
import time
from pathlib import Path

import os

from .config import DATA_DIR, ROOT, mask

# chat/ lives next to the app; a separate AIIQ_DATA (tests, portable installs) keeps its chats with its data.
CHAT_DIR = DATA_DIR / "chat" if os.environ.get("AIIQ_DATA") else ROOT / "chat"
CHAT_DIR.mkdir(parents=True, exist_ok=True)
SESSION = ".session"  # the record folder inside each chat folder


GONE: set[str] = set()  # chats deleted while the app runs: a task still stopping must not bring the folder back


def path(session_id: str, create: bool = True) -> Path:
    if not re.fullmatch(r"[0-9a-f]{6,32}", session_id or ""):
        raise ValueError("invalid session id")
    p = CHAT_DIR / session_id / SESSION
    if create and session_id in GONE:
        raise FileNotFoundError("this chat was deleted")
    if create:
        p.mkdir(parents=True, exist_ok=True)
    return p


def write_meta(session: dict, **extra) -> None:
    p = path(session["id"]) / "session.json"
    try:
        meta = json.loads(p.read_text(encoding="utf-8"))
    except (FileNotFoundError, json.JSONDecodeError):
        meta = {"id": session["id"], "created": session.get("created") or time.time()}
    meta.update({k: session.get(k) for k in ("title", "project_id") if k in session}, updated=time.time(), **extra)
    p.write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")


def append_message(session_id: str, msg_id: int, role: str, content: str, meta: dict) -> None:
    rec = {"id": msg_id, "ts": time.time(), "role": role, "content": mask(content),
           "status": meta.get("status"), "model": meta.get("model"),
           "attachments": [a.get("name") for a in meta.get("attachments", [])] or None,
           "steps": [{"kind": s["kind"], "title": s["title"], "status": s["status"]} for s in meta.get("steps", [])] or None}
    with open(path(session_id) / "messages.jsonl", "a", encoding="utf-8") as f:
        f.write(json.dumps({k: v for k, v in rec.items() if v is not None}, ensure_ascii=False) + "\n")


def append_summary(session_id: str, summary: str, stats: dict) -> None:
    p = path(session_id) / "summary.md"
    head = "" if p.exists() else "# Context compression history\n\n"
    n = (p.read_text(encoding="utf-8").count("\n## ") if p.exists() else 0) + 1
    with open(p, "a", encoding="utf-8") as f:
        f.write(f"{head}## Compression #{n} — {time.strftime('%Y-%m-%d %H:%M')}\n"
                f"- Messages summarized: {stats.get('compressed')}\n"
                f"- Token: ~{stats.get('before', 0):,} → ~{stats.get('after', 0):,}\n\n{summary}\n\n")


def state_file(session_id: str) -> Path:
    return path(session_id) / "PROJECT_STATE.md"


def remove(session_id: str) -> None:
    """Deleting a chat deletes its whole folder: its files and its record."""
    p = path(session_id, create=False).parent
    if p.exists() and p.resolve().parent == CHAT_DIR.resolve():
        from .config import rmtree_long
        rmtree_long(p)


APP_DIRS = (SESSION + "/", ".aiiq/")  # the app's own folders inside a work folder


def hide_own(root: Path, path=None) -> None:
    """On Windows a dot does not hide a folder: a lead tidying up the finished work saw .aiiq and .doc-sources in its listing and deleted them,
    backups included (2026-12-26). They get the hidden mark Explorer and Get-ChildItem respect; elsewhere the dot does it."""
    if os.name != "nt":
        return
    import ctypes
    for d in {Path(root) / ".aiiq", Path(root) / SESSION, Path(root) / ".doc-sources", *([(Path(root) / str(path)).parent / ".doc-sources"] if path else [])}:
        try:
            if d.is_dir() and not (had := d.stat().st_file_attributes) & 2:
                ctypes.windll.kernel32.SetFileAttributesW(str(d), had | 2)
        except (OSError, ValueError):
            pass


def git_exclude(root: Path) -> bool:
    """When the work folder is inside a git repository, the app's own folders (.session/ with the chat record and
    ledger, .aiiq/ with scripts and backups) are listed in that repository's .git/info/exclude: a local list that is
    never committed and leaves the user's .gitignore alone. Without it `git status` was never clean - the ledger is
    written every turn - and a model committed "Clean up session files" 30 times (evren, eval skill_git).
    Returns True when the list was changed."""
    try:
        root = Path(root).resolve()
        top = next((p for p in (root, *root.parents) if (p / ".git").exists()), None)
        if top is None:
            return False
        git = top / ".git"
        if git.is_file():  # a worktree / submodule: ".git" names the real folder
            m = re.match(r"gitdir:\s*(.+)", git.read_text(encoding="utf-8", errors="replace").strip())
            if not m:
                return False
            git = (top / m.group(1).strip()).resolve()
        rel = root.relative_to(top).as_posix()
        want = ["/" + (f"{rel}/" if rel != "." else "") + d for d in APP_DIRS]
        f = git / "info" / "exclude"
        have = f.read_text(encoding="utf-8", errors="replace") if f.is_file() else ""
        lines = {ln.strip() for ln in have.splitlines()}
        new = [w for w in want if w not in lines]
        if not new:
            return False
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(have + ("" if not have or have.endswith("\n") else "\n")
                     + "# AI IQ 300: the app's own folders\n" + "\n".join(new) + "\n", encoding="utf-8")
        return True
    except (OSError, ValueError):
        return False
