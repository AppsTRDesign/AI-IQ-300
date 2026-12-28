"""Pages at computer, tablet and phone size in a real browser: pictures on one sheet, and what is measurably wrong (scroll, cut text, errors, small targets).
Usage: <folder | http://address> [page.html more.html ...] [--out shots] [--sizes 1440,820,390] [--dark] [--full] [--each]

A folder is served by itself on a free port and every .html in it is opened (first 12). Writes <out>/sheet.png (--each: one picture per
page and size too), and prints the faults page by page with the element they belong to. Look at sheet.png with inspect_media.
"""
from __future__ import annotations

import functools
import http.server
import io
import sys
import threading
from pathlib import Path

MEASURE = r"""() => {
  const out = [], name = e => e.tagName.toLowerCase() + (e.id ? '#' + e.id : e.classList.length ? '.' + [...e.classList].slice(0, 2).join('.') : '') + (e.textContent.trim() ? ` "${e.textContent.trim().replace(/\s+/g, ' ').slice(0, 30)}"` : '');
  const W = document.documentElement.clientWidth, inScroller = e => { for (let p = e.parentElement; p; p = p.parentElement) { const o = getComputedStyle(p); if (/auto|scroll|hidden|clip/.test(o.overflowX) && p !== document.body && p !== document.documentElement) return true; if (o.position === 'fixed') return true; } return false; };
  if (document.documentElement.scrollWidth > W + 1) { const wide = [...document.body.querySelectorAll('*')].filter(e => { const r = e.getBoundingClientRect(); return r.width && r.right > W + 1 && !inScroller(e) && getComputedStyle(e).position !== 'fixed'; }); out.push(`scrolls sideways by ${document.documentElement.scrollWidth - W}px: ` + (wide.slice(-2).map(name).join(', ') || '?')); }
  for (const e of document.querySelectorAll('h1,h2,h3,p,a,button,td,th,label,b,span')) { const s = getComputedStyle(e); if (e.clientWidth > 1 && e.scrollWidth > e.clientWidth + 2 && s.overflowX === 'hidden' && s.textOverflow !== 'ellipsis' && !/inset/.test(s.clipPath)) out.push('cut text: ' + name(e)); }
  for (const i of document.images) if (i.complete && !i.naturalWidth && i.getAttribute('src')) out.push('picture does not load: ' + i.getAttribute('src'));
  if (W < 500) { const small = [...document.querySelectorAll('a,button,input,select,summary')].filter(e => { const r = e.getBoundingClientRect(), s = getComputedStyle(e); if (!r.width || s.visibility === 'hidden' || +s.opacity === 0 || s.position === 'absolute' && r.width < 3 || e.closest('p,li,td,dd,figcaption,h3,label,.skip')) return false; return r.height < 32 || r.width < 24; }); if (small.length) out.push(`${small.length} touch target(s) under 32px: ` + small.slice(0, 4).map(name).join(', ')); }
  return out; }"""


def serve(folder: Path) -> str:
    class Quiet(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a):
            pass
    s = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=str(folder)))
    threading.Thread(target=s.serve_forever, daemon=True).start()
    return f"http://127.0.0.1:{s.server_address[1]}/"


def browser(p):
    """Playwright's own Chromium, else the computer's Chrome or Edge."""
    last = None
    for kw in ({}, {"channel": "chrome"}, {"channel": "msedge"}):
        try:
            return p.chromium.launch(**kw)
        except Exception as e:  # noqa: BLE001
            last = e
    raise SystemExit(f"no browser to open: {str(last)[:200]}\ninstall one: python -m playwright install chromium")


def main(argv: list[str]) -> int:
    if not argv or argv[0].startswith("-"):
        print(__doc__)
        return 2
    from PIL import Image, ImageDraw
    from playwright.sync_api import sync_playwright

    def opt(n, d):
        return argv[argv.index(n) + 1] if n in argv and argv.index(n) + 1 < len(argv) else d
    sizes = [int(x) for x in opt("--sizes", "1440,820,390").split(",")]
    out = Path(opt("--out", "shots"))
    out.mkdir(parents=True, exist_ok=True)
    taken = {opt("--out", ""), opt("--sizes", "")}
    pages = [a for a in argv[1:] if not a.startswith("--") and a not in taken]
    root = Path(argv[0])
    if root.is_file():
        pages, root = [root.name], root.parent
    if root.is_dir():
        pages = pages or [f.relative_to(root).as_posix() for f in sorted(root.rglob("*.html")) if "node_modules" not in f.parts][:12]
        base = serve(root.resolve())
    else:
        base, pages = argv[0].rstrip("/") + "/", pages or [""]
    cells, faults = [], 0
    with sync_playwright() as p:
        b = browser(p)
        for w in sizes:
            ctx = b.new_context(viewport={"width": w, "height": 900 if w > 500 else 844}, color_scheme="dark" if "--dark" in argv else "light", has_touch=w < 900, reduced_motion="reduce")
            for name in pages:
                page, said = ctx.new_page(), []
                page.on("pageerror", lambda e, s=said: s.append("script error: " + str(e).splitlines()[0][:160]))
                page.on("console", lambda m, s=said: s.append("console: " + m.text[:160]) if m.type == "error" and "Failed to load resource" not in m.text else None)
                page.on("response", lambda r, s=said: s.append(f"{r.status}: {r.url[:120]}") if r.status >= 400 and not r.url.endswith("favicon.ico") else None)
                try:
                    page.goto(base + name, wait_until="load", timeout=30_000)
                    page.wait_for_timeout(250)
                    if "--full" in argv:  # lazy pictures and what appears while scrolling
                        page.evaluate("async()=>{for(let y=0;y<document.body.scrollHeight;y+=700){scrollTo(0,y);await new Promise(r=>setTimeout(r,40))}scrollTo(0,0)}")
                    said += page.evaluate(MEASURE)
                    img = Image.open(io.BytesIO(page.screenshot(full_page="--full" in argv))).convert("RGB")
                    if "--each" in argv:
                        img.save(out / f"{(name or 'index').replace('/', '-').removesuffix('.html')}-{w}.png")
                    cells.append((f"{name or base} · {w}px", img))
                except Exception as e:  # noqa: BLE001
                    said.append("does not open: " + str(e).splitlines()[0][:160])
                for s in dict.fromkeys(said):
                    print(f"{name or '/'} @{w}: {s}")
                    faults += 1
                page.close()
            ctx.close()
        b.close()
    if cells:
        cols = min(len(pages), 4) if len(pages) > 1 else len(cells)
        cw = max(280, min(560, 1900 // cols))
        thumbs = [(t, i.resize((cw, max(1, round(i.height * cw / i.width))))) for t, i in cells]
        thumbs = [(t, i.crop((0, 0, cw, min(i.height, 1700)))) for t, i in thumbs]
        rows = [thumbs[i:i + cols] for i in range(0, len(thumbs), cols)]
        sheet = Image.new("RGB", (cols * (cw + 16) + 16, sum(max(i.height for _, i in r) + 40 for r in rows) + 16), "#8b9094")
        y, d = 16, ImageDraw.Draw(sheet)
        for r in rows:
            for n, (t, i) in enumerate(r):
                d.text((16 + n * (cw + 16), y), t, fill="#ffffff")
                sheet.paste(i, (16 + n * (cw + 16), y + 16))
            y += max(i.height for _, i in r) + 40
        sheet.save(out / "sheet.png")
        print(f"{len(cells)} pictures on {out / 'sheet.png'}")
    print(f"{faults} thing(s) to look at" if faults else "nothing measurable is wrong")
    return 1 if faults else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    sys.exit(main(sys.argv[1:]))
