"""Can everybody use the page? Names of controls, contrast as it is drawn, headings, labels, keyboard way with visible focus, traps, zoom, moving things, language.
Usage: <address | folder | .html file> [page.html ...] [--dark] [--phone]

Measured in a real browser: WCAG 2.2 A and AA as far as a machine can see it (about half). Each fault with the element, the rule and what repairs it.
"""
from __future__ import annotations

import sys
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve()
sys.path.insert(0, str(HERE.parents[2] / "_lib"))
sys.path.insert(0, str(HERE.parent))
import webkit as wk  # noqa: E402
from shots import browser, serve  # noqa: E402

LOOK = r"""() => {
 const out = [], seen = e => { const r = e.getBoundingClientRect(), s = getComputedStyle(e); return r.width > 0 && r.height > 0 && s.visibility !== 'hidden' && +s.opacity > .05 && !e.closest('[aria-hidden=true],[hidden],[inert]'); };
 const tag = e => { const c = e.classList.length ? '.' + e.classList[0] : ''; return '<' + e.tagName.toLowerCase() + (e.id ? '#' + e.id : c) + '>' + (e.textContent.trim() ? ` "${e.textContent.trim().replace(/\s+/g, ' ').slice(0, 32)}"` : e.getAttribute('src') ? ' ' + e.getAttribute('src').slice(-40) : e.name ? ` ${e.name}` : ''); };
 const add = (rule, e, fix) => out.push([rule, e ? tag(e) : '', fix]);
 const byId = v => (v || '').split(/\s+/).map(i => document.getElementById(i)).filter(Boolean).map(e => e.textContent).join(' ').trim();
 const name = e => (byId(e.getAttribute('aria-labelledby')) || e.getAttribute('aria-label') || (e.labels && [...e.labels].map(l => l.textContent).join(' ').trim()) || (/IMG|AREA/.test(e.tagName) || e.type === 'image' ? e.alt : '') || (/^(submit|button|reset)$/.test(e.type) && e.tagName === 'INPUT' ? e.value || e.type : '') || (/A|BUTTON|SUMMARY/.test(e.tagName) || e.getAttribute('role') ? (e.textContent.trim() || [...e.querySelectorAll('img[alt],svg title,[aria-label]')].map(x => x.alt || x.textContent || x.getAttribute('aria-label')).join(' ').trim()) : '') || e.title || '').trim();
 const h = document.documentElement; if (!h.lang) add('3.1.1 language', null, 'html lang=".."');
 if (!document.title.trim()) add('2.4.2 title', null, '<title>');
 const vp = document.querySelector('meta[name=viewport]'); if (vp && /user-scalable\s*=\s*(no|0)|maximum-scale\s*=\s*1(\.0)?\b/.test(vp.content)) add('1.4.4 zoom is forbidden', null, 'take user-scalable / maximum-scale out of the viewport line');
 for (const i of document.images) if (seen(i) && !i.hasAttribute('alt') && i.getAttribute('role') !== 'presentation') add('1.1.1 picture without alt', i, 'alt="what it shows", or alt="" for decoration');
 for (const s of document.querySelectorAll('svg[role=img]')) if (seen(s) && !s.getAttribute('aria-label') && !s.querySelector('title') && !s.getAttribute('aria-labelledby')) add('1.1.1 drawing without a name', s, 'aria-label, or aria-hidden="true" for decoration');
 for (const e of document.querySelectorAll('a[href],button,summary,[role=button],[role=link],[role=tab],[role=switch],[role=checkbox]')) if (seen(e) && !name(e)) add('4.1.2 control without a name', e, 'aria-label="what it does"');
 for (const e of document.querySelectorAll('input:not([type=hidden]):not([type=submit]):not([type=button]):not([type=reset]),select,textarea')) if (seen(e) && !name(e)) add('1.3.1 field without a label', e, '<label for> beside it' + (e.placeholder ? ' (a placeholder is none)' : ''));
 for (const e of document.querySelectorAll('div[onclick],span[onclick],[role=button]:not(button)')) if (seen(e) && e.tabIndex < 0) add('2.1.1 only for the mouse', e, 'a real <button>');
 for (const e of document.querySelectorAll('[tabindex]')) if (e.tabIndex > 0) add('2.4.3 tabindex over 0', e, 'tabindex="0" and the right order in the page');
 const ids = {}; for (const e of document.querySelectorAll('[id]')) (ids[e.id] ||= []).push(e); for (const k in ids) if (ids[k].length > 1 && document.querySelector(`[for="${CSS.escape(k)}"],[aria-labelledby~="${CSS.escape(k)}"],[aria-controls~="${CSS.escape(k)}"],[aria-describedby~="${CSS.escape(k)}"]`)) add('4.1.1 the same id twice', ids[k][1], k);
 for (const a of ['aria-labelledby', 'aria-describedby', 'aria-controls']) for (const e of document.querySelectorAll(`[${a}]`)) if (seen(e) && !(e.getAttribute('aria-expanded') === 'false') && e.getAttribute(a).split(/\s+/).some(i => i && !document.getElementById(i))) add('1.3.1 ' + a + ' points nowhere', e, e.getAttribute(a));
 const hs = [...document.querySelectorAll('h1,h2,h3,h4,h5,h6')].filter(seen); let last = 0; for (const e of hs) { const n = +e.tagName[1]; if (last && n > last + 1) add('1.3.1 heading level left out', e, `h${last} is followed by h${n}`); last = n; }
 if (!hs.some(e => e.tagName === 'H1')) add('2.4.6 no h1', null, 'one heading that names the page');
 if (!document.querySelector('main,[role=main]')) add('1.3.1 no <main>', null, 'landmarks: header, nav, main, footer');
 const words = {}; for (const a of document.querySelectorAll('a[href]')) if (seen(a)) { const n = name(a).toLowerCase(); if (/^(here|click here|more|read more|buraya|tıkla(yın)?|devamı|hier|mehr|ici|plus|aqui|mais)$/.test(n)) add('2.4.4 link says nothing by itself', a, 'name what it leads to'); }
 for (const v of document.querySelectorAll('video[autoplay]:not([muted]),audio[autoplay]')) add('1.4.2 sound starts by itself', v, 'no autoplay, or muted with a button');
 for (const v of document.querySelectorAll('video')) if (seen(v) && !v.muted && !v.querySelector('track')) add('1.2.2 video without subtitles', v, '<track kind="captions">');
 for (const f of document.querySelectorAll('iframe')) if (seen(f) && !f.title) add('4.1.2 frame without a title', f, 'title=".."');
 const cv = document.createElement('canvas').getContext('2d', {willReadFrequently: true}); const px = c => { cv.clearRect(0, 0, 1, 1); cv.fillStyle = '#000'; cv.fillStyle = c; cv.fillRect(0, 0, 1, 1); const d = cv.getImageData(0, 0, 1, 1).data; return [d[0], d[1], d[2], d[3] / 255]; };
 const over = (a, b) => [0, 1, 2].map(i => a[i] * a[3] + b[i] * (1 - a[3])).concat(1), lum = c => { const f = c.slice(0, 3).map(v => (v /= 255) <= .04045 ? v / 12.92 : ((v + .055) / 1.055) ** 2.4); return .2126 * f[0] + .7152 * f[1] + .0722 * f[2]; };
 const pics = [...document.querySelectorAll('img,svg,video,canvas,picture')].filter(e => seen(e) || e.closest('[aria-hidden=true]')).map(e => [e, e.getBoundingClientRect()]).filter(([, r]) => r.width > 200 && r.height > 80);
 const said = new Set(); const w = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT); let n, unsure = 0;
 while (n = w.nextNode()) { if (!n.textContent.trim()) continue; const e = n.parentElement; if (!e || /SCRIPT|STYLE|NOSCRIPT|OPTION/.test(e.tagName) || !seen(e) || e.closest(':disabled,[aria-disabled=true]')) continue; const s = getComputedStyle(e); const st = []; let pic = false, fade = 1; for (let p = e; p; p = p.parentElement) { const q = getComputedStyle(p); fade *= +q.opacity; const c = px(q.backgroundColor); if (q.backgroundImage !== 'none') pic = true; if (c[3]) st.push(c); if (c[3] === 1 || pic) break; } const r = e.getBoundingClientRect(), mx = r.x + r.width / 2, my = r.y + r.height / 2; if (pic || pics.some(([q, b]) => !q.contains(e) && b.left < mx && b.right > mx && b.top < my && b.bottom > my)) { unsure++; continue; }
  let bg = [255, 255, 255, 1]; if (matchMedia('(prefers-color-scheme: dark)').matches && /dark/.test(getComputedStyle(h).colorScheme)) bg = [18, 18, 18, 1]; for (const c of st.reverse()) bg = over(c, bg); let fg = px(s.color); fg = over([fg[0], fg[1], fg[2], fg[3] * fade], bg); const a = lum(fg), b = lum(bg), k = (Math.max(a, b) + .05) / (Math.min(a, b) + .05), size = parseFloat(s.fontSize), big = size >= 24 || size >= 18.66 && +s.fontWeight >= 700; if (k < (big ? 3 : 4.5)) { const key = s.color + bg + (big ? 1 : 0); if (!said.has(key)) { said.add(key); const hx = c => '#' + c.slice(0, 3).map(v => Math.round(v).toString(16).padStart(2, '0')).join(''); add('1.4.3 contrast', e, `${k.toFixed(1)} : 1 (${hx(fg)} on ${hx(bg)}), needs ${big ? 3 : 4.5}`); } } }
 return {out, unsure}; }"""
FOCUS = r"""() => { const e = document.activeElement; if (!e || e === document.body) return null; const s = getComputedStyle(e), r = e.getBoundingClientRect(); const k = [s.outlineStyle === 'none' ? '' : s.outlineStyle + s.outlineWidth, s.boxShadow, s.borderColor, s.backgroundColor, s.textDecorationLine, s.color].join('|');
 if (!e.dataset.a11yn) e.dataset.a11yn = String(window.__n = (window.__n || 0) + 1); e.dataset.a11yf ||= k; return {n: e.dataset.a11yn, t: '<' + e.tagName.toLowerCase() + (e.id ? '#' + e.id : e.classList[0] ? '.' + e.classList[0] : '') + '> "' + (e.textContent.trim() || e.getAttribute('aria-label') || e.name || '').replace(/\s+/g, ' ').slice(0, 30) + '"', off: r.width < 2 || r.right < 0 || r.bottom < 0 || r.x > innerWidth, frame: e.tagName === 'IFRAME', parts: /date|time|month|week/.test(e.type || '') || /VIDEO|AUDIO/.test(e.tagName)}; }"""
SHOWN = r"""() => { document.activeElement.blur(); const bad = []; for (const e of document.querySelectorAll('[data-a11yf]')) { const s = getComputedStyle(e), k = [s.outlineStyle === 'none' ? '' : s.outlineStyle + s.outlineWidth, s.boxShadow, s.borderColor, s.backgroundColor, s.textDecorationLine, s.color].join('|'); if (k === e.dataset.a11yf) bad.push('<' + e.tagName.toLowerCase() + (e.classList[0] ? '.' + e.classList[0] : '') + '> "' + (e.textContent.trim() || e.name || '').slice(0, 28) + '"'); } return bad; }"""


def main(argv: list[str]) -> None:
    flags = {f for f in ("--dark", "--phone") if f in argv}
    plain, _ = wk.args([a for a in argv if a not in flags])
    if not plain:
        print(__doc__)
        raise SystemExit(2)
    x, p = plain[0], Path(plain[0])
    if p.is_file():
        urls = [serve(p.resolve().parent) + p.name]
    elif p.is_dir():
        root = serve(p.resolve())
        urls = [root + n for n in (plain[1:] or [f.relative_to(p).as_posix() for f in sorted(p.rglob("*.html")) if "node_modules" not in f.parts][:10])]
    else:
        urls = [x, *(x.rstrip("/") + "/" + n for n in plain[1:])]
    from playwright.sync_api import sync_playwright
    total = 0
    with sync_playwright() as pw:
        b = browser(pw)
        ctx = b.new_context(viewport={"width": 390, "height": 844} if "--phone" in flags else {"width": 1280, "height": 900}, color_scheme="dark" if "--dark" in flags else "light", reduced_motion="reduce")
        for u in urls:
            pg = ctx.new_page()
            pg.goto(u, wait_until="load", timeout=30_000)
            pg.add_style_tag(content="*{transition:none!important;scroll-behavior:auto!important}")
            pg.wait_for_timeout(400)
            r = pg.evaluate(LOOK)
            by = defaultdict(list)
            for rule, e, fix in r["out"]:
                by[rule].append((e, fix))
            way, trap = [], ""
            for _ in range(80):
                pg.keyboard.press("Tab")
                f = pg.evaluate(FOCUS)
                if not f or f["frame"]:
                    break
                if way and f["parts"] and f["n"] == way[-1]["n"]:
                    continue  # day, month, year and the calendar button of one field
                if any(f["n"] == w["n"] for w in way):
                    if way[-1]["n"] == f["n"] or (len(way) > 3 and f["n"] == way[-2]["n"]):
                        trap = f["t"]
                    break
                way.append(f)
            for t in pg.evaluate(SHOWN) if way else []:
                by["2.4.7 focus is not visible"].append((t, ":focus-visible{outline:2px solid ..;outline-offset:2px}"))
            for w in way:
                if w["off"] and w is not way[0]:
                    by["2.4.11 focus goes where nothing is seen"].append((w["t"], "closed menus: hidden or inert"))
            if trap:
                by["2.1.2 the keyboard does not get away"].append((trap, "Tab and Escape must lead out"))
            pg.set_viewport_size({"width": 320, "height": 700})
            pg.wait_for_timeout(150)
            if (w := pg.evaluate("document.documentElement.scrollWidth")) > 322:
                by["1.4.10 at 400 % zoom (320 px) it scrolls sideways"].append(("", f"{w} px wide"))
            n = sum(map(len, by.values()))
            total += n
            print(f"\n{u}: {n or 'no'} faults; {len(way)} stops by keyboard" + (f"; {r['unsure']} texts stand on pictures or gradients: look at their contrast" if r["unsure"] else ""))
            for rule, rows in sorted(by.items(), key=lambda k: -len(k[1])):
                print(f"- {rule} ({len(rows)})")
                for e, fix in rows[:4]:
                    print(f"    {e}  -> {fix}" if e else f"    {fix}")
                if len(rows) > 4:
                    print(f"    ... {len(rows) - 4} more")
            pg.close()
        b.close()
    print("\nA machine sees about half. By hand: does the order make sense read aloud, do alt texts say the right thing, can the main task be done with the keyboard alone.")
    raise SystemExit(1 if total else 0)


if __name__ == "__main__":
    wk.utf8()
    main(sys.argv[1:])
