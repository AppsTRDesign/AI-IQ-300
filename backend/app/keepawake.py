"""Keep the computer from sleeping while automations need it (the rule of the 2026-12-08 night run: the system stays
awake, the display may turn off).

Reasons are counted: "timed" (a timed workflow is switched on, so its 10:00 run is not lost to sleep mode) and
"run:<id>" (a workflow run is going on). The setting automation.keep_awake picks which reasons count:
    "off"    never
    "runs"   only while a run is going on
    "timed"  while a run is going on and while any timed workflow is switched on (default)

Windows: SetThreadExecutionState(ES_CONTINUOUS | ES_SYSTEM_REQUIRED) held by one thread.
Linux:   systemd-inhibit --what=sleep:idle ... sleep infinity (a child process held while needed).
macOS:   caffeinate -i (a child process held while needed).
Nothing here keeps the display on, and nothing changes the system's power settings."""
from __future__ import annotations

import logging
import shutil
import subprocess
import sys
import threading

log = logging.getLogger("aiiq.keepawake")
MODES = ("off", "runs", "timed")
_lock = threading.Lock()
_reasons: set[str] = set()
_holder: dict = {}  # {"kind": "win"|"proc", "event": Event | "proc": Popen, "method": str}


def mode() -> str:
    from .config import load_settings
    m = str(((load_settings().get("automation") or {}).get("keep_awake")) or "timed")
    return m if m in MODES else "timed"


def _wanted() -> bool:
    if "remote" in _reasons:  # remote control has its own switch (Settings > Remote > keep awake)
        return True
    m = mode()
    if m == "off":
        return False
    return any(r.startswith("run:") or (r.startswith("timed") and m == "timed") for r in _reasons)


def set_reason(reason: str, on: bool) -> None:
    with _lock:
        (_reasons.add if on else _reasons.discard)(reason)
        _apply()


def refresh() -> None:
    """The setting changed: hold or release at once."""
    with _lock:
        _apply()


def _apply() -> None:
    want = _wanted()
    if want and not _holder:
        try:
            _start()
        except Exception as e:  # noqa: BLE001 - no way to hold the system awake here: say so in the status
            log.warning("keep awake: %s", e)
            _holder.clear()
            _holder.update(kind="none", method=f"unavailable: {e}"[:200])
    elif not want and _holder:
        _stop()


def _start() -> None:
    if sys.platform == "win32":
        ev = threading.Event()

        def hold():
            import ctypes
            ES_CONTINUOUS, ES_SYSTEM_REQUIRED = 0x80000000, 0x00000001
            ctypes.windll.kernel32.SetThreadExecutionState(ES_CONTINUOUS | ES_SYSTEM_REQUIRED)
            ev.wait()
            ctypes.windll.kernel32.SetThreadExecutionState(ES_CONTINUOUS)

        threading.Thread(target=hold, name="aiiq-keep-awake", daemon=True).start()
        _holder.update(kind="win", event=ev, method="SetThreadExecutionState")
        return
    if sys.platform == "darwin" and shutil.which("caffeinate"):
        cmd, method = ["caffeinate", "-i"], "caffeinate -i"
    elif shutil.which("systemd-inhibit"):
        cmd = ["systemd-inhibit", "--what=sleep:idle", "--who=AI IQ 300", "--why=Scheduled automations",
               "--mode=block", "sleep", "infinity"]
        method = "systemd-inhibit"
    else:
        raise RuntimeError("no caffeinate / systemd-inhibit on this system")
    proc = subprocess.Popen(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    _holder.update(kind="proc", proc=proc, method=method)


def _stop() -> None:
    h = dict(_holder)
    _holder.clear()
    if h.get("kind") == "win":
        h["event"].set()
    elif h.get("kind") == "proc":
        try:
            h["proc"].terminate()
        except OSError:
            pass


def release_all() -> None:
    with _lock:
        _reasons.clear()
        if _holder:
            _stop()


def status() -> dict:
    with _lock:
        return {"mode": mode(), "active": bool(_holder) and _holder.get("kind") != "none",
                "method": _holder.get("method", ""), "reasons": sorted(_reasons)}
