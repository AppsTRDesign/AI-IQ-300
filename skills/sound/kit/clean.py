"""Cleans a recording: hum and hiss out, sharp s softened, long silences shortened, even and at the right loudness.
Usage: <recording or video> <out> [--for podcast|video|speech|broadcast] [--noise 12] [--pause 0.6] [--keep-pauses]
       measure <file>   length, loudness, peak, silence

--noise 6 light, 12 usual, 24 strong (a strong one makes a voice watery). --pause: the longest silence that stays. A video keeps its pauses, so that the mouth still fits.
"""
from __future__ import annotations

import os
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _au import LOUD, SR, arg, clock, even, info, loudness, plain, run  # noqa: E402


def silence(f: str) -> float:
    return sum(float(x) for x in re.findall(r"silence_duration: ([\d.]+)", run("-i", f, "-vn", "-af", "silencedetect=n=-42dB:d=0.7", "-f", "null", "-", want="x")))


def main(a: list[str]) -> int:
    p = plain(a)
    if len(p) != 2:
        print(__doc__)
        return 2
    if p[0] == "measure":
        d, (i, pk) = info(p[1]), loudness(p[1])
        print(f"{clock(d['dur'])} long, {i:.1f} LUFS, peak {pk:.1f} dB, {silence(p[1]):.1f} s in silences over 0.7 s")
        return 0
    src, out, d = p[0], Path(p[1]), info(p[0])
    goal = arg(a, "--for", "video" if d["w"] else "podcast")
    if goal not in LOUD:
        raise SystemExit(f"--for: {', '.join(LOUD)}")
    if not d["audio"]:
        raise SystemExit(f"{src}: no sound in it")
    af = f"highpass=f=75,afftdn=nr={max(1, min(40, float(arg(a, '--noise', '12'))))}:nf=-42:tn=1,deesser=i=.35,dynaudnorm=f=300:g=21:m=8:p=.85"
    if not d["w"] and "--keep-pauses" not in a:
        keep = float(arg(a, "--pause", "0.6"))
        af += f",silenceremove=start_periods=1:start_threshold=-45dB:start_silence=0.1:stop_periods=-1:stop_threshold=-45dB:stop_duration={keep}:stop_silence={keep}"
    raw = out.with_name(f"{out.stem}-{os.getpid()}-raw.wav")
    out.parent.mkdir(parents=True, exist_ok=True)
    before = loudness(src)
    try:
        run("-i", src, "-vn", "-af", af, "-ar", SR, raw)
        lufs, peak = even(raw, out, LOUD[goal], src if d["w"] else "")
    finally:
        raw.unlink(missing_ok=True)
    print(f"{out} {info(out)['dur']:.2f} s (was {d['dur']:.2f}), {lufs:.1f} LUFS (was {before[0]:.1f}), peak {peak:.1f} dB")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
