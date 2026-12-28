"""Voice, music and effects into one finished track: the music goes down by itself while somebody speaks, loudness as the platform wants it.
Usage: <out.mp3 | out.mp4> --voice "a.mp3 | b.mp3@12.5" [--music song.mp3] [--music-volume 0.35] [--fx "whoosh@0*0.5 | ding@8"] [--video clip.mp4] [--for video|podcast|speech|broadcast]
       [--intro 1.5] [--outro 2.5] [--gap 0.4] [--no-duck] [--seconds 30]

Several voices follow one another with --gap between, or begin at @seconds. The music starts --intro seconds before the voice, goes round when it is short and fades out --outro seconds after it.
Loudness: video -14, podcast -16, speech -18, broadcast -23 LUFS. A video's own sound is kept under it with --mix, else replaced.
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _au import LOUD, SR, arg, clock, cues, even, info, plain, run, secs, sfx, track  # noqa: E402


def main(a: list[str]) -> int:
    p = plain(a)
    if len(p) != 1 or not any(x in a for x in ("--voice", "--music", "--fx")):
        print(__doc__)
        return 2
    out, video, music = Path(p[0]), arg(a, "--video"), arg(a, "--music")
    goal = arg(a, "--for", "video")
    if goal not in LOUD:
        raise SystemExit(f"--for: {', '.join(LOUD)}")
    if out.suffix.lower() in (".mp4", ".mov", ".webm", ".mkv", ".m4v") and not video:
        raise SystemExit("--video names the clip the sound goes on")
    at, voices = float(arg(a, "--intro", "1.5" if music and not video else "0")), []
    for v in filter(None, (x.strip() for x in arg(a, "--voice").split("|"))):
        f, _, t = v.rpartition("@") if "@" in v and not Path(v).is_file() else (v, "", "")
        at = secs(t) if t else at
        d = info(f)["dur"]
        voices.append((f, at, d))
        at += d + float(arg(a, "--gap", "0.4"))
    spoken = max((s + d for _, s, d in voices), default=0)
    rows = cues(arg(a, "--fx")) if arg(a, "--fx") else []
    total = float(arg(a, "--seconds", "0")) or (info(video)["dur"] if video else spoken + (float(arg(a, "--outro", "2.5")) if music else 0)
                                                or max([(r["to"] or r["at"] + 4) for r in rows] + [info(music)["dur"] if music else 0]))
    if spoken > total + .05:
        print(f"note: the voice ends at {clock(spoken)}, the {'video' if video else 'track'} at {clock(total)}: the rest is cut")
    ins, g, parts, n = [], "", [], 0
    if voices:
        for f, s, _ in voices:
            ins += ["-i", f]
            g += f"[{n}:a]aresample={SR},aformat=channel_layouts=mono,adelay={int(s * 1000)}:all=1[v{n}];"
            n += 1
        g += "".join(f"[v{i}]" for i in range(n)) + f"amix=inputs={n}:normalize=0,dynaudnorm=f=250:g=15:m=6:p=.8,apad=whole_dur={total},atrim=0:{total}[voice];"
        parts.append("[voice]")
    if music:
        ins += ["-stream_loop", "-1", "-i", music]
        vol = float(arg(a, "--music-volume", "0.35" if voices else "1"))
        g += f"[{n}:a]aresample={SR},aformat=channel_layouts=stereo,atrim=0:{total},asetpts=PTS-STARTPTS,volume={vol},afade=t=in:d=0.4,afade=t=out:st={max(0, total - 2):.2f}:d=2[m];"
        n += 1
        if voices and "--no-duck" not in a:
            g = g.replace("[voice];", "[voice0];[voice0]asplit[voice][key];", 1)
            g += "[m][key]sidechaincompress=threshold=.03:ratio=8:attack=40:release=500:makeup=1[music];"
        else:
            g += "[m]anull[music];"
        parts.append("[music]")
    raw, fx = out.with_name(f"{out.stem}-{os.getpid()}-raw.wav"), out.with_name(f"{out.stem}-{os.getpid()}-fx.wav")
    out.parent.mkdir(parents=True, exist_ok=True)
    try:
        if rows:
            sfx.save(track(rows, total), fx)
            ins += ["-i", fx]
            parts.append(f"[{n}:a]")
            n += 1
        if video and "--mix" in a and info(video)["audio"]:
            ins += ["-i", video]
            g += f"[{n}:a]aresample={SR},volume=.6[own];"
            parts.append("[own]")
        g += "".join(parts) + f"amix=inputs={len(parts)}:normalize=0:duration=longest,atrim=0:{total}[a]"
        run(*ins, "-filter_complex", g, "-map", "[a]", "-ac", 2, "-ar", SR, raw)
        lufs, peak = even(raw, out, LOUD[goal], video)
    finally:
        raw.unlink(missing_ok=True)
        fx.unlink(missing_ok=True)
    print(f"{out} {info(out)['dur']:.2f} s, {lufs:.1f} LUFS, peak {peak:.1f} dB" + "".join(f"\n{clock(s)} {Path(f).name} ({d:.1f} s)" for f, s, d in voices))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
