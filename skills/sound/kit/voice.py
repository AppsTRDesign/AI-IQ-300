"""Gives a finished voice a character (telephone, robot, monster, cave, whisper ...) or a mood; also only a part of it.
Usage: list
       make <voice or video> <out> <effect[+effect]> [--amount 0.6] [--pitch 0] [--speed 1] [--part "0:03-0:07"]
       sheet <voice> <out.wav>   the first 3 seconds in every character one after another, to choose from by ear

A mood is written mood-sad, mood-angry ...; --part changes only those seconds. The picture of a video is kept.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _au import SR, arg, clock, codec, info, plain, run, secs, voicefx  # noqa: E402


def names(text: str, amount: float) -> str:
    out = []
    for n, k in enumerate(filter(None, (x.strip() for x in text.split("+")))):
        try:
            c = voicefx.chain(k, amount, SR)
        except KeyError:
            raise SystemExit(f"no voice effect {k!r}: {', '.join(voicefx.FX)}; moods: {', '.join('mood-' + m for m in voicefx.MOOD)}") from None
        for x in "vxyz":
            c = c.replace(f"[{x}]", f"[{x}{n}]")
        out.append(c)
    return ",".join(out)


def main(a: list[str]) -> int:
    p = plain(a)
    if p and p[0] == "list":
        print("\n".join(f"{k:14} {v[0]}" for k, v in voicefx.FX.items()))
        print("moods: " + ", ".join("mood-" + m for m in voicefx.MOOD))
        return 0
    if len(p) == 3 and p[0] == "sheet":
        d, keys = info(p[1]), list(voicefx.FX)
        cut = min(3.0, d["dur"])
        g = f"[0:a]atrim=0:{cut},aresample={SR},aformat=channel_layouts=mono,asplit={len(keys)}" + "".join(f"[s{i}]" for i in range(len(keys)))
        for i, k in enumerate(keys):
            c = voicefx.chain(k, .7, SR)
            for x in "vxyz":
                c = c.replace(f"[{x}]", f"[{x}{i}]")
            g += f";[s{i}]{c},aresample={SR},apad=whole_dur=4,atrim=0:4[o{i}]"
        g += ";" + "".join(f"[o{i}]" for i in range(len(keys))) + f"concat=n={len(keys)}:v=0:a=1,alimiter=limit=.9:level=0[a]"
        run("-i", p[1], "-filter_complex", g, "-map", "[a]", *codec(Path(p[2])), p[2])
        print("\n".join(f"{clock(i * 4)} {k}" for i, k in enumerate(keys)))
        return 0
    if len(p) != 4 or p[0] != "make":
        print(__doc__)
        return 2
    src, out, d = p[1], Path(p[2]), info(p[1])
    if not d["audio"]:
        raise SystemExit(f"{src}: no sound in it")
    chain = names(p[3], float(arg(a, "--amount", "0.6")))
    if semis := float(arg(a, "--pitch", "0")):
        chain += "," + voicefx.pitch(semis, SR)
    if (speed := float(arg(a, "--speed", "1"))) != 1:
        chain += f",atempo={max(.5, min(2, speed))}"
    out.parent.mkdir(parents=True, exist_ok=True)
    head = f"[0:a]aresample={SR},aformat=channel_layouts=mono"
    if part := arg(a, "--part"):
        s, _, e = part.partition("-")
        s, e = secs(s), secs(e) if e else d["dur"]
        if not 0 <= s < e <= d["dur"] + .1:
            raise SystemExit(f"--part {part}: the recording is {clock(d['dur'])} long")
        g, n = f"{head},asplit=3[a][b][c];", 1
        g += f"[b]atrim={s}:{e},asetpts=PTS-STARTPTS,{chain},aresample={SR}[m];"
        order = "[m]"
        if s > 0:
            g += f"[a]atrim=0:{s},asetpts=PTS-STARTPTS[p];"
            order, n = "[p]" + order, n + 1
        else:
            g += "[a]anullsink;"
        if e < d["dur"] - .02:
            g += f"[c]atrim={e},asetpts=PTS-STARTPTS[q];"
            order, n = order + "[q]", n + 1
        else:
            g += "[c]anullsink;"
        g += f"{order}concat=n={n}:v=0:a=1"
    else:
        g = f"{head},{chain}"
    g += ",alimiter=limit=.93:level=0[o]"
    pic = ["-map", "0:v:0", "-c:v", "copy", "-t", f"{d['dur']:.3f}"] if d["w"] else []
    run("-i", src, "-filter_complex", g, *pic, "-map", "[o]", *codec(out), out)
    now = info(out)["dur"]
    print(f"{out} {now:.2f} s" + (f" (was {d['dur']:.2f} s: subtitles made before no longer fit)" if now < d["dur"] * .97 or now > d["dur"] * 1.15 else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
