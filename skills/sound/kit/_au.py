"""What the sound tools share: the app's own sound and voice modules, ffmpeg, times."""
from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
for p in ("skills/video-studio/kit", "backend/app/tools", "backend/app/voice"):
    if str(ROOT / p) not in sys.path:
        sys.path.append(str(ROOT / p))
from _ff import ENC, clock, exe, info, run, wk  # noqa: E402,F401
import sfx  # noqa: E402
import voicefx  # noqa: E402,F401

SR = 48000
LOUD = {"video": -14, "podcast": -16, "speech": -18, "broadcast": -23, "none": 0}


def loudness(f: str | Path) -> tuple[float, float]:
    """Loudness (LUFS) and the highest peak (dB) of a file."""
    said = run("-i", f, "-af", "ebur128=peak=true", "-vn", "-f", "null", "-", want="x")
    end = said.rsplit("Summary:", 1)[-1]
    i, p = re.search(r"I:\s+(-?[\d.]+|-inf) LUFS", end), re.search(r"Peak:\s+(-?[\d.]+|-inf) dBFS", end)
    return float(i[1]) if i else -99.0, float(p[1]) if p else -99.0


def codec(f: Path) -> list[str]:
    e = f.suffix.lower()
    if e == ".wav":
        return ["-c:a", "pcm_s16le"]
    if e == ".mp3":
        return ["-c:a", "libmp3lame", "-q:a", "2"]
    if e in (".m4a", ".aac", ".mp4", ".mov", ".m4v"):
        return ["-c:a", "aac", "-b:a", "192k"]
    if e in (".ogg", ".opus", ".webm", ".mkv"):
        return ["-c:a", "libopus", "-b:a", "128k"]
    if e == ".flac":
        return ["-c:a", "flac"]
    raise SystemExit(f"{f.name}: write .wav, .mp3, .m4a, .ogg, .flac, .mp4, .mov or .webm")


def even(src: Path, out: Path, lufs: float, video: str = "") -> tuple[float, float]:
    """The file at a loudness, peaks held under -1 dB; the picture of `video` kept as it is."""
    now, _ = loudness(src)
    gain = lufs - now if lufs and now > -70 else 0
    out.parent.mkdir(parents=True, exist_ok=True)
    pic = ["-i", video, "-map", "1:v:0", "-map", "0:a:0", "-c:v", "copy"] if video else ["-vn"]
    run("-i", src, *pic, "-af", f"volume={gain:.2f}dB,alimiter=limit=.84:level=0:latency=1", "-ar", SR, *codec(out), out)
    return loudness(out)


def cues(text: str) -> list[dict]:
    """"whoosh@1.2*0.6 | rain@0-20*0.2 | sounds/x.mp3@4" -> [{"what", "at", "to", "v"}]"""
    rows = []
    for part in filter(None, (x.strip() for x in re.split(r"[|\n]", text))):
        m = re.fullmatch(r"(.+?)@([\d.:]+)(?:-([\d.:]+))?(?:\*([\d.]+))?", part)
        if not m:
            raise SystemExit(f"{part!r}: write sound@seconds, sound@from-to or sound@seconds*volume")
        what = m[1].strip()
        if what not in sfx.SOUNDS and not Path(what).is_file():
            import difflib
            near = difflib.get_close_matches(what, sfx.SOUNDS, 3, .5)
            raise SystemExit(f"{what!r} is neither a built-in sound nor a file" + (f"; near: {', '.join(near)}" if near else "; see: effects list"))
        rows.append({"what": what, "at": secs(m[2]), "to": secs(m[3]) if m[3] else None, "v": float(m[4] or .7)})
    return rows


def secs(t: str) -> float:
    v = 0.0
    for x in str(t).split(":"):
        v = v * 60 + float(x)
    return v


def track(rows: list[dict], total: float):
    """The effects laid out on one line, as samples."""
    import numpy as np
    out = np.zeros(int(total * SR) + 1, dtype=np.float32)
    for i, c in enumerate(rows):
        long = (c["to"] - c["at"]) if c["to"] else 0
        if long < 0:
            raise SystemExit(f"{c['what']}: it ends before it begins")
        if c["what"] in sfx.SOUNDS:
            x = sfx.make(c["what"], long, i)
        else:
            raw = subprocess.run([exe(), "-v", "error", *(["-t", str(long)] if long else []), "-i", c["what"], "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True).stdout
            x = np.frombuffer(raw, np.float32)
            if not len(x):
                raise SystemExit(f"{c['what']}: no sound in it")
        a = int(c["at"] * SR)
        if a >= len(out):
            raise SystemExit(f"{c['what']}@{c['at']:g} is after the end ({total:.1f} s)")
        n = min(len(x), len(out) - a)
        out[a:a + n] += x[:n] * c["v"]
    return out


def arg(a: list[str], name: str, default: str = "") -> str:
    return a[a.index(name) + 1] if name in a and a.index(name) + 1 < len(a) else default


def plain(a: list[str]) -> list[str]:
    """The arguments that are no --name value."""
    out, skip = [], False
    for x in a:
        if skip:
            skip = False
        elif x.startswith("--"):
            skip = x not in ("--no-duck", "--keep-pauses", "--mix")
        else:
            out.append(x)
    return out
