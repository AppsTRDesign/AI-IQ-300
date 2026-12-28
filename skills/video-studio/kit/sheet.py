"""A whole video on one picture: a frame from every scene with its time, and what is measurably wrong (black, frozen, silent, too loud, thin edges, wrong form for a platform).
Usage: <video> <sheet.png> [--frames 16] [--for reels|youtube|x|linkedin|web]

Look at the sheet with inspect_media, or show it. Scene changes are found by themselves.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _ff import clock, info, run, wk  # noqa: E402

RULES = {"reels": (9 / 16, 3, 90, 1080), "youtube": (16 / 9, 1, 43200, 1080), "x": (None, .5, 140, 720), "linkedin": (None, 3, 900, 720), "web": (None, 0, 60, 720)}


def main(argv: list[str]) -> None:
    plain, o = wk.args(argv)
    if len(plain) < 2:
        print(__doc__)
        raise SystemExit(2)
    import cv2
    from PIL import Image, ImageDraw
    f, i, say = plain[0], info(plain[0]), []
    s = run("-i", f, "-vf", "scale=480:-2,blackdetect=d=0.25:pix_th=0.08,freezedetect=n=0.0015:d=2.5,select='gt(scene,0.28)',showinfo", "-an", "-f", "null", "-")
    cuts = [0.0] + [float(x) for x in re.findall(r"showinfo.*?pts_time:([\d.]+)", s)]
    say += [f"black from {clock(float(a))} for {float(d):.1f} s" for a, d in re.findall(r"black_start:([\d.]+).*?black_duration:([\d.]+)", s)]
    say += [f"stands still from {clock(float(a))}" for a in re.findall(r"freeze_start: ([\d.]+)", s)]
    if i["audio"]:
        t = run("-i", f, "-vn", "-af", "silencedetect=n=-45dB:d=1.5,loudnorm=print_format=json", "-f", "null", "-")
        d = json.loads(t[t.rfind("{"):t.rfind("}") + 1])
        lufs = float(d["input_i"])
        say += [f"silent from {clock(max(0, float(a)))}" for a in re.findall(r"silence_start: (-?[\d.]+)", t)]
        if lufs < -20 or lufs > -11:
            say.append(f"loudness {lufs:.0f} LUFS, usual is -14: video-studio/prep loud")
    else:
        say.append("no sound")
    if (r := RULES.get(o.get("for", ""))):
        if r[0] and abs(i["w"] / i["h"] - r[0]) > .02:
            say.append(f"{i['w']}x{i['h']} is the wrong shape for {o['for']}")
        if not r[1] <= i["dur"] <= r[2]:
            say.append(f"{clock(i['dur'])}: {o['for']} takes {r[1]}-{r[2]} s")
        if min(i["w"], i["h"]) < r[3]:
            say.append(f"small: {r[3]} px on the short side is usual")
    if i["pix"] not in ("yuv420p", "yuvj420p", ""):
        say.append(f"{i['pix']}: some phones and browsers cannot play it (yuv420p)")
    n = int(o.get("frames", 16))
    ends = [*cuts[1:], i["dur"]]
    at = [a + min((b - a) * .5, 1.2) for a, b in zip(cuts, ends) if b - a > .15]
    if len(at) < n:
        at = sorted({*at, *(i["dur"] * (k + .5) / n for k in range(n) if min((abs(i["dur"] * (k + .5) / n - x) for x in at), default=9) > i["dur"] / n * .7)})
    at = [at[round(k * (len(at) - 1) / (n - 1))] for k in range(n)] if len(at) > n else at
    c = cv2.VideoCapture(f)
    pics = []
    for t in at:
        c.set(cv2.CAP_PROP_POS_MSEC, t * 1000)
        ok, im = c.read()
        if ok:
            p = Image.fromarray(cv2.cvtColor(im, cv2.COLOR_BGR2RGB))
            p.thumbnail((420, 420))
            pics.append((t, p))
    if not pics:
        raise SystemExit("no frame could be read")
    w, h = pics[0][1].size
    cols = min(len(pics), 6 if h > w else 4)
    sheet = Image.new("RGB", (cols * (w + 10) + 10, -(-len(pics) // cols) * (h + 34) + 10), "#f1f2f4")
    d = ImageDraw.Draw(sheet)
    for k, (t, p) in enumerate(pics):
        x, y = 10 + k % cols * (w + 10), 10 + k // cols * (h + 34)
        sheet.paste(p, (x, y))
        d.text((x, y + h + 6), clock(t), fill="#222")
    sheet.save(plain[1])
    print(f"{clock(i['dur'])}, {i['w']}x{i['h']}, {i['fps']:.0f} fps, {len(cuts)} scenes, a cut every {i['dur'] / len(cuts):.1f} s\nwritten: {plain[1]}\n" + ("- " + "\n- ".join(say[:20]) if say else "nothing to object"))


if __name__ == "__main__":
    wk.utf8()
    main(sys.argv[1:])
