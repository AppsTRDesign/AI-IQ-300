"""Harmless trial inputs sent to a site running on this computer, to see which weak place really answers.
Usage: <http://127.0.0.1:PORT/page> [--max 25] [--cookie "session=..."] [--only xss,sql,path,redirect,csrf,errors]

Works on localhost only and refuses every other address. Reads the pages, fills their forms and address values with marks (a quote, a tag that does
nothing, ../, another site) and looks at the answer: is the mark written unescaped, does the database complain, does true / false change the page.
Writes nothing by itself except through the forms it sends: use a copy of the data. Each hit comes with the request that shows it again.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path
from urllib.parse import parse_qsl, urlencode, urljoin, urlsplit, urlunsplit

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "_lib"))
import webkit as wk  # noqa: E402

MARK = "zq7x"
TAG = f"\"'><{MARK}>"
SQL = re.compile(r"SQL syntax|mysqli?_|PDOException|SQLSTATE|ORA-\d{5}|PostgreSQL.*ERROR|unterminated quoted|sqlite3?\.\w*Error|SQLite3::|near \".*\": syntax error|unrecognized token", re.I)
TRACE = re.compile(r"Traceback \(most recent|Fatal error.*on line|Stack trace:|at \w[\w.]+ \(.*:\d+:\d+\)|Whoops, looks like|Warning: \w+\(.*on line", re.I | re.S)
DONT = re.compile(r"log-?out|cikis|delete|sil\b|remove|pay|odeme|install", re.I)


def forms(p: wk.Page) -> list[dict]:
    out = []
    for m in re.finditer(r"(?is)<form\b([^>]*)>(.*?)</form>", p.html):
        a = dict((k.lower(), v) for k, v in re.findall(r"([\w-]+)\s*=\s*[\"']([^\"']*)", m[1]))
        fields = {}
        for tag in re.findall(r"(?is)<(?:input|textarea|select)\b[^>]*>", m[2]):
            f = dict((k.lower(), v) for k, v in re.findall(r"([\w-]+)\s*=\s*[\"']([^\"']*)", tag))
            if f.get("name") and f.get("type") not in ("file", "submit", "button"):
                fields[f["name"]] = (f.get("type", "text"), f.get("value", ""))
        out.append({"at": urljoin(p.final, a.get("action") or p.final), "post": a.get("method", "get").lower() == "post", "fields": fields, "page": p.where})
    return out


def usual(name: str, kind: str, value: str) -> str:
    return value or {"email": "probe@example.com", "number": "1", "date": "2030-01-01", "tel": "5550000000", "checkbox": "on", "password": "Probe-12345"}.get(kind, "1")


def main(argv: list[str]) -> None:
    plain, o = wk.args(argv)
    if not plain or not wk.is_url(plain[0]):
        print(__doc__)
        raise SystemExit(2)
    start = plain[0]
    if not wk.is_local(start):
        raise SystemExit("Only for a site running on this computer (localhost, 127.0.0.1). For a site on the internet: security/headers, which only looks.")
    only = set(filter(None, o.get("only", "").split(",")))
    on = lambda k: not only or k in only  # noqa: E731
    hits, sent, tried = [], 0, set()
    pages = [p for p in wk.crawl(start, int(o.get("max", 25))) if p.html]
    with wk.client() as c:
        if o.get("cookie"):
            c.headers["Cookie"] = o["cookie"]
        spots = []
        for p in pages:
            for h in [p.final, *(urljoin(p.final, x[0]) for x in p.links)]:
                u = urlsplit(h)
                if u.query and u.netloc == urlsplit(start).netloc and not DONT.search(u.path + u.query):
                    q = dict(parse_qsl(u.query, keep_blank_values=True))
                    spots.append((urlunsplit((u.scheme, u.netloc, u.path, "", "")), False, q, p.where))
            for f in forms(p):
                if urlsplit(f["at"]).netloc == urlsplit(start).netloc and not DONT.search(f["at"]):
                    spots.append((f["at"], f["post"], {k: usual(k, *v) for k, v in f["fields"].items()}, f["page"]))
                    if on("csrf") and f["post"] and ("csrf", f["at"]) not in tried and not any(re.search(r"csrf|token|nonce|authenticity", k, re.I) for k in f["fields"]):
                        tried.add(("csrf", f["at"]))
                        hits.append((2, "a form that changes something carries no token of its own", f"{f['at']} (on {f['page']})", "a CSRF token, or SameSite=Lax cookies and a check of Origin"))

        def send(at, post, data):
            nonlocal sent
            sent += 1
            try:
                return c.post(at, data=data, follow_redirects=False) if post else c.get(at, params=data, follow_redirects=False)
            except Exception:  # noqa: BLE001
                return None
        for at, post, data, where in spots:
            for k in data:
                if (at, post, k) in tried or sent > 600 or re.search(r"csrf|_token|nonce", k, re.I):
                    continue
                tried.add((at, post, k))
                show = lambda v: f"{'POST' if post else 'GET'} {at}?{urlencode({**data, k: v})}"  # noqa: B023, E731
                normal = send(at, post, data)
                if normal is None:
                    continue
                if on("xss") or on("errors"):
                    r = send(at, post, {**data, k: TAG})
                    if r is not None and r.is_redirect:
                        r = c.get(urljoin(at, r.headers.get("location", "/")))
                    if r is not None and on("xss") and f"<{MARK}>" in r.text and "html" in r.headers.get("content-type", "html"):
                        hits.append((1, "the visitor's text becomes part of the page", show(TAG), "escape it where it is written (htmlspecialchars, {{ }}, textContent)"))
                    if r is not None and on("errors") and TRACE.search(r.text) and not SQL.search(r.text):
                        hits.append((2, "the error page shows the code", show(TAG), "errors into a log, a plain page for the visitor"))
                if on("sql"):
                    r = send(at, post, {**data, k: data[k] + "'"})
                    if r is not None and SQL.search(r.text) and not SQL.search(normal.text):
                        hits.append((1, "the database reads the visitor's text as SQL", show(data[k] + "'"), "placeholders in the query"))
                    elif r is not None:
                        yes, no = send(at, post, {**data, k: data[k] + "' AND '1'='1"}), send(at, post, {**data, k: data[k] + "' AND '1'='2"})
                        clean = lambda t: re.sub(r"'(?:&#0?39;|&quot;)?|1.{1,12}=.{1,12}[12]|\s+", "", t)  # noqa: E731
                        if yes is not None and no is not None and data[k] and clean(yes.text) == clean(normal.text) and len(clean(no.text)) < 0.9 * len(clean(yes.text)):
                            hits.append((1, "true and false conditions change the page: SQL is read from the value", show(data[k] + "' AND '1'='2"), "placeholders in the query"))
                if on("path") and re.search(r"file|path|page|doc|name|template|img|dosya|sayfa", k, re.I):
                    for t in ("../../../../../../windows/win.ini", "../../../../../../etc/passwd"):
                        r = send(at, post, {**data, k: t})
                        if r is not None and re.search(r"\[fonts\]|root:.*:0:0:", r.text):
                            hits.append((1, "files outside the site can be read", show(t), "a list of names; the resolved path must stay in the folder"))
                            break
                if on("redirect") and re.search(r"url|next|return|redirect|goto|dest", k, re.I):
                    r = send(at, post, {**data, k: "https://example.org/"})
                    if r is not None and r.is_redirect and r.headers.get("location", "").startswith("https://example.org"):
                        hits.append((2, "sends visitors to any site", show("https://example.org/"), "only own paths"))
    print(f"{len(pages)} pages, {len(tried)} inputs, {sent} requests")
    seen = {}
    for w, what, where, do in hits:
        seen.setdefault((what, where.split("?")[0]), (w, what, where, do))
    wk.report(list(seen.values()))
    print("\nnothing answered to these trials; that is no proof. Also check: whose records can be opened by changing the number (security/access), prices, steps left out" if not seen else "")


if __name__ == "__main__":
    wk.utf8()
    main(sys.argv[1:])
