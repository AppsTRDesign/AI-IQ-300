"""Pages of an admin panel or member area: overview, list, record, board, calendar, inbox, settings, sign-in; written by web-design/template.
Usage: <new folder> <admin|shop-admin|bookings|crm|helpdesk|member|auth> [--name "..."] [--lang tr] [--brand "#hex"]

The tables, boards, calendars and charts work from js/data.js (sample rows, marked as such): put the server's rows there or load them with
fetch into the same shape. Lists sort, search, filter, choose rows, page and keep their state in the address.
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
from _sections import ic  # noqa: E402
from colours import palette  # noqa: E402

BLOCKS: dict[str, str] = {
    "kpis": """<div class="kpis" data-kpis></div>""",
    "chart": """<section class="box"><div class="bh"><h2 data-chart-title>[[Figure that matters most]]</h2><span class="grow"></span><fieldset class="chips"><legend class="sr">[[Period]]</legend><label><input type="radio" name="p" value="7"> 7</label><label><input type="radio" name="p" value="30" checked> 30</label><label><input type="radio" name="p" value="90"> 90</label></fieldset></div><div class="chart" data-chart></div></section>""",
    "today": """<section class="box"><div class="bh"><h2>[[What needs doing today]]</h2></div><ul class="todo" data-today></ul></section>""",
    "table": """<section class="box" data-table="DATA"><div class="bh"><label class="sr" for="q">[[Search]]</label><input id="q" type="search" placeholder="[[Search]]" data-q><fieldset class="chips" data-states><legend class="sr">[[State]]</legend></fieldset><span class="grow"></span><output data-count></output><button class="btn ghost" type="button" data-csv>{i_download} CSV</button></div>
  <div class="bulk" data-bulk hidden><b data-chosen></b><button class="btn ghost" type="button" data-bulk-do="done">[[Mark done]]</button><button class="btn ghost" type="button" data-bulk-do="delete">[[Delete]]</button></div>
  <div class="tw"><table class="cards"><thead></thead><tbody></tbody></table></div><div class="empty" data-empty hidden><p>[[Nothing fits this search]]</p><button class="btn ghost" type="button" data-clear>[[Clear]]</button></div><nav class="pages" aria-label="[[Pages]]" data-pages></nav></section>""",
    "record": """<div class="cols"><section class="box pad" data-record="DATA"><dl class="facts2"></dl></section><section class="box"><div class="bh"><h2>[[History]]</h2></div><ol class="log" data-log></ol></section></div>""",
    "board": """<div class="board" data-board="DATA"></div>""",
    "calendar": """<section class="box" data-calendar><div class="bh"><button class="btn ghost" type="button" data-prev aria-label="[[Previous month]]">{i_chevron-left}</button><h2 aria-live="polite" data-month-name></h2><button class="btn ghost" type="button" data-next aria-label="[[Next month]]">{i_chevron-right}</button><span class="grow"></span><button class="btn ghost" type="button" data-now>[[Today]]</button></div><div class="cal" role="grid"></div></section>""",
    "inbox": """<div class="inbox box" data-inbox><ul class="threads"></ul><section class="talk"><div class="empty"><p>[[Choose a conversation]]</p></div></section></div>""",
    "settings": """<div class="settings"><nav aria-label="[[Settings]]"><a href="#general">[[General]]</a><a href="#people">[[People and roles]]</a><a href="#notices">[[Notifications]]</a><a href="#danger">[[Delete]]</a></nav><div class="stack">
  <form class="box pad" id="general" data-check novalidate data-done="[[Saved]]"><h2>[[General]]</h2><div class="field"><label for="s-name">[[Name]]</label><input id="s-name" name="name" autocomplete="organization" required data-msg="[[Write a name]]"></div><div class="field"><label for="s-mail">[[E-mail for customers]]</label><input id="s-mail" name="email" type="email" autocomplete="email" required data-msg="[[Write a valid e-mail]]"></div><button class="btn" type="submit">[[Save changes]]</button></form>
  <section class="box pad" id="people"><h2>[[People and roles]]</h2><table><thead><tr><th>[[Right]]</th><th>[[Owner]]</th><th>[[Staff]]</th></tr></thead><tbody><tr><td>[[See orders]]</td><td>{i_check}</td><td>{i_check}</td></tr><tr><td>[[Change prices]]</td><td>{i_check}</td><td>{i_minus}</td></tr></tbody></table></section>
  <form class="box pad" id="notices" data-check data-done="[[Saved]]"><h2>[[Notifications]]</h2><label class="switch"><input type="checkbox" role="switch" checked> [[New order by e-mail]]</label><label class="switch"><input type="checkbox" role="switch"> [[Daily summary]]</label><button class="btn" type="submit">[[Save changes]]</button></form>
  <section class="box pad" id="danger"><h2>[[Delete this account]]</h2><p>[[what is lost, and until when it can be brought back]]</p><button class="btn bad" type="button" data-ask="[[Delete the account?]]">[[Delete]]</button></section></div></div>""",
    "member": """<section class="box pad"><h2>[[Hello]], [[name]]</h2><p>[[the next useful thing: next booking, open order]]</p><a class="btn" href="orders.html">[[See it]]</a></section>""",
    "security": """<div class="stack"><form class="box pad" data-check novalidate data-done="[[Password changed]]"><h2>[[Password]]</h2><div class="field"><label for="p-old">[[Current password]]</label><input id="p-old" type="password" autocomplete="current-password" required data-msg="[[Write your current password]]"></div><div class="field"><label for="p-new">[[New password]]</label><input id="p-new" type="password" autocomplete="new-password" minlength="10" required data-msg="[[At least 10 characters]]"></div><button class="btn" type="submit">[[Change password]]</button></form>
  <section class="box pad"><h2>[[Signed-in devices]]</h2><ul class="todo"><li><span>[[Chrome on Windows, this device]]</span></li><li><span>[[Phone, yesterday]]</span><button class="btn ghost" type="button">[[Sign out]]</button></li></ul><button class="btn ghost" type="button" data-ask="[[Sign out everywhere?]]">[[Sign out everywhere]]</button></section>
  <section class="box pad"><h2>[[My data]]</h2><button class="btn ghost" type="button">{i_download} [[Download my data]]</button></section></div>""",
}
FIELD = '<div class="field"><label for="{id}">{label}</label><input id="{id}" name="{name}" type="{type}" autocomplete="{ac}" required {more} data-msg="{msg}"></div>'
MAIL = FIELD.format(id="a-mail", label="[[E-mail]]", name="email", type="email", ac="username", more='inputmode="email"', msg="[[Write a valid e-mail]]")


def pw(ac: str, label: str, more: str = "") -> str:
    return (f'<div class="field"><label for="a-pw">{label}</label><span class="pw"><input id="a-pw" name="password" type="password" autocomplete="{ac}" required {more} data-msg="[[Write the password]]">'
            '<button class="btn ghost" type="button" data-show-pw aria-pressed="false">[[Show]]</button></span></div>')


AUTH = {
    "login.html": ("[[Sign in]]", MAIL + pw("current-password", "[[Password]]") + '<p class="line"><label class="switch"><input type="checkbox" name="stay"> [[Stay signed in]]</label><a href="forgot.html">[[Forgot password?]]</a></p><button class="btn" type="submit">[[Sign in]]</button><p>[[No account?]] <a href="register.html">[[Create one]]</a></p>', "HOME"),
    "register.html": ("[[Create account]]", MAIL + pw("new-password", "[[Password]]", 'minlength="10" aria-describedby="rule"') + '<p id="rule" class="muted">[[At least 10 characters; a sentence works well]]</p><label class="switch"><input type="checkbox" required data-msg="[[Please accept the terms]]"> <span>[[I accept the]] <a href="[[terms]]">[[terms]]</a></span></label><button class="btn" type="submit">[[Create account]]</button><p>[[Have an account?]] <a href="login.html">[[Sign in]]</a></p>', "sent.html"),
    "forgot.html": ("[[New password]]", '<p>[[We send a link that works once, for 30 minutes.]]</p>' + MAIL + '<button class="btn" type="submit">[[Send link]]</button><p><a href="login.html">[[Back to sign in]]</a></p>', "sent.html"),
    "sent.html": ("[[Look at your inbox]]", '<p>[[If the address is known here, a mail is on its way. Look in spam too.]]</p><button class="btn ghost" type="button" data-again="60">[[Send again]]</button><p><a href="login.html">[[Back to sign in]]</a></p>', ""),
    "reset.html": ("[[Choose a new password]]", pw("new-password", "[[New password]]", 'minlength="10"') + '<button class="btn" type="submit">[[Save and sign in]]</button>', "login.html"),
}
# page: (menu words, icon, title, blocks "name" or "table:data")
DASH = ("[[Overview]]", "layout-dashboard", "[[Overview]]", "kpis chart today")
SET = ("[[Settings]]", "settings", "[[Settings]]", "settings")
PANELS: dict[str, tuple[str, dict]] = {
    "admin": ("general panel: overview, list, record, settings, sign-in", {"index.html": DASH, "records.html": ("[[Records]]", "list", "[[Records]]", "table:orders"), "record.html": ("", "", "[[Record]]", "record:orders"), "people.html": ("[[People]]", "users", "[[People]]", "table:people"), "settings.html": SET, **{k: None for k in AUTH}}),
    "shop-admin": ("shop: orders, products, customers, stock", {"index.html": DASH, "orders.html": ("[[Orders]]", "shopping-bag", "[[Orders]]", "table:orders"), "order.html": ("", "", "[[Order]]", "record:orders"), "products.html": ("[[Products]]", "package", "[[Products]]", "table:products"), "customers.html": ("[[Customers]]", "users", "[[Customers]]", "table:people"), "settings.html": SET, "login.html": None, "forgot.html": None, "sent.html": None, "reset.html": None}),
    "bookings": ("appointments, rooms, tables: calendar and list", {"index.html": ("[[Calendar]]", "calendar", "[[Calendar]]", "calendar"), "list.html": ("[[Bookings]]", "list", "[[Bookings]]", "table:orders"), "booking.html": ("", "", "[[Booking]]", "record:orders"), "figures.html": ("[[Figures]]", "bar-chart-3", "[[Figures]]", "kpis chart"), "customers.html": ("[[Customers]]", "users", "[[Customers]]", "table:people"), "settings.html": SET, "login.html": None, "forgot.html": None, "sent.html": None, "reset.html": None}),
    "crm": ("sales: board of stages, contacts, one contact", {"index.html": ("[[Board]]", "kanban", "[[Board]]", "board:orders"), "contacts.html": ("[[Contacts]]", "users", "[[Contacts]]", "table:people"), "contact.html": ("", "", "[[Contact]]", "record:people"), "figures.html": ("[[Figures]]", "bar-chart-3", "[[Figures]]", "kpis chart"), "settings.html": SET, "login.html": None, "forgot.html": None, "sent.html": None, "reset.html": None}),
    "helpdesk": ("support: inbox beside the conversation, tickets", {"index.html": ("[[Inbox]]", "inbox", "[[Inbox]]", "inbox"), "tickets.html": ("[[Tickets]]", "ticket", "[[Tickets]]", "table:orders"), "figures.html": ("[[Figures]]", "bar-chart-3", "[[Figures]]", "kpis chart"), "settings.html": SET, "login.html": None, "forgot.html": None, "sent.html": None, "reset.html": None}),
    "member": ("member area: home, orders, profile, security, sign-in and sign-up", {"index.html": ("[[Home]]", "house", "[[My account]]", "member today"), "orders.html": ("[[Orders]]", "shopping-bag", "[[Orders]]", "table:orders"), "order.html": ("", "", "[[Order]]", "record:orders"), "security.html": ("[[Security]]", "shield-check", "[[Security]]", "security"), "settings.html": SET, **{k: None for k in AUTH}}),
    "auth": ("sign-in, sign-up, forgotten password, new password", {k: None for k in AUTH}),
}


def shell(name: str, lang: str, title: str, body: str, cls: str = "") -> str:
    body = re.sub(r"\{i_([a-z0-9-]+)\}", lambda m: ic(m.group(1)), body)
    return f"""<!DOCTYPE html>
<html lang="{html.escape(lang)}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="robots" content="noindex">
<title>{title} | {html.escape(name)}</title>
<link rel="icon" href="images/logo.svg" type="image/svg+xml">
<link rel="stylesheet" href="css/style.css">
<script src="js/ui.js" defer></script>{'' if cls else chr(10) + '<script src="js/data.js" defer></script>' + chr(10) + '<script src="js/panel.js" defer></script>'}
</head>
<body>
{body}
</body>
</html>
"""


def write(root: Path, key: str, name: str, lang: str, brand: str) -> int:
    import icons
    import page
    what, pages = PANELS[key]
    brand = brand or "#2f5d50"
    for d in ("css", "js", "images"):
        (root / d).mkdir(parents=True, exist_ok=True)
    light, dark = palette(brand, None, False), palette(brand, None, True)
    (root / "css/style.css").write_text((HERE / "admin.css").read_text(encoding="utf-8") + (HERE / "panel.css").read_text(encoding="utf-8") + "\n" + light + "\n@media(prefers-color-scheme:dark){"
                                        + dark.replace(":root[data-theme=dark]", ":root:not([data-theme=light])") + "}\n" + dark + "\n:root{--on:var(--on-brand)}\n", encoding="utf-8")
    shutil.copy(HERE / "ui.js", root / "js/ui.js")
    names: set[str] = set()
    marks, home = 0, next((f for f, v in pages.items() if v), "[[home page]]")
    menu = "".join(f'<a href="{f}">{ic(v[1])}<span>{v[0]}</span></a>' for f, v in pages.items() if v and v[0])
    if len([v for v in pages.values() if v]):
        shutil.copy(HERE / "panel.js", root / "js/panel.js")
        (root / "js/data.js").write_text(sample(lang, next((f for f, v in pages.items() if v and v[3].startswith("record")), "")), encoding="utf-8")
    for f, v in pages.items():
        if v is None:
            title, inner, to = AUTH[f]
            to = home if to == "HOME" else to
            inner = inner if "register.html" in pages or f != "login.html" else re.sub(r"<p>\[\[No account.*?</p>", "", inner)
            text = shell(name, lang, title, f'<main class="auth"><form class="box" data-check novalidate{" action=" + chr(34) + to + chr(34) if to else ""}><img src="images/logo.svg" alt="{html.escape(name)}" width="40" height="40"><h1>{title}</h1>{inner}</form></main>', "auth")
        else:
            words, _icon, title, blocks = v
            parts = []
            for b in blocks.split():
                kind, _, data = b.partition(":")
                parts.append(BLOCKS[kind].replace("DATA", data))
            new = '<button class="btn" type="button" data-new>{i_plus} [[New]]</button>' if "table" in blocks or "calendar" in blocks or "board" in blocks else ""
            text = shell(name, lang, title, f"""<div class="app"><aside class="side"><a class="brand" href="{home}">{html.escape(name)}</a><nav aria-label="[[Main]]">{menu}</nav><div class="me"><b>[[user name]]</b><br><a href="login.html">[[Sign out]]</a></div></aside>
<div class="main"><header class="head"><button class="menu btn ghost" type="button" aria-label="[[Menu]]">{ic("menu")}</button><h1>{title}</h1><span class="grow"></span><button class="btn ghost" type="button" data-theme-switch aria-label="[[Light or dark]]">{ic("moon")}</button>{new}</header>
<main class="page" id="main">{chr(10).join(parts)}</main></div></div>""")
        (root / f).write_text(text, encoding="utf-8")
        page.stand_ins(root, text)
        names |= set(page.icons_of(text))
        marks += text.count("[[")
    import contextlib
    import io
    with contextlib.redirect_stdout(io.StringIO()):
        icons.main([str(root), ",".join(sorted(names | {"arrow-up", "arrow-down", "x"}))])
    print(f"{key}: {len(pages)} pages in {root} ({', '.join(pages)})\n{what}; brand {brand}, {len(names)} icons")
    print(f"to do: fill {marks} [[...]] marks; js/data.js holds SAMPLE rows: put the real columns and rows (or fetch) in the same shape; images/logo.svg is a stand-in.")
    print("sign-in pages post nowhere yet: give each form its server address as action and answer there (rules: use_skill web-design part=\"sign-in\").")
    return 0


def sample(lang: str, record: str) -> str:
    """js/data.js: columns and SAMPLE rows of every list, the figures, the day's work, the conversations."""
    tr = lang.startswith("tr")

    def w(en: str, t: str) -> str:
        return t if tr else en
    states = {"wait": w("Waiting", "Bekliyor"), "ok": w("Done", "Tamamlandı"), "bad": w("Cancelled", "İptal")}
    people = w("Alex Morgan,Sam Carter,Robin Lee,Kim Novak,Chris Dale,Jo Park", "Deniz Ak,Ege Tan,Umut Kaya,Derya Su,Evren Taş,Yağmur Er").split(",")
    order = [{"id": 1001 + i, "name": people[i % 6], "date": f"2026-12-{28 - i % 27:02d}", "total": 120 + (i * 137) % 900, "state": ["wait", "ok", "ok", "bad", "ok"][i % 5]} for i in range(57)]
    folk = [{"id": i + 1, "name": p, "mail": f"kisi{i + 1}@example.com", "orders": 1 + i * 3 % 11, "state": "ok"} for i, p in enumerate(people)]
    goods = [{"id": i + 1, "name": w("Product ", "Ürün ") + str(i + 1), "price": 90 + i * 35, "stock": (i * 7) % 23, "state": "ok" if (i * 7) % 23 > 4 else "wait"} for i in range(18)]
    col = lambda k, en, t, kind="": {"key": k, "label": w(en, t), "kind": kind}  # noqa: E731
    data = {"sample": True, "currency": w("USD", "TRY"), "states": states, "record": record,
            "words": {"rows": w("rows", "kayıt"), "chosen": w("chosen", "seçildi"), "all": w("All", "Hepsi"), "deleted": w("Deleted", "Silindi"), "saved": w("Saved", "Kaydedildi"), "cancel": w("Cancel", "Vazgeç"), "yes": w("Yes, do it", "Evet, yap"),
                      "save": w("Save", "Kaydet"), "required": w("Fill this in", "Bu alanı doldurun"), "ask": w("Delete the chosen rows?", "Seçilen kayıtlar silinsin mi?"), "sort": w("sort by", "sırala:"), "pick": w("choose", "seç"), "move": w("Move to", "Taşı:"), "reply": w("Reply", "Yanıtla"), "send": w("Send", "Gönder"), "back": w("Back", "Geri")},
            "kpis": [{"label": w("Today", "Bugün"), "value": 1840, "money": True, "was": 1610}, {"label": w("Orders", "Sipariş"), "value": 23, "was": 27}, {"label": w("New customers", "Yeni müşteri"), "value": 6, "was": 4}, {"label": w("Waiting", "Bekleyen"), "value": 12, "was": 12}],
            "series": [40 + (i * 37) % 60 + i // 3 for i in range(90)],
            "today": [{"text": w("12 orders wait to be sent", "12 sipariş gönderilmeyi bekliyor"), "href": "#"}, {"text": w("4 products are almost out of stock", "4 ürün tükenmek üzere"), "href": "#"}],
            "log": [{"at": "2026-12-28 09:14", "who": people[0], "text": w("changed the state to Done", "durumu Tamamlandı yaptı")}, {"at": "2026-12-27 17:40", "who": people[1], "text": w("created it", "kaydı açtı")}],
            "threads": [{"name": p, "at": f"{9 + i}:1{i}", "messages": [{"me": False, "text": w("Hello, where is my order?", "Merhaba, siparişim nerede?")}, {"me": True, "text": w("It left today.", "Bugün yola çıktı.")}]} for i, p in enumerate(people[:4])],
            "lists": {"orders": {"columns": [col("id", "No", "No"), col("name", "Name", "Ad"), col("date", "Date", "Tarih", "date"), col("total", "Total", "Tutar", "money"), col("state", "State", "Durum", "state")], "rows": order},
                      "people": {"columns": [col("name", "Name", "Ad"), col("mail", "E-mail", "E-posta"), col("orders", "Orders", "Sipariş", "number"), col("state", "State", "Durum", "state")], "rows": folk},
                      "products": {"columns": [col("name", "Name", "Ad"), col("price", "Price", "Fiyat", "money"), col("stock", "Stock", "Stok", "number"), col("state", "State", "Durum", "state")], "rows": goods}}}
    return "// SAMPLE data: replace the rows with the server's own (same shape), then set sample: false.\nwindow.DATA = " + json.dumps(data, ensure_ascii=False, indent=1) + ";\n"


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")
    import template
    if len(sys.argv) < 3:
        print(__doc__)
        sys.exit(2)
    sys.exit(template.main(sys.argv[1:]))
