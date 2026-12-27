"""A post ready for every platform: the picture cut to each platform's size around what matters, and the text measured against each limit.
Usage: sizes <picture> <out folder> [--for ig,ig45,story,x,li,fb,yt,pin] [--focus x,y | --focus auto] [--fill "#hex"]
       text <post.txt or "text"> [--for x,ig,li,tt,fb,threads]

sizes: ig 1080x1080, ig45 1080x1350, story 1080x1920 (also TikTok / Reels), x 1600x900, li 1200x627, fb 1200x630, yt 1280x720,
pin 1000x1500. The crop keeps the focus point (0-1, default the middle; auto = the busiest part of the picture) in view; --fill
puts the whole picture on a coloured ground instead of cutting it. Story sizes keep the top 250 px and bottom 340 px free of anything
important (where the platform draws its own buttons) and say so.
text: characters as each platform counts them (X counts a link as 23 and most emoji / CJK as 2), the limit, the part hidden behind
"more", hashtags and mentions, and what is over.
"""
from __future__ import annotations

import re
import sys
import unicodedata
from pathlib import Path

SIZES = {"ig": (1080, 1080), "ig45": (1080, 1350), "story": (1080, 1920), "x": (1600, 900), "li": (1200, 627), "fb": (1200, 630),
         "yt": (1280, 720), "pin": (1000, 1500)}
#            limit, shown before "more", hashtag advice
LIMITS = {"x": (280, 280, 2), "ig": (2200, 125, 30), "li": (3000, 210, 5), "tt": (2200, 100, 5), "fb": (63206, 125, 3), "threads": (500, 500, 1)}


def focus_point(img) -> tuple[float, float]:
    """The busiest part (most edges) of the picture, as 0-1 fractions."""
    import numpy as np
    from PIL import ImageFilter
    g = np.asarray(img.convert("L").resize((64, 64)).filter(ImageFilter.FIND_EDGES), dtype=float)
    total = g.sum() or 1
    ys, xs = np.mgrid[0:64, 0:64]
    return float((g * xs).sum() / total / 63), float((g * ys).sum() / total / 63)


def sizes(argv: list[str]) -> None:
    from PIL import Image, ImageOps

    def opt(k, d=None):
        return argv[argv.index(k) + 1] if k in argv and argv.index(k) + 1 < len(argv) else d
    src, out = Path(argv[0]), Path(argv[1])
    out.mkdir(parents=True, exist_ok=True)
    img = ImageOps.exif_transpose(Image.open(src)).convert("RGB")
    names = [n for n in opt("--for", "ig,ig45,story,x,li").split(",") if n in SIZES]
    f = opt("--focus", "0.5,0.5")
    fx, fy = focus_point(img) if f == "auto" else map(float, f.split(","))
    fill = opt("--fill")
    for n in names:
        w, h = SIZES[n]
        if fill:
            frame = Image.new("RGB", (w, h), fill)
            pic = img.copy()
            pic.thumbnail((w, h))
            frame.paste(pic, ((w - pic.width) // 2, (h - pic.height) // 2))
        else:
            scale = max(w / img.width, h / img.height)
            big = img.resize((round(img.width * scale), round(img.height * scale)), Image.LANCZOS)
            left = min(max(0, round(fx * big.width - w / 2)), big.width - w)
            top = min(max(0, round(fy * big.height - h / 2)), big.height - h)
            frame = big.crop((left, top, left + w, top + h))
        name = out / f"{src.stem}-{n}-{w}x{h}.jpg"
        frame.save(name, quality=90, optimize=True, progressive=True)
        lost = "" if fill else f", {100 - round(100 * (w * h) / (img.width * img.height * scale * scale))}% cut away"
        note = " - keep text out of the top 250 px and bottom 340 px" if n == "story" else ""
        print(f"{name.name}{lost}{note}")
    if min(img.size) < 1080:
        print(f"the picture is only {img.width}x{img.height}: larger sizes are stretched and look soft")


def weight(text: str) -> int:
    """X's count: a link is 23, a character outside Latin / Greek / Cyrillic / general punctuation counts 2."""
    text = re.sub(r"https?://\S+", "x" * 23, text)
    n = 0
    for ch in text:
        o = ord(ch)
        n += 1 if (o <= 0x10FF or 0x2000 <= o <= 0x200D or 0x2010 <= o <= 0x201F or 0x2032 <= o <= 0x2037) else 2
    return n


def text(argv: list[str]) -> None:
    p = Path(argv[0])
    body = p.read_text(encoding="utf-8") if p.suffix and p.is_file() else argv[0]
    body = unicodedata.normalize("NFC", body.strip())
    tags, ments = re.findall(r"#\w+", body), re.findall(r"@\w+", body)
    names = argv[argv.index("--for") + 1].split(",") if "--for" in argv else list(LIMITS)
    print(f"{len(body)} characters, {len(body.split())} words, {len(tags)} hashtags, {len(ments)} mentions, {body.count(chr(10)) + 1} lines")
    first = body.split("\n", 1)[0]
    for n in names:
        if n not in LIMITS:
            continue
        lim, shown, tagmax = LIMITS[n]
        count = weight(body) if n == "x" else len(body)
        state = "OK" if count <= lim else f"OVER by {count - lim}"
        extra = []
        if count > shown and shown < lim:
            extra.append(f"after {shown} characters it is behind \"more\": the first line must carry it (now {len(first)} characters)")
        if len(tags) > tagmax:
            extra.append(f"{len(tags)} hashtags, {tagmax} or fewer works better here")
        print(f"{n}: {count}/{lim} {state}" + ("; " + "; ".join(extra) if extra else ""))


def main(argv: list[str]) -> None:
    if len(argv) >= 3 and argv[0] == "sizes":
        sizes(argv[1:])
    elif len(argv) >= 2 and argv[0] == "text":
        text(argv[1:])
    else:
        print(__doc__)
        raise SystemExit(2)


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    main(sys.argv[1:])
