"""A list of sources in one form, made from their addresses, DOIs or ISBNs; and a text checked: every number has its source, every source is used and answers.
Usage: list <url|doi|isbn> [more ...] [--style short|apa|mla|chicago|ieee|bibtex]   |   check <report.md>

Titles, authors and dates are read from the page, Crossref or Open Library: what is not there is left out, not guessed.
"""
from __future__ import annotations

import html
import re
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from pathlib import Path
from urllib.parse import urlsplit

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "_lib"))
import webkit as wk  # noqa: E402
from sources import when  # noqa: E402


def facts(c, x: str) -> dict:
    x = x.strip()
    if m := re.search(r"\b(10\.\d{4,9}/\S+)", x):
        r = c.get(f"https://api.crossref.org/works/{m[1].rstrip('.')}")
        if r.status_code == 200:
            d = r.json()["message"]
            return {"title": html.unescape((d.get("title") or [""])[0]), "by": [(a.get("family", a.get("name", "")), a.get("given", "")) for a in d.get("author", [])], "date": "-".join(f"{n:02d}" for n in (d.get("issued", {}).get("date-parts") or [[0]])[0] if n), "in": html.unescape((d.get("container-title") or [""])[0]), "vol": d.get("volume", ""), "no": d.get("issue", ""), "pages": d.get("page", ""), "url": f"https://doi.org/{m[1].rstrip('.')}", "kind": "article"}
    if re.fullmatch(r"(97[89][- ]?)?[\d][\d -]{8,}[\dXx]", x):
        isbn = re.sub(r"[ -]", "", x)
        d = c.get("https://openlibrary.org/api/books", params={"bibkeys": f"ISBN:{isbn}", "format": "json", "jscmd": "data"}).json().get(f"ISBN:{isbn}")
        if not d:
            return {"title": f"ISBN {isbn} not found", "by": [], "date": "", "in": "", "url": "", "kind": "book"}
        return {"title": d["title"], "by": [(a["name"].split()[-1], " ".join(a["name"].split()[:-1])) for a in d.get("authors", [])], "date": (re.search(r"\d{4}", d.get("publish_date", "")) or [""])[0], "in": ", ".join(p["name"] for p in d.get("publishers", [])), "url": d.get("url", ""), "kind": "book"}
    try:
        p = wk.get(c, x)
    except Exception as e:  # noqa: BLE001
        p = wk.Page(x, "", 0)
        p.error = type(e).__name__
    if not 0 < p.status < 400:
        return {"title": f"NOT REACHED ({p.status or p.error})", "by": [], "date": "", "in": urlsplit(x).hostname or "", "url": x, "kind": "page"}
    if m := re.search(r'name=["\']citation_doi["\'][^>]*content=["\'](10\.[^"\']+)', p.html):
        return facts(c, m[1])
    g = lambda *ps: next((html.unescape(m[1]).strip() for q in ps if (m := re.search(q, p.html, re.S))), "")  # noqa: E731
    who = g(r'"author"\s*:\s*(?:\[\s*)?\{[^{}]*?"name"\s*:\s*"([^"]+)"', r'<meta[^>]*name=["\']author["\'][^>]*content=["\']([^"\']+)')
    day = when(p.html)
    return {"title": g(r'property=["\']og:title["\'][^>]*content=["\']([^"\']+)') or p.title, "by": [(who.split()[-1], " ".join(who.split()[:-1]))] if who and len(who.split()) in (2, 3) else [(who, "")] if who else [], "date": "" if day == "no date" else day, "in": g(r'property=["\']og:site_name["\'][^>]*content=["\']([^"\']+)') or (urlsplit(x).hostname or "").removeprefix("www."), "url": x, "kind": "page"}


def form(d: dict, style: str, n: int) -> str:
    y = d["date"][:4]
    last = lambda a: a[0] + (", " + " ".join(p[0] + "." for p in a[1].split()) if a[1] else "")  # noqa: E731
    full = lambda a: " ".join(filter(None, (a[1], a[0])))  # noqa: E731
    by, seen = d["by"], date.today()
    if style == "apa":
        who = ", ".join(map(last, by[:-1])) + (", & " if len(by) > 1 else "") + last(by[-1]) if by else ""
        return " ".join(filter(None, (who and who.rstrip(".") + ".", f"({y or 'n.d.'}).", f"{d['title']}.", (f"*{d['in']}*" + (f", {d['vol']}" if d.get("vol") else "") + (f"({d['no']})" if d.get("no") else "") + (f", {d['pages']}" if d.get("pages") else "") + ".") if d["in"] else "", d["url"])))
    if style == "mla":
        who = (f"{by[0][0]}, {by[0][1]}".rstrip(", ") + (", et al" if len(by) > 2 else f", and {full(by[1])}" if len(by) == 2 else "") + ".") if by else ""
        return " ".join(filter(None, (who, f'"{d["title"]}."', ", ".join(filter(None, (f"*{d['in']}*" if d["in"] else "", d["date"], d["url"]))) + ".")))
    if style == "chicago":
        who = (f"{by[0][0]}, {by[0][1]}".rstrip(", ") + "".join(f", {full(a)}" for a in by[1:4]) + ".") if by else ""
        return " ".join(filter(None, (who, f'"{d["title"]}."', f"{d['in']}{', ' + d['date'] if d['date'] else ''}." if d["in"] else "", d["url"] + ".")))
    if style == "ieee":
        who = ", ".join(" ".join(p[0] + "." for p in a[1].split()) + " " + a[0] for a in by[:6]).strip()
        return f"[{n}] " + ", ".join(filter(None, (who, f'"{d["title"]},"', f"*{d['in']}*" if d["in"] else "", d["date"]))) + f". [Online]. Available: {d['url']} (seen {seen})"
    if style == "bibtex":
        key = re.sub(r"\W", "", (by[0][0] if by else d["in"].split(".")[0])).lower() + (y or "nd")
        rows = [("title", d["title"]), ("author", " and ".join(f"{a[0]}, {a[1]}".rstrip(", ") for a in by)), ("year", y), ("journal" if d["kind"] == "article" else "publisher" if d["kind"] == "book" else "organization", d["in"]), ("url", d["url"])]
        return f"@{ {'article': 'article', 'book': 'book'}.get(d['kind'], 'misc')}{{{key},\n" + ",\n".join(f"  {k} = {{{v}}}" for k, v in rows if v) + "\n}"
    return f"{n}. [{d['title']}]({d['url']})" + (f", {d['in']}" if d["in"] else "") + (f", {d['date']}" if d["date"] else "")


def main(argv: list[str]) -> None:
    plain, o = wk.args(argv)
    if len(plain) < 2 or plain[0] not in ("list", "check"):
        print(__doc__)
        raise SystemExit(2)
    c = wk.client()
    if plain[0] == "list":
        style = o.get("style", "short")
        if style not in ("short", "apa", "mla", "chicago", "ieee", "bibtex"):
            raise SystemExit("--style short, apa, mla, chicago, ieee or bibtex")
        with ThreadPoolExecutor(6) as ex:
            got = list(ex.map(lambda x: facts(c, x), plain[1:]))
        if style in ("apa", "mla", "chicago"):
            got.sort(key=lambda d: (d["by"][0][0] if d["by"] else d["title"]).lower())
        print("\n".join(form(d, style, i) for i, d in enumerate(got, 1)))
        return
    text = Path(plain[1]).read_text(encoding="utf-8")
    body = re.split(r"(?mi)^#+\s*(sources|references|kaynaklar|kaynakça|quellen|fontes|references bibliographiques)\b", text)[0]
    links = list(dict.fromkeys(re.findall(r"https?://[^\s)\]>\"']+", text)))
    bare = []
    for par in re.split(r"\n\s*\n", re.sub(r"(?m)^#.*$", "", body)):
        if par.lstrip().startswith(("#", "|", "```", "!")) or re.search(r"https?://|\[\d+\]|\[\^", par):
            continue
        bare += [s.strip()[:140] for s in re.split(r"(?<=[.!?])\s+", par) if re.search(r"%\s?\d|\d+([.,]\d+)?\s*(%|percent|million|milyon|billion|milyar|bin\b)|\b(19|20)\d\d\b|(according|göre|laut|selon|segundo)\b", s, re.I)]

    def alive(u):
        try:
            r = c.get(u.rstrip(".,;"))
            return "" if r.status_code < 400 or r.status_code in (401, 403, 405, 429, 999) else str(r.status_code)
        except Exception as e:  # noqa: BLE001
            return type(e).__name__
    with ThreadPoolExecutor(8) as ex:
        dead = [(u, a) for u, a in zip(links, ex.map(alive, links)) if a]
    marks, notes = set(re.findall(r"\[(\d+)\](?!\()", body)), set(re.findall(r"(?m)^\s*(?:\[(\d+)\]|(\d+)\.)\s", text[len(body):]))
    notes = {a or b for a, b in notes}
    print(f"{len(links)} addresses, {len(body.split())} words")
    if bare:
        print(f"\nA FACT WITHOUT A SOURCE NEAR IT ({len(bare)})\n- " + "\n- ".join(bare[:15]))
    if dead:
        print("\nDOES NOT ANSWER\n- " + "\n- ".join(f"{a}: {u}" for u, a in dead))
    if marks - notes:
        print("\nnumbers in the text without an entry: " + ", ".join(sorted(marks - notes, key=int)))
    if marks and notes - marks:
        print("\nentries nobody refers to: " + ", ".join(sorted(notes - marks, key=int)))
    if not (bare or dead or marks - notes):
        print("every fact has a source beside it and every address answers; whether the source says it, only reading shows (web-research/sources)")


if __name__ == "__main__":
    wk.utf8()
    main(sys.argv[1:])
