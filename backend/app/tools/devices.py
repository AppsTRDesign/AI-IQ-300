"""The Android device a chat works with: is it up right now, and did the app on it crash?

`launch` answered "ok" when the start event was sent; an app that fell over in onCreate was reported as running and the
model looked for the fault in a black screenshot. An emulator the user had closed was "Matches: []". Both are read from
the device itself, after each call that touches it (2026-12-24)."""
from __future__ import annotations

import asyncio
import re
import time

from .registry import ToolResult

_USED: dict[str, tuple[str, str]] = {}  # chat -> (serial, avd)
_SYSTEM = re.compile(r"^(?:com\.android\.|com\.google\.android\.|android\b|system)")
TOUCH = {"install", "launch", "flow", "adb", "screenshot", "calculator_check"}


def _chat(owner: str) -> str:
    return (owner or "").split(":")[0]


def up(serial: str) -> bool | None:
    """An emulator listens on the port in its name; None for a real phone (only adb knows)."""
    from .shell_tools import _port_busy
    m = re.fullmatch(r"emulator-(\d{4})", serial or "")
    return _port_busy(int(m[1])) if m else None


def line(owner: str) -> str:
    """For the working memory ('' when the chat used no device)."""
    if not (got := _USED.get(_chat(owner))) or (on := up(got[0])) is None:
        return ""
    return f"Android emulator {got[0]} ({got[1] or 'avd'}), now: " + (
        "running" if on else "CLOSED (mobile_env action=start boots it; nothing on it can be checked until then)")


async def _device_time(serial: str) -> str:
    from . import mobile
    try:
        code, out = await mobile.adb("-s", serial, "shell", "date", "'+%m-%d %H:%M:%S.000'", timeout=5)
    except Exception:  # noqa: BLE001
        return ""
    return out.strip() if not code and re.fullmatch(r"\d\d-\d\d [\d:.]+", out.strip()) else ""


async def crash(ctx, serial: str, since: str, package: str = "") -> str:
    """The app crashes the device recorded since then: the exception, its causes and the project's own lines."""
    from . import mobile
    from .shell_tools import error_context
    code, out = await mobile.adb("-s", serial, "logcat", "-b", "crash", "-d", "-v", "raw", "-T", since, timeout=8)
    if code or not out:
        return ""
    parts = re.split(r"(?m)^(?=FATAL EXCEPTION)", out)
    for part in reversed(parts):
        m = re.search(r"(?m)^Process: ([\w.]+)", part)
        if not m or (m[1] != package if package else _SYSTEM.match(m[1])):
            continue
        own = ".".join(m[1].split(".")[:2])
        rows = [x.rstrip() for x in part.split("\n") if x.strip()]
        keep, frames = [], 0
        for x in rows[1:]:
            if re.match(r"\s*at ", x):
                if own in x and frames < 6:
                    keep.append(x)
                    frames += 1
            elif not x.startswith("Process:") and not re.match(r"\s*\.\.\. \d+ more", x):
                keep.append(x[:400])
        text = "\n".join(keep[:16])
        return f"{m[1]} CRASHED on {serial}:\n{text}{error_context(ctx, text)}"
    return ""


async def around(ctx, name: str, args: dict, body: str, fn) -> ToolResult:
    """The call itself, then what the device says about it."""
    action = str(args.get("action") or body or "").strip().lower() if name == "mobile_env" else ""
    if name == "run":
        m = re.search(r"\badb(?:\.exe)?[\"']?\s+(?:-s\s+(\S+)\s+)?(?:shell|install|uninstall)\b", body or str(args.get("command") or ""))
        if not m:
            return await fn(ctx, args, body)
        serial = m[1] or (_USED.get(_chat(ctx.owner)) or getattr(ctx, "mobile_target", None) or ("", ""))[0]
        if not serial:
            from . import mobile
            try:
                serial = await mobile.select_device()
            except Exception:  # noqa: BLE001 - none or several: the command says it itself
                serial = ""
    elif action in TOUCH:
        serial = args.get("serial") or getattr(ctx, "mobile_target", ("", ""))[0] or (_USED.get(_chat(ctx.owner)) or ("", ""))[0]
    else:
        serial = ""
    since = await _device_time(serial) if serial and up(serial) is not False else ""
    res = await fn(ctx, args, body)
    target = getattr(ctx, "mobile_target", None) or ("", "")
    if name == "mobile_env" and target[0]:
        _USED[_chat(ctx.owner)] = tuple(target)
        serial = serial or target[0]
    if name == "run" and serial:
        _USED.setdefault(_chat(ctx.owner), (serial, ""))
    if not serial or not since and action != "launch":
        return res
    try:
        package = str(args.get("package") or "")
        said, t0 = "", time.monotonic()
        while time.monotonic() - t0 < (5 if action == "launch" and res.ok else 0.6):  # an app falls over in its first seconds
            await asyncio.sleep(0.5)
            if said := await crash(ctx, serial, since or "01-01 00:00:00.000", package):
                break
        if said:
            return ToolResult(False, f"{res.output}\n{said}", {**(res.data or {}), "crashed": True})
        if action == "launch" and res.ok:
            from . import mobile
            code, pid = await mobile.adb("-s", serial, "shell", "pidof", package, timeout=5)
            return ToolResult(not code and bool(pid.strip()), f"{package} is running on {serial} (pid {pid.strip()}), no crash in its "
                              "first 5 s" if pid.strip() else f"{package} was started on {serial} but is not running now "
                              "(it closed itself; no crash was recorded)", res.data)
    except Exception:  # noqa: BLE001 - the look at the device never spoils the call's own result
        pass
    return res
