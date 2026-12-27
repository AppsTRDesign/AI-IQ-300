"""Every file a logo is needed as, from one SVG (or a large PNG), in one step: for the web, phones, social media and print.
Usage: <logo.svg> <out folder> [--name "Brand"] [--colour "#1F4E79"] [--ground "#FFFFFF"]

Writes logo.png (1024 px, see-through), logo-512.png, icon-512.png and icon-192.png (square, padded, on the brand colour for phone
home screens), apple-touch-icon.png (180), favicon.ico (16/32/48), favicon-32.png, og-image.png (1200x630 for link previews: the logo
on --ground), and site.webmanifest; prints the <head> lines that use them. --colour is the icon ground (left out: white).
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from _render import picture  # noqa: E402


def main(argv: list[str]) -> None:
    if len(argv) < 2:
        print(__doc__)
        raise SystemExit(2)

    def opt(k, d=None):
        return argv[argv.index(k) + 1] if k in argv and argv.index(k) + 1 < len(argv) else d
    src, out = Path(argv[0]), Path(argv[1])
    if not src.is_file():
        raise SystemExit(f"no file {src}")
    out.mkdir(parents=True, exist_ok=True)
    name, colour, ground = opt("--name", src.stem), opt("--colour", "#FFFFFF"), opt("--ground", "#FFFFFF")
    made = []

    def save(img, fname):
        img.save(out / fname)
        made.append(fname)
    save(picture(src, 1024), "logo.png")
    save(picture(src, 512, 512, None, 0.04), "logo-512.png")
    icon = picture(src, 512, 512, colour, 0.16)
    save(icon, "icon-512.png")
    save(icon.resize((192, 192)), "icon-192.png")
    save(picture(src, 180, 180, colour, 0.14).convert("RGB"), "apple-touch-icon.png")
    fav = picture(src, 256, 256, None, 0.02)
    fav.save(out / "favicon.ico", sizes=[(16, 16), (32, 32), (48, 48)])
    made.append("favicon.ico")
    save(fav.resize((32, 32)), "favicon-32.png")
    save(picture(src, 1200, 630, ground, 0.22).convert("RGB"), "og-image.png")
    (out / "site.webmanifest").write_text(json.dumps({
        "name": name, "short_name": name[:12], "icons": [{"src": "icon-192.png", "sizes": "192x192", "type": "image/png"},
                                                         {"src": "icon-512.png", "sizes": "512x512", "type": "image/png", "purpose": "any maskable"}],
        "theme_color": colour, "background_color": colour, "display": "standalone"}, ensure_ascii=False, indent=2), encoding="utf-8")
    made.append("site.webmanifest")
    print(f"wrote {len(made)} files in {out}: " + ", ".join(made))
    rel = out.name
    print("<head> lines:\n"
          f'<link rel="icon" href="{rel}/favicon.ico" sizes="48x48">\n<link rel="icon" type="image/png" href="{rel}/favicon-32.png">\n'
          f'<link rel="apple-touch-icon" href="{rel}/apple-touch-icon.png">\n<link rel="manifest" href="{rel}/site.webmanifest">\n'
          f'<meta property="og:image" content="{rel}/og-image.png">\n<meta name="theme-color" content="{colour}">')


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    main(sys.argv[1:])
