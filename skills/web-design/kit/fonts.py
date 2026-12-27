"""Google Fonts kept inside the project (no request to Google on every visit, works offline, faster first paint).
Usage: <project folder> "Fraunces:400,700" "DM Sans:400,500,700" [--subsets latin,latin-ext]
    pairs   (tested display + text pairs that have the Turkish, German, French... letters)

Downloads only the woff2 files of the subsets asked (default latin + latin-ext: every Latin language, Turkish too) to <project>/fonts/,
writes <project>/css/fonts.css with font-display: swap, and prints the <link> and the font-family lines. A family that has no file for a
subset asked is named: its letters would fall back to another font. Cyrillic, greek, arabic... go in --subsets.
"""
from __future__ import annotations

import re
import sys
import urllib.parse
import urllib.request
from pathlib import Path

for stream in (sys.stdout, sys.stderr):
    try:
        stream.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass

UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36"  # woff2 answers
PAIRS = [  # display, text, what it suits; every one has latin-ext and these weights (checked against Google Fonts)
    ("Fraunces:400,700", "DM Sans:400,500,700", "warm, food, cafe, bakery, crafts"),
    ("Playfair Display:400,700", "Source Sans 3:400,600", "classic, hotel, law, wedding"),
    ("DM Serif Display:400", "Inter:400,500,700", "editorial, studio, portfolio"),
    ("Space Grotesk:500,700", "Inter:400,500,700", "tech, product, start-up, dashboard"),
    ("Bricolage Grotesque:600,800", "Figtree:400,500,700", "bold, modern brand, event"),
    ("Lora:500,700", "Nunito Sans:400,600", "calm, health, education, books"),
    ("Archivo Black:400", "Archivo:400,500,700", "sport, gym, loud poster"),
    ("Cormorant Garamond:500,700", "Montserrat:400,500", "luxury, fashion, jewellery"),
    ("Sora:600,700", "Manrope:400,500,700", "finance, SaaS, clean panel"),
    ("Baloo 2:600,800", "Nunito:400,600", "children, playful, pet"),
]


def _get(url: str, binary: bool = False):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=30) as r:
        data = r.read()
    return data if binary else data.decode("utf-8")


def parse_family(spec: str) -> tuple[str, list[int]]:
    name, _, weights = spec.partition(":")
    ws = sorted({int(w) for w in re.findall(r"\d{3}", weights)}) or [400, 700]
    return name.strip(), ws


def main(argv: list[str]) -> int:
    if not argv:
        print(__doc__)
        return 2
    if argv[0] == "pairs":
        for d, t, what in PAIRS:
            print(f'"{d}" "{t}"   - {what}')
        return 0
    subsets = ["latin", "latin-ext"]
    if "--subsets" in argv:
        i = argv.index("--subsets")
        subsets = [s.strip() for s in argv[i + 1].split(",") if s.strip()]
        del argv[i:i + 2]
    project, specs = Path(argv[0]), argv[1:]
    if not project.is_dir() or not specs:
        print(__doc__)
        return 2
    fams = [parse_family(s) for s in specs]
    query = "&".join("family=" + urllib.parse.quote_plus(n) + ":wght@" + ";".join(map(str, ws)) for n, ws in fams)
    try:
        css = _get(f"https://fonts.googleapis.com/css2?{query}&display=swap")
    except Exception as e:  # noqa: BLE001
        print(f"Google Fonts refused ({e}): a family name is not exact (\"DM Sans\") or it has no such weight (DM Serif Display has only 400); "
              "see https://fonts.google.com/specimen/<Name> or use `pairs`")
        return 1
    out_dir = project / "fonts"
    out_dir.mkdir(parents=True, exist_ok=True)
    faces, seen = [], {}
    for subset, block in re.findall(r"/\*\s*([\w-]+)\s*\*/\s*(@font-face\s*\{.*?\})", css, re.S):
        family = re.search(r"font-family:\s*'([^']+)'", block).group(1)
        weight = re.search(r"font-weight:\s*(\d+)", block).group(1)
        style = re.search(r"font-style:\s*(\w+)", block).group(1)
        seen.setdefault(family, set()).add(subset)
        if subset not in subsets:
            continue
        url = re.search(r"url\((https://[^)]+\.woff2)\)", block).group(1)
        file = f"{re.sub(r'[^a-z0-9]+', '-', family.lower())}-{weight}{'-italic' if style == 'italic' else ''}-{subset}.woff2"
        (out_dir / file).write_bytes(_get(url, True))
        faces.append(re.sub(r"url\([^)]+\)", f"url(../fonts/{file})", block))
    css_dir = project / "css"
    css_dir.mkdir(parents=True, exist_ok=True)
    (css_dir / "fonts.css").write_text("/* Fonts kept in the project (fonts.py); subsets: " + ", ".join(subsets) + " */\n" + "\n".join(faces) + "\n",
                                       encoding="utf-8")
    size = sum(f.stat().st_size for f in out_dir.glob("*.woff2"))
    print(f"{len(faces)} font files in {out_dir} ({size // 1024} KB), css/fonts.css written")
    for name, _ in fams:
        if name not in seen:
            print(f"! no family '{name}' at Google Fonts (exact name, e.g. \"Playfair Display\")")
        elif lost := [s for s in subsets if s not in seen[name]]:
            print(f"! {name} has no {', '.join(lost)} letters: those characters fall back to another font; choose another family")
    print('\n<link rel="stylesheet" href="css/fonts.css">  (before your own style sheet; remove any fonts.googleapis.com link)')
    for i, (name, _) in enumerate(fams):
        print(f"--{'display' if i == 0 and len(fams) > 1 else 'text'}: \"{name}\", system-ui, sans-serif;")
    return 0 if faces else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
