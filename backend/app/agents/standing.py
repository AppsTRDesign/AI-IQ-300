"""Where a project's work stands, kept by the app in the project itself (.aiiq/progress.json): the factory's stages and the model's own to-do
list, with the files made so far. The chat's checkpoint holds one task and goes with the next one; "go on" then began at stage 0 of 8 with an
empty record (user, 2026-12-26). Nothing here depends on the model: every change of the list is written as it happens."""
from __future__ import annotations

import json
import time
from pathlib import Path

FILE = "progress.json"
KEEP_DAYS = 60


def _file(root) -> Path:
    return Path(root) / ".aiiq" / FILE


def _read(root) -> dict:
    try:
        data = json.loads(_file(root).read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def _write(root, data: dict) -> None:
    from ..config import atomic_write
    from ..sessions import hide_own
    try:
        f = _file(root)
        if not data:
            f.unlink(missing_ok=True)
            return
        f.parent.mkdir(parents=True, exist_ok=True)
        atomic_write(f, json.dumps(data, ensure_ascii=False, indent=1))
        hide_own(Path(root))
    except OSError:
        pass


def _open(todos: list[dict]) -> list[dict]:
    return [t for t in todos or [] if t.get("status") != "completed"]


def files_of(run) -> list[str]:
    ctx = getattr(run, "live_ctx", None)
    return list(dict.fromkeys([*getattr(run, "prior_files", []), *map(str, getattr(ctx, "files_changed", []) or [])]))[-80:]


def keep(run, ended: str = "") -> None:
    """The list as it stands now; a finished one goes. ended: the task's status at its end."""
    ctx, todos = getattr(run, "live_ctx", None), getattr(run, "todos", None) or []
    if ctx is None or not getattr(ctx, "root", None) or len(todos) < 2 or getattr(run, "todos_auto", False):
        return
    kind = getattr(run, "factory", "") or "list"
    data = _read(ctx.root)
    if not _open(todos) or ended == "ok" and kind == "list":
        if data.pop(kind, None) is not None:
            _write(ctx.root, data)
        return
    was = data.get(kind) or {}
    data[kind] = {"at": time.time(), "chat": run.session.get("id"), "local": bool(getattr(ctx, "local_origin", False)),
                  "request": str(run.__dict__.get("first_request") or getattr(ctx, "goal", "") or "")[:1500],
                  "todos": [{k: t[k] for k in ("content", "status", "stage") if t.get(k)} for t in todos],
                  "seen": sorted(k for k, v in run.__dict__.get("stage_seen", {}).items() if v), "files": files_of(run)}
    if time.time() - (was.get("at") or 0) > 60 or {**was, "at": 0} != {**data[kind], "at": 0}:  # the same list again needs no new file
        _write(ctx.root, data)


def found(root, kind: str, cloud: bool) -> dict | None:
    """The unfinished list of this kind in the project. One a local model worked on does not go to a cloud model by itself."""
    row = _read(root).get(kind)
    if not isinstance(row, dict) or not _open(row.get("todos")) or time.time() - (row.get("at") or 0) > KEEP_DAYS * 86400 or cloud and row.get("local"):
        return None
    return row


def told(run, root, cloud: bool) -> str:
    """A plain task in a folder where work stopped: the model hears of it, its own list first, else a factory's. Three times at most: work nobody
    goes on with is not brought up for ever."""
    kind, row = next(((k, r) for k in ("list", "app", "web") if (r := found(root, k, cloud)) and int(r.get("told") or 0) < 3), ("", None))
    if row is None:
        return ""
    data = _read(root)
    data[kind]["told"] = int(row.get("told") or 0) + 1
    _write(root, data)
    run.__dict__["kept_list"], run.__dict__["kept_files"], run.__dict__["kept_request"] = row["todos"], row.get("files") or [], row.get("request") or ""
    return note(row)


def board(fresh: list[dict], root, was: list[dict]) -> list[dict]:
    """The factory's stages in the user's language with the states they had; a finished stage whose own file is gone is open again."""
    states = {t.get("stage"): t.get("status") for t in was or []}
    if set(states) != {t.get("stage") for t in fresh}:
        return fresh
    for t in fresh:
        there = not t.get("paths") or any((Path(root) / p).exists() for p in t["paths"])
        t["status"] = "completed" if states[t["stage"]] == "completed" and there else "pending"
    if left := _open(fresh):
        now = next((t for t in left if states[t["stage"]] == "in_progress"), left[0])
        now["status"] = "in_progress"
    return fresh


def note(row: dict) -> str:
    """For the model: what is done and what is left. It decides itself whether the message goes on with that work."""
    mark = {"completed": "x", "in_progress": ">"}
    rows = "  ".join(f"{i}. [{mark.get(t.get('status'), ' ')}] {t.get('content')}" for i, t in enumerate(row.get("todos") or [], 1))
    return (f"\n[Kept by the app: earlier work in this folder stopped before its end. Its request: {row.get('request') or '?'}\nIts list ([x] done, "
            f"[>] in progress): {rows}\n" + (f"Files made so far: {', '.join(row['files'][-60:])}\n" if row.get("files") else "")
            + "If the message goes on with that work: go on with the first open item, what is done stays done; tick the list with todo done=[number]. "
              "If it is about something else, leave this aside" + ("; todo start=1 then empties the stage list.]" if any(t.get("stage") for t in row.get("todos") or []) else ".]"))


def from_chat(session_id: str, kind: str) -> dict | None:
    """The same out of the chat itself: what the parts of the unfinished factory work left in its messages (chats from before this record, or
    one whose record was lost). Newest first until a part that finished."""
    from .. import db
    files, lists, request = [], [], ""
    for r in db.query("SELECT role, content, meta FROM messages WHERE session_id=? ORDER BY id DESC LIMIT 60", (session_id,)):
        if r["role"] == "user":
            request = r["content"] if lists else request
            continue
        try:
            meta = json.loads(r["meta"] or "{}")
        except ValueError:
            continue
        todos = [t for t in meta.get("todos") or [] if isinstance(t, dict) and t.get("stage")]
        if meta.get("status") == "ok" and not _open(todos) or not todos or meta.get("factory", kind) != kind:
            break
        lists.append(todos)
        files[:0] = [str(s["data"]["path"]) for s in meta.get("steps") or [] if s.get("status") == "done" and isinstance(s.get("data"), dict)
                     and s["data"].get("path") and s["data"].get("tool") in ("write_file", "edit_file")]
    if not lists:
        return None
    best = [dict(t) for t in max(lists, key=lambda x: len(x) - len(_open(x)))]
    from .factory import WORK
    after = {"app": "m_build", "web": "server"}[kind]
    if any(t["stage"] == after and t.get("status") == "pending" for t in best):  # the code itself was not finished yet
        next(t for t in best if t["stage"] == WORK[kind][-1][0])["status"] = "pending"
    return {"todos": best, "files": list(dict.fromkeys(files))[-80:], "request": str(request)[:1500]} if _open(best) else None


def remembered(run) -> None:
    """What the list brings along as done stands in the memory already: every "go on" wrote all of it there once more."""
    run.__dict__.setdefault("_mem_todos", set()).update(str(t.get("content") or "")[:120] for t in run.todos if t.get("status") == "completed")


def take_up(run, root, fresh: list[dict], cloud: bool, prior: dict | None = None) -> str:
    """The start of a factory task: its board with what is finished already, from the chat's stopped task or from the project, whichever got
    further. Returns the note for the model ('' for a new work)."""
    kept = found(root, run.factory, cloud)
    chat = from_chat(run.session["id"], run.factory)
    rows = [r for r in (prior, kept, None if kept and kept.get("files") else chat) if r and (r is prior or _open(r.get("todos"))) and {t.get("stage") for t in r["todos"]} == {t["stage"] for t in fresh}]
    row = max(rows, key=lambda r: len(r["todos"]) - len(_open(r["todos"])), default=None)
    run.todos = board(fresh, root, row["todos"]) if row else fresh
    if row is None:
        return ""
    # what the work was asked for in the first place; "go on" stood here after the second part, and the wish itself was gone (2026-12-26)
    first = str((chat or {}).get("request") or (prior or {}).get("origin") or row.get("request") or "")
    run.__dict__["first_request"] = first
    run.prior_files = list(dict.fromkeys(f for r in rows for f in r.get("files") or []))
    from types import SimpleNamespace

    from . import factory
    for f in run.prior_files:  # the files written before say which stages they covered: the board follows them as it did then
        if (Path(root) / f).exists():
            factory.follow(run, "write_file", {"path": f}, SimpleNamespace(ok=True, data={}))
    run.__dict__.setdefault("stage_seen", {}).update({k: True for k in row.get("seen") or []})
    remembered(run)
    return note({**row, "todos": run.todos, "files": run.prior_files, "request": first})


def anew(run) -> None:
    """Another work than the one that stopped: its stages start from the first."""
    for i, t in enumerate(run.todos):
        t["status"] = "pending" if i else "in_progress"
        for k in ("verify", "verified_at", "proof", "lasting", "proof_paths", "failed_check"):
            t.pop(k, None)
    run.prior_files = []
    for k in ("first_request", "stage_seen", "_mem_todos", "prior_failed"):
        run.__dict__.pop(k, None)
    ctx = getattr(run, "live_ctx", None)
    if ctx is not None and getattr(ctx, "root", None):
        data = _read(ctx.root)
        if data.pop(run.factory, None) is not None:
            _write(ctx.root, data)


def left_line(run, lang: str) -> str:
    """For the project's memory: a task that stopped with open items."""
    from .checks import ui_text
    todos = getattr(run, "todos", None) or []
    if len(todos) < 2 or getattr(run, "todos_auto", False) or not (left := _open(todos)):
        return ""
    return ui_text(lang, "ai_mem_left", done=len(todos) - len(left), n=len(todos),
                   list="; ".join(str(t.get("content") or "")[:60] for t in left[:8]))
