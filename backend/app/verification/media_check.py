"""Audio and video (edit_video, generate_video, animate_image, text_to_speech, recordings): ffprobe reads the
streams and the duration; without ffprobe a .wav is read by the wave module, anything else is UNVERIFIED."""
from __future__ import annotations

import asyncio
import json
import shutil
import wave
from pathlib import Path

from .core import Finding, Result

VIDEO = {".mp4", ".m4v", ".mkv", ".webm", ".mov", ".avi", ".flv", ".wmv", ".mpg", ".mpeg", ".gif"}
AUDIO = {".mp3", ".wav", ".m4a", ".aac", ".ogg", ".oga", ".opus", ".flac", ".wma"}


async def _ffprobe(path: Path) -> dict | None:
    exe = shutil.which("ffprobe")
    if not exe:
        return None
    try:
        p = await asyncio.create_subprocess_exec(exe, "-v", "error", "-show_entries",
                                                 "format=duration:stream=codec_type,width,height", "-of", "json",
                                                 str(path), stdout=asyncio.subprocess.PIPE,
                                                 stderr=asyncio.subprocess.PIPE)
        out, err = await asyncio.wait_for(p.communicate(), 30)
    except (OSError, asyncio.TimeoutError):
        return None
    try:
        data = json.loads(out or b"{}")
    except ValueError:
        data = {}
    data["_rc"], data["_err"] = p.returncode, (err or b"").decode("utf-8", "replace").strip()
    return data


def _wav(path: Path) -> dict | None:
    try:
        with wave.open(str(path), "rb") as w:
            return {"duration": w.getnframes() / float(w.getframerate() or 1), "streams": ["audio"]}
    except (wave.Error, EOFError, OSError):
        return None


async def verify(path: Path) -> Result:
    path = Path(path)
    target, s = path.name, path.suffix.lower()
    if not path.is_file():
        return Result.of("media", [Finding("FILE_MISSING", "error", "a media file", "no file",
                                           f"{target} is not on disk")], target=target)
    probe = await _ffprobe(path)
    if probe is None:
        info = _wav(path) if s == ".wav" else None
        if info is None and s == ".wav":
            return Result.of("media", [Finding("MEDIA_UNREADABLE", "error", "a playable file", "unreadable",
                                               f"{target} is not a readable WAV file")], target=target)
        if info is None:
            return Result.of("media", [Finding("MEDIA_NOT_CHECKED", "unverified", "a playable file", "no ffprobe",
                                               f"{target} could not be checked (ffprobe is not installed)", False)],
                             target=target)
    else:
        streams = [x.get("codec_type") for x in probe.get("streams", [])]
        if probe["_rc"] != 0 or not streams:
            why = probe["_err"].splitlines()[-1][:160] if probe["_err"] else "no streams"
            return Result.of("media", [Finding("MEDIA_UNREADABLE", "error", "a playable file", why,
                                               f"{target} is not a playable media file ({why})")], target=target)
        try:
            dur = float((probe.get("format") or {}).get("duration") or 0)
        except ValueError:
            dur = 0.0
        info = {"duration": dur, "streams": streams}
    findings = []
    streams, dur = info["streams"], info["duration"]
    if s in VIDEO and s != ".gif" and "video" not in streams:
        findings.append(Finding("MEDIA_NO_VIDEO", "error", "a video stream", ", ".join(streams),
                                f"{target} has no video stream"))
    if s in AUDIO and "audio" not in streams:
        findings.append(Finding("MEDIA_NO_AUDIO", "error", "an audio stream", ", ".join(streams),
                                f"{target} has no audio stream"))
    if dur <= 0.05 and s != ".gif":
        findings.append(Finding("MEDIA_EMPTY", "error", "a duration above 0", f"{dur:.2f} s",
                                f"{target} has no length ({dur:.2f} s)"))
    return Result.of("media", findings, facts={"duration": round(dur, 3), "streams": streams},
                     checked=["opens", "streams", "duration"], target=target)
