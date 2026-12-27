"""A task that the app's end cut off (power cut, crash, restart) goes on by itself at the next start (2026-12-24, finding 462).

Off by default (setting agent.auto_resume). The new task is the one "continue" would start: it gets the record of the old one,
finished team parts are not run again and files already written stay. At most two tries. When a message or a post was being
sent and nobody knows whether it arrived, nothing goes on by itself: the chat says so and waits for the user."""
from __future__ import annotations

import asyncio
import logging
import time

log = logging.getLogger("aiiq.resume")
MAX_TRIES = 2
MAX_AGE = 24 * 3600  # an older task is no longer what the user is waiting for
START_AFTER, GAP = 12, 6  # seconds: the app is up first, and several tasks do not start in one moment
KEEP = ("model", "account_id", "permission_mode", "ui_lang", "factory_mode", "goal_mode", "team_mode", "team_members", "team_people", "team_as", "team_all", "effort")
_found: list[dict] = []


def keep(run, opts: dict) -> None:
    """The options a continuation needs stay with the run; its checkpoint writes them down (continuity._checkpoint)."""
    run.__dict__["opts_keep"] = {k: opts[k] for k in KEEP if opts.get(k)}
    run.__dict__["auto_tries"] = int(opts.get("auto_tries") or 0)


def found(state: dict) -> None:
    """A task that was running when the app ended (continuity.recover_interrupted)."""
    _found.append({k: state.get(k) for k in ("session_id", "request", "model", "opts", "auto_tries", "ts", "receipts")})


def verdict(state: dict) -> str:
    """"go", "unsure" (something was being sent), or "" (not by itself)."""
    if not state.get("request") or time.time() - float(state.get("ts") or 0) > MAX_AGE or int(state.get("auto_tries") or 0) >= MAX_TRIES:
        return ""
    return "unsure" if any(r.get("pending") for r in (state.get("receipts") or {}).values()) else "go"


async def go() -> None:
    from ..config import load_settings
    rows, _found[:] = list(_found), []
    if not (load_settings().get("agent") or {}).get("auto_resume"):
        return
    await asyncio.sleep(START_AFTER)
    for state in rows:
        try:
            _one(state)
        except Exception:  # noqa: BLE001 - one chat's continuation never holds up the others
            log.exception("auto resume of %s", state.get("session_id"))
        await asyncio.sleep(GAP)
    from .. import office_team
    office_team.next_up()  # what waits in the office's queue, once nothing of it runs


def _one(state: dict) -> None:
    from .. import db
    from .checks import ui_text
    from .continuity import resumable_checkpoint
    from .orchestrator import RUNS, start_run
    sid, what = state.get("session_id") or "", verdict(state)
    rows = db.query("SELECT * FROM sessions WHERE id=?", (sid,))
    # the user was faster, or wrote something else meanwhile
    if not what or not rows or any(r.session["id"] == sid for r in RUNS.values()) or not resumable_checkpoint(sid):
        return
    opts = dict(state.get("opts") or {})
    lang = opts.get("ui_lang") or "en"
    if what == "unsure":
        db.add_message(sid, "assistant", ui_text(lang, "ai_resume_unsure"),
                       {"steps": [], "status": "interrupted", "resumable": True})
        return
    opts.setdefault("model", state.get("model"))
    text = ui_text(lang, "ai_auto_resumed")
    start_run({**dict(rows[0]), "context_used": 0}, text, {**opts, "attachments": [], "images": None, "app_event": True, "resume": True,
                                                          "auto_tries": int(state.get("auto_tries") or 0) + 1})
