"""Before and after: two versions of a site or two pictures laid over each other; where they differ, how much, with the changed places framed.
Usage: <old address|folder|picture> <new address|folder|picture> [page.html ...] [--sizes 1440,390] [--out compare]   |   keep <address|folder> [page ...] [--out before]

keep takes the pictures now, to compare after a change: compare before <address>. Differences of a few pixels in letters are not counted.
"""
from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve()
sys.path.insert(0, str(HERE.parents[2] / "_lib"))
sys.path.insert(0, str(HERE.parent))
import webkit as wk  # noqa: E402
from shots import browser, serve  # noqa: E402

PIC = (".png", ".jpg", ".jpeg", ".webp")


def take(src: str, names: list[str], sizes: list[int], out: Path) -> list[Path]:
    from playwright.sync_api import sync_playwright
    p = Path(src)
    if p.is_dir():
        root = serve(p.resolve())
        names = names or [f.relative_to(p).as_posix() for f in sorted(p.rglob("*.html")) if "node_modules" not in f.parts][:12]
    else:
        root, names = src.rstrip("/") + ("/" if names else ""), names or [""]
    out.mkdir(parents=True, exist_ok=True)
    made = []
    with sync_playwright() as pw:
        b = browser(pw)
        for w in sizes:
            ctx = b.new_context(viewport={"width": w, "height": 900}, reduced_motion="reduce")
            for n in names:
                pg = ctx.new_page()
                pg.goto(root + n, wait_until="load", timeout=30_000)
                pg.add_style_tag(content="*,*::before,*::after{animation:none!important;transition:none!important;caret-color:transparent!important}")
                pg.evaluate("async()=>{for(let y=0;y<document.body.scrollHeight;y+=700){scrollTo(0,y);await new Promise(r=>setTimeout(r,30))}scrollTo(0,0)}")
                pg.wait_for_timeout(250)
                f = out / f"{(n or 'index').replace('/', '-').removesuffix('.html')}-{w}.png"
                pg.screenshot(path=str(f), full_page=True)
                made.append(f)
                pg.close()
        b.close()
    return made


def main(argv: list[str]) -> None:
    plain, o = wk.args(argv)
    if len(plain) < 2:
        print(__doc__)
        raise SystemExit(2)
    sizes = [int(x) for x in o.get("sizes", "1440,390").split(",")]
    if plain[0] == "keep":
        out = Path(o.get("out", "before"))
        print(f"kept {len(take(plain[1], plain[2:], sizes, out))} pictures in {out}")
        return
    import cv2
    import numpy as np
    out = Path(o.get("out", "compare"))
    a, b = Path(plain[0]), Path(plain[1])
    out.mkdir(parents=True, exist_ok=True)
    kept = a.is_dir() and any(f.suffix == ".png" for f in a.iterdir()) and not any(a.glob("*.html"))
    if a.suffix.lower() in PIC and b.suffix.lower() in PIC:
        pairs = [(a, b)]
    else:
        old = sorted(a.glob("*.png")) if kept else take(plain[0], plain[2:], sizes, out / "old")
        if kept and "sizes" not in o:
            sizes = sorted({int(f.stem.rsplit("-", 1)[1]) for f in old if f.stem.rsplit("-", 1)[-1].isdigit()}, reverse=True) or sizes
        new = {f.name: f for f in take(plain[1], plain[2:], sizes, out / "new")}
        pairs = [(f, new[f.name]) for f in old if f.name in new]
        for n in sorted({f.name for f in old} ^ set(new)):
            print(f"{n}: only in {'the new' if n in new else 'the old'} one")
    load = lambda f: cv2.imdecode(np.fromfile(f, np.uint8), cv2.IMREAD_COLOR)  # noqa: E731
    changed = 0
    for f, g in pairs:
        x, y = load(f), load(g)
        note = ""
        if x.shape[1] != y.shape[1]:
            x = cv2.resize(x, (y.shape[1], round(x.shape[0] * y.shape[1] / x.shape[1])))
            note = ", other width: scaled"
        h = max(x.shape[0], y.shape[0])
        if x.shape[0] != y.shape[0]:
            note += f", {y.shape[0] - x.shape[0]:+d} px high"
        x, y = (cv2.copyMakeBorder(i, 0, h - i.shape[0], 0, 0, cv2.BORDER_CONSTANT, value=(255, 0, 255)) for i in (x, y))
        d = cv2.absdiff(cv2.GaussianBlur(x, (3, 3), 0), cv2.GaussianBlur(y, (3, 3), 0)).max(2)
        m = (d > 28).astype(np.uint8)
        part = m.mean() * 100
        if part < .005:
            print(f"{g.name}: the same{note}")
            continue
        changed += 1
        spots, _ = cv2.findContours(cv2.dilate(m, np.ones((25, 25), np.uint8)), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        boxes = sorted((cv2.boundingRect(c) for c in spots), key=lambda r: -r[2] * r[3])
        z = y.copy()
        for bx, by, bw, bh in boxes[:40]:
            cv2.rectangle(z, (bx, by), (bx + bw, by + bh), (40, 40, 230), 3)
        to = out / f"diff-{g.stem}.png"
        cv2.imencode(".png", np.hstack([x, np.full((h, 12, 3), 90, np.uint8), z]))[1].tofile(to)
        print(f"{g.name}: {part:.2f} % other{note}; {len(boxes)} places, the largest: " + "; ".join(f"{bw}x{bh} at {bx},{by}" for bx, by, bw, bh in boxes[:4]) + f" -> {to}")
    print(f"\n{changed} of {len(pairs)} differ" + ("; left the old one, right the new one with frames: meant or not?" if changed else ""))


if __name__ == "__main__":
    wk.utf8()
    main(sys.argv[1:])
