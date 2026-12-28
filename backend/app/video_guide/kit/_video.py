"""Shared by the video tools: where the programs are, and running one with its output live."""
from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

for stream in (sys.stdout, sys.stderr):
    try:
        stream.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass

ROOT = Path(__file__).resolve().parents[3]  # skills/video-production/kit/ -> the app
DATA = Path(os.environ.get("AIIQ_DATA") or ROOT / "data")
HOME = DATA / "video"
ENV = {**os.environ, "DO_NOT_TRACK": "1", "HYPERFRAMES_SKIP_SKILLS": "1", "CI": "1", "FORCE_COLOR": "0", "NO_COLOR": "1",
       # its frame store lost the frames of films with several videos (ENOENT at the first video, 2026-12-28): each film cuts its own
       "HYPERFRAMES_EXTRACT_CACHE_DIR": os.environ.get("HYPERFRAMES_EXTRACT_CACHE_DIR", "off")}


def home(pid: str) -> Path:
    h = HOME / pid
    if not (h / "pack.json").is_file():
        raise SystemExit(f"{pid} is not installed (Settings > Modules > Video making); expected in {h}")
    return h


def node_bin(pid: str, name: str) -> str:
    b = home(pid) / "node_modules" / ".bin" / (name + (".cmd" if os.name == "nt" else ""))
    if not b.is_file():
        raise SystemExit(f"{b} is missing: install {pid} again in Settings > Modules")
    return str(b)


def run(argv: list[str], cwd: Path | str) -> int:
    """Runs a program with its output printed as it comes (renders take minutes)."""
    print("$ " + " ".join(f'"{a}"' if " " in str(a) else str(a) for a in argv), flush=True)
    p = subprocess.Popen([str(a) for a in argv], cwd=str(cwd), env=ENV, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                         stderr=subprocess.STDOUT, text=True, encoding="utf-8", errors="replace")
    for line in p.stdout:
        print(line.rstrip(), flush=True)
    return p.wait()


def opt(argv: list[str], name: str, default: str = "") -> str:
    if name in argv and argv.index(name) + 1 < len(argv):
        i = argv.index(name)
        value = argv[i + 1]
        del argv[i:i + 2]
        return value
    return default
