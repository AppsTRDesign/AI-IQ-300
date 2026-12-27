"""Puts the kit's tested style sheet and page behaviour into a project, in the brand's colours, in one step.
Usage: <project folder> [--kind site|admin] [--brand "#b4441f"] [--accent "#f0b429"] [--display "Fraunces"] [--text "DM Sans"]

Writes css/style.css (site: header with phone menu, hero, cards, steps, questions, forms, states, toast, dark theme; admin: side bar
drawer, figures, tables that become cards on a phone, status marks, sign-in) and js/ui.js (phone menu / drawer, form checks in words,
toast with Undo, theme switch). Fonts named here are loaded from Google Fonts with the letters of every language.
An existing css/style.css is kept: the new one is written as css/kit.css to link before it. Prints the classes and the markup they expect.
"""
from __future__ import annotations

import re
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))
from colours import palette  # noqa: E402

MARKUP = {
    "site": """<a class="skip" href="#main">Skip to content</a>
<header class="top"><div class="wrap"><a class="logo" href="index.html"><img src="images/logo.svg" alt="NAME"></a>
  <button class="menu-btn" aria-label="Menu">&#9776;</button><nav><a href="index.html">...</a></nav><a class="btn" href="#book">ONE ACTION</a></div></header>
<main id="main"><section class="wrap hero"><div><h1>WHAT, FOR WHOM</h1><p>ONE LINE MORE</p><div class="actions"><a class="btn">..</a><a class="btn ghost">..</a></div></div><img ...></section>
  <section class="wrap"><h2>..</h2><div class="grid"><a class="card" href=".."><img ..><div class="in"><span class="badge">..</span><h3>..</h3><p class="price">..</p></div></a></div></section>
  <section class="wrap split">..</section>  ol.steps > li  |  details > summary  |  dl.hours  |  form[data-check] .field > label + input[required][data-msg="..."]
  states: .skel (loading), .empty (one sentence + the button that fills it), .oops (what happened, what to do); toast("Saved", {undo})
</main><footer><div class="wrap">address, hours, links, picture credits</div></footer><button data-theme-switch>theme</button>
<script src="js/ui.js" defer></script>""",
    "admin": """div.app > aside.side(a.brand, nav > a, div.me) + div.main > header.head(button.menu, h1, .grow, .btn) + div.page
figures: div.kpis > div.kpi(span, b, em.up|em.down)   table: div.box > div.bh + div.tw > table.cards (td data-l="Label" for phones)
status: span.st.ok|wait|bad   sign-in: main.auth > form.box[data-check]   toast("Saved", {undo})   <script src="js/ui.js" defer></script>""",
}


def fonts(display: str, text: str) -> str:
    fams = [f for f in dict.fromkeys((display, text)) if f]
    q = "&".join("family=" + f.replace(" ", "+") + ":wght@400;600;700" for f in fams)
    return f'@import url("https://fonts.googleapis.com/css2?{q}&display=swap");\n' if fams else ""


def main(argv: list[str]) -> None:
    if not argv or argv[0].startswith("-"):
        print(__doc__)
        raise SystemExit(2)

    def opt(name: str, default: str = "") -> str:
        return argv[argv.index(name) + 1] if name in argv and argv.index(name) + 1 < len(argv) else default
    root, kind = Path(argv[0]).resolve(), opt("--kind", "site")
    if kind not in MARKUP:
        raise SystemExit("--kind is site or admin")
    css = (HERE / ("site.css" if kind == "site" else "admin.css")).read_text(encoding="utf-8")
    head = ""
    if brand := opt("--brand"):
        pal = palette(brand, opt("--accent") or None, False)
        dark = palette(brand, opt("--accent") or None, True)
        css += "\n/* the brand's own colours (colours.py palette) */\n" + pal + "\n@media(prefers-color-scheme:dark){" + dark.replace(":root[data-theme=dark]", ":root:not([data-theme=light])") + "}\n" + dark + "\n"
        if kind == "admin":
            css += ":root{--on:var(--on-brand)}\n"
    display, text = opt("--display"), opt("--text")
    if display or text:
        head = fonts(display, text)
        css += ":root{" + (f'--display:"{display}",Georgia,serif;' if display else "") + (f'--text:"{text}",system-ui,sans-serif;' if text else "") + "}\n"
        if kind == "admin" and text:
            css += f'body{{font-family:"{text}",system-ui,sans-serif}}\n'
    (root / "css").mkdir(parents=True, exist_ok=True)
    (root / "js").mkdir(parents=True, exist_ok=True)
    target = root / "css" / "style.css"
    if target.exists() and not re.search(r"--brand", target.read_text(encoding="utf-8", errors="replace")[:4000]):
        target = root / "css" / "kit.css"
    target.write_text(head + css, encoding="utf-8")
    shutil.copy(HERE / "ui.js", root / "js" / "ui.js")
    print(f"wrote {target.relative_to(root).as_posix()} and js/ui.js in {root}")
    if target.name == "kit.css":
        print('css/style.css was there already: link css/kit.css before it: <link rel="stylesheet" href="css/kit.css">')
    print("markup the classes expect:\n" + MARKUP[kind])


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    main(sys.argv[1:])
