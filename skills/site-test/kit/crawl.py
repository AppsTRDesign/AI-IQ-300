"""Every page of a site checked in one go, without a browser: status, redirects, time, title and description, broken links, pictures, styles and scripts.
Usage: <https://site or http://127.0.0.1:port> [--max 300] [--json report.json] [--external]

Follows the links of the same site from the start page (10 at a time), checks every link, picture, style sheet and script a page
uses (HEAD, then GET when HEAD is refused). Prints the faults first (4xx / 5xx, failed requests, redirect chains of 3 or more,
pages without title or description, duplicate titles, http:// parts on an https page, slow pages over 2 s), then a summary.
--external also checks links to other sites (status only).
"""
from __future__ import annotations

import asyncio
import json
import re
import sys
import time
from collections import Counter, defaultdict
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urldefrag, urljoin, urlsplit


class Page(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.links, self.parts, self.title, self.desc, self._t = [], [], "", None, False

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "a" and a.get("href"):
            self.links.append(a["href"])
        elif tag == "img" and a.get("src"):
            self.parts.append(("picture", a["src"]))
        elif tag == "script" and a.get("src"):
            self.parts.append(("script", a["src"]))
        elif tag == "link" and a.get("href") and any(r in (a.get("rel") or "").lower() for r in ("stylesheet", "icon", "preload", "manifest")):
            self.parts.append(("style" if "stylesheet" in (a.get("rel") or "") else "file", a["href"]))
        elif tag == "meta" and (a.get("name") or "").lower() == "description":
            self.desc = (a.get("content") or "").strip()
        elif tag == "title":
            self._t = True

    def handle_endtag(self, tag):
        if tag == "title":
            self._t = False

    def handle_data(self, data):
        if self._t:
            self.title += data


async def main(argv: list[str]) -> None:
    if not argv or argv[0].startswith("-"):
        print(__doc__)
        raise SystemExit(2)
    import httpx

    def opt(k, d=None):
        return argv[argv.index(k) + 1] if k in argv and argv.index(k) + 1 < len(argv) else d
    start, most, external = argv[0].rstrip("/") + "/", int(opt("--max", "300")), "--external" in argv
    host = urlsplit(start).netloc
    pages: dict[str, dict] = {}
    checked: dict[str, dict] = {}
    used_on: dict[str, set] = defaultdict(set)
    queue, seen = [start], {start}
    sem = asyncio.Semaphore(10)
    async with httpx.AsyncClient(follow_redirects=False, timeout=15, headers={"User-Agent": "Mozilla/5.0 (site check)"}, verify=False) as c:
        async def fetch(url: str, get: bool) -> dict:
            hops, t0, cur = [], time.monotonic(), url
            async with sem:
                for _ in range(8):
                    try:
                        r = await (c.get(cur) if get else c.head(cur))
                        if not get and r.status_code in (403, 405, 501):
                            r = await c.get(cur)
                    except httpx.HTTPError as e:
                        return {"status": 0, "error": type(e).__name__, "hops": hops, "ms": round((time.monotonic() - t0) * 1000)}
                    if r.is_redirect and r.headers.get("location"):
                        hops.append(r.status_code)
                        cur = urljoin(cur, r.headers["location"])
                        continue
                    return {"status": r.status_code, "final": cur, "hops": hops, "ms": round((time.monotonic() - t0) * 1000),
                            "type": r.headers.get("content-type", ""), "text": r.text if get and "html" in r.headers.get("content-type", "") else "",
                            "bytes": len(r.content) if get else int(r.headers.get("content-length") or 0)}
            return {"status": 0, "error": "too many redirects", "hops": hops, "ms": 0}

        while queue and len(pages) < most:
            batch, queue = queue[:10], queue[10:]
            for url, res in zip(batch, await asyncio.gather(*(fetch(u, True) for u in batch))):
                pages[url] = res
                if not res.get("text"):
                    continue
                p = Page()
                try:
                    p.feed(res["text"])
                except Exception:  # noqa: BLE001 - broken HTML: what was read so far
                    pass
                res.update(title=" ".join(p.title.split()), desc=p.desc)
                base = res.get("final") or url
                for kind, ref in p.parts:
                    full = urldefrag(urljoin(base, ref))[0]
                    if full.startswith(("http://", "https://")):
                        used_on[(kind, full)].add(url)
                for href in p.links:
                    full = urldefrag(urljoin(base, href))[0]
                    if not full.startswith(("http://", "https://")):
                        continue
                    full = re.sub(r"/index\.html?$", "/", full)  # / and /index.html are one page
                    if urlsplit(full).netloc == host:
                        if full not in seen and not re.search(r"\.(pdf|zip|jpe?g|png|gif|webp|svg|mp4|mp3|docx?|xlsx?)$", full, re.I):
                            seen.add(full)
                            queue.append(full)
                        used_on[("link", full)].add(url)
                    elif external:
                        used_on[("external", full)].add(url)
        todo = [(k, u) for (k, u) in used_on if u not in pages]
        results = await asyncio.gather(*(fetch(u, False) for _, u in todo))
        for (k, u), res in zip(todo, results):
            checked[u] = {**res, "kind": k}
    faults, warn = [], []
    for u, r in {**pages, **checked}.items():
        where = sorted({p for (k, x), ps in used_on.items() if x == u for p in ps})[:3]
        at = f" (on {', '.join(urlsplit(w).path or '/' for w in where)})" if where else ""
        if not r.get("status") or r["status"] >= 400:
            faults.append(f"{r.get('status') or r.get('error')}  {r.get('kind', 'page')}  {u}{at}")
        elif len(r.get("hops") or []) >= 3:
            warn.append(f"{len(r['hops'])} redirects  {u}")
    titles = Counter(r.get("title") for r in pages.values() if r.get("title"))
    for u, r in pages.items():
        if "html" not in r.get("type", "") or not r.get("status") or r["status"] >= 400:
            continue
        if not r.get("title"):
            warn.append(f"no <title>  {u}")
        elif titles[r["title"]] > 1:
            warn.append(f"title used by {titles[r['title']]} pages: \"{r['title'][:60]}\"  {u}")
        if not r.get("desc"):
            warn.append(f"no meta description  {u}")
        if r.get("ms", 0) > 2000:
            warn.append(f"slow: {r['ms']} ms  {u}")
        if u.startswith("https://") and re.search(r"""(?:src|href)=["']http://""", r.get("text", "")):
            warn.append(f"http:// part on an https page  {u}")
    warn = list(dict.fromkeys(warn))
    print(f"{len(pages)} pages, {len(checked)} links and files checked on {host}")
    print(f"\nFAULTS ({len(faults)}):\n" + ("\n".join(faults) if faults else "none"))
    print(f"\nTO LOOK AT ({len(warn)}):\n" + ("\n".join(warn[:80]) if warn else "none"))
    ms = sorted(r.get("ms", 0) for r in pages.values() if r.get("status"))
    if ms:
        print(f"\npage times: median {ms[len(ms) // 2]} ms, slowest {ms[-1]} ms")
    if out := opt("--json"):
        Path(out).write_text(json.dumps({"pages": {u: {k: v for k, v in r.items() if k != "text"} for u, r in pages.items()},
                                         "checked": checked, "faults": faults, "warnings": warn}, ensure_ascii=False, indent=1), encoding="utf-8")
        print(f"report: {out}")


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    import warnings
    warnings.filterwarnings("ignore")
    asyncio.run(main(sys.argv[1:]))
