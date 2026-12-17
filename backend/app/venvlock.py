"""The app's own Python packages stay as the app installed them (2026-12-17).

Agents' commands use the app's Python on purpose (python-docx, openpyxl, Pillow... are ready there), and every
`pip install` goes into it (shell_tools.venv_pip). A live App Factory run then put Flask into the app's .venv, and a
project's requirements.txt with an older pin (starlette, pydantic, httpx) would have replaced the app's own versions
and broken the app itself on its next start.

lock() writes the versions installed now into a constraints file and points the venv's own pip.ini (pip.conf
elsewhere) at it: pip run with this venv may add packages but never change one that is there. pip of any other
environment (a project's own venv) does not read this file. The app's installer sets PIP_CONSTRAINT to an empty file
(os.devnull) for its own updates (installer.py), which replaces this one (an empty PIP_CONSTRAINT does not). A pip.ini
the user wrote is never replaced."""
from __future__ import annotations

import sys
from pathlib import Path

MARK = "# AI IQ 300 version lock"
SKIP = {"pip", "setuptools", "wheel"}  # pip upgrading itself is harmless and common


def _ini() -> Path:
    return Path(sys.prefix) / ("pip.ini" if sys.platform == "win32" else "pip.conf")


def lock() -> str:
    """'' when not in a venv or the user's own pip.ini is there; else the constraints file's path."""
    if sys.prefix == sys.base_prefix:
        return ""
    ini = _ini()
    try:
        if ini.exists() and not ini.read_text(encoding="utf-8", errors="replace").startswith(MARK):
            return ""
        from importlib import metadata
        pins = {}
        for d in metadata.distributions():
            name = (d.metadata.get("Name") or "").strip()
            if name and d.version and name.lower() not in SKIP:
                pins[name.lower()] = f"{name}=={d.version}"
        if len(pins) < 5:  # an odd listing: never lock a venv on a half-read state
            return ""
        cons = Path(sys.prefix) / "aiiq-app-packages.txt"
        text = MARK + " (rewritten at every start; the installer ignores it)\n" + "\n".join(sorted(pins.values())) + "\n"
        if not cons.exists() or cons.read_text(encoding="utf-8", errors="replace") != text:
            cons.write_text(text, encoding="utf-8")
        # pip splits config values at spaces ("D:\Claude\AI IQ 300", "C:\Users\Onur GamePC"): a file:// address
        # with %20 is one word
        body = (f"{MARK}: the packages the app installed stay as they are; new ones can still be added.\n"
                f"[install]\nconstraint = {cons.resolve().as_uri()}\n")
        if not ini.exists() or ini.read_text(encoding="utf-8", errors="replace") != body:
            ini.write_text(body, encoding="utf-8")
        return str(cons)
    except OSError:
        return ""
