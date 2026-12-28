"""Ready moving parts, drawn in any size with a see-through ground: titles, name bars, price tags, lists, chats, calls to action, word captions, wipes, grounds, stick figures.
Usage: list [kind] [--json]  |  show <part>
       make <part> <out.webm> [--size 9:16|16:9|1:1|4:5|WxH] [--theme night] [--accent #ff5500] [--seconds 4] [--place top|middle|bottom] [--lang tr] [--fps 30] [--<field> "text"]...
       captions <words.json> <out.webm> [--style caption-pop|caption-box|caption-clean] [--size 9:16] [--theme volt]   (words.json: subtitles hear ... --words)
       still <part> <out.png> [--at 1.5] ...   one frame, to look at first

The file is a layer: edit_video add_clips {"type": "video", "src": out, "start": 2, "x": 0, "y": 0, "scale": 1}. Grounds and end cards are whole scenes. Needs no program besides ffmpeg.
A wipe covers the picture in its middle: start it half its length before a cut. stick-scene: --action wave|talk|run|... (--action help lists them; angry:happy = the action with another face) --at park. In vertical sizes the texts keep clear of the app's own buttons and captions.
"""
from __future__ import annotations

import base64
import html
import json
import math
import re
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _ff import exe, wk  # noqa: E402
from _parts import BASE, PARTS, THEMES  # noqa: E402

SIZES = {"9:16": (1080, 1920), "16:9": (1920, 1080), "1:1": (1080, 1080), "4:5": (1080, 1350)}
STAR = '<svg viewBox="0 0 24 24" class="w{no}" style="--i:{i}"><path d="M12 2l3 6.600 7 .8-5.200 4.800 1.500 7L12 17.700 5.700 21.200l1.500-7L2 9.400l7-.8z"/></svg>'


def size(text: str) -> tuple[int, int]:
    if text in SIZES:
        return SIZES[text]
    if not (m := re.fullmatch(r"(\d{2,4})[x:](\d{2,4})", text)) or min(map(int, m.groups())) < 64:
        raise SystemExit(f"--size {text}: one of {', '.join(SIZES)} or WxH")
    return int(m[1]) // 2 * 2, int(m[2]) // 2 * 2


def theme(o: dict) -> dict:
    name = o.get("theme", "night")
    if name not in THEMES:
        raise SystemExit(f"no theme {name}: {', '.join(THEMES)}")
    v = dict(zip(("a", "b", "ink", "paper", "on", "f", "g"), THEMES[name]))
    if c := o.get("accent"):
        if not re.fullmatch(r"#[0-9a-fA-F]{6}", c):
            raise SystemExit("--accent: a colour like #ff5500")
        r, g, b = (int(c[i:i + 2], 16) / 255 for i in (1, 3, 5))
        light = sum(k * (x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4) for k, x in zip((.2126, .7152, .0722), (r, g, b)))
        v.update(a=c, on="#111111" if light > .3 else "#ffffff")
    return v


def picture(src: str) -> str:
    p = Path(src)
    kind = {".png": "png", ".jpg": "jpeg", ".jpeg": "jpeg", ".webp": "webp", ".svg": "svg+xml"}.get(p.suffix.lower())
    if not kind or not p.is_file():
        raise SystemExit(f"{src}: a png, jpg, webp or svg file that exists")
    return f'<img src="data:image/{kind};base64,{base64.b64encode(p.read_bytes()).decode()}">'


ACTIONS = "stand wave talk walk run jump dance think idea shrug point shock angry cry win love sleep work phone fall carry".split()
PLACES = "none room office street park school".split()


def stick(v: dict, t: dict, secs: float) -> str:
    who = []
    for i, k in enumerate(("action", "action2")):
        act, _, mood = v[k].strip().partition(":")
        if not act and not (i and v["text2"]):
            continue
        act = act or "stand"
        if act not in ACTIONS:
            raise SystemExit(f"no action {act}: {', '.join(ACTIONS)}")
        who.append({"act": act, "mood": mood, "flip": -1 if i else 1, "col": t["b"] if i else t["a"]})
    if v["at"] not in PLACES:
        raise SystemExit(f"no place {v['at']}: {', '.join(PLACES)}")
    cfg = {"who": who or [{"act": "stand", "mood": "", "flip": 1, "col": t["a"]}], "a": t["a"], "b": t["b"], "ink": t["ink"], "paper": t["paper"], "place": v["at"], "d": secs}
    tail = '<svg viewBox="0 0 20 16"><path d="M3 0L7 15L16 0" fill="#fff" stroke="#1b1b1f" stroke-width="2.4" stroke-linejoin="round"/></svg>'
    says = "".join(f'<div class="b" id="b{i}" style="--i:{i}">{html.escape(v[k])}{tail}</div>' for i, k in enumerate(("text", "text2")) if v[k].strip())
    line = f'<div class="ln">{html.escape(v["line"])}</div>' if v["line"].strip() else ""
    js = Path(__file__).with_name("_stick.js").read_text(encoding="utf-8").replace("CFG", json.dumps(cfg).replace("<", "\\u003c"), 1)
    return f'<div class="{"two" if len(who) > 1 else ""}"><svg id="st"></svg>{says}{line}</div><script>{js}</script>'


def words_html(words: list[dict], many: int) -> str:
    groups: list[list[dict]] = []
    for x in words:
        g = groups[-1] if groups else None
        if not g or len(g) >= many or x["a"] - g[-1]["b"] > .6 or g[-1]["t"][-1:] in ".!?":
            groups.append(g := [])
        g.append(x)
    return "".join(f'<div class="g" data-a="{g[0]["a"]}" data-b="{min(g[-1]["b"] + .35, n[0]["a"] if n else 1e9):.3f}">'
                   + " ".join(f'<span class="w" data-a="{x["a"]}" data-b="{x["b"]}">{html.escape(x["t"])}</span>' for x in g) + "</div>"
                   for g, n in zip(groups, [*groups[1:], None]))


def page(name: str, o: dict, W: int, H: int, secs: float, words: list | None = None) -> str:
    p = PARTS[name]
    v = {k: str(o.get(k, d)) for k, d in p["f"].items()}
    bad = [k for k in o if k not in p["f"] and k not in ("size", "theme", "accent", "seconds", "place", "fps", "at", "style", "lang", "flat")]
    if bad:
        raise SystemExit(f"{name} has no field {', '.join(bad)}; its fields: {', '.join(p['f']) or 'none'}")
    v["place"] = o.get("place") or p.get("place", "bottom")
    if v["place"] not in ("top", "middle", "bottom"):
        raise SystemExit("--place: top, middle or bottom")
    e = html.escape

    def many(k: str) -> list[str]:
        return [x.strip() for x in v[k].split("|") if x.strip()]

    def put(m: re.Match) -> str:
        how, _, key = m[1].rpartition(":")
        if not how and key not in v and key not in ("star", "slats", "bars", "stick"):
            return m[0]
        if key == "star":
            return "M" + " L".join(f"{math.cos(i * math.pi / 20) * (48 if i % 2 else 41):.1f} {math.sin(i * math.pi / 20) * (48 if i % 2 else 41):.1f}" for i in range(40)) + "Z"
        if key == "slats":
            return "".join(f'<b style="--i:{i}"></b>' for i in range(8))
        if key == "bars":
            n, of = int(re.sub(r"\D", "", v["n"]) or 1), min(20, int(re.sub(r"\D", "", v["of"]) or 1))
            return "".join(f"<i>{'<u class=now></u>' if i == n else '<u></u>' if i < n else ''}</i>" for i in range(1, of + 1))
        if key == "stick":
            return stick(v, t, secs)
        if how == "caption":
            return words_html(words or [], int(key))
        if how == "w":
            return " ".join(f'<span class="w" style="--i:{i}">{e(x)}</span>' for i, x in enumerate(v[key].split()))
        if how == "m":
            return " ".join(f'<span class="m"><b style="--i:{i}">{e(x)}</b></span>' for i, x in enumerate(v[key].split()))
        if how == "c":  # the letters of a word stay together on one line
            i, out = 0, []
            for word in v[key].split():
                out.append('<span style="white-space:nowrap">' + "".join(f'<span class="w" style="--i:{i + j}">{e(x)}</span>' for j, x in enumerate(word)) + "</span>")
                i += len(word) + 1
            return " ".join(out)
        if how == "stars":
            n = max(0, min(5, round(float(v[key].replace(",", ".") or 5))))
            return "".join(STAR.format(i=i, no="" if i < n else " no") for i in range(5))
        if how == "ul":
            return "<ul>" + "".join(f'<li style="--i:{i}"><svg viewBox="0 0 24 24"><path d="M5 13l5 5L20 7"/></svg><span>{e(x)}</span></li>' for i, x in enumerate(many(key))) + "</ul>"
        if how == "chat":
            return "".join(f'<p style="--i:{i}"{" class=me" if x.startswith(">") else ""}>{e(x.lstrip("> "))}</p>' for i, x in enumerate(many(key)))
        if how == "img":  # a picture, or the first letter of the name
            key, _, other = key.partition("|")
            return picture(v[key]) if v.get(key) else e(v[other].lstrip("@ ")[:1].upper())
        return e(v[key]).replace("|", "<br>")

    t = theme(o)
    asked = [t["f"], t["g"]] + (["JetBrains Mono"] if name == "title-type" else ["Playfair Display"] if name == "title-magazine" else [])
    axes = {"Anton": "", "Archivo Black": "", "Patrick Hand": "", "Barlow": ":wght@400;600;700;800", "Cormorant Garamond": ":wght@400..700", "Playfair Display": ":ital,wght@1,500"}
    links = "".join(f'<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family={f.replace(" ", "+")}{axes.get(f, ":wght@400..800")}&display=swap">' for f in dict.fromkeys(asked))
    lang = o.get("lang") or ("tr" if re.search("[ğışİĞŞ]", "".join(v.values())) else "en")  # capitals: i -> İ or I
    var = f"--a:{t['a']};--b:{t['b']};--ink:{t['ink']};--paper:{t['paper']};--on:{t['on']};--f:'{t['f']}';--g:'{t['g']}';--u:{min(W, H) / 100}px;--d:{secs}s;--out:{max(.1, secs - .4):.2f}s"
    cls = ("tall" if H > W * 1.3 else "wide" if W > H else "") + (" flat" if o.get("flat") else "") + (" full" if p.get("full") and p["kind"] != "end" else "")
    return (f'<!doctype html><html lang="{e(lang)}"><head><meta charset="utf-8">{links}'
            f'<style>:root{{{var}}}{BASE}{".stage{animation:none!important}" if p["kind"] in ("end", "caption") else ""}{p["c"]}</style></head><body class="{cls}">'
            + re.sub(r"\{([a-z:|0-9]+)\}", put, p["h"]) + "</body></html>")


SEEK = """(t) => {
  for (const a of document.getAnimations({subtree: true})) { a.pause(); a.currentTime = t * 1000; }
  for (const e of document.querySelectorAll('[data-count]')) {
    const raw = e.dataset.count, n = parseFloat(raw.replace(/[^0-9.]/g, '')) || 0, k = 1 - Math.pow(1 - Math.min(1, t / 1.6), 3), d = (raw.split('.')[1] || '').length;
    e.textContent = (n * k).toLocaleString(document.documentElement.lang || 'en', {minimumFractionDigits: d, maximumFractionDigits: d});
  }
  for (const e of document.querySelectorAll('[data-down]')) e.textContent = Math.max(1, Math.ceil(+e.dataset.down - t - 0.001));
  for (const g of document.querySelectorAll('.g')) {
    const now = t >= +g.dataset.a && t < +g.dataset.b; g.classList.toggle('now', now);
    if (now) for (const w of g.querySelectorAll('.w')) { w.classList.toggle('on', t >= +w.dataset.a && t < +w.dataset.b); w.classList.toggle('was', t >= +w.dataset.b); }
  }
  const posed = window.pose ? pose(t) : '';
  return posed + document.getAnimations({subtree: true}).map(a => { const p = a.effect.getComputedTiming().progress; return p === null ? 'x' : p.toFixed(4); }).join()
    + '|' + [...document.querySelectorAll('[data-count],[data-down],.g.now')].map(e => e.textContent + [...e.querySelectorAll('.w')].map(w => w.className)).join();
}"""

FIT = """() => { const r = [], W = innerWidth, H = innerHeight;
  for (const s of document.querySelectorAll('.stage')) {
    let z = parseFloat(getComputedStyle(document.documentElement).getPropertyValue('--u')), n = 0;
    const over = () => [...s.querySelectorAll('*')].some(e => { if (e.closest('.gl,svg') || !e.offsetWidth) return false; const b = e.getBoundingClientRect(); return b.right > W + 1 || b.left < -1 || b.bottom > H + 1 || b.top < -1; }) || (!s.querySelector('.gl') && (s.scrollWidth > s.clientWidth + 1 || s.scrollHeight > s.clientHeight + 1));
    while (over() && n++ < 30) { z *= .95; s.style.setProperty('--u', z + 'px'); }
    if (n) r.push(n > 30 ? 'too long' : Math.round(100 * Math.pow(.95, n)));
  } return r; }"""


def open_page(pw, doc: str, W: int, H: int, secs: float):
    try:
        b = pw.chromium.launch()
    except Exception:  # noqa: BLE001 - no downloaded Chromium: the Edge every Windows has
        b = pw.chromium.launch(channel="msedge")
    g = b.new_page(viewport={"width": W, "height": H})
    g.set_default_timeout(20000)
    g.route(re.compile(r"^https?://(?!fonts\.g)"), lambda r: r.abort())
    g.set_content(doc, wait_until="commit")
    try:
        g.wait_for_load_state("load", timeout=9000)
        g.evaluate("() => Promise.race([document.fonts.ready, new Promise(r => setTimeout(r, 4000))])")
    except Exception:  # noqa: BLE001 - no internet: the computer's own fonts
        print("the theme's fonts did not come, the computer's own are used")
    at = [secs * .6] if "class=\"g\"" not in doc else [float(x) + .01 for x in re.findall(r'class="g" data-a="([\d.]+)"', doc)]
    for t in at:  # texts longer than the room are made smaller, before the first frame
        g.evaluate(SEEK, t)
        for r in g.evaluate(FIT):
            print(f"note: the text is too long for this part{'' if r == 'too long' else f', drawn at {r} %'}; shorter words read better")
    return b, g


def draw(name: str, out: str, o: dict, words: list | None = None) -> dict:
    from playwright.sync_api import sync_playwright
    p = PARTS[name]
    W, H = size(o.get("size", "9:16"))
    fps = max(10, min(60, float(o.get("fps", 30))))
    less = p.get("soft", 1)  # blurred clouds: drawn small and at half the pace, nobody can see the difference
    BW, BH, W, H, fps = W, H, W // less // 2 * 2, H // less // 2 * 2, fps / (2 if less > 1 or p.get("strip") else 1)
    strip = {"clip": {"x": 0, "y": 0, "width": W, "height": max(4, round(min(W, H) * p["strip"] / 200) * 2)}} if p.get("strip") else {}
    secs = float(o.get("seconds") or 0) or (words[-1]["b"] + .4 if words else float(o.get("from", 3)) if name == "countdown" else p["sec"])
    if not .2 <= secs <= 900:
        raise SystemExit("--seconds: 0.2 to 900")
    solid = bool(p.get("solid"))
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    codec = (["-c:v", "libx264", "-crf", "17", "-pix_fmt", "yuv420p", "-movflags", "+faststart"] if solid and out.endswith(".mp4") else
             ["-c:v", "libvpx-vp9", "-pix_fmt", "yuv420p" if solid else "yuva420p", "-crf", "24", "-b:v", "0", "-deadline", "realtime", "-cpu-used", "6", "-row-mt", "1", "-auto-alt-ref", "0"])
    n = max(2, round(secs * fps))
    with sync_playwright() as pw, tempfile.TemporaryFile() as said:
        b, g = open_page(pw, page(name, o, W, H, secs, words), W, H, secs)
        ff = subprocess.Popen([exe(), "-hide_banner", "-v", "error", "-y", "-f", "image2pipe", "-framerate", f"{fps:g}", "-c:v", "png", "-i", "-", "-vf", f"scale={BW}:-2:flags=bicubic,fps={fps * 2:g}" if less > 1 else "null", *codec, out], stdin=subprocess.PIPE, stderr=said)
        last, png, drawn = None, b"", 0
        try:
            for i in range(n):
                state = g.evaluate(SEEK, i / fps)
                if state != last:  # a still stretch is drawn once
                    png, last, drawn = g.screenshot(omit_background=not solid, animations="allow", **strip), state, drawn + 1
                ff.stdin.write(png)
            ff.stdin.close()
        except OSError:
            pass
        b.close()
        if ff.wait():
            said.seek(0)
            raise SystemExit("ffmpeg: " + said.read().decode("utf-8", "replace")[-500:])
    return {"file": out, "seconds": round(secs, 2), "width": BW, "height": strip["clip"]["height"] if strip else BH, "drawn": drawn}


def fields(argv: list[str]) -> tuple[list[str], dict]:
    plain, o, i = [], {}, 0
    while i < len(argv):
        if argv[i].startswith("--"):
            k, eq, v = argv[i][2:].partition("=")
            if not eq:
                i += 1
                if i >= len(argv):
                    raise SystemExit(f"--{k} needs a value")
                v = argv[i]
            o[k] = v
        else:
            plain.append(argv[i])
        i += 1
    return plain, o


def main(argv: list[str]) -> None:
    if not argv:
        raise SystemExit(__doc__)
    as_json = "--json" in argv
    cmd, *rest = [a for a in argv if a != "--json"]
    plain, o = fields(rest)
    if cmd == "list":
        rows = {k: p for k, p in PARTS.items() if not plain or p["kind"] == plain[0]}
        if not rows:
            raise SystemExit(f"kinds: {', '.join(dict.fromkeys(p['kind'] for p in PARTS.values()))}")
        if as_json:
            print(json.dumps({"parts": [{"id": k, "kind": p["kind"], "about": p["about"], "seconds": p["sec"], "fields": p["f"], "place": p.get("place", ""), "solid": bool(p.get("solid"))} for k, p in rows.items()],
                              "themes": {k: v[:4] for k, v in THEMES.items()}, "sizes": list(SIZES)}, ensure_ascii=False))
            return
        kind = ""
        for k, p in rows.items():
            if p["kind"] != kind:
                kind = p["kind"]
                print(f"[{kind}]")
            print(f"  {k}: {p['about']}. Fields: {', '.join(p['f']) or '-'}")
        print("themes: " + ", ".join(THEMES))
        return
    if cmd == "captions":
        if len(plain) != 2:
            raise SystemExit("captions <words.json> <out.webm>")
        words = json.loads(Path(plain[0]).read_text(encoding="utf-8"))
        words = words.get("words", []) if isinstance(words, dict) else words
        if not words:
            raise SystemExit(f"{plain[0]}: no words in it")
        style = o.pop("style", "caption-pop")
        if PARTS.get(style, {}).get("kind") != "caption":
            raise SystemExit("--style: " + ", ".join(k for k, p in PARTS.items() if p["kind"] == "caption"))
        r = draw(style, plain[1], o, words)
    else:
        if not plain or plain[0] not in PARTS:
            raise SystemExit(f"no part {plain[0] if plain else ''}: `list` shows them all")
        name = plain[0]
        if cmd == "show":
            p = PARTS[name]
            print(f"{name}: {p['about']}. {p['sec']} s\n" + "\n".join(f'  --{k} "{v}"' for k, v in p["f"].items()))
            return
        if cmd not in ("make", "still") or len(plain) != 2:
            raise SystemExit(__doc__)
        if cmd == "still":
            from playwright.sync_api import sync_playwright
            W, H = size(o.get("size", "9:16"))
            secs = float(o.get("seconds") or PARTS[name]["sec"] or 3)
            with sync_playwright() as pw:
                b, g = open_page(pw, page(name, o, W, H, secs), W, H, secs)
                g.evaluate(SEEK, float(o.get("at", secs * .6)))
                Path(plain[1]).parent.mkdir(parents=True, exist_ok=True)
                g.screenshot(path=plain[1], omit_background=not PARTS[name].get("solid"), animations="allow")
                b.close()
            print(f"written: {plain[1]}")
            return
        r = draw(name, plain[1], o)
    print(json.dumps(r) if as_json else f"written: {r['file']}: {r['width']}x{r['height']}, {r['seconds']} s")


if __name__ == "__main__":
    wk.utf8()
    main(sys.argv[1:])
