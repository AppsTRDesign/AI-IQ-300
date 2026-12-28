"""Colours worked out, not guessed: contrast of two colours (WCAG), or a whole palette from one brand colour.
Usage: contrast "#777" "#fff"  |  palette "#b4441f" [--accent "#f0b429"] [--dark]

contrast prints the ratio and whether it passes for text (4.5:1) and large text or icons (3:1).
palette prints CSS variables: the brand colour moved until white or ink text on it passes, the neutrals from paper to ink with
the brand's hue, state colours, and the same for a dark theme with --dark. Paste them into :root.
"""
from __future__ import annotations

import colorsys
import re
import sys


def rgb(c: str) -> tuple[float, float, float]:
    c = c.strip().lstrip("#")
    if re.fullmatch(r"[0-9a-fA-F]{3}", c):
        c = "".join(x * 2 for x in c)
    if not re.fullmatch(r"[0-9a-fA-F]{6}", c):
        m = re.fullmatch(r"rgba?\((\d+)[ ,]+(\d+)[ ,]+(\d+).*\)", c.replace("#", ""))
        if not m:
            raise SystemExit(f"not a colour: {c} (write #rrggbb, #rgb or rgb(r, g, b))")
        return tuple(int(x) / 255 for x in m.groups())
    return tuple(int(c[i:i + 2], 16) / 255 for i in (0, 2, 4))


def hexed(c) -> str:
    return "#" + "".join(f"{round(max(0, min(1, x)) * 255):02x}" for x in c)


def lum(c) -> float:
    return sum(w * (x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4) for w, x in zip((0.2126, 0.7152, 0.0722), c))


def ratio(a, b) -> float:
    la, lb = sorted((lum(a), lum(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


def shade(c, light: float, sat: float | None = None):
    h, _, s = colorsys.rgb_to_hls(*c)
    return colorsys.hls_to_rgb(h, light, s if sat is None else sat)


def readable(brand, on, need: float = 4.5):
    """The brand colour, darker or lighter as little as needed, so `on` text on it reaches the ratio."""
    h, li, s = colorsys.rgb_to_hls(*brand)
    step = -0.01 if lum(on) > 0.5 else 0.01
    c = brand
    while ratio(c, on) < need and 0.02 < li < 0.98:
        li += step
        c = colorsys.hls_to_rgb(h, li, s)
    return c


def palette(brand_s: str, accent_s: str | None, dark: bool) -> str:
    brand = rgb(brand_s)
    white, ink = rgb("#ffffff"), shade(brand, 0.12, 0.18)
    on = white if ratio(brand, white) >= ratio(brand, ink) or ratio(readable(brand, white), brand) <= ratio(readable(brand, ink), brand) else ink
    fixed = readable(brand, on)
    rows = {"--brand": fixed, "--on-brand": on}
    if accent_s:
        rows["--accent"] = rgb(accent_s)
    if dark:
        rows.update({"--bg": shade(brand, 0.075, 0.12), "--card": shade(brand, 0.105, 0.12), "--line": shade(brand, 0.19, 0.1),
                     "--muted": shade(brand, 0.68, 0.08), "--ink": shade(brand, 0.92, 0.1),
                     "--ok": rgb("#5cc792"), "--wait": rgb("#e0b35a"), "--bad": rgb("#f08a80")})
        lighter = readable(brand, rows["--bg"], 4.5)
        rows["--brand"], rows["--on-brand"] = readable(lighter, ink), ink
    else:
        rows.update({"--bg": shade(brand, 0.975, 0.25), "--card": white, "--line": shade(brand, 0.89, 0.12),
                     "--muted": shade(brand, 0.38, 0.1), "--ink": ink, "--ok": rgb("#1f7a4d"), "--wait": rgb("#8a5a00"), "--bad": rgb("#b3261e")})
    rows["--brand-text"] = readable(rows["--brand"], rows["--card"])  # the brand colour for links and words on the page
    out = [f"  {k}:{hexed(v)};" for k, v in rows.items()]
    checks = [("--ink on --bg", rows["--ink"], rows["--bg"]), ("--muted on --bg", rows["--muted"], rows["--bg"]),
              ("--on-brand on --brand", rows["--on-brand"], rows["--brand"]), ("--brand-text on --card", rows["--brand-text"], rows["--card"])]
    note = "\n".join(f"  /* {n}: {ratio(a, b):.1f}:1 */" for n, a, b in checks)
    moved = "" if hexed(fixed) == hexed(brand) else f"  /* {brand_s} moved to {hexed(fixed)} so text on it can be read */\n"
    return (":root[data-theme=dark]{\n" if dark else ":root{\n") + "\n".join(out) + "\n" + moved + note + "\n}"


def main(argv: list[str]) -> None:
    if len(argv) >= 3 and argv[0] == "contrast":
        a, b = rgb(argv[1]), rgb(argv[2])
        r = ratio(a, b)
        print(f"{argv[1]} on {argv[2]}: {r:.2f}:1 - text {'passes' if r >= 4.5 else 'FAILS'} (4.5), large text and icons {'pass' if r >= 3 else 'FAIL'} (3)")
        if r < 4.5:
            print(f"readable text colour on {argv[2]} nearest to {argv[1]}: {hexed(readable(a, b))}")
        return
    if len(argv) >= 2 and argv[0] == "palette":
        acc = argv[argv.index("--accent") + 1] if "--accent" in argv else None
        print(palette(argv[1], acc, False))
        if "--dark" in argv:
            print(palette(argv[1], acc, True))
        return
    print(__doc__)
    raise SystemExit(2)


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    main(sys.argv[1:])
