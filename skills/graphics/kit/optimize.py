"""Pictures made light for the web or mail: right size, WebP or AVIF, no camera data, several widths with the <picture> lines; whole folders at once.
Usage: <picture|folder> <out folder> [--max 1920] [--format webp|avif|jpg|png|same] [--quality 80] [--widths 480,960,1600] [--under 300]

--under: at most so many KB each (quality goes down step by step, not under 45). SVG is cleaned of editor leftovers. The originals stay. Turned photos are set upright;
place and camera are taken out, the colour profile becomes sRGB.
"""
from __future__ import annotations

import io
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "_lib"))
import webkit as wk  # noqa: E402


def svg(t: str) -> str:
    t = re.sub(r"<!--.*?-->|<\?xml.*?\?>|<!DOCTYPE[^>]*>|<metadata.*?</metadata>|<sodipodi:.*?(?:/>|</sodipodi:[^>]*>)", "", t, flags=re.S)
    t = re.sub(r'\s(?:inkscape|sodipodi|serif|sketch|xmlns:(?:inkscape|sodipodi|serif|sketch|rdf|cc|dc))(?::[\w-]+)?="[^"]*"', "", t)
    t = re.sub(r"(\d+\.\d{3})\d+", r"\1", t)
    return re.sub(r">\s+<", "><", t).strip() if "<text" not in t else t.strip()


def main(argv: list[str]) -> None:
    plain, o = wk.args(argv)
    if len(plain) < 2:
        print(__doc__)
        raise SystemExit(2)
    from PIL import Image, ImageCms, ImageOps
    src, out = Path(plain[0]), Path(plain[1])
    files = sorted(f for f in src.rglob("*") if f.suffix.lower() in (".jpg", ".jpeg", ".png", ".webp", ".avif", ".gif", ".bmp", ".tif", ".tiff", ".svg") and out.resolve() not in f.resolve().parents) if src.is_dir() else [src]
    if not files:
        raise SystemExit("no pictures there")
    if out.resolve() == (src if src.is_dir() else src.parent).resolve():
        raise SystemExit("another folder for the results: the originals stay")
    before = after = 0
    lines = []
    for f in files:
        rel = f.relative_to(src) if src.is_dir() else Path(f.name)
        (out / rel).parent.mkdir(parents=True, exist_ok=True)
        size = f.stat().st_size
        before += size
        if f.suffix.lower() == ".svg":
            t = svg(f.read_text(encoding="utf-8"))
            (out / rel).write_text(t, encoding="utf-8")
            after += len(t.encode())
            print(f"{rel}: {size // 1024} -> {len(t.encode()) // 1024} KB")
            continue
        im = Image.open(f)
        if getattr(im, "is_animated", False):
            (out / rel).write_bytes(f.read_bytes())
            after += size
            print(f"{rel}: moving, copied as it is (as a video it would be a tenth)")
            continue
        im = ImageOps.exif_transpose(im)
        if icc := im.info.get("icc_profile"):
            try:
                im = ImageCms.profileToProfile(im, ImageCms.ImageCmsProfile(io.BytesIO(icc)), ImageCms.createProfile("sRGB"), outputMode="RGBA" if "A" in im.getbands() else "RGB")
            except ImageCms.PyCMSError:
                pass
        clear = "A" in im.getbands() or "transparency" in im.info
        im = im.convert("RGBA" if clear else "RGB")
        fmt = o.get("format", "webp")
        fmt = {"jpeg": "jpg", "bmp": "png", "tif": "jpg", "tiff": "jpg"}.get(e := f.suffix.lower()[1:], e) if fmt == "same" else fmt
        if fmt == "jpg" and clear:
            im = Image.alpha_composite(Image.new("RGBA", im.size, "white"), im).convert("RGB")
        widths = [int(w) for w in o["widths"].split(",") if int(w) < im.width] or [im.width] if o.get("widths") else [min(im.width, int(o.get("max", 1920)))]
        made = []
        for w in widths:
            x = im if w == im.width else im.resize((w, round(im.height * w / im.width)), Image.LANCZOS)
            q = int(o.get("quality", 60 if fmt == "avif" else 80))
            while True:
                b = io.BytesIO()
                x.save(b, {"jpg": "JPEG", "webp": "WEBP", "avif": "AVIF", "png": "PNG"}[fmt], **({"optimize": True} if fmt == "png" else {"quality": q, **({"method": 6} if fmt == "webp" else {"progressive": True, "optimize": True} if fmt == "jpg" else {})}))
                if not o.get("under") or b.tell() <= int(o["under"]) * 1024 or q <= 45 or fmt == "png":
                    break
                q -= 7
            to = out / rel.with_name(rel.stem + (f"-{w}" if o.get("widths") else "") + "." + fmt)
            to.write_bytes(b.getvalue())
            after += b.tell()
            made.append((to, w, x.height, b.tell()))
        print(f"{rel}: {im.width}x{im.height} {size // 1024} KB -> " + ", ".join(f"{w}x{h} {n // 1024} KB" for _, w, h, n in made) + (f" OVER {o['under']} KB" if o.get("under") and made[-1][3] > int(o["under"]) * 1024 else ""))
        if o.get("widths"):
            big = made[-1]
            lines.append(f'<img src="{big[0].relative_to(out).as_posix()}" srcset="' + ", ".join(f"{t.relative_to(out).as_posix()} {w}w" for t, w, *_ in made) + f'" sizes="(max-width: 700px) 100vw, 50vw" width="{big[1]}" height="{big[2]}" alt="[[what it shows]]" loading="lazy" decoding="async">')
    print(f"\n{len(files)} pictures, {before / 1e6:.1f} -> {after / 1e6:.1f} MB in {out}" + ("\n" + "\n".join(lines) if lines else ""))


if __name__ == "__main__":
    wk.utf8()
    main(sys.argv[1:])
