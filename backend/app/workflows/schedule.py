"""Timed triggers: daily at a time (on chosen weekdays), monthly on a day, once at a date, every N minutes, or a 5-field
cron expression.

The loop checks every 20 seconds while the app runs. Each enabled workflow keeps next_at (when it is due); a run
that was missed while the app was closed runs once at start when the workflow asks for it (catch_up), otherwise the
next time is counted from now. While a timed workflow is enabled the computer is kept from going to sleep (Windows,
Linux, macOS; setting automation.keep_awake, see keepawake.py), so a 09:00 run is not lost to sleep mode."""
from __future__ import annotations

import asyncio
import calendar
import datetime as dt
import logging

from . import store
from .nodes import trigger_of

log = logging.getLogger("aiiq.workflows")
TICK = 20
_FIELDS = ((0, 59), (0, 23), (1, 31), (1, 12), (0, 6))  # minute hour day-of-month month day-of-week (0 = Sunday)
_NAMES = {"sun": 0, "mon": 1, "tue": 2, "wed": 3, "thu": 4, "fri": 5, "sat": 6,
          "jan": 1, "feb": 2, "mar": 3, "apr": 4, "may": 5, "jun": 6, "jul": 7, "aug": 8, "sep": 9, "oct": 10,
          "nov": 11, "dec": 12}


def _say(key: str, fallback: str, **values) -> str:
    from .nodes import Say, ui_lang
    return Say(ui_lang())(key, fallback, **values)


class CronError(ValueError):
    """Told in the app's language, or in the page's own (nodes.check)."""

    def __init__(self, key: str, fallback: str, **values):
        super().__init__(fallback)
        self.said = (key, fallback, values)

    def __str__(self) -> str:
        key, fallback, values = self.said
        return _say(key, fallback, **values)


def parse_cron(expr: str) -> list[set[int]]:
    """'*/15 9-17 * * mon-fri' -> one set of allowed values per field. Raises ValueError with a readable reason."""
    parts = expr.lower().split()
    if len(parts) != 5:
        raise CronError("cron_fields", "A cron expression has 5 fields: minute hour day month weekday (e.g. {ex}).", ex="0 9 * * 1-5")
    out = []
    for part, (lo, hi) in zip(parts, _FIELDS):
        vals: set[int] = set()
        for item in part.split(","):
            step = 1
            if "/" in item:
                item, s = item.split("/", 1)
                if not s.isdigit() or int(s) < 1:
                    raise CronError("cron_part", "'{part}' cannot be read", part=part)
                step = int(s)
            if item in ("*", ""):
                a, b = lo, hi
            elif "-" in item:
                x, y = item.split("-", 1)
                a, b = _val(x, lo, hi), _val(y, lo, hi)
                if hi == 6 and b == 0 and a:  # "5-7", "mon-sun": Sunday closes the week here
                    b = 6
                    vals.add(0)
            else:
                a = _val(item, lo, hi)
                b = hi if step > 1 else a
            if a > b:
                raise CronError("cron_part", "'{part}' cannot be read", part=part)
            vals.update(range(a, b + 1, step))
        if hi == 6 and 7 in vals:
            vals.add(0)
        out.append(vals)
    return out


def _val(x: str, lo: int, hi: int) -> int:
    v = _NAMES.get(x, None)
    if v is None:
        if not x.isdigit():
            raise CronError("cron_part", "'{part}' cannot be read", part=x)
        v = int(x)
    if hi == 6 and v == 7:
        v = 0
    if not lo <= v <= hi:
        raise CronError("cron_range", "{v} is outside {lo}-{hi}", v=v, lo=lo, hi=hi)
    return v


def _cron_next(fields: list[set[int]], after: dt.datetime) -> dt.datetime:
    t = after.replace(second=0, microsecond=0) + dt.timedelta(minutes=1)
    minute, hour, dom, month, dow = fields
    for _ in range(366 * 24 * 60):  # one year of minutes at most
        if t.month not in month:
            t = (t.replace(day=1, hour=0, minute=0) + dt.timedelta(days=32)).replace(day=1)
            continue
        # cron rule: when both day fields are restricted, either one matching is enough
        dom_all, dow_all = len(dom) == 31, len(dow) == 7
        wd = (t.weekday() + 1) % 7
        day_ok = (t.day in dom or wd in dow) if not (dom_all or dow_all) else (t.day in dom and wd in dow)
        if not day_ok:
            t = t.replace(hour=0, minute=0) + dt.timedelta(days=1)
            continue
        if t.hour not in hour:
            t = t.replace(minute=0) + dt.timedelta(hours=1)
            continue
        if t.minute not in minute:
            t += dt.timedelta(minutes=1)
            continue
        return t
    raise CronError("cron_never", "this time never comes")


def next_due(params: dict, after: float) -> float | None:
    """Epoch seconds of the next run after `after` (local time), or None for a manual trigger."""
    kind = params.get("kind") or "manual"
    now = dt.datetime.fromtimestamp(after)
    if kind == "interval":
        minutes = max(1.0, min(10080.0, float(params.get("minutes") or 60)))
        return after + minutes * 60
    if kind == "daily":
        hh, mm = (int(x) for x in str(params.get("time") or "09:00").split(":")[:2])
        days = {int(d) % 7 for d in (params.get("days") or [0, 1, 2, 3, 4, 5, 6])}  # 0 = Sunday
        t = now.replace(hour=hh, minute=mm, second=0, microsecond=0)
        if t <= now:
            t += dt.timedelta(days=1)
        for _ in range(8):
            if (t.weekday() + 1) % 7 in days:
                return t.timestamp()
            t += dt.timedelta(days=1)
        return None
    if kind == "monthly":
        hh, mm = (int(x) for x in str(params.get("time") or "09:00").split(":")[:2])
        for i in range(2):
            y, m = divmod(now.year * 12 + now.month - 1 + i, 12)
            day = min(int(float(params.get("day") or 1)), calendar.monthrange(y, m + 1)[1])  # the 31st in a shorter month: its last day
            if (t := dt.datetime(y, m + 1, day, hh, mm)) > now:
                return t.timestamp()
        return None
    if kind == "once":
        t = dt.datetime.fromisoformat(str(params.get("at") or ""))
        return t.timestamp() if t > now else None
    if kind == "cron":
        return _cron_next(parse_cron(str(params.get("cron") or "")), now).timestamp()
    return None


def upcoming(params: dict, n: int = 3) -> list[float]:
    """The next runs a trigger gives, for the screen; [] when it has none or cannot be read."""
    out, t = [], dt.datetime.now().timestamp()
    try:
        while len(out) < n and (t := next_due(params, t)):
            out.append(t)
    except (ValueError, TypeError):
        return out
    return out


def timed(wf: dict) -> bool:
    t = trigger_of(wf)
    return bool(wf.get("enabled") and t and (t.get("params") or {}).get("kind") in ("daily", "monthly", "once", "interval", "cron"))


# ---------- keep the computer awake while timed workflows are on (keepawake.py: every OS, setting) ----------
def _keep_awake(on: bool) -> None:
    from .. import keepawake
    keepawake.set_reason("timed", on)


def _changed() -> None:
    from ..events import bus
    bus.publish("lists", "changed", {"what": "workflows"})


def plan(wf: dict, now: float, first: bool = False) -> tuple[bool, float | None]:
    """(run now?, next_at) for one workflow. first: the app just started (a missed run may be caught up)."""
    params = (trigger_of(wf) or {}).get("params") or {}
    due = wf.get("next_at")
    if not due:
        return False, next_due(params, now)
    if due <= now:
        missed = now - due > TICK * 3  # the app was closed (or asleep) when it was due
        run = not (first and missed) or bool(wf.get("catch_up"))
        return run, next_due(params, now)
    return False, due


async def watch() -> None:
    """Background loop (started in the app's lifespan)."""
    from . import engine
    from .nodes import Say, shown, ui_lang
    first = True
    try:
        await asyncio.to_thread(store.close_cut_runs, Say(ui_lang())("app_closed", "The app was closed before this run finished."),
                                {r["id"] for r in engine.running()})
    except Exception:  # noqa: BLE001
        log.exception("cut workflow runs")
    while True:
        try:
            now = dt.datetime.now().timestamp()
            any_timed = False
            for wf in store.all_workflows():
                if not timed(wf):
                    if wf.get("next_at"):
                        store.patch_state(wf["id"], next_at=None)
                    continue
                any_timed = True
                try:
                    run, nxt = plan(wf, now, first)
                except (ValueError, TypeError) as e:
                    log.warning("workflow %s schedule: %s", wf["id"], e)
                    continue
                due = wf.get("next_at")
                over = nxt is None and (trigger_of(wf).get("params") or {}).get("kind") == "once"
                if nxt != due or over:  # a one-time workflow switches itself off when its time has passed
                    store.patch_state(wf["id"], next_at=nxt, **({"enabled": False} if over else {}))
                if over:
                    _changed()
                rare = bool(due) and (nxt or due + 86400) - due >= 6 * 3600  # not for every 15 minutes
                if run and not engine.running_for(wf["id"]):
                    try:
                        engine.start(wf, {"kind": "schedule"})
                    except ValueError as e:  # said in the history and by a notification; the others still get their turn
                        engine.not_started(wf, {"kind": "schedule"}, str(e))
                elif run and rare:  # its last run still goes on: left out, and the history says so
                    engine.not_started(wf, {"kind": "schedule"}, shown("err_wf_running", "This workflow is already running", ui_lang()), "missed")
                elif due and due <= now and not run and rare:
                    engine.not_started(wf, {"kind": "schedule"}, Say(ui_lang())(
                        "missed", "Not run: the app was closed at {when}.", when=dt.datetime.fromtimestamp(due).strftime("%Y-%m-%d %H:%M")), "missed")
            _keep_awake(any_timed)
            first = False
        except asyncio.CancelledError:
            _keep_awake(False)
            raise
        except Exception:  # noqa: BLE001  one broken workflow never stops the loop
            log.exception("workflow scheduler")
        await asyncio.sleep(TICK)
