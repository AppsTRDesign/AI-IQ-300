"""AIQ_* variables: where the tools this app works with really are.

A computer often has a second Java, Gradle or Android SDK (Android Studio's, a school course's...), and ANDROID_HOME /
JAVA_HOME say only which one the user's other programs want. The app names its own tools with its own prefix, so the two
never mix: AIQ_ANDROID_HOME, AIQ_JAVA_HOME, AIQ_GRADLE_HOME, AIQ_FLUTTER_HOME, AIQ_ADB, AIQ_NODE, AIQ_PHP ...

  - every run command and coding agent gets them (mobile.add_to_run_env)
  - the user's own environment gets them too, so new terminals and other programs see them: Windows HKCU\\Environment;
    Linux ~/.config/environment.d + a line in the shell profiles; macOS launchctl + the shell profiles. Written after an
    install, an update or a removal and at the app's start, only when something changed. PATH is never touched.
  - system_info / mobile_info / software info list them for the models
  - an app with another data folder (a test copy, AIIQ_DATA) only READS them: it finds the installed tools and writes nothing

  python -m app.tool_homes [--remove]      (in backend/; the installer and the uninstaller call it)
"""
from __future__ import annotations

import json
import os
import shutil
import sys
import time
from pathlib import Path

from .config import DATA_DIR, ROOT

WIN = sys.platform == "win32"
OWNER = DATA_DIR.resolve() == (ROOT / "data").resolve()  # the installed app; not a copy with a data folder of its own
NAMES = ("AIQ_HOME", "AIQ_DATA", "AIQ_PYTHON", "AIQ_ANDROID_HOME", "AIQ_ADB", "AIQ_EMULATOR", "AIQ_CMDLINE_TOOLS", "AIQ_SDKMANAGER", "AIQ_AVDMANAGER", "AIQ_AVD_HOME",
         "AIQ_JAVA_HOME", "AIQ_GRADLE_HOME", "AIQ_FLUTTER_HOME", "AIQ_MAESTRO_HOME", "AIQ_KOTLIN_HOME", "AIQ_NODE", "AIQ_NPM", "AIQ_PHP",
         "AIQ_COMPOSER", "AIQ_GIT", "AIQ_FFMPEG", "AIQ_FFPROBE")
_MARK = "# AI IQ 300 tools (AIQ_*)"
_CACHE: dict = {"at": 0.0, "homes": {}}


def hint(name: str) -> Path | None:
    """What another AI IQ 300 on this computer wrote (a test copy finds the installed tools). The app itself never asks: it is
    the one that writes them, and an old value must not outlive a newer tool."""
    if OWNER or not (v := os.environ.get(name) or _stored().get(name)):
        return None
    return Path(v) if Path(v).exists() else None


_WROTE = DATA_DIR / "aiq_paths.json"  # what the app itself wrote last: another value in the registry was set by the user


def chosen(name: str) -> Path | None:
    """The folder the user pointed AIQ_* at by hand: it goes before everything the app finds by itself."""
    if not OWNER or not (v := _stored().get(name)) or not Path(v).exists():
        return None
    try:
        wrote = json.loads(_WROTE.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None  # nothing noted yet: the value may be the app's own
    return Path(v) if v != wrote.get(name) else None


def homes(fresh: bool = False) -> dict[str, str]:
    """{AIQ_*: path} of what is there now (kept for half a minute: every run command asks)."""
    if not fresh and _CACHE["homes"] and time.monotonic() - _CACHE["at"] < 30:
        return dict(_CACHE["homes"])
    from . import find_tools, policy, toolchain
    from .tools import mobile
    path = policy.minimal_env().get("PATH", "")
    if ff := os.environ.get("PATH"):  # the app's own ffmpeg / composer folder is only on this process's PATH
        path = os.pathsep.join([path, ff])
    sdk, jdk, gradle, flutter = mobile.sdk_root(), mobile.java_home(), mobile.gradle_bin(), mobile.flutter_bin()
    kotlin = toolchain.kotlin_home()
    cmdline = find_tools.cmdline(sdk)
    tools = cmdline / "bin"
    bat, exe = (".bat", ".exe") if WIN else ("", "")
    found = {
        "AIQ_HOME": ROOT, "AIQ_DATA": DATA_DIR, "AIQ_PYTHON": sys.executable,
        "AIQ_ANDROID_HOME": sdk, "AIQ_ADB": sdk / "platform-tools" / f"adb{exe}", "AIQ_EMULATOR": sdk / "emulator" / f"emulator{exe}",
        "AIQ_CMDLINE_TOOLS": cmdline, "AIQ_SDKMANAGER": tools / f"sdkmanager{bat}", "AIQ_AVDMANAGER": tools / f"avdmanager{bat}",
        "AIQ_AVD_HOME": chosen("AIQ_AVD_HOME") or find_tools.avd_home(),
        "AIQ_JAVA_HOME": jdk, "AIQ_GRADLE_HOME": Path(gradle).resolve().parents[1] if gradle else None,
        "AIQ_FLUTTER_HOME": Path(flutter).resolve().parents[1] if flutter else None,
        "AIQ_MAESTRO_HOME": mobile.maestro_home(), "AIQ_KOTLIN_HOME": kotlin,
        "AIQ_NODE": shutil.which("node", path=path), "AIQ_NPM": shutil.which("npm", path=path), "AIQ_PHP": shutil.which("php", path=path),
        "AIQ_COMPOSER": shutil.which("composer", path=path), "AIQ_GIT": shutil.which("git", path=path),
        "AIQ_FFMPEG": shutil.which("ffmpeg", path=path), "AIQ_FFPROBE": shutil.which("ffprobe", path=path),
    }
    out = {k: str(found[k]) for k in NAMES if found[k] and Path(found[k]).exists()}
    _CACHE.update(at=time.monotonic(), homes=out)
    return dict(out)


# ---- the user's own environment ------------------------------------------------------------------------------------
def _conf() -> Path:
    return Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config") / "aiiq" / "tools.sh"


def _stored() -> dict[str, str]:
    """The AIQ_* values other programs get now."""
    if WIN:
        import winreg
        out = {}
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment") as k:
                for name in NAMES:
                    try:
                        out[name] = str(winreg.QueryValueEx(k, name)[0])
                    except OSError:
                        pass
        except OSError:
            pass
        return out
    import shlex
    try:
        rows = (shlex.split(x.removeprefix("export ")) for x in _conf().read_text(encoding="utf-8").splitlines() if x.startswith("export AIQ_"))
        return dict(r[0].split("=", 1) for r in rows if r)
    except (OSError, ValueError):
        return {}


def _write_windows(want: dict[str, str]) -> None:
    import ctypes
    import winreg
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment", 0, winreg.KEY_SET_VALUE) as k:
        for name in NAMES:
            if name in want:
                winreg.SetValueEx(k, name, 0, winreg.REG_SZ, want[name])
            else:
                try:
                    winreg.DeleteValue(k, name)
                except OSError:
                    pass
    ctypes.windll.user32.SendMessageTimeoutW(0xFFFF, 0x1A, 0, "Environment", 2, 2000, None)  # new terminals see it at once


def _write_unix(want: dict[str, str]) -> None:
    """One small file with the values, read by the shells through one marked line; desktop programs get them from systemd /
    launchd."""
    import shlex
    import subprocess
    home, conf, mac = Path.home(), _conf(), sys.platform == "darwin"
    line = f'[ -f {shlex.quote(str(conf))} ] && . {shlex.quote(str(conf))}  {_MARK}'
    if want:
        conf.parent.mkdir(parents=True, exist_ok=True)
        conf.write_text("# Written by AI IQ 300: its own tools. Changed with every install, update and removal.\n"
                        + "".join(f"export {k}={shlex.quote(v)}\n" for k, v in want.items()), encoding="utf-8")
    else:
        conf.unlink(missing_ok=True)
    main = home / (".zprofile" if mac else ".profile")  # made when missing; the others only when the user has them
    for f in {main, home / ".bashrc", home / ".zshrc", home / ".bash_profile", home / ".profile"}:
        if not f.is_file() and not (f == main and want):
            continue
        old = f.read_text(encoding="utf-8", errors="surrogateescape") if f.is_file() else ""
        rows = [x for x in old.splitlines() if _MARK not in x]
        new = "\n".join([*rows, *([line] if want else [])]) + "\n"
        if new != old:
            f.write_text(new, encoding="utf-8", errors="surrogateescape")
    if mac:
        for k in NAMES:
            subprocess.run(["launchctl", "setenv", k, want[k]] if k in want else ["launchctl", "unsetenv", k], capture_output=True, timeout=10)
    else:
        d = conf.parent.parent / "environment.d" / "60-aiq-tools.conf"
        if want:
            d.parent.mkdir(parents=True, exist_ok=True)
            d.write_text("".join(f'{k}="{v}"\n' for k, v in want.items()), encoding="utf-8")
        else:
            d.unlink(missing_ok=True)


def publish(remove: bool = False) -> dict[str, str]:
    """The user's environment gets the values as they are now. A copy with another data folder never writes."""
    want = {} if remove else homes(fresh=True)
    if OWNER:
        picked = {k for k in want if chosen(k)}  # stays the user's choice next time too
        if _stored() != want:
            (_write_windows if WIN else _write_unix)(want)
        if not remove:
            from .tools import mobile
            _WROTE.write_text(json.dumps({k: v for k, v in want.items() if k not in picked}, indent=1), encoding="utf-8")
            mobile.renew_paths(want)
    return want


if __name__ == "__main__":
    print("\n".join(f"{k}={v}" for k, v in publish("--remove" in sys.argv).items()))
