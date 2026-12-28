"""A whole, working page from tested sections, in the kit's classes, to fill with the business's real words.
Usage: <project folder> hero,menu,steps,hours,booking [--name "Lavanta Kahve"] [--lang tr] [--out index.html]
    list            (every section with what it is for)
    check <file>    (what is still left to fill: [[...]] marks, empty links, missing pictures)

Every page gets the header (logo, links of its own sections, one button, phone menu) and the footer. Text the business must give
stands as [[like this]]; write the real words there (prices, hours, address), never leave one. Pictures are named images/<section>.svg:
stand-ins are written so the page can be
looked at, draw the real ones over them. A whole site of several pages in one step: web-design/template.
"""
from __future__ import annotations

import html
import re
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from _sections import EXTRA_CSS, SECTIONS, ic  # noqa: E402

for stream in (sys.stdout, sys.stderr):
    try:
        stream.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass


def fill_icons(markup: str) -> str:
    return re.sub(r"\{i_([a-z0-9-]+)\}", lambda m: ic(m.group(1)), markup)


def render(wanted: list[str], name: str, lang: str, nav: list[tuple[str, str]], action: tuple[str, str], title: str = "", look: bool = False, shop: bool = False) -> str:
    """One page of the kit: head, header with the links in nav [(address, words)], the sections, footer."""
    links = "".join(f'<a href="{a}">{w}</a>' for a, w in nav)
    body = "\n".join(fill_icons(SECTIONS[w][3]) for w in wanted)
    if not re.search(r"<h1", body):  # a page without a first screen still says what it is
        body = body.replace("<h2>", "<h1>", 1).replace("</h2>", "</h1>", 1)
    if "fetchpriority" not in body and "hero" in " ".join(wanted):
        body = re.sub(r'(<img src="images/hero[^>]*?)>', r'\1 fetchpriority="high">', body, count=1)
    cart = f'<a class="cart-link" href="cart.html" aria-label="[[Cart]]">{ic("shopping-bag")}<output data-cart-count></output></a>' if shop else ""
    return f"""<!DOCTYPE html>
<html lang="{html.escape(lang)}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title or html.escape(name) + " | [[what it is, 3-6 words]]"}</title>
<meta name="description" content="[[one sentence for search results, up to 155 characters]]">
<meta property="og:title" content="{title or html.escape(name)}">
<meta property="og:type" content="website">
<meta property="og:image" content="images/share.png">
<meta name="theme-color" content="[[brand colour as #hex]]">
<link rel="icon" href="images/logo.svg" type="image/svg+xml">
{'<link rel="stylesheet" href="css/fonts.css">' + chr(10) if look else ''}<link rel="stylesheet" href="css/style.css">
<link rel="stylesheet" href="css/sections.css">
{'<link rel="stylesheet" href="css/look.css">' + chr(10) if look else ''}<script src="js/ui.js" defer></script>
{'<script src="js/shop.js" defer></script>' + chr(10) if shop else ''}</head>
<body>
<a class="skip" href="#main">[[Skip to content]]</a>
<header class="top"><div class="wrap">
  <a class="logo" href="./"><img src="images/logo.svg" alt="" width="36" height="36"><span>{html.escape(name)}</span></a>
  <button class="menu-btn" type="button" aria-label="[[Menu]]" aria-expanded="false">{ic("menu")}</button>
  <nav aria-label="[[Main]]">{links}</nav>
  {cart}<a class="btn" href="{action[0]}">{action[1]}</a>
</div></header>
<main id="main">
{body}
</main>
<footer><div class="wrap">
  <div><b>{html.escape(name)}</b><p>[[street, number, district, city]]<br><a href="tel:[[+905551112233]]">[[0555 111 22 33]]</a></p></div>
  <div><b>[[Hours]]</b><p>[[short hours]]</p></div>
  <div><b>[[Follow]]</b><p><a href="[[instagram link]]" rel="noopener">{ic("instagram")} Instagram</a></p><p class="muted">[[picture credits, if any]] · © [[year of the request]]</p></div>
</div></footer>
<button class="btn ghost theme" type="button" data-theme-switch aria-label="[[Light or dark]]">{ic("moon")}</button>
</body>
</html>
"""


def icons_of(page: str) -> list[str]:
    return sorted({n for names in _uses(page).values() for n in names})


def pictures(page: str) -> list[str]:
    return sorted(set(re.findall(r'(?:src|poster|content)="(images/[^"]+)"', page)) | {"images/logo.svg"})


def placeholder(project: Path, rel: str, shape: tuple[int, int] = (800, 600)) -> bool:
    """A quiet stand-in so the page can be looked at before its pictures are drawn; check names it until it is replaced."""
    f = project / rel
    if f.exists() or not rel.endswith(".svg"):
        return False
    w, h = shape
    f.parent.mkdir(parents=True, exist_ok=True)
    if rel.endswith("logo.svg"):
        body = '<rect width="36" height="36" rx="10" fill="#7a8a84"/><path d="M11 24V12h7a5 5 0 0 1 0 10h-7" fill="none" stroke="#fff" stroke-width="2.5"/>'
        w = h = 36
    else:
        body = (f'<rect width="{w}" height="{h}" fill="#dfe5e2"/><circle cx="{w * .74:.0f}" cy="{h * .3:.0f}" r="{h * .11:.0f}" fill="#f3f0e6"/>'
                f'<path d="M0 {h * .78:.0f} L{w * .3:.0f} {h * .45:.0f} L{w * .52:.0f} {h * .7:.0f} L{w * .7:.0f} {h * .52:.0f} L{w} {h * .8:.0f} V{h} H0Z" fill="#b9c6c0"/>'
                f'<path d="M0 {h * .88:.0f} Q{w * .4:.0f} {h * .74:.0f} {w} {h * .9:.0f} V{h} H0Z" fill="#98aaa2"/>')
    f.write_text(f'<!-- kit:stand-in, draw this picture --><svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}">{body}</svg>\n', encoding="utf-8")
    return True


def stand_ins(project: Path, page: str) -> None:
    for rel in pictures(page):
        m = re.search(rf'src="{re.escape(rel)}"[^>]*?width="(\d+)" height="(\d+)"', page)
        placeholder(project, rel, (int(m[1]), int(m[2])) if m else (800, 600))


def build(project: Path, wanted: list[str], name: str, lang: str, out: str) -> int:
    unknown = [w for w in wanted if w not in SECTIONS]
    if unknown:
        print(f"no section {', '.join(unknown)}; there are: {', '.join(SECTIONS)}")
        return 2
    target = project / out
    if target.exists():
        print(f"{target} is there already: give another --out, or change that page by hand")
        return 2
    main_action = next((w for w in ("booking", "contact", "pricing", "products", "menu", "cards") if w in wanted), wanted[-1])
    shop = bool({"products", "product", "cart", "checkout"} & set(wanted))
    page = render(wanted, name, lang, [(f"#{w}", SECTIONS[w][1]) for w in wanted if SECTIONS[w][1]], (f"#{main_action}", "[[main action]]"), shop=shop)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(page, encoding="utf-8")
    (project / "css").mkdir(parents=True, exist_ok=True)
    (project / "css" / "sections.css").write_text(EXTRA_CSS, encoding="utf-8")
    if shop:
        (project / "js").mkdir(exist_ok=True)
        shutil.copy(Path(__file__).parent / "shop.js", project / "js" / "shop.js")
    stand_ins(project, page)
    print(f"wrote {target} ({len(wanted)} sections) and css/sections.css")
    print(f"to fill: {page.count('[[')} marks [[...]]; pictures to draw (stand-ins are there): {', '.join(pictures(page))}")
    print("next, if not done yet:")
    print(f'  web-design/site_kit "{project}" --kind site --brand "#hex" --display "Font" --text "Font"')
    print(f'  web-design/icons "{project}" {",".join(icons_of(page))}')
    print(f'then fill every [[...]], draw the pictures, and check: web-design/page check "{target}"')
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
    for x in list(dict.fromkeys(left)):
        print(f"to fill: [[{x}]]")
    if empty:
        print(f"{empty} link(s) that go nowhere (href=\"#\" or empty)")
    for m in missing:
        print(f"missing file: {m}")
    for s in sorted(set(re.findall(r'"(images/[^"#?]+\.svg)"', text))):
        if (root / s).is_file() and "kit:stand-in" in (root / s).read_text(encoding="utf-8", errors="replace")[:80]:
            print(f"still a stand-in, draw it: {s}")
            left.append(s)
    for sprite, names in _uses(text).items():
        have = set(re.findall(r'<symbol id="([\w-]+)"', (root / sprite).read_text(encoding="utf-8"))) if (root / sprite).is_file() else set()
        for n in sorted(names - have):
            print(f"icon '{n}' is not in {sprite}: add it with web-design/icons")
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
            print(f"{k:12} {what}")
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
