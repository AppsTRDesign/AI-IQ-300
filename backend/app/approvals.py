"""Pending approvals. The backend blocks a tool call until the user answers in the UI.
Each approval is bound to a hash of the exact operation; the executed operation is that same object."""
from __future__ import annotations

import asyncio
import contextvars
import hashlib
import json
import logging
import time
import uuid

from .events import bus

_pending: dict[str, tuple[asyncio.Future, str, str]] = {}  # id -> (future, op hash, run id)
_cards: dict[str, dict] = {}  # id -> the request as shown to the user (a client that reconnects gets it again)
REMIND = (600, 1800)  # seconds after which an unanswered question is told again; then once an hour
# Who asks inside a task: {"id", "title", "wait": fn("approval" | "")} of a team member (team.py), None for the lead
WHO: contextvars.ContextVar[dict | None] = contextvars.ContextVar("aiiq_approval_who", default=None)


class Answer:
    """The user's answer: true when allowed. expired: nobody answered in time, which is not a refusal (2026-12-24,
    finding 461: after ten minutes away from the computer the task was told "DENIED by user")."""
    __slots__ = ("ok", "expired")

    def __init__(self, ok: bool, expired: bool = False):
        self.ok, self.expired = bool(ok), expired

    def __bool__(self) -> bool:
        return self.ok


def limit() -> float | None:
    """How long a question waits, in seconds (setting agent.approval_minutes; 0 = until it is answered)."""
    from .config import load_settings
    try:
        minutes = float((load_settings().get("agent") or {}).get("approval_minutes", 120))
    except (TypeError, ValueError):
        minutes = 120
    return minutes * 60 if minutes > 0 else None


def pending_for(run_id: str) -> list[dict]:
    """Approvals of a task that still wait for an answer (for the state a reconnecting client receives)."""
    return [c for aid, c in _cards.items() if c["run_id"] == run_id and aid in _pending and not _pending[aid][0].done()]


def op_hash(op: dict) -> str:
    return hashlib.sha256(json.dumps(op, sort_keys=True, ensure_ascii=False).encode()).hexdigest()[:16]


async def request(run_id: str, op: dict, category: str, reasons: list[str], preview: dict | None = None) -> Answer:
    if run_id.startswith("mcp:"):
        return Answer(False)  # a call from an outside MCP client (mcp_server.py): nobody is at an approval card for it
    aid = uuid.uuid4().hex[:12]
    digest = op_hash(op)
    fut = asyncio.get_running_loop().create_future()
    _pending[aid] = (fut, digest, run_id)
    card = {"run_id": run_id, "approval_id": aid, "hash": digest, "op": op,
            "category": category, "reasons": reasons, "preview": preview, "at": time.time()}
    if who := WHO.get():
        card["member"], card["member_title"] = who["id"], who["title"]
        who["wait"]("approval")
    _cards[aid] = card
    bus.publish("run", "approval.request", card)
    _notify(card)
    began, told, expired = time.monotonic(), 0, False
    try:
        while True:
            end, spent = limit(), time.monotonic() - began  # read each time: a change of the setting counts at once
            if end is not None and spent >= end:
                expired = True
                return Answer(False, True)
            remind = REMIND[told] if told < len(REMIND) else REMIND[-1] + 3600 * (told - len(REMIND) + 1)
            try:
                return Answer(await asyncio.wait_for(asyncio.shield(fut), max(0.05, min(remind, end or remind, spent + 60) - spent)))
            except asyncio.TimeoutError:
                if time.monotonic() - began >= remind:
                    told += 1
                    _notify(card)
    finally:
        _pending.pop(aid, None)
        _cards.pop(aid, None)
        if who:
            who["wait"]("")
        bus.publish("run", "approval.resolved", {"run_id": run_id, "approval_id": aid, "expired": expired})


def _notify(card: dict) -> None:
    try:
        from . import notifier
        notifier.approval_waiting(card)
    except Exception:  # noqa: BLE001 - a notification never stops the question itself
        logging.getLogger("aiiq.notify").exception("approval notification")


def not_answered() -> str:
    """What a model is told when nobody answered in time."""
    return (f"NOT ANSWERED: nobody answered this approval within {round((limit() or 0) / 60)} minutes, so it was not run. The user did "
            "not refuse it. Go on with what needs no approval, and say in your answer that this step still waits for the user's yes.")


def resolve(aid: str, digest: str, approved: bool) -> bool:
    item = _pending.get(aid)
    if not item or item[1] != digest or item[0].done():
        return False  # unknown, stale or changed operation
    item[0].set_result(approved)
    return True


def cancel_all_for(run_id: str) -> None:
    for fut, _, rid in list(_pending.values()):
        if rid == run_id and not fut.done():
            fut.set_result(False)
