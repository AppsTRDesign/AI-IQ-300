"""What is deleted in one place is gone in all of them (user, 2026-12-25). One piece of work is a chat in the side bar, a task
on the office's board with its floor, and - when an automation gave it - a run in that automation's history. Whichever of the
three the user deletes, the other two go with it, in every open window: they stayed, and led to a chat that was not there.
What a project's folder holds and what the team has learned stays."""
from __future__ import annotations

import asyncio
import json
import logging

log = logging.getLogger("aiiq.gone")


def _runs_of(wid: str, tids: set[str], sids: set[str], at: float) -> set[str]:
    """The run of an automation that gave this task: its step names it, or (the step failed) it was put on the board while the run went."""
    from .workflows import store
    out = set()
    for p in (store.RUNS_DIR / wid).glob("*.json"):
        try:
            run = json.loads(p.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        nodes = run.get("nodes") or {}
        if (run.get("started") or 0) - 1 <= at <= (run.get("ended") or 9e12) or any(v.get("task") in tids or v.get("session") in sids for v in nodes.values() if v.get("task") or v.get("session")):
            out.add(p.stem)
    return out


def _tasks_of(wid: str, rid: str) -> tuple[set[str], set[str]]:
    from .workflows import store
    from . import office_team
    run = store.get_run(wid, rid) or {}
    nodes, since, till = run.get("nodes") or {}, (run.get("started") or 0) - 1, run.get("ended") or 9e12
    return ({v["task"] for v in nodes.values() if v.get("task")} | {x["id"] for x in office_team._read().get("tasks") or [] if x.get("flow") == wid and since <= x["created"] <= till},
            {v["session"] for v in nodes.values() if v.get("session")})


def collect(sids=(), tids=(), wids=(), runs=()) -> dict:
    """Everything that belongs to what is deleted: {sids, tids, wids, runs: {(automation, run)}}."""
    from . import office_team
    s, t, w, r = set(filter(None, sids)), set(filter(None, tids)), set(filter(None, wids)), set(runs)
    for wid, rid in list(r):
        a, b = _tasks_of(wid, rid)
        t, s = t | a, s | b
    rows, plans = office_team._read().get("tasks") or [], office_team.schedules()
    size = -1
    while size != (size := len(s) + len(t) + len(w)):
        for x in rows:
            if x["id"] in t or x.get("session") and x["session"] in s or x.get("flow") and x["flow"] in w:
                t.add(x["id"])
                s |= {x["session"]} if x.get("session") else set()
        w |= {p["id"] for p in plans if p["job"] and p["job"] in t}  # a habit of one job has nothing left to look after
    for x in rows:
        if x["id"] in t and x.get("flow") and x["flow"] not in w:
            r |= {(x["flow"], rid) for rid in _runs_of(x["flow"], {x["id"]}, {x["session"]} if x.get("session") else set(), x["created"])}
    return {"sids": s, "tids": t, "wids": w, "runs": {k for k in r if k[0] not in w}}


def also(sids=(), tids=(), wids=(), runs=()) -> dict:
    """What goes with it, as numbers for the question before the delete (without what was named itself)."""
    c = collect(sids, tids, wids, runs)
    return {"chats": len(c["sids"] - set(sids)), "tasks": len(c["tids"] - set(tids)), "plans": len(c["wids"] - set(wids)), "runs": len(c["runs"] - set(runs))}


async def wipe(sids=(), tids=(), wids=(), runs=(), stopped: bool = False) -> dict:
    """Deletes all of it. stopped: the chats named have been stopped by the caller. Called on the event loop."""
    from . import office, office_team
    from .agents import orchestrator
    from .main import drop_chat
    from .workflows import engine, store
    c = await asyncio.to_thread(collect, sids, tids, wids, runs)
    for wid in c["wids"]:
        if rid := engine.running_for(wid):
            engine.stop(rid)
    for wid, rid in c["runs"]:
        engine.stop(rid)
    await asyncio.gather(*(orchestrator.cancel_session(s, wait=3.0) for s in c["sids"] - (set(sids) if stopped else set())), return_exceptions=True)
    await asyncio.to_thread(office_team.drop_tasks, c["tids"])
    for sid in c["sids"]:
        await drop_chat(sid)
    for wid in c["wids"]:
        await asyncio.to_thread(store.delete, wid)
    for wid, rid in c["runs"]:
        await asyncio.to_thread(store.delete_run, wid, rid)
    flows = {rid for _, rid in c["runs"]}
    office.close(lambda f: f["meta"].get("session") in c["sids"] and f["kind"] == "chat" or f["kind"] == "flow" and (f["meta"].get("flow") in c["wids"] or f["meta"].get("flow_run") in flows))
    if c["wids"] or c["runs"]:
        office_team._tell_plans()
    office_team.next_up()  # the one that was deleted may have held the queue
    return {k: len(v) for k, v in c.items()}
