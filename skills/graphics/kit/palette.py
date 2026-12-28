"""The colours of a picture, logo or page picture as a palette with names of use: main, accent, ground, ink, each readable; as CSS and a picture card.
Usage: <picture|logo.svg> [--count 6] [--out palette.png]

Takes areas of colour, not single pixels; greys are kept apart. For a whole theme from the main one: web-design/colours palette.
"""
from __future__ import annotations

import colorsys
import sys
from pathlib import Path

HERE = Path(__file__).resolve()
for p in (HERE.parents[2] / "_lib", HERE.parents[2] / "web-design" / "kit", HERE.parent):
    sys.path.insert(0, str(p))
import webkit as wk  # noqa: E402
from colours import hexed, ratio, readable, rgb  # noqa: E402


def main(argv: list[str]) -> None:
    plain, o = wk.args(argv)
    if not plain or not Path(plain[0]).is_file():
        print(__doc__)
        raise SystemExit(2)
    import cv2
    import numpy as np
    from _render import picture
    from PIL import Image, ImageDraw
    f = Path(plain[0])
    im = picture(f, 400) if f.suffix.lower() == ".svg" else Image.open(f).convert("RGBA")
    im.thumbnail((260, 260))
    a = np.asarray(im).reshape(-1, 4)
    a = a[a[:, 3] > 200][:, :3]
    if len(a) < 20:
        raise SystemExit("the picture is empty or see-through")
    lab = cv2.cvtColor(a.reshape(1, -1, 3).astype(np.float32) / 255, cv2.COLOR_RGB2Lab)[0]
    cv2.setRNGSeed(7)
    k = min(14, len(np.unique(a // 8, axis=0)))
    _, idx, mid = cv2.kmeans(lab, k, None, (3, 40, .3), 3, cv2.KMEANS_PP_CENTERS)
    share = np.bincount(idx.ravel(), minlength=k) / len(idx)
    groups: list[list] = []
    for i in np.argsort(-share):
        near = next((g for g in groups if np.linalg.norm(g[0] - mid[i]) < 14), None)
        if near:
            near[1] += share[i]
        elif share[i] > .003:
            groups.append([mid[i], float(share[i])])
    rows = []
    for m, s in groups:
        r, g, b = cv2.cvtColor(np.array([[m]], np.float32), cv2.COLOR_Lab2RGB)[0][0].clip(0, 1)
        rows.append((f"#{round(r * 255):02x}{round(g * 255):02x}{round(b * 255):02x}", s, float(np.hypot(m[1], m[2])), float(m[0])))
    strong = sorted((x for x in rows if x[2] > 18 and 12 < x[3] < 93), key=lambda x: -(x[1] ** .5 * x[2]))
    use = {}
    if strong:
        use["main"] = strong[0][0]
        hue = lambda h: colorsys.rgb_to_hsv(*rgb(h))[0]  # noqa: E731
        far = [x for x in strong[1:] if min(d := abs(hue(x[0]) - hue(strong[0][0])), 1 - d) > .08]
        if far:
            use["accent"] = far[0][0]
    light, dark = max(rows, key=lambda x: x[3]), min(rows, key=lambda x: x[3])
    use["ground"] = light[0] if light[3] > 88 else "#ffffff"
    use["ink"] = dark[0] if ratio(rgb(dark[0]), rgb(use["ground"])) >= 7 else "#1a1a1a"
    for h, s, c, _ in rows[:int(o.get("count", 6))]:
        print(f"{h}  {s * 100:4.1f} %" + ("  grey" if c < 8 else "") + "".join(f"  <- {k}" for k, v in use.items() if v == h))
    print("\n:root{" + ";".join(f"--{k}:{v}" for k, v in use.items()) + "}")
    for k in ("main", "accent"):
        if k in use and ratio(rgb(use[k]), rgb(use["ground"])) < 4.5:
            print(f"{k} as text on the ground: {hexed(readable(rgb(use[k]), rgb(use['ground'])))} ({use[k]} itself is too pale for text)")
    if o.get("out"):
        show = list(dict.fromkeys([*use.values(), *(x[0] for x in rows)]))[:8]
        card = Image.new("RGB", (150 * len(show), 190), "white")
        d = ImageDraw.Draw(card)
        for i, h in enumerate(show):
            d.rectangle((150 * i, 0, 150 * i + 149, 149), fill=h)
            d.text((150 * i + 12, 156), f"{h}\n{', '.join(k for k, v in use.items() if v == h)}", fill="#222")
        card.save(o["out"])
        print(f"written: {o['out']}")


if __name__ == "__main__":
    wk.utf8()
    main(sys.argv[1:])
