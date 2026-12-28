"""Pages in several languages tied together: the tags written for a set of addresses, or the whole site checked both ways.
Usage: tags tr=https://x/tr/ en=https://x/en/ [default=https://x/en/]  |  check <http://address or folder> [--max 60]

check finds what makes search engines drop the whole set: a page that does not name itself, a translation that does not point back, a wrong code
(en-UK is en-GB), a relative address, a target that is missing or kept out of search, <html lang> that says something else.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path
from urllib.parse import urljoin

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "_lib"))
import webkit as wk  # noqa: E402

LANGS = set("aa ab af am ar as az ba be bg bn bs ca cs cy da de el en eo es et eu fa fi fr ga gl gu he hi hr hu hy id is it ja ka kk km kn ko ku ky la lb lo lt lv mk ml mn mr ms mt my nb ne nl nn no pa pl ps pt ro ru sd si sk sl so sq sr sv sw ta te tg th tk tl tr tt ug uk ur uz vi xh yi zh zu".split())
WRONG = {"uk": "GB", "en": "", "eu": "", "la": ""}


def code_fault(code: str) -> str:
    if code.lower() == "x-default":
        return ""
    m = re.fullmatch(r"([A-Za-z]{2,3})(?:-([A-Za-z]{4}))?(?:-([A-Za-z]{2}|\d{3}))?", code)
    if not m or m[1].lower() not in LANGS:
        return f'"{code}" is no language code (tr, en, en-GB, zh-Hant)'
    if m[3] and m[3].lower() in WRONG:
        return f'"{code}": region {m[3].upper()} does not exist' + (f", write {m[1]}-{WRONG[m[3].lower()]}" if WRONG[m[3].lower()] else "")
    return ""


def main(argv: list[str]) -> None:
    plain, o = wk.args(argv)
    if len(plain) < 2 or plain[0] not in ("tags", "check"):
        print(__doc__)
        raise SystemExit(2)
    if plain[0] == "tags":
        for x in plain[1:]:
            code, _, url = x.partition("=")
            code = "x-default" if code == "default" else code
            if f := code_fault(code) or ("" if wk.is_url(url) else f"{url}: a full address is needed"):
                raise SystemExit(f)
            print(f'<link rel="alternate" hreflang="{code}" href="{url}">')
        print("(the same block goes into every one of these pages, its own line included)")
        return
    pages = wk.load(plain[1], int(o.get("max", 60)))
    key = lambda u: re.sub(r"(^|/)index\.html?$", r"\1", u).rstrip("/")  # noqa: E731
    by = {key(p.final): p for p in pages}
    rows, n = [], 0
    for p in pages:
        if not p.alternates:
            continue
        n += 1
        me = key(p.final)
        there = {h: key(urljoin(p.final if wk.is_url(p.final) else "", a) if wk.is_url(p.final) else str(Path(p.where).parent / a).replace("\\", "/").removeprefix("./")) for h, a in p.alternates}
        for h, a in p.alternates:
            if f := code_fault(h):
                rows.append((1, f, p.where, "correct the code"))
            if wk.is_url(p.final) and not wk.is_url(a):
                rows.append((1, "relative address in hreflang", p.where, "full address with https://"))
        if me not in there.values() and not any(wk.is_url(a) for _, a in p.alternates if not wk.is_url(p.final)):
            rows.append((1, "does not name itself", p.where, "add its own language line"))
        for h, u in there.items():
            q = by.get(u)
            if q and q is not p:
                if not any(key(urljoin(q.final, a) if wk.is_url(q.final) else str(Path(q.where).parent / a).replace("\\", "/").removeprefix("./")) == me for _, a in q.alternates):
                    rows.append((1, f"{q.where} does not point back", p.where, "every page of the set carries the same block"))
                if q.lang and h != "x-default" and q.lang.split("-")[0].lower() != h.split("-")[0].lower():
                    rows.append((2, f'{q.where} says lang="{q.lang}" but is named {h}', p.where, "make both the same"))
                if q.status >= 400 or "noindex" in q.meta.get("robots", ""):
                    rows.append((1, f"{q.where} cannot be found", p.where, "remove the line or open the page"))
        if "x-default" not in there and len(there) > 1:
            rows.append((3, "no x-default", p.where, "the page for visitors of any other language"))
    print(f"{len(pages)} pages, {n} with language links" + ("" if n else ": nothing to check. One language needs none; more languages: tags"))
    wk.report(rows)
    if n and not rows:
        print("the set is whole")


if __name__ == "__main__":
    wk.utf8()
    main(sys.argv[1:])
