"""Several pictures or drawings side by side on one sheet with their names, to compare concepts or check a set at a glance.
Usage: <out.png> <picture or .svg> [more ...] [--cols 3] [--cell 400] [--ground "#F4F4F5"] [--dark]

Each picture is fitted into a square cell with its file name under it; --dark puts every one also on a dark ground (does a logo hold on
both?). Look at the sheet with inspect_media or show it to the user.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from _render import picture  # noqa: E402


def main(argv: list[str]) -> None:
    files = [Path(a) for a in argv[1:] if not a.startswith("--") and Path(a).suffix]
    if len(argv) < 2 or not files:
        print(__doc__)
        raise SystemExit(2)
    from PIL import Image, ImageDraw, ImageFont

    def opt(k, d):
        return argv[argv.index(k) + 1] if k in argv and argv.index(k) + 1 < len(argv) else d
    cell, cols, ground = int(opt("--cell", "400")), int(opt("--cols", "3")), opt("--ground", "#F4F4F5")
    grounds = [ground, "#18181B"] if "--dark" in argv else [ground]
    items = [(f, g) for f in files for g in grounds]
    cols = min(cols * len(grounds), len(items))
    rows = -(-len(items) // cols)
    label = 34
    sheet = Image.new("RGB", (cols * cell, rows * (cell + label)), "white")
    draw = ImageDraw.Draw(sheet)
    try:
        font = ImageFont.truetype("segoeui.ttf", 18)
    except OSError:
        font = ImageFont.load_default()
    for k, (f, g) in enumerate(items):
        x, y = (k % cols) * cell, (k // cols) * (cell + label)
        img = picture(f, cell - 24, cell - 24, g, 0.08).convert("RGB")
        sheet.paste(img, (x + 12, y + 12))
        draw.text((x + 12, y + cell - 4), f.name + (" (dark)" if g != ground else ""), fill="#3F3F46", font=font)
    out = Path(argv[0])
    out.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out)
    print(f"wrote {out}: {len(items)} pictures, {cols} x {rows}")


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    main(sys.argv[1:])
