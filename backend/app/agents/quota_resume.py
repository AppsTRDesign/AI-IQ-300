"""A CLI agent's plan limit is reached mid-task: the task goes on by itself when the limit resets (2026-12-16).

Claude Code answers "You've hit your 5-hour limit · resets 11:50pm (Europe/Istanbul)", Codex "You've hit your usage
limit ... try again at 3:05 PM" / "... in 2 hours 15 minutes". The reset time is read from that text; at that time (+1
min) the chat gets the next task from the app: the same model and options, the same CLI session (external_main resumes
it), and an App Factory task keeps its stages with their states. The plan is kept in data/quota_resume.json so an app
restart does not lose it. Without a readable time, nothing is scheduled (the user sees the limit as an error)."""
from __future__ import annotations

import asyncio
import json
import logging
import re
import time
from datetime import datetime, timedelta

from ..config import DATA_DIR

FILE = DATA_DIR / "quota_resume.json"
MARGIN = 60  # seconds after the reset time
MAX_WAIT = 8 * 24 * 3600  # a weekly limit at most
log = logging.getLogger("aiiq.quota")
_TASKS: dict[str, asyncio.Task] = {}

CLOCK = re.compile(r"(?:resets?|try again at|available at|until)\s+(?:on\s+)?(?:(\w{3,9})\s+)?(\d{1,2})(?::(\d{2}))?\s*"
                   r"([ap]\.?m\.?)?(?:\s*\(([A-Za-z_]+/[A-Za-z_]+)\))?", re.I)
DELAY = re.compile(r"(?:try again|resets?)\s+in\s+((?:\d+\s*(?:days?|d|hours?|hrs?|h|minutes?|mins?|m)\s*,?\s*(?:and\s*)?)+)",
                   re.I)
DAYS = {d: i for i, d in enumerate(("mon", "tue", "wed", "thu", "fri", "sat", "sun"))}


def reset_at(text: str, now: float | None = None) -> float | None:
    """The epoch time the limit resets, read from the program's own message; None when it names none."""
    now = now or time.time()
    if m := DELAY.search(text or ""):
        secs = 0
        for n, unit in re.findall(r"(\d+)\s*([a-z]+)", m.group(1).lower()):
            secs += int(n) * (86400 if unit.startswith("d") else 3600 if unit.startswith("h") else 60)
        return now + secs if 0 < secs <= MAX_WAIT else None
    m = CLOCK.search(text or "")
    if not m:
        return None
    day, hour, minute, ampm, tz = m.group(1), int(m.group(2)), int(m.group(3) or 0), (m.group(4) or "").lower(), m.group(5)
    if not m.group(3) and not ampm:
        return None  # a bare number is no time
    if ampm.startswith("p") and hour < 12:
        hour += 12
    elif ampm.startswith("a") and hour == 12:
        hour = 0
    if hour > 23 or minute > 59:
        return None
    try:
        from zoneinfo import ZoneInfo
        zone = ZoneInfo(tz) if tz else None
    except Exception:  # noqa: BLE001 - unknown zone: the computer's own
        zone = None
    base = datetime.fromtimestamp(now, zone) if zone else datetime.fromtimestamp(now)
    at = base.replace(hour=hour, minute=minute, second=0, microsecond=0)
    if day and day[:3].lower() in DAYS:
        at += timedelta(days=(DAYS[day[:3].lower()] - at.weekday()) % 7)
    elif 0 <= now - at.timestamp() < 6 * 3600:
        return now  # that time has just passed (the message was read late): the limit is already reset
    while at.timestamp() <= now:
        at += timedelta(days=1)
    return at.timestamp() if at.timestamp() - now <= MAX_WAIT else None


def _load() -> dict:
    try:
        return json.loads(FILE.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def _save(data: dict) -> None:
    try:
        FILE.parent.mkdir(parents=True, exist_ok=True)
        FILE.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    except OSError:
        log.exception("quota resume save")


def schedule(session_id: str, when: float, opts: dict, todos: list | None, lang: str, model: str) -> None:
    """Keeps the plan and starts its timer (one per chat: a newer limit replaces an older plan)."""
    keep = {k: v for k, v in (opts or {}).items()
            if k in ("model", "permission_mode", "ui_lang", "factory_mode", "goal_mode", "effort")}
    data = _load()
    data[session_id] = {"at": when, "opts": keep, "todos": todos or [], "lang": lang, "model": model,
                        "made": time.time()}
    _save(data)
    _arm(session_id, data[session_id])


def cancel(session_id: str) -> None:
    """The user went on (wrote a message) or deleted the chat: no automatic continuation."""
    if t := _TASKS.pop(session_id, None):
        t.cancel()
    data = _load()
    if data.pop(session_id, None) is not None:
        _save(data)


def pending(session_id: str) -> dict | None:
    return _load().get(session_id)


def _arm(session_id: str, plan: dict) -> None:
    if t := _TASKS.pop(session_id, None):
        t.cancel()
    _TASKS[session_id] = asyncio.get_event_loop().create_task(_wait_and_go(session_id, plan))


async def _wait_and_go(session_id: str, plan: dict) -> None:
    try:
        await asyncio.sleep(max(1.0, plan["at"] + MARGIN - time.time()))
        from .. import db
        from .checks import ui_text
        from .orchestrator import RUNS, start_run
        while any(r.session["id"] == session_id for r in RUNS.values()):  # the user's own task first
            await asyncio.sleep(20)
        if pending(session_id) is None:  # cancelled meanwhile
            return
        rows = db.query("SELECT * FROM sessions WHERE id=?", (session_id,))
        cancel_file_only(session_id)
        if not rows:
            return
        text = ui_text(plan.get("lang") or "en", "ai_quota_resumed",
                       "[From the app, not the user] The plan limit of {model} has reset. Continue the task exactly "
                       "where it stopped: do not start over, do not redo finished steps; check the files and the "
                       "to-do list, then go on with the next open step.", model=plan.get("model") or "")
        opts = {**plan.get("opts", {}), "attachments": [], "images": None, "app_event": True,
                "carry_todos": plan.get("todos") or []}
        start_run(dict(rows[0]), text, opts)
    except asyncio.CancelledError:
        pass
    except Exception:  # noqa: BLE001 - a continuation never breaks the app
        log.exception("quota resume")
    finally:
        if _TASKS.get(session_id) is asyncio.current_task():
            _TASKS.pop(session_id, None)


def cancel_file_only(session_id: str) -> None:
    data = _load()
    if data.pop(session_id, None) is not None:
        _save(data)


def restore() -> None:
    """At app start: plans kept from before (the timer of a past time fires at once)."""
    for sid, plan in _load().items():
        if isinstance(plan, dict) and plan.get("at"):
            _arm(sid, plan)
