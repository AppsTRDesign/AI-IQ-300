"""Every form of a page tried as people really fill it: empty, wrong, right; says what it accepts that it should not, and errors nobody sees.
Usage: <address or .html file> [--form 1] [--send]

Finds the fields and what they want (mail, number, date, required), then: sent empty, with a wrong mail, with very long and foreign text, by keyboard. Without --send
nothing leaves the page: requests that change something are held back and listed. --send only on a test copy of the user's own site.
"""
from __future__ import annotations

import sys
from pathlib import Path
from urllib.parse import urlsplit

HERE = Path(__file__).resolve()
sys.path.insert(0, str(HERE.parents[2] / "_lib"))
sys.path.insert(0, str(HERE.parent))
import webkit as wk  # noqa: E402
from shots import browser, serve  # noqa: E402

FIELDS = """f => [...f.elements].filter(e => /INPUT|SELECT|TEXTAREA/.test(e.tagName) && !/hidden|submit|button|reset|image/.test(e.type)).map((e, i) => { e.dataset.probe = i;
 const r = e.getBoundingClientRect(), l = (e.labels && e.labels[0] && e.labels[0].textContent.trim()) || e.getAttribute('aria-label') || '';
 return {i, tag: e.tagName, type: e.type, name: e.name || e.id, label: l.replace(/\\s+/g, ' ').slice(0, 40), ph: e.placeholder || '', req: e.required || e.getAttribute('aria-required') === 'true', auto: e.autocomplete, max: e.maxLength, seen: r.width > 0 && r.height > 0}; })"""
STATE = """f => ({bad: [...f.elements].filter(e => e.willValidate && !e.checkValidity()).map(e => e.name || e.id), aria: [...f.elements].filter(e => e.getAttribute('aria-invalid') === 'true').map(e => e.name || e.id),
 told: [...document.querySelectorAll('[role=alert],[aria-live],.error,.invalid-feedback,.field-error,.help.is-danger,[class*=error]')].filter(e => e.offsetParent && e.textContent.trim()).map(e => e.textContent.trim().slice(0, 80)), focus: document.activeElement.name || document.activeElement.id || document.activeElement.tagName})"""


TEXT = "document.body.innerText.split('\\n').map(t => t.trim()).filter(Boolean)"


def right(f: dict) -> str:
    n = (f["name"] + f["label"] + f["auto"]).lower()
    return {"email": "deneme.kisi@example.com", "tel": "+90 532 000 00 00", "url": "https://example.com", "number": "2", "date": "2027-06-15", "time": "14:30", "datetime-local": "2027-06-15T14:30", "month": "2027-06", "password": "Deneme-1234!", "color": "#336699", "range": "50"}.get(f["type"]) or ("deneme.kisi@example.com" if "mail" in n else "+90 532 000 00 00" if "phone" in n or "tel" in n else "Çağrı Örnek" if "name" in n or "ad" in n else "Merhaba, bu bir deneme.")


def main(argv: list[str]) -> None:
    send = "--send" in argv
    plain, o = wk.args([a for a in argv if a != "--send"])
    if not plain:
        print(__doc__)
        raise SystemExit(2)
    x = plain[0]
    if (p := Path(x)).is_file():
        x = serve(p.resolve().parent) + p.name
    if send and not wk.local(x):
        print(f"note: real messages go to {urlsplit(x).hostname}")
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        b = browser(pw)
        pg = b.new_page(viewport={"width": 1200, "height": 900})
        held, errs = [], []
        pg.on("pageerror", lambda e: errs.append(str(e).splitlines()[0][:150]))
        pg.on("dialog", lambda d: (errs.append(f"tells by a pop-up window: {d.message[:80]}"), d.dismiss()))

        def gate(route, req):
            if not send and (req.method not in ("GET", "HEAD", "OPTIONS") or getattr(gate, "sent", False) and req.is_navigation_request()):
                held.append(f"{req.method} {req.url[:110]}")
                return route.fulfill(status=200, content_type="application/json", body="{}") if not req.is_navigation_request() else route.abort()
            return route.continue_()
        pg.route("**/*", gate)
        gate.sent = False
        pg.goto(x, wait_until="load", timeout=30_000)
        n = pg.locator("form").count()
        if not n:
            raise SystemExit("no <form> on this page" + (" (fields stand without one: Enter does not send, password managers do not see them)" if pg.locator("input,textarea").count() else ""))
        for k in ([int(o["form"]) - 1] if o.get("form") else range(min(n, 6))):
            faults = []

            def fresh():
                gate.sent = False
                pg.goto(x, wait_until="load", timeout=30_000)
                f = pg.locator("form").nth(k)
                return f, f.evaluate(FIELDS)

            def press(f, enter=False):
                held.clear()
                gate.sent = True
                before = set(pg.evaluate(TEXT))
                btn = f.locator("button:not([type=button]):not([type=reset]),input[type=submit],input[type=image]").first
                try:
                    if enter:
                        f.locator("input[data-probe]:visible").first.press("Enter")
                    else:
                        btn.click(timeout=3000)
                except Exception as e:  # noqa: BLE001
                    return {"gone": True, "why": str(e).splitlines()[0][:100]}
                pg.wait_for_timeout(600)
                try:
                    return {**f.evaluate(STATE), "sent": list(held), "new": [t for t in pg.evaluate(TEXT) if t not in before][:4]}
                except Exception:  # noqa: BLE001 - the page went on
                    return {"sent": list(held) or ["another page"], "bad": [], "aria": [], "told": [], "focus": ""}

            def fill(f, fs, over=None):
                for q in fs:
                    if not q["seen"]:
                        continue
                    e = f.locator(f'[data-probe="{q["i"]}"]')
                    try:
                        if q["tag"] == "SELECT":
                            vals = e.evaluate("e => [...e.options].filter(o => o.value && !o.disabled).map(o => o.value)")
                            if vals:
                                e.select_option(vals[0])
                        elif q["type"] in ("checkbox", "radio"):
                            e.check(timeout=1500, force=True)
                        elif q["type"] != "file":
                            e.fill((over or {}).get(q["i"], right(q)), timeout=2000)
                    except Exception as err:  # noqa: BLE001
                        faults.append(f"{q['name'] or q['type']}: cannot be filled ({str(err).splitlines()[0][:80]})")
            f, fs = fresh()
            vis = [q for q in fs if q["seen"]]
            search = len(vis) == 1 and vis[0]["type"] in ("search", "text") and not vis[0]["req"]
            print(f"\nform {k + 1}: " + ", ".join(f"{q['label'] or q['name'] or q['type']}{'*' if q['req'] else ''} ({q['type']})" for q in vis))
            for q in vis:
                who = q["name"] or q["label"] or q["type"]
                if not q["label"] and q["type"] not in ("checkbox", "radio") or not q["label"] and not q["name"]:
                    faults.append(f"{who}: no label" + (" (a placeholder disappears while typing)" if q["ph"] else ""))
                if ("mail" in (who + q["label"]).lower()) and q["type"] != "email":
                    faults.append(f"{who}: type={q['type']}, a phone shows the wrong keyboard (email)")
                if not q["name"]:
                    faults.append(f"{who}: no name, it is not sent")
            if not search:
                r = press(f)
                if r.get("gone"):
                    faults.append("the send button cannot be pressed: " + r["why"])
                elif r["sent"]:
                    faults.append("sent EMPTY: nothing is required")
                elif not r["told"] and not r["bad"] and not r["new"]:
                    faults.append("sent empty: nothing happens and nothing is said")
                elif r["told"] and not r["aria"]:
                    faults.append("the error is shown but not tied to its field (aria-invalid, aria-describedby)")
                if mail := next((q for q in vis if q["type"] == "email" or "mail" in (q["name"] + q["label"]).lower()), None):
                    f, fs = fresh()
                    fill(f, fs, {mail["i"]: "yanlis@"})
                    if press(f).get("sent"):
                        faults.append('takes "yanlis@" as a mail address')
                f, fs = fresh()
                long = next((q for q in vis if q["type"] == "text" or q["tag"] == "TEXTAREA"), None)
                if long:
                    fill(f, fs, {long["i"]: "Ğüçlü <b>ışık</b> 'O\"Neil' 日本 🙂 " * 40})
                    if pg.evaluate("document.documentElement.scrollWidth > innerWidth + 1"):
                        faults.append("long text pushes the page wide")
            f, fs = fresh()
            fill(f, fs)
            r = press(f, enter=not send and any(q["type"] in ("text", "email", "search") for q in vis))
            if not r.get("sent") and r.get("new") and not r.get("told"):
                r["sent"] = [f'nothing goes to a server, the page only says "{r["new"][0][:90]}"']
            print("filled in rightly: " + ("; ".join(r.get("sent", [])) or f"NOT sent. {', '.join(r.get('told', []) or r.get('bad', []) or ['no reason shown'])}") + (f'; the page says: {r["told"][0]}' if r.get("sent") and r.get("told") else ""))
            for t in dict.fromkeys(faults):
                print(f"- {t}")
        for e in dict.fromkeys(errs):
            print(f"- script: {e}")
        b.close()
    print("\nnothing was really sent; the server's own checks are not tried by this" if not send else "")


if __name__ == "__main__":
    wk.utf8()
    main(sys.argv[1:])
