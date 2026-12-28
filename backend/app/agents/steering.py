"""Messages the user sends while a task runs.

A message waits in the task's queue (run.steer) and is shown there until the model really reads it; then it becomes a
step of the task at that point. It is read at once while the model is only thinking or has not started to answer: that
turn is stopped and asked again with the message. A file or an answer being written is finished first, unless the user
says "read it now". A coding agent (Codex, Claude Code) gets it with its next step (news), pictures too, and is never cut for it. One the lead has answered beside
the team's work leaves the queue at once; the model still gets what is to be done ("seen"). A message that was not read when the user stops the task goes back to the message box.
"""
from __future__ import annotations

import time
import uuid

from .. import db
from .checks import LANG_NAMES
from .runstate import RUNS, Run, _emit, _step


def of(session_id: str) -> Run | None:
    return next((r for r in RUNS.values() if r.session["id"] == session_id), None)


def view(run: Run) -> list[dict]:
    """The queue as the page shows it."""
    auto = {"auto": True} if run.steer and hears(run) else {}
    return [{**auto, **{k: h[k] for k in ("id", "mid", "text", "attachments", "at", "now")}, **({"said": h["said"]} if h.get("said") else {}), **({"beside": True} if h.get("beside") else {})} for h in run.steer if not h.get("seen")]


def _tell(run: Run) -> None:
    _emit(run, "steer", queue=view(run))


def add(run: Run, text: str, display: str = "", attachments: list | None = None, images: list | None = None, beside: bool = True) -> dict:
    """text: what the model gets (the attached files' contents and paths in it); display: what the user wrote."""
    now = time.time()
    h = {"id": uuid.uuid4().hex[:8], "for_model": text, "text": display or text, "attachments": attachments or [],
         "images": images or None, "at": now, "now": False}
    h["mid"] = db.add_message(run.session["id"], "user", h["text"], {
        "steer": True, "steer_id": h["id"], "source": "steer", "received_at": now, "run_id": run.id,
        **({"attachments": h["attachments"]} if h["attachments"] else {})})
    run.steer.append(h)
    _keep_given(run, text)
    from .. import office_talk
    if beside and not images and not any(x.get("kind") != "ref" for x in attachments or []) and office_talk.to_lead(run, h):  # the editor's open file is no attachment  # a team is at work: the lead answers beside it, now
        h["beside"] = True
    _tell(run)
    return h


def _sig(path) -> tuple | None:
    try:
        st = path.stat()
        return st.st_size, st.st_mtime_ns
    except OSError:
        return None


def _keep_given(run: Run, text: str) -> None:
    """The files that came with a message are the user's: the picture they had sent stood under the answer as a result of the task."""
    root = getattr(getattr(run, "live_ctx", None), "root", None)
    if root and SAVED in text:
        for rel in text.rsplit(SAVED, 1)[1].split("]", 1)[0].split(", "):
            if sig := _sig(root / rel):
                run.__dict__.setdefault("given", {})[rel] = sig


def given(run: Run, root, rel: str) -> bool:
    """Still as the user sent it (one the task has changed is its work)."""
    sig = run.__dict__.get("given", {}).get(rel)
    return bool(sig) and _sig(root / rel) == sig


def not_given(run: Run, root, changed: dict) -> dict:
    mine = [f for f in changed.get("files") or [] if given(run, root, f["path"])]
    if mine:
        changed["files"] = [f for f in changed["files"] if f not in mine]
        for k in ("added", "removed"):
            if k in changed:
                changed[k] -= sum(f.get(k) or 0 for f in mine)
    return changed


def answered(run: Run, h: dict, text: str, work: bool, handed: str = "") -> None:
    """The lead has answered beside the team's work. A question is settled with it; work stays in the queue, with what was said."""
    if h not in run.steer:
        return  # read by the model itself in the meantime
    h.pop("beside", None)
    h["said"] = text
    if work:
        h["for_model"] += (f"\n\n[You have answered this while the team was working: \"{text[:600]}\" Do not answer it again, do what is asked."
                           + (f" You have given it to {handed} already: do not do it yourself, look at the result when it is there." if handed else "") + "]")
    else:
        run.steer.remove(h)
    show(run, [h])
    h["seen"] = True  # the user has the answer: it does not hang over the message box until the team is through (2026-12-28)
    _tell(run)


def news(run: Run) -> str:
    """What waits for a coding agent, given to it with the result of its own step (its hook) or of one of the app's tools. It read nothing
    before its turn was over: messages hung in the queue, and "read now" ended the turn with the whole team in it (2026-12-28)."""
    # A picture goes along as its file in the working folder, which the program opens itself. A message with one was left out here:
    # it hung in the queue until the task was over (user, 2026-12-29, finding 1489)
    mine = [h for h in run.steer if not h.get("beside") and (not h["images"] or SAVED in h["for_model"])]
    ctx = getattr(run, "live_ctx", None)
    told = ctx.__dict__.pop("team_news", "") if ctx is not None else ""
    out = f"[App note] {told} Nothing to answer: go on with the work." if told else ""
    if mine:
        run.steer[:] = [h for h in run.steer if h not in mine]
        show(run, mine)
        _tell(run)
        out += ("\n\n" if out else "") + ("[App note: the user sent this while you were working. These are the user's own words and go before your earlier plan]\n"
                + "\n".join(f"<user_message>\n{h['for_model'].strip()}\n</user_message>" for h in mine)
                + ("\nLook at the attached pictures with your file reading tool, at the paths given." if any(h["images"] for h in mine) else "")
                + "\nFirst write to the user, before your next step: a question is answered in one or two sentences, a wish gets one sentence on what you will do. They see it under "
                "their message while you work on. " + (f"Write it in {LANG_NAMES.get(ctx.lang, ctx.lang)} unless they wrote in another language. " if getattr(ctx, "lang", "") else "")
                + "What is finished stays. Do what the message asks within this task and then go on with the rest.")
    return out


SAVED = "[Attached files, saved in the working folder: "  # main._with_attachments
GRACE = 20.0  # seconds "read now" gives a coding agent that hears nothing at its own steps (Antigravity) before its turn is cut


def hears(run: Run) -> bool:
    """A coding agent that is given the message at its next step by itself: nothing is ever cut for it."""
    from .. import external_agents
    found = external_agents.main_agent(run.model or "")
    return bool(found) and external_agents.REGISTRY[found[0]].hears_steps


async def reach(run: Run, hid: str) -> bool:
    """"Read now" for a coding agent. True: its turn has to be cut. Never while a team works in that turn: the cut stopped all members and
    the work began again from nothing; there the lead answers beside it."""
    import asyncio
    from .. import office_talk
    from . import team
    h = next((x for x in run.steer if x["id"] == hid), None)
    until = time.monotonic() + GRACE
    while h and h in run.steer and not h.get("seen") and run.id in RUNS and not run.finishing:
        if team.LIVE.get(run.id):
            if not h.get("beside") and not h.get("said") and not h.get("asked") and not h["images"] and office_talk.to_lead(run, h):
                h["beside"] = h["asked"] = True
                _tell(run)
            return False
        if time.monotonic() >= until and not hears(run):
            return True
        await asyncio.sleep(0.5)
    return False


def beside_team(run: Run) -> None:
    """The lead has just handed out the work: what still waits is answered beside it, not after the last member."""
    from .. import office_talk
    for h in run.steer:
        if not any(h.get(k) for k in ("beside", "said", "asked")) and not h["images"] and office_talk.to_lead(run, h):
            h["beside"] = h["asked"] = True
    _tell(run)


def hurry(run: Run, hid: str) -> bool:
    """The user does not want to wait for the current file or answer: what is written is kept, the turn stops."""
    h = next((x for x in run.steer if x["id"] == hid), None)
    if not h:
        return False
    h["now"] = True
    _tell(run)
    return True


def withdraw(run: Run, hid: str) -> dict | None:
    """Taken out of the queue (deleted, or taken back to edit it) before the model read it."""
    h = next((x for x in run.steer if x["id"] == hid), None)
    if not h:
        return None
    run.steer.remove(h)
    db.execute("DELETE FROM messages WHERE session_id=? AND id=?", (run.session["id"], h["mid"]))
    _tell(run)
    return h


def cut_due(run: Run, acting: bool) -> bool:
    return bool(run.steer) and (not acting or any(h["now"] for h in run.steer))


def show(run: Run, hints: list[dict]) -> None:
    """The messages become steps of the task, at the point where the model reads them."""
    for h in hints:
        if h.get("seen"):
            continue
        sid = _step(run, "note", "steer", "done", h["text"], {
            "id": h["id"], "mid": h["mid"], "run_id": run.id, "received_at": h["at"], "applied_at": time.time(), **({"said": h["said"]} if h.get("said") else {}),
            **({"attachments": h["attachments"]} if h["attachments"] else {})})
        run.__dict__["reply"] = None if h.get("said") else {"step": sid, "text": ""}  # runstate._reply


def take(run: Run) -> list[dict]:
    hints, run.steer[:] = list(run.steer), []
    show(run, hints)
    _tell(run)
    return hints


def give_back(run: Run) -> None:
    """The task was stopped with messages still waiting: nothing is lost, they return to the message box."""
    hints, run.steer[:] = [h for h in run.steer if not h.get("seen")], []
    if not hints:
        return
    db.execute(f"DELETE FROM messages WHERE session_id=? AND id IN ({','.join('?' * len(hints))})",
               (run.session["id"], *(h["mid"] for h in hints)))
    _emit(run, "steer_back", text="\n\n".join(h["text"] for h in hints), ids=[h["mid"] for h in hints],
          attachments=[a for h in hints for a in h["attachments"]])
    _tell(run)


def follow_up(run: Run, session: dict, status: str, opts: dict) -> bool:
    """At the end of a task: messages that came after its last model turn start the next one at once. A coding agent
    (Codex, Claude Code) reads nothing while it works, so all of its messages come here."""
    if not run.steer:
        return False
    if status == "cancelled" and not run.__dict__.get("steer_restart"):
        give_back(run)
        return False
    from .orchestrator import start_run
    hints, run.steer[:] = list(run.steer), []
    _tell(run)
    images = [i for h in hints for i in h["images"] or []]
    keep = {k: v for k, v in opts.items() if not k.startswith("_") and k not in ("app_event", "carry_todos")}  # what only that round was about ends with it
    if getattr(run, "factory", ""):
        if run.todos and all(t.get("status") == "completed" for t in run.todos):
            keep["factory_mode"] = None  # the factory is through: this is a wish about what it made
        else:
            keep["carry_todos"] = [dict(t) for t in run.todos]
    text = "\n\n".join(h["for_model"] for h in hints)
    if cut := status == "cancelled":
        text += "\n\n[App note: your turn was cut so that you read this now. All you have made stands. Do what the message asks, then go on with the task where it stood; nothing is planned or handed out a second time.]"
    new = start_run(session, text, {
        **keep, "skip_user_msg": True, "_cut": cut, "steer_hints": hints, "resume": False, "attachments": [], "images": images or None,
        "saved_attachments": [], "display_text": None, "text": None, "plan_mode": False})
    if cut:
        new.__dict__["no_meeting"] = True  # the same task goes on
    return True
