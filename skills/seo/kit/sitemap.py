"""sitemap.xml and robots.txt written from the pages that are really there (and may be found), with the languages of each page.
Usage: <http://address or folder> --base https://the-domain [--out folder] [--ai allow|no-training|block] [--max 500]

Leaves out pages with noindex, pages that answer with an error and copies (canonical elsewhere). lastmod is the file's own date, never today's
for all. robots.txt names the sitemap; --ai no-training shuts out crawlers that collect training text but lets AI search read and cite.
An existing robots.txt keeps its own rules: only the sitemap line and the AI part are renewed.
"""
from __future__ import annotations

import re
import sys
from datetime import datetime
from pathlib import Path
from urllib.parse import urldefrag, urljoin, urlsplit
from xml.sax.saxutils import escape

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "_lib"))
import webkit as wk  # noqa: E402

TRAIN = ["GPTBot", "ClaudeBot", "Google-Extended", "Applebot-Extended", "CCBot", "Meta-ExternalAgent", "Bytespider", "Amazonbot"]
SEARCH = ["OAI-SearchBot", "ChatGPT-User", "Claude-SearchBot", "Claude-User", "PerplexityBot", "Perplexity-User", "DuckAssistBot"]
MARK = ("# AI crawlers (written by seo/sitemap)", "# end of AI crawlers")


def robots(old: str, base: str, ai: str) -> str:
    old = re.sub(rf"(?s){re.escape(MARK[0])}.*?{re.escape(MARK[1])}\n*", "", old)
    old = re.sub(r"(?im)^sitemap:.*\n?", "", old).strip() or "User-agent: *\nDisallow:"
    part = ""
    if ai in ("no-training", "block"):
        names = TRAIN + (SEARCH if ai == "block" else [])
        part = f"\n\n{MARK[0]}\n" + "\n".join(f"User-agent: {n}" for n in names) + f"\nDisallow: /\n{MARK[1]}"
    return f"{old}{part}\n\nSitemap: {base}/sitemap.xml\n"


def main(argv: list[str]) -> None:
    plain, o = wk.args(argv)
    if not plain or not wk.is_url(o.get("base", "")) and not wk.is_url(plain[0]):
        print(__doc__)
        raise SystemExit(2)
    target = plain[0]
    pages = wk.load(target, int(o.get("max", 500)))
    base = (o.get("base") or "{0.scheme}://{0.netloc}".format(urlsplit(pages[0].final))).rstrip("/")
    root = Path(o.get("out") or (target if Path(target).is_dir() else "."))
    rows, left = [], []
    for p in pages:
        if wk.is_url(target):
            u = urlsplit(p.final)
            url, date = base + (u.path or "/") + (f"?{u.query}" if u.query else ""), ""
        else:
            path = re.sub(r"(^|/)index\.html?$", r"\1", p.where)
            url, date = f"{base}/{path}", datetime.fromtimestamp((Path(target) / p.where if Path(target).is_dir() else Path(target)).stat().st_mtime).strftime("%Y-%m-%d")
        canon = urljoin(url, p.canonical).rstrip("/") if p.canonical else ""
        why = ("noindex" if "noindex" in p.meta.get("robots", "").lower() else f"answers {p.status}" if p.status != 200 else
               f"a copy of {canon}" if canon and urlsplit(canon).path.rstrip("/") != urlsplit(url).path.rstrip("/") else
               "an error page" if re.search(r"(^|/)(404|500|offline)\.html?$", p.where) else "a page cut to components" if p.where.endswith("components.html") else "")
        if why:
            left.append(f"{p.where}: {why}")
            continue
        rows.append((urldefrag(url)[0], date, [(h, urljoin(url, a)) for h, a in p.alternates]))
    rows = sorted(dict((r[0], r) for r in rows).values())
    alt = any(r[2] for r in rows)
    xml = ['<?xml version="1.0" encoding="UTF-8"?>', '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"' + (' xmlns:xhtml="http://www.w3.org/1999/xhtml"' if alt else "") + ">"]
    for url, date, alts in rows:
        xml.append(f"  <url><loc>{escape(url)}</loc>" + (f"<lastmod>{date}</lastmod>" if date else "")
                   + "".join(f'<xhtml:link rel="alternate" hreflang="{h}" href="{escape(a)}"/>' for h, a in alts) + "</url>")
    root.mkdir(parents=True, exist_ok=True)
    (root / "sitemap.xml").write_text("\n".join([*xml, "</urlset>", ""]), encoding="utf-8")
    rb = root / "robots.txt"
    rb.write_text(robots(rb.read_text(encoding="utf-8") if rb.is_file() else "", base, o.get("ai", "allow")), encoding="utf-8")
    print(f"{root / 'sitemap.xml'}: {len(rows)} addresses\n{rb}: written" + ("\nleft out:\n  " + "\n  ".join(left) if left else ""))
    print("Next: put both at the root of the domain, then hand the sitemap in once in Google Search Console and Bing Webmaster Tools.")


if __name__ == "__main__":
    wk.utf8()
    main(sys.argv[1:])
