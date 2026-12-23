"""Deleting a chat or a project's files for real, and saying so when something stays (Sorun 60, 2026-12-19).

A chat's folder was deleted once, in the background, with every error swallowed: files another program still held (a
git pack, an editor, a server started outside the app), and files a stopping task wrote a moment later, stayed on disk
and nobody was told. Now a delete is tried several times, checked again after a pause, kept in data/pending_deletes.json
until it is done (also across an app restart), and the user hears what is left and where. Only folders of a deleted
chat or project inside the app's own chat folder are ever deleted here; files a chat wrote elsewhere are only listed.
"""
from __future__ import annotations

import asyncio
import json
import logging
import os
import re
import threading
import time
from pathlib import Path

from . import db
from .config import DATA_DIR, atomic_write, rmtree_long
from .events import bus
from .sessions import CHAT_DIR

PENDING = DATA_DIR / "pending_deletes.json"
PROJECTS_DIR = CHAT_DIR / "projects"
TRIES = (0, 1, 2, 4, 8)  # seconds before each try: a file held for a moment (antivirus, a closing server) frees itself
RECHECK = 6  # a task that was still stopping may write once more: looked at again after this long
RETRY_EVERY = 15 * 60
_lock = threading.Lock()
log = logging.getLogger("aiiq.leftovers")


def deletable(path: Path) -> bool:
    """Only a folder directly under chat/ or chat/projects/ - never those two, never anything else."""
    try:
        p = Path(path).resolve()
        return p.parent in (CHAT_DIR.resolve(), PROJECTS_DIR.resolve()) and p != PROJECTS_DIR.resolve()
    except OSError:
        return False


def measure(path: Path, seconds: float = 1.5, sample: int = 8) -> dict:
    """Files, bytes and a few names under a folder; `partial` when there were too many to count in time."""
    files = size = 0
    names: list[str] = []
    end = time.monotonic() + seconds
    if not path.exists():
        return {"files": 0, "bytes": 0, "names": [], "partial": False}
    for d, _dirs, fs in os.walk(path):
        for f in fs:
            files += 1
            full = os.path.join(d, f)
            if len(names) < sample:
                names.append(os.path.relpath(full, path).replace("\\", "/"))
            try:
                size += os.lstat(full).st_size
            except OSError:
                pass
        if time.monotonic() > end:
            return {"files": files, "bytes": size, "names": names, "partial": True}
    return {"files": files, "bytes": size, "names": names, "partial": False}


def pending() -> dict[str, dict]:
    try:
        d = json.loads(PENDING.read_text(encoding="utf-8"))
        return d if isinstance(d, dict) else {}
    except (OSError, ValueError):
        return {}


def _note(path: str, entry: dict | None) -> None:
    with _lock:
        d = pending()
        if entry is None:
            if d.pop(path, None) is None:
                return
        else:
            d[path] = entry
        try:
            atomic_write(PENDING, json.dumps(d, ensure_ascii=False, indent=1))
        except OSError:
            log.exception("pending deletes")


def _in_use(path: Path) -> bool:
    """The folder belongs to a chat or project that exists (again): never deleted from a stale list."""
    if path.parent.resolve() == PROJECTS_DIR.resolve():
        want = os.path.normcase(str(path.resolve()))
        return any(os.path.normcase(str(Path(r["path"]).resolve())) == want for r in db.query("SELECT path FROM projects"))
    return bool(db.query("SELECT 1 FROM sessions WHERE id=?", (path.name,)))


def _try(path: Path, since: float) -> bool:
    if since:
        from .process_manager import manager, reap_strays
        try:  # a program the chat started outside the app's own list keeps its folder locked (Windows)
            reap_strays(path, since, manager.tracked_pids())
        except Exception:  # noqa: BLE001
            pass
    rmtree_long(path)
    return not path.exists()


async def purge(path: Path, title: str = "", since: float = 0.0, quiet: bool = False) -> dict:
    """Deletes the folder of a deleted chat / project. Returns {"left": 0} or what stayed."""
    path = Path(path)
    if not deletable(path) or not path.exists():
        _note(str(path), None)
        return {"left": 0}
    from .tools import langserver
    await langserver.release(path)  # the app's own code checker works in the folder and keeps it locked
    entry = {"title": title[:120], "since": since, "at": time.time()}
    told = (pending().get(str(path)) or {}).get("left")  # the user heard of files that stayed
    _note(str(path), {**entry, "left": told} if told else entry)
    for wait in TRIES[:1] if quiet else TRIES:
        if wait:
            await asyncio.sleep(wait)
        if await asyncio.to_thread(_in_use, path):
            _note(str(path), None)
            return {"left": 0}
        if not await asyncio.to_thread(_try, path, since):
            continue
        if not quiet:
            await asyncio.sleep(RECHECK)
            if path.exists():  # written again after the delete
                continue
        _note(str(path), None)
        if quiet and told:
            bus.publish("session", "leftover_gone", {"title": title, "path": str(path)})
        return {"left": 0}
    info = await asyncio.to_thread(measure, path)
    out = {"title": title, "path": str(path), "left": info["files"], **info}
    _note(str(path), {**entry, "left": info["files"]})
    if not quiet and info["files"]:  # an empty folder is no news: it is tried again without a word
        bus.publish("session", "leftover", out)
    return out


async def watch() -> None:
    """Retries what could not be deleted: at start and every 15 minutes."""
    await asyncio.sleep(20)
    while True:
        for p, e in pending().items():
            try:
                await purge(Path(p), e.get("title") or "", float(e.get("since") or 0), quiet=True)
            except Exception:  # noqa: BLE001 - the next round tries again
                log.exception("pending delete %s", p)
        await asyncio.sleep(RETRY_EVERY)


_CLONE = re.compile(r"\bgit(?:\.exe)?\s+clone\b([^\n;&|]*)", re.I)
_URL = re.compile(r"(?:https?://|git@|ssh://)\S+", re.I)


def _clone_target(args: str, cwd: str) -> Path | None:
    parts = [x.strip("\"'") for x in re.findall(r"\"[^\"]*\"|'[^']*'|\S+", args)]
    at = next((i for i, x in enumerate(parts) if _URL.match(x)), None)
    if at is None:
        return None
    dest = parts[at + 1] if at + 1 < len(parts) and not parts[at + 1].startswith("-") else \
        re.sub(r"\.git$", "", parts[at].rstrip("/").rsplit("/", 1)[-1].rsplit(":", 1)[-1])
    return Path(dest) if Path(dest).is_absolute() else Path(cwd) / dest if cwd else None


def outside(sid: str, root: Path, limit: int = 12) -> list[str]:
    """Files and cloned repositories this chat put outside its own folder and that still exist: deleting the chat does
    not touch them, so the user is told where they are."""
    base = Path(root).resolve()
    created = next((r["created"] or 0 for r in db.query("SELECT created FROM sessions WHERE id=?", (sid,))), 0)
    out: dict[str, None] = {}

    def add(p: Path | None, new_only: bool = False) -> None:
        try:
            if p is None or not p.is_absolute() or not p.exists():
                return
            rp = p.resolve()
            if rp == base or base in rp.parents or (new_only and rp.stat().st_ctime < created - 1):
                return
            out[str(rp)] = None
        except (OSError, ValueError):
            return
    for r in db.query("SELECT meta FROM messages WHERE session_id=? AND role='assistant'", (sid,)):
        try:
            steps = json.loads(r["meta"] or "{}").get("steps") or []
        except ValueError:
            continue
        for s in steps:
            d = s.get("data") or {}
            if s.get("status") != "done":
                continue
            if d.get("tool") in ("write_file", "edit_file", "make_doc") and d.get("path"):
                add(Path(str(d["path"])))
            elif d.get("tool") in ("run", "start"):
                cwd = str(d.get("cwd") or (d.get("args") or {}).get("cwd") or base)
                cwd = cwd if Path(cwd).is_absolute() else str(base / cwd)
                for m in _CLONE.finditer(str(d.get("command") or "")):
                    add(_clone_target(m.group(1), cwd), new_only=True)
    return list(out)[:limit]


def orphans() -> list[dict]:
    """Folders under chat/ that belong to no chat or project in the app (left by deletes of earlier versions), and the
    deletes still waiting. Listed for the user; nothing here is deleted without being asked."""
    waiting = pending()
    out = []
    folders = [p for p in CHAT_DIR.iterdir() if p.is_dir() and re.fullmatch(r"[0-9a-f]{6,32}", p.name)] \
        if CHAT_DIR.is_dir() else []
    if PROJECTS_DIR.is_dir():
        folders += [p for p in PROJECTS_DIR.iterdir() if p.is_dir()]
    for p in folders:
        if not _in_use(p):
            out.append({"path": str(p), "name": p.name, "title": (waiting.get(str(p)) or {}).get("title", ""),
                        "pending": str(p) in waiting, "project": p.parent == PROJECTS_DIR, **measure(p, 0.5, 3)})
    return out
