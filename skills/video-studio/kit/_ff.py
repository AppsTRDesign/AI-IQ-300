"""ffmpeg for the video tools: found, asked and run."""
from __future__ import annotations

import json
import shutil
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "_lib"))
import webkit as wk  # noqa: E402,F401


def exe(name: str = "ffmpeg") -> str:
    if e := shutil.which(name):
        return e
    raise SystemExit(f"{name} is missing: Settings > Modules installs it")


def info(f: str | Path) -> dict:
    if not Path(f).is_file():
        raise SystemExit(f"{f} is not there")
    r = subprocess.run([exe("ffprobe"), "-v", "error", "-show_format", "-show_streams", "-of", "json", str(f)], capture_output=True)
    d = json.loads(r.stdout or "{}")
    v = next((s for s in d.get("streams", []) if s["codec_type"] == "video" and not s.get("disposition", {}).get("attached_pic")), None)
    a = next((s for s in d.get("streams", []) if s["codec_type"] == "audio"), None)
    if not v and not a:
        raise SystemExit(f"{f}: no picture and no sound in it")
    turn = abs(int(next((x["rotation"] for x in (v or {}).get("side_data_list", []) if "rotation" in x), 0))) % 180 == 90
    w, h = (v["height"], v["width"]) if v and turn else (v["width"], v["height"]) if v else (0, 0)
    n, _, m = (v or {}).get("avg_frame_rate", "0/1").partition("/")
    return {"dur": float(d["format"].get("duration", 0)), "w": w, "h": h, "fps": float(n) / float(m or 1) if float(m or 1) else 0, "audio": bool(a), "codec": (v or a)["codec_name"], "size": int(d["format"].get("size", 0)), "pix": (v or {}).get("pix_fmt", "")}


def run(*args: str, want: str = "") -> str:
    """Runs ffmpeg; the last lines when it fails. want: gives back what it said (for measuring filters)."""
    r = subprocess.run([exe(), "-hide_banner", "-nostdin", "-y", *map(str, args)], capture_output=True)
    said = r.stderr.decode("utf-8", "replace")
    if r.returncode:
        raise SystemExit("ffmpeg: " + "\n".join(x for x in said.splitlines() if x.strip())[-700:])
    return said


ENC = ["-c:v", "libx264", "-crf", "18", "-preset", "medium", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart"]


def clock(t: float) -> str:
    return f"{int(t // 60)}:{t % 60:05.2f}"
