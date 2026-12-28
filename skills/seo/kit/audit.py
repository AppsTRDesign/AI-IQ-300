"""The whole search check of a site: every page's title, text, headings, links, pictures, structured data, addresses and the site's own files.
Usage: <http://address or folder> [--max 40] [--focus "keyword"] [--json report.json]

Reads the pages as a search engine does (the HTML that is sent, without running scripts), compares them with each other and lists what harms
results now, what is worth putting right and what is good to have, each with its pages and what to do. The number at the end is the share of
checks passed, a way to compare before and after, not a rank. Speed: site-test/speed. Search for keywords: seo/keywords.
"""
from __future__ import annotations

import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path
from urllib.parse import urldefrag, urljoin, urlsplit

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "_lib"))
import webkit as wk  # noqa: E402

VAGUE = {"home", "anasayfa", "ana sayfa", "untitled", "index", "document", "welcome", "page", "startseite", "accueil", "início"}
SAY = {"click here", "here", "read more", "more", "learn more", "buraya tıklayın", "tıklayın", "devamı", "daha fazla", "detay", "hier", "mehr", "ici", "en savoir plus", "saiba mais"}


def page_rows(p: wk.Page, first: bool, focus: str) -> tuple[list[tuple], int]:
    """(rows, number of checks made) of one page."""
    rows, n = [], 0

    def check(bad, weight, what, do):
        nonlocal n
        n += 1
        if bad:
            rows.append((weight, what, p.where, do))
    robots = (p.meta.get("robots", "") + " " + p.headers.get("x-robots-tag", "")).lower()
    check("noindex" in robots, 1, "kept out of search by noindex", "remove it when the page should be found; keep it on cart, account and search pages")
    t, d = p.title, p.meta.get("description", "")
    check(not t, 1, "no <title>", "one sentence of its own: subject, what makes it different, brand (50-60 characters)")
    check(t and t.lower().strip() in VAGUE, 1, "the title says nothing", "name the subject and the place or brand, not \"Home\"")
    check(len(t) > 65, 2, "title longer than 65 characters is cut in results", "the important words first, 50-60 characters")
    check(t and len(t) < 20 and t.lower() not in VAGUE, 3, "title under 20 characters", "use the room: what, for whom, where")
    check(not d, 2, "no description", "120-155 characters: what the visitor gets, one fact, the next step")
    check(len(d) > 170 or 0 < len(d) < 70, 3, "description too long or too short", "120-155 characters")
    h1 = [h for h in p.heads if h[0] == 1]
    check(not h1, 2, "no <h1>", "one main heading that says what the page is about")
    check(len(h1) > 1, 3, "more than one <h1>", "one main heading; the others become <h2>")
    jump = next((f"h{a[0]} then h{b[0]}" for a, b in zip(p.heads, p.heads[1:]) if b[0] > a[0] + 1), "")
    check(jump, 3, "heading levels jump", "h1 > h2 > h3 without leaving one out; size is the style sheet's work")
    check(not p.lang, 2, "no lang on <html>", 'write the page\'s language: <html lang="tr">')
    check("viewport" not in p.meta, 1, "no viewport line: a phone shows the desktop page small", '<meta name="viewport" content="width=device-width, initial-scale=1">')
    thin = p.words < 120 and not p.forms
    check(thin, 2, "under 120 words in the sent HTML", "real content for the visitor's question, or join it with another page; text that only a script writes is not seen by many readers (AI search above all)")
    check(any(x["alt"] is None for x in p.pics), 2, "pictures without alt", "say what is on it in the page's language; alt=\"\" for a mere ornament")
    check(any(not (x["w"] and x["h"]) for x in p.pics), 3, "pictures without width and height: the page jumps while loading", "write both; CSS may still scale it")
    check(p.pics and p.pics[0]["lazy"], 2, "the first picture is loaded lazily: the page's largest part comes late", 'remove loading="lazy" there, add fetchpriority="high"')
    check(p.ld_bad, 1, "structured data that cannot be read", "the JSON is broken; make it with seo/schema make")
    check(not p.ld and not p.ld_bad, 3 if not first else 2, "no structured data", "seo/schema make (Organization or LocalBusiness on the first page, Product, Article, BreadcrumbList ...)")
    check(not p.meta.get("og:title") or not p.meta.get("og:image"), 3, "no sharing card (og:title, og:image)", "seo/meta tags writes them; the picture 1200 x 630")
    check(any(" ".join(x[1].lower().split()) in SAY for x in p.links), 3, "links that say only \"here\" or \"more\"", "name the target in the link's own words")
    if wk.is_url(p.where):
        check(p.status >= 400, 1, f"answers {p.status}", "bring it back or send it on with 301 to the nearest page, and correct the links to it")
        check(not p.canonical, 3, "no canonical address", "the page's own full address in <link rel=\"canonical\">")
        check(p.canonical and urljoin(p.final, p.canonical).rstrip("/") != urldefrag(p.final)[0].rstrip("/"), 2, "the canonical address names another page", "right only for true copies; else its own address")
        check(p.ms > 1500, 2, "the server takes over 1.5 s to answer", "cache, database queries; measure with site-test/speed")
        check(p.where.startswith("https") and re.search(r'(?:src|href)="http://(?!localhost|127)[^"]+\.(?:js|css|png|jpe?g|webp)', p.html), 1, "http:// files on an https page are blocked", "https:// addresses")
        path = urlsplit(p.where).path
        check(re.search(r"[A-Z_]|%[0-9A-F]{2}|\?.*(id|p)=\d", path + "?" + urlsplit(p.where).query), 3, "address with capitals, underscores or numbers instead of words", "short, lower case, words with hyphens; the old one gets a 301")
    if focus:
        f = focus.lower()
        check(first and f not in t.lower(), 2, f'"{focus}" is not in the title', "use the visitor's own words, once, near the start")
        check(first and not any(f in h[1].lower() for h in p.heads if h[0] < 3), 3, f'"{focus}" is in no main heading', "h1 or one h2, only where it reads naturally")
    return rows, n


def site_rows(target: str, pages: list[wk.Page]) -> tuple[list[tuple], int]:
    rows, n = [], 4
    for name, get in (("title", lambda p: p.title), ("description", lambda p: p.meta.get("description", ""))):
        same = defaultdict(list)
        for p in pages:
            if get(p):
                same[get(p)].append(p.where)
        for text, at in same.items():
            if len(at) > 1:
                rows += [(2, f'the same {name} on {len(at)} pages: "{text[:60]}"', w, "each page answers another question: its own words") for w in at]
    if wk.is_url(target):
        base = "{0.scheme}://{0.netloc}".format(urlsplit(pages[0].final))
        with wk.client() as c:
            def text(path):
                try:
                    r = c.get(base + path)
                    return r.text if r.status_code == 200 and "<html" not in r.text[:300].lower() else ""
                except Exception:  # noqa: BLE001
                    return ""
            robots, sitemap = text("/robots.txt"), text("/sitemap.xml")
            n += 4
            if not robots:
                rows.append((2, "no robots.txt", "site", "seo/sitemap writes it"))
            elif re.search(r"(?ims)^user-agent:\s*\*\s*$(?:(?!^user-agent).)*^disallow:\s*/\s*$", robots):
                rows.append((1, "robots.txt shuts out every search engine", "robots.txt", 'remove "Disallow: /"'))
            m = re.search(r"(?im)^sitemap:\s*(\S+)", robots)
            if not sitemap and not m:
                rows.append((2, "no sitemap", "site", "seo/sitemap writes it from the pages"))
            r = c.get(base + "/this-page-does-not-exist-7f3a")
            if r.status_code == 200:
                rows.append((2, "a missing page answers 200", "site", "the error page must answer 404"))
            if base.startswith("https") and not wk.is_local(base):
                try:
                    r = c.get(base.replace("https://", "http://"))
                    if not str(r.url).startswith("https"):
                        rows.append((1, "http:// does not lead to https://", "site", "301 for every address"))
                except Exception:  # noqa: BLE001
                    pass
        into = Counter(urldefrag(urljoin(p.final, h))[0].rstrip("/") for p in pages for h, *_ in p.links)
        rows += [(3, "only one link leads there", p.where, "link it from pages of the same subject") for p in pages[1:] if into[p.final.rstrip("/")] < 2 and len(pages) > 6]
        bad = {p.where: p.status for p in pages if p.status >= 400}
        rows += [(1, f"links to a page that answers {bad[u]}", f"{p.where} line {ln}", f"correct or remove: {u}") for p in pages for h, _, ln, _ in p.links if (u := urldefrag(urljoin(p.final, h))[0]) in bad]
    else:
        root = Path(target) if Path(target).is_dir() else Path(target).parent
        have = {p.where for p in pages}
        for p in pages:
            for h, _, ln, _ in p.links:
                u = urldefrag(h)[0].split("?")[0]
                if u and not re.match(r"[a-z]+:|//|/|\{", u) and not (root / Path(p.where).parent / u).exists() and u not in have:
                    rows.append((1, "link to a file that is not there", f"{p.where}:{ln}", f"make it or correct the link: {u}"))
        for f, do in (("sitemap.xml", "seo/sitemap FOLDER --base https://the-domain"), ("robots.txt", "the same command writes it")):
            if not (root / f).is_file():
                rows.append((2, f"no {f}", "site", do))
    return rows, n


def main(argv: list[str]) -> None:
    plain, o = wk.args(argv)
    if not plain:
        print(__doc__)
        raise SystemExit(2)
    pages = wk.load(plain[0], int(o.get("max", 40)))
    rows, checks = site_rows(plain[0], pages)
    for i, p in enumerate(pages):
        if p.html or p.status >= 400:
            r, n = page_rows(p, not i or p.where in ("index.html", "index.htm"), o.get("focus", ""))
            rows += r
            checks += n
    print(f"{len(pages)} pages read, {sum(p.words for p in pages)} words" + (f", stopped at --max {o.get('max', 40)}: there may be more" if len(pages) >= int(o.get("max", 40)) and wk.is_url(plain[0]) else ""))
    print("kinds of structured data: " + (", ".join(sorted({str(x.get("@type")) for p in pages for x in p.ld if isinstance(x, dict)})) or "none"))
    wk.report(rows)
    print(f"\n{len(rows)} remarks; {max(0, round(100 * (1 - len(rows) / max(1, checks))))} % of {checks} checks passed")
    if o.get("json"):
        Path(o["json"]).write_text(json.dumps([dict(zip(("weight", "what", "where", "do"), r)) for r in rows], ensure_ascii=False, indent=1), encoding="utf-8")
        print("saved: " + o["json"])


if __name__ == "__main__":
    wk.utf8()
    main(sys.argv[1:])
