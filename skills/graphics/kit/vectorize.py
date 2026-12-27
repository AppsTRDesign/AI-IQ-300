"""A raster logo or drawing (PNG / JPG) turned into a clean SVG, its colours kept, for sharp printing and a brand pack.
Usage: <in.png> <out.svg> [--colours 8] [--detail low|mid|high] [--bw]

The picture's colours are first reduced to --colours (flat areas, no noise), then traced with vtracer; --bw traces in black and white.
Prints the size of the SVG and the number of paths: a photo gives thousands (it is no logo: keep it as a picture).
"""
from __future__ import annotations

import re
import sys
import tempfile
from pathlib import Path


def main(argv: list[str]) -> None:
    if len(argv) < 2:
        print(__doc__)
        raise SystemExit(2)
    import vtracer
    from PIL import Image

    def opt(k, d):
        return argv[argv.index(k) + 1] if k in argv and argv.index(k) + 1 < len(argv) else d
    src, out = Path(argv[0]), Path(argv[1])
    n, detail = int(opt("--colours", "8")), opt("--detail", "mid")
    img = Image.open(src).convert("RGBA")
    if max(img.size) > 1600:
        img.thumbnail((1600, 1600))
    flat = Image.new("RGBA", img.size, (255, 255, 255, 0))
    rgb = img.convert("RGB").quantize(colors=max(2, n), method=Image.Quantize.MEDIANCUT).convert("RGB")
    flat.paste(rgb, mask=img.split()[3])
    with tempfile.TemporaryDirectory() as tmp:
        mid = Path(tmp) / "flat.png"
        flat.save(mid)
        speck, prec = {"low": (12, 5), "mid": (6, 6), "high": (2, 8)}.get(detail, (6, 6))
        conf = dict(hierarchical="stacked", mode="spline", filter_speckle=speck, color_precision=prec, layer_difference=16, corner_threshold=60,
                    length_threshold=4.0, splice_threshold=45, path_precision=3, max_colors=max(2, n))
        if "--bw" in argv:
            conf["clustering"] = "binary"
        if hasattr(vtracer, "convert_image_to_svg_py"):  # the other vtracer package
            conf.pop("max_colors")
            conf.pop("clustering", None)
            vtracer.convert_image_to_svg_py(str(mid), str(out), colormode="binary" if "--bw" in argv else "color", **conf)
        else:
            vtracer.convert_file(str(mid), str(out), vtracer.Config(**conf))
    text = out.read_text(encoding="utf-8")
    paths = len(re.findall(r"<path", text))
    print(f"wrote {out}: {paths} paths, {len(text) // 1024} KB" + (" - many paths: this is a photo more than a logo" if paths > 1500 else ""))


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    main(sys.argv[1:])
