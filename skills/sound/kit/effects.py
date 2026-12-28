"""54 sound effects made here (whoosh, impact, pop, applause, rain ...): written as files or placed on a video or recording.
Usage: list [group]
       make <name[,name...]> <out.wav | folder> [--seconds 3] [--seed 1] [--pitch -3]
       put <video or audio> <out> "whoosh@1.2*0.6 | pop@3 | rain@0-20*0.2 | sounds/own.mp3@7" [--duck 0]

put: sound@second, sound@from-to for the ones of any length, *volume (0-1.5, default 0.7). The picture is kept untouched, the voice stays as loud as it was.
No key, no licence, the same seed gives the same sound. --duck 0.4 lowers the original sound under the effects.
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _au import SR, arg, codec, cues, info, plain, run, sfx, track, voicefx  # noqa: E402


def main(a: list[str]) -> int:
    p = plain(a)
    if not p:
        print(__doc__)
        return 2
    if p[0] == "list":
        for g in dict.fromkeys(v[0] for v in sfx.SOUNDS.values()):
            if len(p) < 2 or p[1] == g:
                print(f"{g}: " + ", ".join(f"{k} {'any length' if e else f'{s:g} s'}" for k, (gg, s, e, _) in sfx.SOUNDS.items() if gg == g))
        return 0
    if p[0] == "make" and len(p) == 3:
        names = [x.strip() for x in p[1].split(",") if x.strip()]
        for n in names:
            if n not in sfx.SOUNDS:
                raise SystemExit(f"no sound {n!r}; see: effects list")
        for n in names:
            f = Path(p[2]) if len(names) == 1 and Path(p[2]).suffix else Path(p[2]) / f"{n}.wav"
            x = sfx.make(n, float(arg(a, "--seconds", "0")), int(arg(a, "--seed", "0")))
            semis = float(arg(a, "--pitch", "0"))
            if f.suffix.lower() == ".wav" and not semis:
                sfx.save(x, f)
            else:
                t = f.with_name(f.stem + "-raw.wav")
                sfx.save(x, t)
                try:
                    run("-i", t, *(["-af", voicefx.pitch(semis, SR)] if semis else []), *codec(f), f)
                finally:
                    t.unlink()
            print(f"{f} {info(f)['dur']:.2f} s")
        return 0
    if p[0] == "put" and len(p) == 4:
        src, out, rows = p[1], Path(p[2]), cues(p[3])
        d = info(src)
        if out.resolve() == Path(src).resolve():
            raise SystemExit("write to another file: the original stays")
        t = out.with_name(f"{out.stem}-{os.getpid()}-fx.wav")
        sfx.save(track(rows, d["dur"]), t)
        duck = float(arg(a, "--duck", "0"))
        try:
            voice = f"[0:a]aresample={SR}[v];" if d["audio"] else ""
            if voice and duck:
                voice += f"[1:a]asplit[e][k];[v][k]sidechaincompress=threshold=.02:ratio={1 + duck * 12:.1f}:attack=8:release=260[w];[w][e]amix=inputs=2:normalize=0:duration=first"
            elif voice:
                voice += "[v][1:a]amix=inputs=2:normalize=0:duration=first"
            graph = (voice or "[1:a]anull") + ",alimiter=limit=.93:level=0:latency=1[a]"
            run("-i", src, "-i", t, "-filter_complex", graph, *(["-map", "0:v:0", "-c:v", "copy"] if d["w"] else []), "-map", "[a]", "-t", f"{d['dur']:.3f}", *codec(out), out)
        finally:
            t.unlink()
        print(f"{out} {info(out)['dur']:.2f} s: " + ", ".join(f"{Path(r['what']).stem} at {r['at']:g} s" for r in rows))
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
