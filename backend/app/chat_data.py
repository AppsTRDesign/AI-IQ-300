"""Everything a chat leaves outside its own folder, and how it goes with the chat (2026-12-20: a deleted chat's notes,
pictures, command records and CLI sessions were still in data/).

A chat's files are in chat/<id>/ (leftovers.py deletes that folder). This module knows the other places:
  data/memory/projects/<id>/  notes of a project (memory.py; a chat's own notes are in its folder)
  data/aiiq.db                its messages, its commands (processes), the words of its messages in the search index
  data/project_env.json       its variables; data/env_folders.json its extra folders; data/memory_log.json rule dates
  data/kv_cache               the local model's saved state (llamacpp.forget_chat), data/chat_notify.json its bell
  ~/.codex, ~/.claude, ~/.gemini   the sessions Codex / Claude Code / Antigravity kept for this chat, by their exact id
Photo and music caches live inside the chat's folder since the same day. What earlier versions left is listed by
remains() for Settings > General and deleted only when the user presses the button.
"""
from __future__ import annotations

import json
import logging
import re
import threading
from pathlib import Path

from . import db, sessions
from .config import DATA_DIR

log = logging.getLogger("aiiq.chat_data")
OLD_CACHES = ("stock_cache", "music_cache")  # before 2026-12-20 one for all chats
_pack = threading.Lock()


def _steps(*steps) -> None:
    for step in steps:
        try:
            step()
        except Exception:  # noqa: BLE001 - a record that cannot be cleared never stops the delete
            log.exception("chat data")


def cli_sessions(sid: str) -> list[dict]:
    """The sessions the coding programs kept for this chat (external_main writes them down)."""
    out = []
    try:
        rec = sessions.path(sid, create=False)
        for name in ("main_agent.json", "main_sessions.json"):
            if (rec / name).is_file():
                d = json.loads((rec / name).read_text(encoding="utf-8"))
                out += d if isinstance(d, list) else [d]
    except (OSError, ValueError):
        pass
    return [x for x in out if isinstance(x, dict) and x.get("id") and x.get("agent")]


def forget_cli(rows: list[dict]) -> int:
    from .cli_agents import REGISTRY
    n = 0
    for agent, sid in {(str(r["agent"]), str(r["id"])) for r in rows}:
        if agent in REGISTRY and re.fullmatch(r"[0-9a-fA-F]{8}(?:-[0-9a-fA-F]{4}){3}-[0-9a-fA-F]{12}", sid):
            n += REGISTRY[agent].forget_session(sid)
    return n


def forget_chat(sid: str, cli: list[dict] | None = None) -> None:
    from . import environment, memory, notifier, places
    from .llm import llamacpp
    from .process_manager import manager
    _steps(lambda: notifier.set_chat_flag(sid, False) if notifier.chat_flags().get(sid) else None,
           lambda: memory.forget_scope(f"chat:{sid}"),
           lambda: environment.forget(f"s:{sid}"),
           lambda: places.forget(f"s:{sid}"),
           lambda: manager.forget(sid),
           lambda: llamacpp.forget_chat(sid),
           lambda: forget_cli(cli or []))


def forget_project(pid: str) -> None:
    from . import environment, memory, places
    _steps(lambda: memory.forget_scope(f"project:{pid}"), lambda: environment.forget(f"p:{pid}"), lambda: places.forget(f"p:{pid}"))


def pack() -> None:
    """Deleted text really leaves the database file: the search index drops its old words, freed pages are cut off."""
    if not _pack.acquire(blocking=False):
        return
    try:
        if db.FTS["ok"]:
            db.execute("INSERT INTO messages_fts(messages_fts) VALUES('optimize')")
        db.execute("VACUUM")
        db.query("PRAGMA wal_checkpoint(TRUNCATE)")
    except Exception as e:  # noqa: BLE001 - in use by a running task: the next delete does it
        log.info("database not packed now: %s", e)
    finally:
        _pack.release()


def _alive() -> tuple[set[str], set[str]]:
    return {r["id"] for r in db.query("SELECT id FROM sessions")}, {r["id"] for r in db.query("SELECT id FROM projects")}


def remains() -> list[dict]:
    """What deleted chats and projects of earlier versions left: [{kind, count, bytes, names}]. Nothing is deleted."""
    from . import environment, memory
    chats, projects = _alive()
    gone = [n for n in memory.all_notes() if (m := re.fullmatch(r"(chat|project):(.+)", n["scope"]))
            and m[2] not in (chats if m[1] == "chat" else projects)]
    out = []

    def add(kind: str, names: list[str], size: int) -> None:
        if names:
            out.append({"kind": kind, "count": len(names), "bytes": size, "names": names[:8]})
    add("notes", [n["name"] for n in gone], sum(Path(n["path"]).stat().st_size for n in gone if Path(n["path"]).is_file()))
    for c in OLD_CACHES:
        files = [p for p in (DATA_DIR / c).rglob("*") if p.is_file()] if (DATA_DIR / c).is_dir() else []
        add(c, [p.name for p in files if p.suffix != ".json"], sum(p.stat().st_size for p in files))
    rows = [r for r in db.query("SELECT id, owner, argv FROM processes") if (o := str(r["owner"] or "").split(":")[0])
            and re.fullmatch(r"[0-9a-f]{6,32}", o) and o not in chats]
    add("commands", [(r["argv"] or "")[:80] for r in rows], sum(len(r["argv"] or "") for r in rows))
    keys = environment.orphans(chats, projects)
    add("env", keys, 0)
    return out


def clear_remains() -> None:
    """The button in Settings > General: exactly what remains() lists."""
    from . import environment, memory
    from .config import rmtree_long
    chats, projects = _alive()

    def notes() -> None:
        for s in memory.all_scopes():
            m = re.fullmatch(r"(chat|project):(.+)", s)
            if m and m[2] not in (chats if m[1] == "chat" else projects):
                memory.forget_scope(s)

    def commands() -> None:
        for r in db.query("SELECT DISTINCT owner FROM processes"):
            o = str(r["owner"] or "").split(":")[0]
            if re.fullmatch(r"[0-9a-f]{6,32}", o) and o not in chats:
                db.execute("DELETE FROM processes WHERE owner=?", (r["owner"],))
    _steps(notes, commands, *(lambda c=c: rmtree_long(DATA_DIR / c) if (DATA_DIR / c).is_dir() else None for c in OLD_CACHES),
           lambda: [environment.forget(k) for k in environment.orphans(chats, projects)], pack)
