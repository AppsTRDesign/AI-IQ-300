"""Running without a window (2026-12-19): MCP and remote control work as long as the computer is on.

One switch, app.background. While the terminal window is open the app runs there and the switch changes nothing. On: a
small process (launcher.py --keep --after PID) waits, and when that window is closed the app goes on without one; it also
starts with the user's sign-in (Windows: HKCU Run, Linux: ~/.config/autostart, macOS: a LaunchAgent). run.bat / run.sh
bring it back into a window. Off: closing the window ends it, and a windowless app ends at once.
launcher.py --keep is the process that stays: it starts the app and starts it again when it ends by itself. The app's
own quit button, the next installer and a newer version end it for good (exit code 0)."""
from __future__ import annotations

import os
import subprocess
import sys
import threading
import time
from pathlib import Path

from .config import DATA_DIR, load_settings, save_settings

ROOT = Path(__file__).resolve().parents[2]
NAME = "AI IQ 300"
RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"
LOOP = None  # the server's event loop, set at start
LOG = DATA_DIR / "logs" / "app.log"


def enabled() -> bool:
    return bool((load_settings().get("app") or {}).get("background"))


def hidden() -> bool:
    """This app runs without a window of its own (launcher.py --keep started it)."""
    return os.environ.get("AIIQ_BACKGROUND") == "1"


def port() -> int:
    import json
    try:
        return int(json.loads((DATA_DIR / "app_control.json").read_text(encoding="utf-8")).get("port") or 8300)
    except (OSError, ValueError, TypeError):
        return 8300


def keep_argv(p: int | None = None) -> list[str]:
    exe = Path(sys.executable)
    if sys.platform == "win32" and (w := exe.with_name("pythonw.exe")).is_file():
        exe = w  # no console window; the app under it gets a hidden one
    return [str(exe), str(ROOT / "launcher.py"), "--keep", "--port", str(p or port())]


def _autostart_file() -> Path:
    if sys.platform == "darwin":
        return Path.home() / "Library" / "LaunchAgents" / "com.aiiq300.app.plist"
    return Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config") / "autostart" / "ai-iq-300.desktop"


def _autostart(on: bool) -> None:
    argv = keep_argv()
    if sys.platform == "win32":
        import winreg
        with winreg.CreateKey(winreg.HKEY_CURRENT_USER, RUN_KEY) as k:
            if on:
                winreg.SetValueEx(k, NAME, 0, winreg.REG_SZ, subprocess.list2cmdline(argv))
            else:
                try:
                    winreg.DeleteValue(k, NAME)
                except FileNotFoundError:
                    pass
        return
    f = _autostart_file()
    if not on:
        f.unlink(missing_ok=True)
        return
    f.parent.mkdir(parents=True, exist_ok=True)
    if sys.platform == "darwin":
        import plistlib
        f.write_bytes(plistlib.dumps({"Label": "com.aiiq300.app", "ProgramArguments": argv, "RunAtLoad": True,
                                      "WorkingDirectory": str(ROOT)}))
    else:
        import shlex
        f.write_text(f"[Desktop Entry]\nType=Application\nName={NAME}\nExec={shlex.join(argv)}\nPath={ROOT}\n"
                     f"Icon={ROOT / 'packaging' / 'assets' / 'icon.png'}\nTerminal=false\n", encoding="utf-8")


def autostart_on() -> bool:
    if sys.platform != "win32":
        return _autostart_file().is_file()
    import winreg
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY) as k:
            return bool(winreg.QueryValueEx(k, NAME)[0])
    except OSError:
        return False


def status() -> dict:
    from .agents import orchestrator
    return {"enabled": enabled(), "hidden": hidden(), "autostart": autostart_on(), "log": str(LOG), "pid": os.getpid(),
            "running": len(orchestrator.RUNS)}


def _tell(type_: str, payload: dict) -> None:
    from .events import bus
    if LOOP and LOOP.is_running():
        LOOP.call_soon_threadsafe(bus.publish, "system", type_, payload)


def end() -> None:
    """Ends this app for good in a moment (the answer still goes out): nothing starts it again. Work that does not stop by
    itself gets 10 seconds: an app that held on for longer was killed by the next start, and its keeper took that for a
    crash (2026-12-20)."""
    import signal

    f = DATA_DIR / "app_control.json"
    try:
        import json
        ctl = json.loads(f.read_text(encoding="utf-8"))
        if ctl.get("pid") == os.getpid():
            f.write_text(json.dumps({**ctl, "ended": True}), encoding="utf-8")
    except (OSError, ValueError):
        pass

    def go() -> None:
        time.sleep(0.4)
        if not enabled():
            _tell("ended", {})  # the open pages say so
            time.sleep(0.3)
        signal.raise_signal(signal.SIGINT)
        time.sleep(10)
        os._exit(0)
    threading.Thread(target=go, name="aiiq-end", daemon=True).start()


def set_enabled(on: bool) -> None:
    _autostart(on)  # first: what the system refuses is an error, not a switch that only looks on
    save_settings({"app": {"background": on}})
    _tell("background", {"on": on})
    if on and not hidden():
        follow()
    elif not on and hidden():
        end()


def refresh() -> None:
    """The folder was moved, or Python with it: the entry follows."""
    if enabled():
        try:
            _autostart(True)
        except OSError:
            pass


def follow() -> None:
    """The process that takes over when this one's window is closed. One at a time: a second one finds the lock taken."""
    kw = {"creationflags": 0x00000008 | 0x00000200} if sys.platform == "win32" else {"start_new_session": True}
    env = {k: v for k, v in os.environ.items() if k not in ("AIIQ_CONTROL_TOKEN", "AIIQ_BACKGROUND", "AIIQ_KEEP")}
    subprocess.Popen([*keep_argv(), "--after", str(os.getpid())], cwd=str(ROOT), env=env, stdin=subprocess.DEVNULL,
                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, **kw)
