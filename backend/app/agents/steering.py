"""Messages the user sends while a task runs.

A message waits in the task's queue (run.steer) and is shown there until the model really reads it; then it becomes a
step of the task at that point. It is read at once while the model is only thinking or has not started to answer: that
turn is stopped and asked again with the message. A file or an answer being written is finished first, unless the user
says "read it now". A message that was not read when the user stops the task goes back to the message box.
"""
from __future__ import annotations

import time
import uuid

from .. import db
from .runstate import RUNS, Run, _emit, _step


def of(session_id: str) -> Run | None:
    return next((r for r in RUNS.values() if r.session["id"] == session_id), None)


def view(run: Run) -> list[dict]:
    """The queue as the page shows it."""
    return [{k: h[k] for k in ("id", "mid", "text", "attachments", "at", "now")} for h in run.steer]


def _tell(run: Run) -> None:
    _emit(run, "steer", queue=view(run))


def add(run: Run, text: str, display: str = "", attachments: list | None = None, images: list | None = None) -> dict:
    """text: what the model gets (the attached files' contents and paths in it); display: what the user wrote."""
    now = time.time()
    h = {"id": uuid.uuid4().hex[:8], "for_model": text, "text": display or text, "attachments": attachments or [],
         "images": images or None, "at": now, "now": False}
    h["mid"] = db.add_message(run.session["id"], "user", h["text"], {
        "steer": True, "steer_id": h["id"], "source": "steer", "received_at": now, "run_id": run.id,
        **({"attachments": h["attachments"]} if h["attachments"] else {})})
    run.steer.append(h)
    _tell(run)
    return h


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
        _step(run, "note", "steer", "done", h["text"], {
            "id": h["id"], "mid": h["mid"], "run_id": run.id, "received_at": h["at"], "applied_at": time.time(),
            **({"attachments": h["attachments"]} if h["attachments"] else {})})


def take(run: Run) -> list[dict]:
    hints, run.steer[:] = list(run.steer), []
    show(run, hints)
    _tell(run)
    return hints


def give_back(run: Run) -> None:
    """The task was stopped with messages still waiting: nothing is lost, they return to the message box."""
    hints, run.steer[:] = list(run.steer), []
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
    start_run(session, "\n\n".join(h["for_model"] for h in hints), {
        **opts, "skip_user_msg": True, "steer_hints": hints, "resume": False, "attachments": [], "images": images or None,
        "saved_attachments": [], "display_text": None, "text": None, "plan_mode": False})
    return True
