"""Pictures for the app stores from plain screenshots: each in a phone with its sentence above it, in the exact sizes the stores take.
Usage: <out folder> "shot1.png|The sentence" "shot2.png|Another" [--brand "#hex"] [--ink "#hex"] [--sizes iphone,ipad,phone,tablet] [--font "Inter"]

iphone 1320x2868, ipad 2064x2752, phone 1080x1920 (Google Play), tablet 1920x1200; and feature.png 1024x500 with --name and --line. The sentence says what
the user gets, at most 7 words; the first two pictures decide. Only real screens of the app: the stores refuse others.
"""
from __future__ import annotations

import base64
import html
import sys
from pathlib import Path

HERE = Path(__file__).resolve()
sys.path.insert(0, str(HERE.parents[2] / "_lib"))
sys.path.insert(0, str(HERE.parents[2] / "web-design" / "kit"))
import webkit as wk  # noqa: E402
from colours import hexed, ratio, readable, rgb, shade  # noqa: E402

SIZES = {"iphone": (1320, 2868), "ipad": (2064, 2752), "phone": (1080, 1920), "tablet": (1920, 1200)}


def main(argv: list[str]) -> None:
    plain, o = wk.args(argv)
    if len(plain) < 2:
        print(__doc__)
        raise SystemExit(2)
    from playwright.sync_api import sync_playwright
    out = Path(plain[0])
    out.mkdir(parents=True, exist_ok=True)
    brand = rgb(o.get("brand", "#2f6fed"))
    ink = rgb(o["ink"]) if o.get("ink") else rgb("#ffffff") if ratio(brand, rgb("#ffffff")) >= 3 else rgb("#141414")
    ground, low = hexed(readable(brand, ink)), hexed(shade(readable(brand, ink), 0.3 if ink[0] > 0.5 else 0.85))
    shots, notes = [], []
    for x in plain[1:]:
        f, _, line = x.partition("|")
        if not Path(f).is_file():
            raise SystemExit(f"{f} is not there")
        if len(line.split()) > 7:
            notes.append(f'"{line}": over 7 words, small in the store')
        shots.append((f"data:image/{'png' if f.endswith('.png') else 'jpeg'};base64,{base64.b64encode(Path(f).read_bytes()).decode()}", line.strip()))
    font = html.escape(o.get("font", "Inter")) + ",'Segoe UI',system-ui,sans-serif"
    made = []
    with sync_playwright() as pw:
        try:
            b = pw.chromium.launch()
        except Exception:  # noqa: BLE001
            b = pw.chromium.launch(channel="msedge")
        page = b.new_page()

        def shoot(w, h, body, name):
            page.set_viewport_size({"width": w, "height": h})
            page.set_content(f"<style>*{{box-sizing:border-box;margin:0}}body{{width:{w}px;height:{h}px;overflow:hidden;background:linear-gradient(170deg,{ground},{low});color:{hexed(ink)};font-family:{font}}}</style>{body}", wait_until="load")
            page.screenshot(path=str(out / name))
            made.append(name)
        for size in [s.strip() for s in o.get("sizes", "iphone,phone").split(",")]:
            if size not in SIZES:
                raise SystemExit(f"{size}: known sizes are {', '.join(SIZES)}")
            w, h = SIZES[size]
            for n, (src, line) in enumerate(shots, 1):
                if w > h:
                    body = f'<div style="display:grid;grid-template-columns:1fr auto;align-items:center;height:100%;padding:0 {w * .07}px;gap:{w * .05}px"><h1 style="font-size:{w * .05}px;line-height:1.12;text-wrap:balance">{html.escape(line)}</h1><img src="{src}" style="height:{h * .86}px;border-radius:{h * .04}px;border:{h * .012}px solid #14161a;box-shadow:0 {h * .03}px {h * .08}px #0006"></div>'
                else:
                    body = (f'<h1 style="height:{h * .2}px;display:grid;place-items:center;padding:{h * .03}px {w * .08}px 0;text-align:center;font-size:{w * .078}px;line-height:1.12;letter-spacing:-.02em;text-wrap:balance">{html.escape(line)}</h1>'
                            f'<img src="{src}" style="display:block;margin:{h * .025}px auto 0;width:{w * (.62 if size == "ipad" else .78)}px;border-radius:{w * .085}px;border:{w * .016}px solid #14161a;box-shadow:0 {w * .03}px {w * .09}px #0006">')
                shoot(w, h, body, f"{size}-{n}.png")
        if o.get("name"):
            shoot(1024, 500, f'<div style="display:grid;grid-template-columns:1fr 330px;height:100%;align-items:center;padding:0 0 0 64px"><div><h1 style="font-size:68px;line-height:1.05">{html.escape(o["name"])}</h1><p style="margin-top:16px;font-size:30px;line-height:1.3">{html.escape(o.get("line", shots[0][1]))}</p></div>'
                  f'<img src="{shots[0][0]}" style="width:250px;margin-top:150px;rotate:6deg;border-radius:30px;border:6px solid #14161a;box-shadow:0 20px 50px #0006"></div>', "feature.png")
        b.close()
    print(f"{len(made)} pictures in {out}: {', '.join(made)}" + ("\n- " + "\n- ".join(notes) if notes else ""))


if __name__ == "__main__":
    wk.utf8()
    main(sys.argv[1:])
