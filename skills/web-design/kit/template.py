"""A whole site or panel of several linked pages from a ready template, in one step: pages, colours, fonts, icons, behaviour.
Usage: <new folder> <template> --name "Lavanta Kahve" [--lang tr] [--brand "#hex"] [--look NAME] [--no-fonts]
    list [word]     (site templates with their pages; looks; panel templates)
    show <template> (its pages and the sections on each)

A template is a start for its kind of business, not the design: choose the look and the brand colour for THIS one, drop or add
sections (page.py list), then fill every [[...]] with real words and draw the pictures over the stand-ins. Colours are made readable
by themselves, fonts are kept in the project (--no-fonts: offline), the shop has a working cart, forms check themselves.
"""
from __future__ import annotations

import html
import json
import re
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))
import fonts  # noqa: E402
import icons  # noqa: E402
import page  # noqa: E402
from _sections import EXTRA_CSS, SECTIONS  # noqa: E402
from colours import palette  # noqa: E402

# look: (for what, "Display:weights", "Text:weights", css over the kit's base)
LOOKS: dict[str, tuple[str, str, str, str]] = {
    "warm": ("food, crafts, small places", "Fraunces:400,700", "DM Sans:400,500,700", "section{padding:64px 0}"),
    "editorial": ("magazine, studio, law, architecture", "DM Serif Display:400", "Inter:400,500,700",
                  ":root{--r:0px;--r-s:0px;--sh:none}h1{font-size:clamp(2.6rem,7vw,5.2rem);line-height:1.02;letter-spacing:-.02em}h2{padding-top:20px;border-top:1px solid var(--ink);font-size:clamp(1.7rem,3.4vw,2.6rem)}"
                  ".card{border-width:0 0 1px;background:none}.card .in{padding-inline:0}.badge{padding:0;background:none;text-transform:none}.btn{min-height:48px}.seg,.seg label{border-radius:0}section{padding:72px 0}"),
    "bold": ("sport, events, street food, young brands", "Bricolage Grotesque:600,800", "Figtree:400,500,700",
             ":root{--r:22px}h1{font-size:clamp(2.8rem,9vw,6rem);line-height:.95;letter-spacing:-.03em;font-weight:800}h2{font-size:clamp(2rem,5vw,3.4rem);line-height:1;font-weight:800}.btn{min-height:52px;border-radius:99px;padding-inline:26px}"
             ".card{border-width:2px;border-color:var(--ink)}.steps li{border-left-width:8px}.stats dd{font-size:clamp(3rem,8vw,5.5rem)}"),
    "calm": ("health, therapy, education, elderly care", "Lora:500,700", "Nunito Sans:400,600",
             ":root{--r:20px}body{font-size:17px;line-height:1.7}h1{font-size:clamp(2rem,4.4vw,3rem);font-weight:500}section{padding:72px 0}.card{border-color:transparent;box-shadow:var(--sh)}.wrap{width:min(1040px,100% - 32px)}"),
    "luxury": ("hotel, jewellery, beauty, wedding", "Cormorant Garamond:500,700", "Montserrat:400,500",
               ":root{--r:2px;--r-s:2px;--sh:none}h1,h2{font-weight:500;letter-spacing:-.01em}h1{font-size:clamp(2.8rem,7vw,5rem);line-height:1.05}h2{font-size:clamp(2rem,4vw,3.2rem)}body{font-size:15.5px}section{padding:88px 0}.btn{font-weight:500;padding-inline:28px}.card{border:0;background:none}.card .in{padding-inline:0}"),
    "tech": ("software, product, service for companies", "Space Grotesk:500,700", "Inter:400,500,700",
             ":root{--r:14px;--r-s:10px}h1{font-size:clamp(2.4rem,6vw,4.4rem);line-height:1.04;letter-spacing:-.035em}h2{letter-spacing:-.025em}body{font-size:15.5px}.card,.bento article,.plans article{box-shadow:0 1px 0 var(--line)}.badge{border:1px solid var(--line);background:var(--card)}"),
    "industrial": ("building, workshop, machines, logistics", "Archivo Black:400", "Archivo:400,500,700",
                   ":root{--r:4px;--r-s:4px;--sh:none}h1{font-size:clamp(2.2rem,6vw,4.2rem);line-height:1;font-weight:400}h2,h3{font-weight:400}.steps li,.card{border:2px solid var(--ink)}.steps li{border-left:12px solid var(--accent)}.stats{border-block-width:3px;border-color:var(--ink)}"),
    "playful": ("children, pets, sweets, hobby", "Baloo 2:600,800", "Nunito:400,600",
                ":root{--r:28px;--r-s:18px}h1{font-size:clamp(2.4rem,6.5vw,4.4rem);line-height:1.02;font-weight:800}.btn{border-radius:99px;box-shadow:0 4px 0 color-mix(in srgb,var(--brand) 65%,#000)}.btn:active{transform:translateY(3px);box-shadow:0 1px 0 color-mix(in srgb,var(--brand) 65%,#000)}.btn.ghost{box-shadow:none}.card{border-width:2px}"),
    "clean": ("shop, portal, finance, offices", "Sora:600,700", "Manrope:400,500,700", ":root{--r:12px;--r-s:10px}h1{letter-spacing:-.02em}section{padding:48px 0}"),
}
H, C = "index.html", "contact.html"
# id: (kind of business, look, brand, accent, {file: (link words, sections)}, main action file)
SITES: dict[str, tuple[str, str, str, str, dict[str, tuple[str, str]], str]] = {
    "cafe": ("cafe, bakery, patisserie: one page", "warm", "#8a3f1d", "#e8b04a", {H: ("", "hero menu about gallery hours booking")}, "#booking"),
    "restaurant": ("restaurant with menu page and reservations", "luxury", "#6b1f2a", "#c79a5b", {H: ("[[Home]]", "hero-full about cards quotes hours cta"), "menu.html": ("[[Menu]]", "page-head menu"), "reservation.html": ("[[Reservation]]", "page-head booking faq")}, "reservation.html"),
    "shop": ("online shop: list with filters, product, cart, checkout", "clean", "#1f4e5f", "#f2a541", {H: ("[[Home]]", "hero cards rows newsletter"), "products.html": ("[[Products]]", "products"), "product.html": ("", "product"), "cart.html": ("", "cart"), "checkout.html": ("", "checkout"), C: ("[[Contact]]", "contact faq")}, "products.html"),
    "florist": ("flowers, gifts: occasions, products, same-day delivery", "luxury", "#7a2e4d", "#d9a441", {H: ("[[Home]]", "hero-full cards steps quotes hours"), "products.html": ("[[Bouquets]]", "products"), "product.html": ("", "product"), "cart.html": ("", "cart"), "checkout.html": ("", "checkout")}, "products.html"),
    "clinic": ("doctor, dentist, physiotherapy, vet", "calm", "#1d6a72", "#e7a977", {H: ("[[Home]]", "hero cards team steps hours faq"), "treatments.html": ("[[Treatments]]", "page-head cards faq"), "appointment.html": ("[[Appointment]]", "page-head booking")}, "appointment.html"),
    "beauty": ("hairdresser, barber, nails, spa", "luxury", "#3a2e39", "#c08497", {H: ("", "hero-full menu team gallery hours booking")}, "#booking"),
    "gym": ("gym, yoga, dance, martial arts: classes and plans", "bold", "#d1361f", "#111111", {H: ("[[Home]]", "hero features pricing team cta"), "schedule.html": ("[[Classes]]", "page-head timeline"), C: ("[[Contact]]", "page-head contact hours")}, "index.html#pricing"),
    "hotel": ("hotel, pension, holiday flat", "luxury", "#29483f", "#c8a35f", {H: ("[[Home]]", "hero-full about cards gallery quotes"), "rooms.html": ("[[Rooms]]", "page-head cards compare"), "around.html": ("[[Around]]", "page-head rows events"), "booking.html": ("[[Booking]]", "page-head booking faq")}, "booking.html"),
    "real-estate": ("estate agent: search, homes, one home", "clean", "#1e3a5f", "#d98e32", {H: ("[[Home]]", "hero-search cards stats steps"), "homes.html": ("[[Homes]]", "page-head cards"), "home.html": ("", "page-head gallery about contact"), C: ("[[Contact]]", "page-head contact team")}, "homes.html"),
    "law": ("lawyer, accountant, consultant", "editorial", "#22303c", "#a9803f", {H: ("[[Home]]", "hero cards about steps"), "team.html": ("[[Team]]", "page-head team"), "articles.html": ("[[Articles]]", "page-head posts"), C: ("[[Contact]]", "page-head contact hours")}, C),
    "builder": ("builder, roofer, electrician, workshop", "industrial", "#c2510c", "#f2b705", {H: ("[[Home]]", "hero cards work steps stats contact"), "work.html": ("[[Work]]", "page-head work"), "quote.html": ("[[Quote]]", "page-head contact faq")}, "quote.html"),
    "agency": ("agency, studio, freelancer, photographer", "editorial", "#1b1b1b", "#ff5a36", {H: ("[[Home]]", "hero-center work stats cards"), "project.html": ("", "page-head article gallery"), "about.html": ("[[About]]", "page-head about team timeline"), C: ("[[Contact]]", "page-head contact")}, C),
    "saas": ("software product: features, prices, docs, download", "tech", "#1f5f4a", "#e9b949", {H: ("[[Product]]", "hero-center logos features rows pricing faq cta"), "pricing.html": ("[[Pricing]]", "page-head pricing compare faq"), "docs.html": ("[[Docs]]", "page-head article"), "download.html": ("[[Download]]", "page-head downloads")}, "pricing.html"),
    "app-landing": ("page for a phone app with store links", "tech", "#3b3f8f", "#ffb347", {H: ("", "hero features rows downloads faq")}, "#downloads"),
    "school": ("school, course, language or driving school", "calm", "#2b5d8a", "#f0b03f", {H: ("[[Home]]", "hero cards steps team quotes"), "courses.html": ("[[Courses]]", "page-head cards pricing"), "programme.html": ("[[Programme]]", "page-head timeline"), C: ("[[Register]]", "page-head contact")}, C),
    "event": ("event, concert, conference, festival", "bold", "#5b2a86", "#f5c518", {H: ("[[Event]]", "hero-full stats timeline team"), "tickets.html": ("[[Tickets]]", "page-head pricing faq"), "place.html": ("[[Place]]", "page-head hours gallery")}, "tickets.html"),
    "wedding": ("wedding or celebration invitation with answers", "luxury", "#5c6b4f", "#c9a26b", {H: ("", "hero-full about timeline hours gallery booking")}, "#booking"),
    "magazine": ("blog, news, magazine", "editorial", "#9c2a1f", "#2d2d2d", {H: ("[[Home]]", "posts cards newsletter"), "article.html": ("", "page-head article posts"), "about.html": ("[[About]]", "page-head about team")}, "index.html#posts"),
    "nonprofit": ("association, charity, club", "warm", "#2f6b3c", "#e0a030", {H: ("[[Home]]", "hero stats rows events newsletter"), "projects.html": ("[[Projects]]", "page-head cards"), "join.html": ("[[Join]]", "page-head steps contact")}, "join.html"),
    "kids": ("nursery, toy shop, pet shop, children's club", "playful", "#e0562f", "#2a9d8f", {H: ("", "hero features gallery timeline pricing hours contact")}, "#contact"),
    "resume": ("one person: work, history, contact", "editorial", "#274046", "#e6a15c", {H: ("", "hero work timeline contact")}, "#contact"),
    "company": ("company site: services, about, jobs, news", "clean", "#174a7e", "#e39a2d", {H: ("[[Home]]", "hero cards rows stats posts cta"), "services.html": ("[[Services]]", "page-head cards steps"), "about.html": ("[[About]]", "page-head about timeline team"), "jobs.html": ("[[Jobs]]", "page-head jobs"), C: ("[[Contact]]", "page-head contact hours")}, C),
}


def listing(word: str = "") -> int:
    import panel
    print("Sites:")
    for k, (what, look, brand, _a, pages, _m) in SITES.items():
        if word.lower() in f"{k} {what}".lower():
            print(f"  {k:12} {what} [{len(pages)} page{'s' if len(pages) > 1 else ''}, look {look}, {brand}]")
    print("Looks (--look):")
    for k, (what, d, t, _c) in LOOKS.items():
        print(f"  {k:12} {what} ({d.split(':')[0]} + {t.split(':')[0]})")
    print("Panels:")
    for k, (what, pages) in panel.PANELS.items():
        print(f"  {k:12} {what} [{', '.join(pages)}]")
    return 0


def quiet(fn, *a) -> int:
    """A kit tool's work without its long help text (this tool prints one summary for all of them)."""
    import contextlib
    import io
    with contextlib.redirect_stdout(io.StringIO()):
        return fn(*a)


def look_fonts(root: Path, display: str, text: str, load: bool) -> str:
    """The two fonts in the project; the variables that name them. Offline the page falls back to the system's fonts."""
    (root / "css").mkdir(parents=True, exist_ok=True)
    ok = False
    if load:
        try:
            ok = quiet(fonts.main, [str(root), display, text]) == 0
        except Exception:  # noqa: BLE001 - no internet
            ok = False
    if not ok:
        (root / "css" / "fonts.css").write_text("/* fonts not loaded yet: web-design/fonts . \"%s\" \"%s\" */\n" % (display, text), encoding="utf-8")
    d, t = display.split(":")[0], text.split(":")[0]
    return f':root{{--display:"{d}",Georgia,serif;--text:"{t}",system-ui,"Segoe UI",sans-serif}}\n' + ("" if ok else "/* fonts missing */\n")


def write_site(root: Path, key: str, name: str, lang: str, brand: str, look: str, load: bool) -> int:
    what, look0, brand0, accent, pages, action = SITES[key]
    look, brand = look or look0, brand or brand0
    if look not in LOOKS:
        print(f"no look '{look}': {', '.join(LOOKS)}")
        return 2
    _for, display, text, css = LOOKS[look]
    for d in ("css", "js", "images"):
        (root / d).mkdir(parents=True, exist_ok=True)
    fonts_css = look_fonts(root, display, text, load)
    light, dark = palette(brand, accent, False), palette(brand, accent, True)
    base = (HERE / "site.css").read_text(encoding="utf-8")
    (root / "css/style.css").write_text(base + "\n/* the brand's colours */\n" + light + "\n@media(prefers-color-scheme:dark){" + dark.replace(":root[data-theme=dark]", ":root:not([data-theme=light])")
                                        + "}\n" + dark + "\n", encoding="utf-8")
    (root / "css/sections.css").write_text(EXTRA_CSS, encoding="utf-8")
    (root / "css/look.css").write_text(f"/* look: {look} ({_for}) */\n" + fonts_css + re.sub(r"}(?=[^}\s])", "}\n", css) + "\n", encoding="utf-8")
    shutil.copy(HERE / "ui.js", root / "js/ui.js")
    shop = "cart.html" in pages
    if shop:
        shutil.copy(HERE / "shop.js", root / "js/shop.js")
    nav = [(f, w) for f, (w, _s) in pages.items() if w]
    names: set[str] = {"chevron-right"}
    marks = 0
    for f, (words, secs) in pages.items():
        wanted = secs.split()
        links = nav if len(pages) > 1 else [(f"#{w}", SECTIONS[w][1]) for w in wanted if SECTIONS[w][1]]
        title = "" if f == H else f"{words or '[[page title]]'} | {html.escape(name)}"
        text_ = page.render(wanted, name, lang, links, (action, "[[main action]]"), title, True, shop)
        text_ = text_.replace('content="[[brand colour as #hex]]"', f'content="{re.search(r"--brand:(#[0-9a-f]+)", light)[1]}"')
        target = next((x for x in ("contact.html", "quote.html", "booking.html", "appointment.html", "reservation.html", "products.html", "tickets.html") if x in pages), "#main")
        text_ = text_.replace('href="[[main link]]"', f'href="{action}"').replace('href="[[second link]]"', f'href="{next((a for a, _ in links[1:]), target)}"')
        text_ = re.sub(r'href="#(booking|\[\[(?:section|main section|second section) id\]\])"', lambda m: m[0] if m[1] == "booking" and "booking" in wanted else f'href="{action}"', text_)
        text_ = text_.replace("[[list page].html]", "homes.html" if "homes.html" in pages else H)
        text_ = text_.replace("[[article.html]]", "article.html" if "article.html" in pages else "#posts")
        (root / f).write_text(text_, encoding="utf-8")
        page.stand_ins(root, text_)
        names |= set(page.icons_of(text_))
        marks += text_.count("[[")
    quiet(icons.main, [str(root), ",".join(sorted(names))])
    (root / "404.html").write_text(page.render(["page-head"], name, lang, nav, (action, "[[main action]]"), f"404 | {html.escape(name)}", True, shop)
                                   .replace("[[page title]]", "[[This page is not here]]"), encoding="utf-8")
    print(f"{key}: {len(pages) + 1} pages in {root} ({', '.join([*pages, '404.html'])})")
    print(f"look {look} ({display.split(':')[0]} + {text.split(':')[0]}), brand {brand}, {len(names)} icons, js: ui.js{', shop.js (working cart, filters)' if shop else ''}")
    if "fonts missing" in fonts_css:
        print(f'fonts not in the project yet: web-design/fonts "{root}" "{display}" "{text}"')
    print(f"to do: fill {marks} [[...]] marks with real words (leave out sections this business has nothing true for); draw the pictures over the stand-ins in images/;")
    print("the design's one idea of its own goes into css/look.css. Then: web-design/page check <page>, web-design/check <folder>, look_over.")
    if shop:
        print('prices: <html lang="tr" data-currency="TRY"> formats them; the server counts the order again from ids and amounts.')
    return 0


def main(argv: list[str]) -> int:
    if not argv or argv[0] in ("-h", "--help"):
        print(__doc__)
        return 2
    if argv[0] == "list":
        return listing(argv[1] if len(argv) > 1 else "")
    import panel
    if argv[0] == "show" and len(argv) > 1:
        if argv[1] in panel.PANELS:
            print(json.dumps(panel.PANELS[argv[1]][1], indent=1))
            return 0
        if argv[1] in SITES:
            for f, (w, s) in SITES[argv[1]][4].items():
                print(f"{f:18} {s}")
            return 0
    if len(argv) < 2 or argv[1] not in {**SITES, **panel.PANELS}:
        print(f"no template '{argv[1] if len(argv) > 1 else argv[0]}'\n")
        listing()
        return 2

    def opt(n: str, d: str = "") -> str:
        return argv[argv.index(n) + 1] if n in argv and argv.index(n) + 1 < len(argv) else d
    root = Path(argv[0]).resolve()
    if any((root / f).exists() for f in ("index.html", "css/style.css")):
        print(f"{root} already holds a site: choose a new folder, or take single sections with web-design/page")
        return 2
    root.mkdir(parents=True, exist_ok=True)
    if argv[1] in panel.PANELS:
        return panel.write(root, argv[1], opt("--name", "[[Name]]"), opt("--lang", "en"), opt("--brand"))
    return write_site(root, argv[1], opt("--name", "[[Business name]]"), opt("--lang", "en"), opt("--brand"), opt("--look"), "--no-fonts" not in argv)


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")
    sys.exit(main(sys.argv[1:]))
