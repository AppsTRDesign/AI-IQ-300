"""A whole, working page from tested sections, in the kit's classes, to fill with the business's real words.
Usage: <project folder> hero,menu,steps,hours,booking [--name "Lavanta Kahve"] [--lang tr] [--out index.html]
    list            (every section with what it is for)
    check <file>    (what is still left to fill: [[...]] marks, empty links, missing pictures)

Every page gets the header (logo, links of its own sections, one button, phone menu) and the footer. Text the business must give
stands as [[like this]]; write the real words there (prices, hours, address), never leave one. Pictures are named images/<section>.svg:
draw them (or stock_photo). Run site_kit.py first (css/style.css, js/ui.js) and icons.py for the icons the page names; this prints
both commands with the icons it uses.
"""
from __future__ import annotations

import html
import re
import sys
from pathlib import Path

for stream in (sys.stdout, sys.stderr):
    try:
        stream.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass


def ic(name: str) -> str:
    return f'<svg class="i" aria-hidden="true"><use href="images/icons.svg#{name}"/></svg>'


# id: (what it is for, link label, icons it uses, markup)
SECTIONS: dict[str, tuple[str, str, list[str], str]] = {
    "hero": ("first screen: what it is and for whom, one more line, the main button, a picture of the thing itself", "", ["arrow-right"], """
<section class="wrap hero">
  <div>
    <span class="badge">[[short place or kind, e.g. Moda · coffee and cakes]]</span>
    <h1>[[what it is and for whom, under 10 words]]</h1>
    <p>[[one line more: what makes it this place]]</p>
    <div class="actions"><a class="btn" href="#[[main section id]]">[[main action]] {i_arrow-right}</a><a class="btn ghost" href="#[[second section id]]">[[second action]]</a></div>
  </div>
  <img src="images/hero.svg" alt="[[what the picture shows]]" width="800" height="600">
</section>"""),
    "menu": ("menu or price list in groups, prices aligned", "[[Menu]]", [], """
<section class="wrap" id="menu">
  <h2>[[Menu]]</h2>
  <div class="split">
    <div><h3>[[group 1, e.g. Coffee]]</h3>
      <dl class="prices">
        <div><dt>[[item]]</dt><dd>[[price]]</dd><p>[[one line about it]]</p></div>
        <div><dt>[[item]]</dt><dd>[[price]]</dd><p>[[one line about it]]</p></div>
        <div><dt>[[item]]</dt><dd>[[price]]</dd><p>[[one line about it]]</p></div>
      </dl></div>
    <div><h3>[[group 2, e.g. Cakes]]</h3>
      <dl class="prices">
        <div><dt>[[item]]</dt><dd>[[price]]</dd><p>[[one line about it]]</p></div>
        <div><dt>[[item]]</dt><dd>[[price]]</dd><p>[[one line about it]]</p></div>
        <div><dt>[[item]]</dt><dd>[[price]]</dd><p>[[one line about it]]</p></div>
      </dl></div>
  </div>
</section>"""),
    "cards": ("products, services or rooms as cards with a picture, a badge, a price", "[[Services]]", [], """
<section class="wrap" id="cards">
  <h2>[[Services]]</h2>
  <div class="grid">
    <a class="card" href="#booking"><img src="images/cards-1.svg" alt="[[what it shows]]" width="400" height="300" loading="lazy"><div class="in"><span class="badge">[[kind]]</span><h3>[[name]]</h3><p>[[one line of facts]]</p><p class="price">[[price]]</p></div></a>
    <a class="card" href="#booking"><img src="images/cards-2.svg" alt="[[what it shows]]" width="400" height="300" loading="lazy"><div class="in"><span class="badge">[[kind]]</span><h3>[[name]]</h3><p>[[one line of facts]]</p><p class="price">[[price]]</p></div></a>
    <a class="card" href="#booking"><img src="images/cards-3.svg" alt="[[what it shows]]" width="400" height="300" loading="lazy"><div class="in"><span class="badge">[[kind]]</span><h3>[[name]]</h3><p>[[one line of facts]]</p><p class="price">[[price]]</p></div></a>
  </div>
</section>"""),
    "about": ("the place and the people: a picture beside a few honest sentences and facts", "[[About]]", [], """
<section class="wrap split" id="about">
  <img src="images/about.svg" alt="[[what the picture shows]]" width="800" height="600" loading="lazy">
  <div><h2>[[About us]]</h2><p>[[two or three true sentences: since when, who, what they care about]]</p>
    <ul class="facts"><li><b>[[number or year]]</b> [[what it counts]]</li><li><b>[[number]]</b> [[what it counts]]</li></ul></div>
</section>"""),
    "steps": ("how it goes, in 3-4 numbered steps", "[[How it works]]", [], """
<section class="wrap" id="steps">
  <h2>[[How it works]]</h2>
  <ol class="steps">
    <li><h3>[[step]]</h3><p>[[one sentence]]</p></li>
    <li><h3>[[step]]</h3><p>[[one sentence]]</p></li>
    <li><h3>[[step]]</h3><p>[[one sentence]]</p></li>
  </ol>
</section>"""),
    "gallery": ("pictures of the place or the work, in a grid that keeps their shape", "[[Gallery]]", [], """
<section class="wrap" id="gallery">
  <h2>[[Gallery]]</h2>
  <div class="gallery">
    <img src="images/gallery-1.svg" alt="[[what it shows]]" width="600" height="450" loading="lazy">
    <img src="images/gallery-2.svg" alt="[[what it shows]]" width="600" height="450" loading="lazy">
    <img src="images/gallery-3.svg" alt="[[what it shows]]" width="600" height="450" loading="lazy">
    <img src="images/gallery-4.svg" alt="[[what it shows]]" width="600" height="450" loading="lazy">
  </div>
</section>"""),
    "hours": ("opening hours, address with a map link, phone", "[[Hours and address]]", ["clock", "map-pin", "phone"], """
<section class="wrap split" id="hours">
  <div><h2>[[Hours and address]]</h2>
    <dl class="hours"><dt>[[Monday-Friday]]</dt><dd>[[08:00-20:00]]</dd><dt>[[Saturday]]</dt><dd>[[09:00-22:00]]</dd><dt>[[Sunday]]</dt><dd>[[09:00-20:00]]</dd></dl></div>
  <div class="contact">
    <p>{i_map-pin} <a href="https://www.google.com/maps/search/?api=1&amp;query=[[address for the map, + between words]]" target="_blank" rel="noopener">[[street, number, district, city]]</a></p>
    <p>{i_phone} <a href="tel:[[+905551112233]]">[[0555 111 22 33]]</a></p>
    <p>{i_clock} [[today's hours or a note, e.g. kitchen closes 21:30]]</p>
  </div>
</section>"""),
    "faq": ("the questions people really ask, opening one by one", "[[Questions]]", [], """
<section class="wrap" id="faq">
  <h2>[[Questions]]</h2>
  <details><summary>[[question]]</summary><p>[[answer]]</p></details>
  <details><summary>[[question]]</summary><p>[[answer]]</p></details>
  <details><summary>[[question]]</summary><p>[[answer]]</p></details>
</section>"""),
    "booking": ("booking or contact form that checks itself and says what went wrong in words", "[[Booking]]", ["send"], """
<section class="wrap split" id="booking">
  <div><h2>[[Book a table]]</h2><p>[[what happens after sending, e.g. we confirm by phone within an hour]]</p></div>
  <form data-check novalidate data-done="[[what the visitor sees after sending]]">
    <div class="row">
      <div class="field"><label for="f-name">[[Name]]</label><input id="f-name" name="name" autocomplete="name" required data-msg="[[Write your name]]"></div>
      <div class="field"><label for="f-tel">[[Phone]]</label><input id="f-tel" name="tel" type="tel" autocomplete="tel" required data-msg="[[Write a phone number]]"></div>
    </div>
    <div class="row">
      <div class="field"><label for="f-date">[[Date]]</label><input id="f-date" name="date" type="date" required data-msg="[[Choose a day]]"></div>
      <div class="field"><label for="f-time">[[Time]]</label><input id="f-time" name="time" type="time" required data-msg="[[Choose a time]]"></div>
      <div class="field"><label for="f-n">[[People]]</label><input id="f-n" name="people" type="number" min="1" max="20" value="2" required data-msg="[[1 to 20 people]]"></div>
    </div>
    <div class="field"><label for="f-note">[[Note (optional)]]</label><textarea id="f-note" name="note"></textarea></div>
    <button class="btn" type="submit">{i_send} [[Send booking]]</button>
  </form>
</section>"""),
    "cta": ("one last call to act, on the brand colour", "", [], """
<section class="wrap"><div class="cta-band"><h2>[[one sentence that asks to act]]</h2><a class="btn" href="#[[section id]]">[[action]]</a></div></section>"""),
}
EXTRA_CSS = """/* page.py sections: price lists, facts, gallery, contact lines, call band */
.prices{margin:0}.prices>div{display:grid;grid-template-columns:1fr auto;gap:2px 16px;padding:12px 0;border-bottom:1px dashed var(--line)}
.prices dt{font-weight:600}.prices dd{margin:0;font-weight:700;font-variant-numeric:tabular-nums}.prices p{grid-column:1/-1;margin:0;color:var(--muted);font-size:.92rem}
.facts{display:flex;gap:32px;flex-wrap:wrap;padding:0;list-style:none}.facts b{display:block;font:700 1.8rem var(--display);color:var(--brand-text,var(--brand))}
.gallery{display:grid;gap:12px;grid-template-columns:repeat(auto-fill,minmax(min(240px,100%),1fr))}.gallery img{width:100%;aspect-ratio:4/3;object-fit:cover;border-radius:var(--r-s)}
.contact p{display:flex;gap:10px;align-items:center}.contact .i{color:var(--brand-text,var(--brand))}
.cta-band{display:flex;flex-wrap:wrap;gap:16px 32px;align-items:center;justify-content:space-between;padding:32px;border-radius:var(--r);background:var(--brand);color:var(--on-brand)}
.cta-band h2{margin:0}.cta-band .btn{background:var(--on-brand);color:var(--brand)}
.i{display:inline-block;width:1.25em;height:1.25em;flex:none;fill:none;stroke:currentColor;stroke-width:var(--icon-stroke,1.75);stroke-linecap:round;stroke-linejoin:round;vertical-align:-.2em}
.theme{position:fixed;right:16px;bottom:16px;z-index:20;width:44px;padding:0;border-radius:50%;background:var(--card)}
"""


def fill_icons(markup: str) -> str:
    return re.sub(r"\{i_([a-z0-9-]+)\}", lambda m: ic(m.group(1)), markup)


def build(project: Path, wanted: list[str], name: str, lang: str, out: str) -> int:
    unknown = [w for w in wanted if w not in SECTIONS]
    if unknown:
        print(f"no section {', '.join(unknown)}; there are: {', '.join(SECTIONS)}")
        return 2
    target = project / out
    if target.exists():
        print(f"{target} is there already: give another --out, or change that page by hand")
        return 2
    links = "".join(f'<a href="#{w}">{SECTIONS[w][1]}</a>' for w in wanted if SECTIONS[w][1])
    main_action = next((w for w in ("booking", "menu", "cards") if w in wanted), wanted[-1])
    body = "\n".join(fill_icons(SECTIONS[w][3]) for w in wanted)
    page = f"""<!DOCTYPE html>
<html lang="{html.escape(lang)}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(name)} | [[what it is, 3-6 words]]</title>
<meta name="description" content="[[one sentence for search results, up to 155 characters]]">
<meta property="og:title" content="{html.escape(name)}">
<meta property="og:image" content="images/hero.svg">
<link rel="icon" href="images/logo.svg" type="image/svg+xml">
<link rel="stylesheet" href="css/style.css">
<link rel="stylesheet" href="css/sections.css">
<script src="js/ui.js" defer></script>
</head>
<body>
<a class="skip" href="#main">[[Skip to content]]</a>
<header class="top"><div class="wrap">
  <a class="logo" href="./"><img src="images/logo.svg" alt="" width="36" height="36"><span>{html.escape(name)}</span></a>
  <button class="menu-btn" aria-label="[[Menu]]" aria-expanded="false">{ic("menu")}</button>
  <nav>{links}</nav>
  <a class="btn" href="#{main_action}">[[main action]]</a>
</div></header>
<main id="main">
{body}
</main>
<footer><div class="wrap">
  <div><b>{html.escape(name)}</b><p>[[street, number, district, city]]<br><a href="tel:[[+905551112233]]">[[0555 111 22 33]]</a></p></div>
  <div><b>[[Hours]]</b><p>[[short hours]]</p></div>
  <div><b>[[Follow]]</b><p><a href="[[instagram link]]" rel="noopener">{ic("instagram")} Instagram</a></p><p class="muted">[[picture credits, if any]] · © [[year of the request]]</p></div>
</div></footer>
<button class="btn ghost theme" data-theme-switch aria-label="[[Light or dark]]">{ic("moon")}</button>
</body>
</html>
"""
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(page, encoding="utf-8")
    css = project / "css" / "sections.css"
    css.parent.mkdir(parents=True, exist_ok=True)
    css.write_text(EXTRA_CSS, encoding="utf-8")
    icons = sorted({"menu", "instagram", "moon", *(i for w in wanted for i in SECTIONS[w][2])})
    pics = sorted(set(re.findall(r'src="(images/[^"]+)"', page)) | {"images/logo.svg"})
    kit = Path(__file__).parent
    print(f"wrote {target} ({len(wanted)} sections) and css/sections.css")
    print(f"to fill: {page.count('[[')} marks [[...]]; pictures to draw: {', '.join(pics)}")
    print("next, if not done yet:")
    print(f'  "{sys.executable}" "{kit / "site_kit.py"}" "{project}" --kind site --brand "#hex" --display "Font" --text "Font"')
    print(f'  "{sys.executable}" "{kit / "icons.py"}" "{project}" {",".join(icons)}')
    print(f'then fill every [[...]], draw the pictures, and check: "{sys.executable}" "{Path(__file__)}" check "{target}"')
    return 0


def _uses(text: str) -> dict[str, set[str]]:
    out: dict[str, set[str]] = {}
    for sprite, name in re.findall(r'<use href="([^"#]+)#([\w-]+)"', text):
        out.setdefault(sprite, set()).add(name)
    return out


def check(file: Path) -> int:
    text = file.read_text(encoding="utf-8", errors="replace")
    root = file.parent
    left = re.findall(r"\[\[([^\]]*)\]\]", text)
    empty = len(re.findall(r'href="(?:#|)"', text))
    missing = sorted({s for s in re.findall(r'(?:src|href)="((?:images|css|js|fonts)/[^"#?]+)', text) if not (root / s).exists()})
    for x in dict.fromkeys(left):
        print(f"to fill: [[{x}]]")
    if empty:
        print(f"{empty} link(s) that go nowhere (href=\"#\" or empty)")
    for m in missing:
        print(f"missing file: {m}")
    for sprite, names in _uses(text).items():
        have = set(re.findall(r'<symbol id="([\w-]+)"', (root / sprite).read_text(encoding="utf-8"))) if (root / sprite).is_file() else set()
        for n in sorted(names - have):
            print(f"icon '{n}' is not in {sprite}: add it with icons.py")
            missing.append(n)
    if not (left or missing):
        print(f"{file.name}: nothing left to fill, every file it names is there")
    return 1 if left or missing else 0


def main(argv: list[str]) -> int:
    if not argv:
        print(__doc__)
        return 2
    if argv[0] == "list":
        for k, (what, *_rest) in SECTIONS.items():
            print(f"{k:8} {what}")
        print("(header and footer come with every page)")
        return 0
    if argv[0] == "check" and len(argv) > 1:
        return check(Path(argv[1]))

    def opt(n: str, d: str) -> str:
        return argv[argv.index(n) + 1] if n in argv and argv.index(n) + 1 < len(argv) else d
    if len(argv) < 2:
        print(__doc__)
        return 2
    wanted = [w.strip() for w in argv[1].split(",") if w.strip()]
    return build(Path(argv[0]), wanted, opt("--name", "[[Business name]]"), opt("--lang", "en"), opt("--out", "index.html"))


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
