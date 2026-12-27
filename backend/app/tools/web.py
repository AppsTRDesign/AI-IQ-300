"""Web research: search APIs (Google, Yandex, Bing, Brave, Tavily, SearXNG) when configured, then the free ddgs
metasearch library (Google, Yahoo, Bing, Yandex, Brave backends in parallel), Wikipedia/Wikidata and the built-in
keyless engines, and as the last resort the same search pages in a warm background browser; results fused across engines (reciprocal rank fusion), off-topic results dropped, engines that
answer with challenges or unrelated results rested for a while; page reading with a real-browser fallback for JS
pages, structured data (JSON-LD) extraction, an archived copy (Wayback Machine) for pages that cannot be read, and
parallel multi-source research.

Policy: this module does NOT try to defeat bot protection (no challenge solving, fingerprint spoofing or proxy
rotation). When a site blocks automated access, the result says so clearly so the agent uses other sources
instead of treating a block page as content.
"""
from __future__ import annotations

import asyncio
import base64
import datetime
import json
import math
import re
import time
from html import unescape
from pathlib import Path
from urllib.parse import parse_qs, quote_plus, unquote, urlparse

import httpx

from ..config import get_secret, load_settings

UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) "
      "Chrome/131.0.0.0 Safari/537.36")
HEADERS = {"User-Agent": UA, "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
           "Accept-Language": "tr-TR,tr;q=0.9,en-US;q=0.8,en;q=0.7"}
# Sites whose published robot policy asks for an honest, identifying User-Agent (Wikimedia).
HONEST_UA = "AI-IQ-300/0.3 (local research assistant; https://github.com/AppsTRDesign)"
HONEST_DOMAINS = re.compile(r"(^|\.)(wikipedia|wikimedia|wikidata|wiktionary)\.org$", re.I)


def headers_for(url: str) -> dict:
    host = urlparse(url).hostname or ""
    return {**HEADERS, "User-Agent": HONEST_UA} if HONEST_DOMAINS.search(host) else HEADERS


BLOCK_MARKERS = re.compile(
    r"attention required|just a moment\.\.\.|cf-chl|cf_chl|enable javascript and cookies|checking your browser|"
    r"sorry, you have been blocked|access denied|captcha|are you a robot|unusual traffic|request blocked|"
    r"ddos protection|perimeterx|datadome", re.I)


def _strip(s: str) -> str:
    return unescape(re.sub(r"<[^>]+>", "", s or "")).strip()


def _clean_url(u: str) -> str:
    if "duckduckgo.com/l/" in u:  # DDG redirect wrapper
        q = parse_qs(urlparse(u if u.startswith("http") else "https:" + u).query)
        return unquote(q.get("uddg", [u])[0])
    if "bing.com/ck/a" in u:  # Bing click tracker: u=a1<base64url of the real URL>
        enc = parse_qs(urlparse(u).query).get("u", [""])[0]
        if enc.startswith("a1"):
            try:
                real = base64.urlsafe_b64decode(enc[2:] + "=" * (-len(enc[2:]) % 4)).decode()
                if real.startswith("http"):
                    return real
            except (ValueError, UnicodeDecodeError):
                pass
    return u


STOP_WORDS = {"ve", "ile", "için", "bir", "en", "the", "and", "for", "of", "in", "a", "to", "nasıl", "nedir", "how", "what"}


def _terms(text: str) -> set[str]:
    """Meaningful query words (numbers such as years are not topic words)."""
    return {w for w in re.findall(r"\w+", text.lower()) if len(w) > 1 and not w.isdigit() and w not in STOP_WORDS}


def _relevance(query_terms: set[str], r: dict) -> int:
    hay = f"{r['title']} {r['snippet']} {r['url']}".lower()
    return sum(1 for w in query_terms if w in hay or (len(w) > 4 and w[:5] in hay))  # stem match: tarifi ~ tarif


# ------------------------------------------------------------------ search engines
class EngineBlocked(Exception):
    """The engine answered with a challenge or rate-limit page instead of results."""


def _check(r: httpx.Response, found: int) -> None:
    if not found and (r.status_code in (202, 403, 429, 503) or re.search(r"anomaly|captcha|challenge", r.text[:20000], re.I)):
        raise EngineBlocked(f"HTTP {r.status_code}")


async def _ddg(c: httpx.AsyncClient, q: str) -> list[dict]:
    r = await c.post("https://html.duckduckgo.com/html/", data={"q": q, "kl": "tr-tr"})
    out = []
    for block in re.findall(r'<div class="result results_links.*?</div>\s*</div>', r.text, re.S):
        m = re.search(r'class="result__a" href="([^"]+)"[^>]*>(.*?)</a>', block, re.S)
        sn = re.search(r'class="result__snippet"[^>]*>(.*?)</a>', block, re.S)
        if m:
            out.append({"url": _clean_url(unescape(m.group(1))), "title": _strip(m.group(2)), "snippet": _strip(sn.group(1) if sn else "")})
    _check(r, len(out))
    return out


async def _ddg_lite(c: httpx.AsyncClient, q: str) -> list[dict]:
    r = await c.post("https://lite.duckduckgo.com/lite/", data={"q": q})
    links = re.findall(r"<a rel=\"nofollow\" href=\"([^\"]+)\" class='result-link'>(.*?)</a>", r.text, re.S)
    snips = re.findall(r"<td class='result-snippet'>(.*?)</td>", r.text, re.S)
    _check(r, len(links))
    return [{"url": _clean_url(unescape(u)), "title": _strip(t), "snippet": _strip(snips[i]) if i < len(snips) else ""}
            for i, (u, t) in enumerate(links)]


async def _bing(c: httpx.AsyncClient, q: str) -> list[dict]:
    r = await c.get(f"https://www.bing.com/search?q={quote_plus(q)}&setlang=tr")
    out = []
    for li in re.findall(r'<li class="b_algo".*?</li>', r.text, re.S):
        m = re.search(r'<h2[^>]*><a[^>]+href="([^"]+)"[^>]*>(.*?)</a>', li, re.S)
        sn = re.search(r"<p[^>]*>(.*?)</p>", li, re.S)
        if m and m.group(1).startswith("http"):
            out.append({"url": _clean_url(unescape(m.group(1))), "title": _strip(m.group(2)), "snippet": _strip(sn.group(1) if sn else "")})
    _check(r, len(out))
    return out


async def _wikipedia(c: httpx.AsyncClient, q: str) -> list[dict]:
    out = []
    for lang in ("tr", "en"):
        r = await c.get(f"https://{lang}.wikipedia.org/w/api.php", headers={"User-Agent": HONEST_UA},
                        params={"action": "query", "list": "search", "srsearch": q, "format": "json", "srlimit": 3})
        for it in r.json().get("query", {}).get("search", []):
            out.append({"url": f"https://{lang}.wikipedia.org/wiki/{quote_plus(it['title'].replace(' ', '_'))}",
                        "title": it["title"], "snippet": _strip(it.get("snippet"))})
    return out


DDGS_BACKENDS = ("google", "yahoo", "bing", "yandex", "brave")


def _ddgs_sync(q: str, backend: str) -> list[dict]:
    from ddgs import DDGS
    from ddgs.exceptions import DDGSException
    try:
        rows = DDGS(timeout=6).text(q, region="tr-tr", safesearch="moderate", max_results=10, backend=backend)
    except DDGSException as e:
        if "no results" in str(e).lower():
            return []
        raise
    out = [{"url": r.get("href", ""), "title": r.get("title", ""), "snippet": r.get("body", "")} for r in rows or []]
    # Some ddgs versions glue the following results' titles onto a title ("A | SiteB | SiteC..."): cut each title
    # where the next result's title starts.
    for cur, nxt in zip(out, out[1:]):
        head = nxt["title"][:25]
        if len(head) >= 12 and (at := cur["title"].find(head, 8)) > 0:
            cur["title"] = cur["title"][:at].rstrip(" -|·")
    for r in out:
        r["title"] = r["title"][:160]
    return out


async def _ddgs(q: str, backend: str) -> list[dict]:
    """ddgs (github.com/deedy5/ddgs): a free metasearch library; one backend per call, run in a worker thread."""
    return await asyncio.to_thread(_ddgs_sync, q, backend)


async def _wikidata(c: httpx.AsyncClient, q: str) -> list[dict]:
    """Entities (brands, products, places, people) with a one-line description."""
    r = await c.get("https://www.wikidata.org/w/api.php", headers={"User-Agent": HONEST_UA},
                    params={"action": "wbsearchentities", "search": q, "language": "tr", "uselang": "tr", "format": "json",
                            "limit": 4})
    return [{"url": f"https://www.wikidata.org/wiki/{x['id']}", "title": x.get("label", x["id"]),
             "snippet": x.get("description", "")} for x in r.json().get("search", [])]


async def _google(c: httpx.AsyncClient, q: str, key: str, cx: str) -> list[dict]:
    """Google Programmable Search (Custom Search JSON API): an API key and a search engine ID (cx)."""
    r = await c.get("https://www.googleapis.com/customsearch/v1", params={"key": key, "cx": cx, "q": q, "num": 10})
    r.raise_for_status()
    return [{"url": x["link"], "title": x.get("title", ""), "snippet": x.get("snippet", "")} for x in r.json().get("items", [])]


async def _yandex(c: httpx.AsyncClient, q: str, key: str, folder: str) -> list[dict]:
    """Yandex Search API (Yandex Cloud, v2): an API key and the cloud folder ID; the answer is base64 XML."""
    r = await c.post("https://searchapi.api.cloud.yandex.net/v2/web/search", headers={"Authorization": f"Api-Key {key}"},
                     json={"query": {"searchType": "SEARCH_TYPE_TR", "queryText": q}, "folderId": folder,
                           "responseFormat": "FORMAT_XML", "groupSpec": {"groupsOnPage": "10"}})
    r.raise_for_status()
    xml = base64.b64decode(r.json().get("rawData", "")).decode("utf-8", "replace")
    out = []
    for doc in re.findall(r"<doc\b.*?</doc>", xml, re.S):
        url = re.search(r"<url>(.*?)</url>", doc, re.S)
        title = re.search(r"<title>(.*?)</title>", doc, re.S)
        passage = re.search(r"<passage>(.*?)</passage>", doc, re.S) or re.search(r"<headline>(.*?)</headline>", doc, re.S)
        if url:
            out.append({"url": unescape(url.group(1)), "title": _strip(title.group(1) if title else ""),
                        "snippet": _strip(passage.group(1) if passage else "")})
    return out


async def _bing_api(c: httpx.AsyncClient, q: str, key: str) -> list[dict]:
    """Bing Web Search API v7 (Azure key). Microsoft stopped selling it in 2025; existing keys keep working."""
    r = await c.get("https://api.bing.microsoft.com/v7.0/search", params={"q": q, "count": 10, "mkt": "tr-TR"},
                    headers={"Ocp-Apim-Subscription-Key": key})
    r.raise_for_status()
    return [{"url": x["url"], "title": x.get("name", ""), "snippet": x.get("snippet", "")}
            for x in r.json().get("webPages", {}).get("value", [])]


async def _brave(c: httpx.AsyncClient, q: str, key: str) -> list[dict]:
    r = await c.get("https://api.search.brave.com/res/v1/web/search", params={"q": q, "count": 10},
                    headers={"X-Subscription-Token": key, "Accept": "application/json"})
    r.raise_for_status()
    return [{"url": x["url"], "title": x.get("title", ""), "snippet": _strip(x.get("description")), "date": _day(x.get("page_age"))}
            for x in r.json().get("web", {}).get("results", [])]


async def _tavily(c: httpx.AsyncClient, q: str, key: str) -> list[dict]:
    r = await c.post("https://api.tavily.com/search", json={"api_key": key, "query": q, "max_results": 10})
    r.raise_for_status()
    return [{"url": x["url"], "title": x.get("title", ""), "snippet": x.get("content", "")[:400], "date": _day(x.get("published_date"))} for x in r.json().get("results", [])]


SEARX_SEEN: dict[str, dict] = {}  # query -> the engines SearXNG used / that did not answer (for the search report)


SEARX_START_WAIT = 4.0  # a stopped local SearXNG: this long for it, then the backup engines answer this search


async def _searxng(c: httpx.AsyncClient, q: str, base: str) -> list[dict]:
    try:
        r = await c.get(f"{base.rstrip('/')}/search", params={"q": q, "format": "json"})
    except (httpx.ConnectError, httpx.RemoteProtocolError):
        # this app's own SearXNG (WSL service / Docker container) was stopped: it is started in the background (one
        # shared start) and this search waits only a few seconds for it - the backup engines answer meanwhile instead
        # of the search waiting up to 25 s for the start
        from . import searx_local
        if not searx_local.local_url(base):
            raise
        start = asyncio.ensure_future(searx_local.ensure(wait=60))
        try:
            up = await asyncio.wait_for(asyncio.shield(start), SEARX_START_WAIT)
        except asyncio.TimeoutError:
            up = False
        if not up:
            raise
        r = await c.get(f"{base.rstrip('/')}/search", params={"q": q, "format": "json"})
    r.raise_for_status()
    data = r.json()
    # After some minutes without a search all of its engines time out together, and the next search brings 45 results in a
    # second (2026-12-20, its own log at 12:52, 13:00, 13:06): asked again at once, instead of 12-20 s with the backups.
    t0 = time.monotonic()
    while not data.get("results") and time.monotonic() - t0 < 4 and any(
            "timeout" in str(u).lower() for u in data.get("unresponsive_engines") or []):
        r = await c.get(f"{base.rstrip('/')}/search", params={"q": q, "format": "json"})
        r.raise_for_status()
        data = r.json()
    rows = data.get("results", [])
    used = sorted({e for x in rows for e in (x.get("engines") or [x.get("engine")]) if e})
    down = sorted({str(u[0] if isinstance(u, (list, tuple)) else u) for u in data.get("unresponsive_engines") or []})
    SEARX_SEEN[q] = {"used": used, "down": down}
    if len(SEARX_SEEN) > 50:
        SEARX_SEEN.pop(next(iter(SEARX_SEEN)))
    return [{"url": x["url"], "title": x.get("title", ""), "snippet": x.get("content", ""), "date": _day(x.get("publishedDate"))} for x in rows]


async def _searx_late(c: httpx.AsyncClient, q: str, base: str) -> list[dict]:
    """In the backup group, when this app's own SearXNG was down for the primary group: its background start (begun
    there) is awaited a little longer and, once up, it answers this search too (2026-12-15: it was back ~1 s after
    the backups finished, which had taken 15 s mostly for ddgs time-outs)."""
    from . import searx_local
    if not await searx_local.ensure(wait=12):
        return []
    return await _searxng(c, q, base)


def api_engines(query: str) -> list[tuple[str, object]]:
    """The search APIs the user configured (a key, plus an ID where the API needs one): these are used first."""
    cfg = load_settings().get("search", {})
    off = set(cfg.get("disabled") or [])  # engines switched off in Settings > Web and media
    out = []
    for name, fn in _api_engines(query, cfg):
        if name not in off:
            out.append((name, fn))
    return out


async def test_engine(engine: str, query: str) -> dict:
    """Settings > Web and media > Test: one engine alone, with its own error (no fallback to others)."""
    cfg = load_settings().get("search", {})
    table = dict(_api_engines(query, cfg, need_key=False))
    table.update({"duckduckgo": lambda c: _ddg_any(c, query), "bing": lambda c: _bing(c, query),
                  "wikipedia": lambda c: _wikipedia(c, query), "wikidata": lambda c: _wikidata(c, query),
                  **{f"ddgs-{b}": (lambda c, b=b: _ddgs(query, b)) for b in DDGS_BACKENDS}})
    fn = table.get(engine)
    if not fn:
        return {"ok": False, "error": "not configured (key / ID missing)"}
    t0 = time.monotonic()
    try:
        async with httpx.AsyncClient(timeout=20, follow_redirects=True, headers=HEADERS) as c:
            res = await asyncio.wait_for(fn(c), 25)
    except EngineBlocked:
        return {"ok": False, "error": "blocked (bot check / rate limit)", "ms": int((time.monotonic() - t0) * 1000)}
    except httpx.HTTPStatusError as e:
        return {"ok": False, "error": f"HTTP {e.response.status_code}: {e.response.text[:200]}", "ms": int((time.monotonic() - t0) * 1000)}
    except Exception as e:  # noqa: BLE001 - shown to the user as the engine's error
        return {"ok": False, "error": (str(e) or type(e).__name__)[:300], "ms": int((time.monotonic() - t0) * 1000)}
    return {"ok": bool(res), "count": len(res), "ms": int((time.monotonic() - t0) * 1000),
            "results": [{"title": r.get("title", ""), "url": r.get("url", "")} for r in res[:5]],
            **({} if res else {"error": "no results"})}


def _api_engines(query: str, cfg: dict, need_key: bool = True) -> list[tuple[str, object]]:
    out = []
    if (key := get_secret("google_search_key")) and cfg.get("google_cx"):
        out.append(("google", lambda c, key=key: _google(c, query, key, cfg["google_cx"])))
    if (key := get_secret("yandex_search_key")) and cfg.get("yandex_folder"):
        out.append(("yandex", lambda c, key=key: _yandex(c, query, key, cfg["yandex_folder"])))
    if key := get_secret("bing_search_key"):
        out.append(("bing-api", lambda c, key=key: _bing_api(c, query, key)))
    if key := get_secret("brave_api_key"):
        out.append(("brave", lambda c, key=key: _brave(c, query, key)))
    if key := get_secret("tavily_api_key"):
        out.append(("tavily", lambda c, key=key: _tavily(c, query, key)))
    if cfg.get("searxng_url"):
        out.append(("searxng", lambda c: _searxng(c, query, cfg["searxng_url"])))
    return out


# An engine that answers with a challenge page or with results unrelated to the query (some engines do that to
# automated clients) is rested for a while instead of slowing every search down; it is tried again afterwards.
REST_SECONDS = 600
BLOCK_REST = 120
_RESTING: dict[str, float] = {}
_FAILS: dict[str, int] = {}  # failures in a row (timeouts, connection errors): an engine that keeps failing rests
QUORUM_ENGINES, QUORUM_RESULTS, QUORUM_GRACE = 2, 8, 1.5  # enough answers: the slower engines get 1.5 s more
ONE_GRACE = 4  # one engine brought enough: the others get 4 s (2026-12-20: 9 s went by waiting for three that failed)
# How long one engine may take before its group goes on without it. SearXNG asks its own engines with a 3 s timeout
# and answered in ~1 s (2026-12-15, 8 queries); 8 s leaves room for a slow moment and sends a hung one to the backups
# sooner than the old 15 s did.
ENGINE_WAIT = {"browser": 35, "ddgs": 9, "searxng": 11, "searx": 16}  # searx-late: a start (~15 s) + its answer
_CACHE: dict[str, tuple[float, list[dict], list[str], str]] = {}  # words -> (when, results, engines, search settings)
CACHE_SECONDS = 600


async def _run(engines: list, query: str, report: dict, terms: set[str]) -> list[tuple[str, list[dict]]]:
    now = time.monotonic()
    live = []
    for name, fn in engines:
        if _RESTING.get(name, 0) > now:
            report[name] = "resting"
        else:
            live.append((name, fn))
    # B9 (2026-12-15): the engines run at once and the search waited for the slowest - one that timed out every
    # time (ddgs-google, 9 s) made every search 9 s although three others had answered in 2-3 s. Once two engines
    # brought enough results about the question, the others get a short grace and are left out.
    async with httpx.AsyncClient(timeout=15, follow_redirects=True, headers=HEADERS) as c:
        tasks = {asyncio.ensure_future(asyncio.wait_for(fn(c), ENGINE_WAIT.get(n.split("-")[0], 15))): n
                 for n, fn in live}
        results: dict[str, object] = {}
        pending, grace_end = set(tasks), None
        while pending:
            timeout = None if grace_end is None else max(0.0, grace_end - time.monotonic())
            done, pending = await asyncio.wait(pending, timeout=timeout, return_when=asyncio.FIRST_COMPLETED)
            for t in done:
                results[tasks[t]] = t.exception() or t.result()
            if not done and grace_end is not None:
                break
            # counted as _fuse keeps them (2 query words for longer queries); Wikipedia / Wikidata are reference
            # pages added to every search, not web results (one Wikipedia hit made the quorum and the fused list
            # then fell to the slow browser engines)
            need = 1 if len(terms) < 3 else 2
            ok = [r for n, r in results.items() if isinstance(r, list) and r and not n.startswith("wiki")]
            hits = [sum(1 for r in rs if not terms or _relevance(terms, r) >= need) for rs in ok]
            if len(ok) >= QUORUM_ENGINES and sum(hits) >= QUORUM_RESULTS:
                grace_end = min(grace_end or float("inf"), time.monotonic() + QUORUM_GRACE)
            elif grace_end is None and max(hits, default=0) >= QUORUM_RESULTS:
                grace_end = time.monotonic() + ONE_GRACE
        for t in pending:
            t.cancel()
            report[tasks[t]] = "skipped (slow, enough results)"
    out = []
    for name, _ in live:
        if name not in results:
            continue
        res = results[name]
        if isinstance(res, EngineBlocked):
            report[name] = "blocked"
            _RESTING[name] = now + BLOCK_REST  # usually a short rate limit
        elif isinstance(res, BaseException):
            report[name] = "error: " + (str(res)[:120] or type(res).__name__)
            # timeouts / refused connections in a row: rested 2, 4, 6, 8 min instead of costing every search its wait
            _FAILS[name] = _FAILS.get(name, 0) + 1
            if _FAILS[name] >= 2:
                _RESTING[name] = now + BLOCK_REST * min(4, _FAILS[name])
        elif not res:
            report[name] = "empty"
        elif terms and sum(1 for r in res if _relevance(terms, r)) < max(1, len(res) * 0.3):
            report[name] = "off-topic"  # e.g. unrelated pages for every query: not trusted for a while
            if name in SCRAPERS:
                _RESTING[name] = now + REST_SECONDS
        else:
            report[name] = f"ok ({len(res)})"
            if name in ("searxng", "searx-late") and (seen := SEARX_SEEN.get(query)):
                report[name] += (f" via {', '.join(seen['used'][:8])}" if seen["used"] else "") + (
                    f"; not answering: {', '.join(seen['down'][:8])}" if seen["down"] else "")
            out.append((name, res))
        if not isinstance(res, BaseException):
            _FAILS.pop(name, None)
    return out


SAME_ENGINE = {"bing-api": "bing", "brave": "brave", "google": "google", "yandex": "yandex"}  # API -> ddgs back end
SCRAPERS = {"duckduckgo", "bing", "browser-duckduckgo", "browser-bing", "browser-brave", *(f"ddgs-{b}" for b in DDGS_BACKENDS)}
_DDG_LOCK = asyncio.Lock()
_DDG_LAST = [0.0]
DDG_GAP = 2.0  # DuckDuckGo answers bursts with a challenge: searches are spaced out


_DDG_BLOCKED = [0.0]  # until when DuckDuckGo refuses plain requests from this address (then the browser is used)
DDG_COOLDOWN = 900


async def _ddg_any(c: httpx.AsyncClient, q: str) -> list[dict]:
    """DuckDuckGo HTML, then its lite page, then a real browser page. DuckDuckGo answers plain requests from many
    addresses with an "anomaly" check (HTTP 202) for a while; then the plain pages are skipped for 15 minutes and the
    real browser (which passes the check) is asked directly. One search at a time, spaced out."""
    async with _DDG_LOCK:
        wait = _DDG_LAST[0] + DDG_GAP - time.monotonic()
        if wait > 0:
            await asyncio.sleep(wait)
        try:
            if time.monotonic() > _DDG_BLOCKED[0]:
                try:
                    return await _ddg(c, q)
                except EngineBlocked:
                    await asyncio.sleep(1)
                    try:
                        return await _ddg_lite(c, q)
                    except EngineBlocked:
                        _DDG_BLOCKED[0] = time.monotonic() + DDG_COOLDOWN
            return await dict(BROWSER_ENGINES(q))["browser-duckduckgo"](c)
        finally:
            _DDG_LAST[0] = time.monotonic()


def switched_off(name: str, off: set[str]) -> bool:
    """Whether a free engine belongs to a card the user switched off in Settings (2026-12-22: with "Wikipedia / Wikidata"
    off Wikidata was still asked, and with DDGS and DuckDuckGo off the Bing page and the background browser went on)."""
    site = name.removeprefix("browser-")
    card = "duckduckgo" if site == "duckduckgo" else "wikipedia" if site.startswith("wiki") else "ddgs"
    return name in off or card in off


async def search(query: str, limit: int = 8, report: dict | None = None) -> tuple[list[dict], list[str]]:
    """Order: 1) the primary group - the search APIs with a key and SearXNG, at once; 2) the backup group - ddgs'
    back ends, DuckDuckGo/Bing pages, Wikipedia/Wikidata - only when the primary group is off, failed, timed out or
    brought fewer than 5 results; 3) the background browser when everything is still thin. Measured 2026-12-15 on 8
    queries: the local SearXNG gave 207 on-topic results from 178 sites in 7.5 s, ddgs 116 from 51 sites in 46 s - so
    SearXNG leads and ddgs backs it up. Results are fused across engines: a page several engines return ranks higher,
    results that share no topic word with the query are dropped. report (optional) gets each engine's state."""
    report = {} if report is None else report
    q = re.sub(r"\s+", " ", query).strip()
    # the same words in another order ("2026 best laptops" / "best laptops 2026") are the same search
    ckey = " ".join(sorted(q.lower().split()))
    cfg = load_settings().get("search") or {}
    sig = json.dumps(cfg, sort_keys=True)  # an engine switched on or off counts at once, not after the cache's 10 minutes
    if (hit := _CACHE.get(ckey)) and hit[3] == sig and time.monotonic() - hit[0] < CACHE_SECONDS:
        report["cache"] = "hit"
        return hit[1][: limit * 2], hit[2]
    terms = _terms(q)
    free = [(f"ddgs-{b}", lambda c, b=b: _ddgs(q, b)) for b in DDGS_BACKENDS] + [
        ("wikipedia", lambda c: _wikipedia(c, q)), ("wikidata", lambda c: _wikidata(c, q))]
    scrapers = [("duckduckgo", lambda c: _ddg_any(c, q)), ("bing", lambda c: _bing(c, q))]
    off = set(cfg.get("disabled") or [])
    free = [e for e in free if not switched_off(e[0], off)]
    scrapers = [e for e in scrapers if not switched_off(e[0], off)]
    apis = api_engines(q)
    # Configured APIs first: when they found enough, nothing else is asked (fast, and their quota is the user's choice).
    lists = await _run(apis, q, report, terms) if apis else []
    # Counted after the relevance gate (Sorun 62, 2026-12-19): 8 hits of which 2 were about the question read as "enough",
    # so ddgs was never asked and the search went straight to the slow background browser.
    if len(_fuse(lists, terms)) < 5:
        # One remote engine is asked once: an engine whose API was just asked is not asked again through ddgs, and
        # the Bing page is read directly only when ddgs cannot ask Bing now (resting).
        asked = {SAME_ENGINE[a] for a in report if a in SAME_ENGINE and not str(report[a]).startswith(("error", "resting"))}
        fb = [e for e in free if e[0].removeprefix("ddgs-") not in asked or not e[0].startswith("ddgs-")]
        bing_by_ddgs = any(n == "ddgs-bing" for n, _ in fb) and _RESTING.get("ddgs-bing", 0) <= time.monotonic()
        late = []
        base = cfg.get("searxng_url") or ""
        if str(report.get("searxng", "")).startswith("error") and "searxng" not in off:
            from . import searx_local
            if searx_local.local_url(base) and searx_local.load().get("backend"):
                late = [("searx-late", lambda c: _searx_late(c, q, base))]
        lists += await _run(late + fb + [e for e in scrapers if not (e[0] == "bing" and (bing_by_ddgs or "bing" in asked))],
                            q, report, terms)
    else:
        lists += await _run([e for e in free if e[0].startswith("wiki")], q, report, terms)  # Wikipedia/Wikidata always add reference pages
    merged = _fuse(lists, terms)
    if sum(1 for r in merged if not r["engines"][0].startswith("wiki")) < 4:
        # Still thin (APIs off or out of quota, fast engines refusing): the same search pages in the background
        # browser, which renders them like a normal visit. Challenges are never solved: such an engine is skipped.
        lists += await _run([e for e in BROWSER_ENGINES(q) if not switched_off(e[0], off)], q, report, terms)
        merged = _fuse(lists, terms)
    used = [n for n, _ in lists]
    if merged:
        _CACHE[ckey] = (time.monotonic(), merged, used, sig)
        if len(_CACHE) > 300:
            _CACHE.pop(next(iter(_CACHE)))
    return merged[: limit * 2], used


SNIPPET_MAX = 420
GLUE_MARK = re.compile(r"\s*(See full list on \S+|Tüm listeyi \S+ sitesinde görün|Devamını oku|Read more)\b", re.I)


def tidy_result(r: dict) -> dict:
    """One result's own title and snippet. Scraped pages (ddgs' Bing / Yahoo backends) sometimes glue the next
    results onto one: a title "A … Fixes ...assistant-ui · The frontend library" (another site's title after a
    "..."), a snippet that runs on through five other pages ("See full list on github.com ..."). The model then
    read another product's description as the answer (it took AI IQ 300 for a React library)."""
    title = str(r.get("title") or "")
    if (m := re.search(r"\s?(\.\.\.|…)(?=[^\s.…])", title)) and m.start() >= 12:
        title = title[:m.start()].rstrip(" -|·") + "…"
    snip = str(r.get("snippet") or "")
    if (m := GLUE_MARK.search(snip)):
        snip = snip[:m.start()].rstrip()
    if len(snip) > SNIPPET_MAX:
        cut = snip[:SNIPPET_MAX]
        end = max(cut.rfind(". "), cut.rfind("? "), cut.rfind("! "))
        snip = (cut[:end + 1] if end > 120 else cut.rstrip()) + " …"
    return {**r, "title": title[:160], "snippet": snip}


_TRACKING = re.compile(r"^(utm_\w+|fbclid|gclid|dclid|msclkid|yclid|igshid|mc_cid|mc_eid|_ga|_gl|ref_src|spm|"
                       r"srsltid|ved|ei)$", re.I)


def url_key(url: str) -> str:
    """One spelling of an address: no scheme, www, fragment, trailing slash or tracking parameters (utm_*, fbclid,
    gclid, srsltid...), the other parameters in order. The same page found by two engines (one with a tracking
    tail) or read twice is one source."""
    u = urlparse((url or "").strip())
    if not u.netloc:
        return re.sub(r"^https?://(www\.)?", "", (url or "").strip().lower()).rstrip("/")
    query = "&".join(sorted(p for p in u.query.split("&") if p and not _TRACKING.match(p.split("=", 1)[0])))
    host = u.netloc.lower().removeprefix("www.")
    return (host + u.path.rstrip("/") + ("?" + query if query else "")).lower()


def _fuse(lists: list[tuple[str, list[dict]]], terms: set[str]) -> list[dict]:
    """Reciprocal rank fusion (a page several engines return ranks higher), then the relevance gate."""
    fused: dict[str, dict] = {}
    for name, res in lists:
        for rank, r in enumerate(res):
            if not r.get("url", "").startswith("http"):
                continue
            r = tidy_result(r)
            key = url_key(r["url"])
            item = fused.setdefault(key, {**r, "engine": name, "engines": [], "score": 0.0})
            if name in item["engines"]:
                continue
            item["score"] += 1 / (20 + rank)
            item["engines"].append(name)
            item["date"] = item.get("date") or r.get("date") or ""
            if len(r.get("snippet", "")) > len(item.get("snippet", "")):
                item["snippet"] = r["snippet"]
    merged = list(fused.values())
    if terms:
        need = 1 if len(terms) < 3 else 2
        best = max((_relevance(terms, r) for r in merged), default=0)
        merged = [r for r in merged if _relevance(terms, r) >= min(need, best) and best > 0]
        merged.sort(key=lambda r: (-min(_relevance(terms, r), need), -r["score"]))
    else:
        merged.sort(key=lambda r: -r["score"])
    return [{k: v for k, v in r.items() if k != "score"} for r in merged]


# ------------------------------------------------------------------ page reading
# A tag whose attribute holds a ">" (Wikipedia keeps whole templates in data-mw) ended there and the rest became text
TAG = re.compile(r"""<[a-zA-Z/!](?:=\s*"[^"]*"|=\s*'[^']*'|[^>])*+>|<[^>]+>""")


def html_to_text(html: str) -> tuple[str, str]:
    title = _strip((re.search(r"<title[^>]*>(.*?)</title>", html, re.S | re.I) or [None, ""])[1])
    body = html
    for tag in ("article", "main"):
        m = re.search(rf"<{tag}\b[^>]*>(.*?)</{tag}>", html, re.S | re.I)
        if m and len(m.group(1)) > 500:
            body = m.group(1)
            break
    body = re.sub(r"<(script|style|noscript|svg|nav|footer|header|form|iframe)\b[^>]*>.*?</\1>", " ", body, flags=re.S | re.I)
    body = re.sub(r"<(br|/p|/div|/li|/h\d|/tr)\b[^>]*>", "\n", body, flags=re.I)
    text = unescape(TAG.sub(" ", body))
    text = re.sub(r"[ \t\xa0]+", " ", text)
    text = re.sub(r"\n\s*\n+", "\n\n", text).strip()
    return title, text


_DAY = re.compile(r"((?:19|20)\d\d)-(\d\d)-(\d\d)")
_DATE_KEYS = {"published": r"article:published_time|datePublished|date_published|dc\.date(?:\.issued)?|date|pubdate|publish[-_]?date",
              "updated": r"article:modified_time|og:updated_time|dateModified|date_modified|last-modified|dc\.date\.modified|lastmod"}


def _day(value) -> str:
    """The day in a date a page or an engine gives ("2024-03-11T08:00:00Z" -> "2024-03-11"), "" when it is none."""
    m = _DAY.search(str(value or ""))
    if not m:
        return ""
    try:
        day = datetime.date(int(m[1]), int(m[2]), int(m[3]))
    except ValueError:
        return ""
    return day.isoformat() if datetime.date(1995, 1, 1) < day <= datetime.date.today() + datetime.timedelta(days=1) else ""


def page_dates(html: str) -> dict:
    """The dates a page states about itself (meta tags, JSON-LD, its first <time>): {"published": day, "updated": day}.
    Without them a guide of 2024 and one of this month looked the same to the model (2026-12-25)."""
    out = {}
    metas = re.findall(r"<meta\b[^>]{0,600}>", html[:400_000], re.I)
    for name, keys in _DATE_KEYS.items():
        for tag in metas:
            if re.search(rf"""(?:name|property|itemprop|http-equiv)\s*=\s*["']?(?:{keys})["'\s>]""", tag, re.I) and (
                    m := re.search(r"""content\s*=\s*["']([^"']+)""", tag, re.I)) and (day := _day(m[1])):
                out[name] = day
                break
        if name not in out and (m := re.search(rf"""["']date{'Published' if name == 'published' else 'Modified'}["']\s*:\s*["']([^"']+)""", html)):
            if day := _day(m[1]):
                out[name] = day
    if not out:
        times = {d for t in re.findall(r"""<time\b[^>]*datetime\s*=\s*["']([^"']+)""", html, re.I) if (d := _day(t))}
        if len(times) == 1:  # several are a list of posts or releases: they do not date the page
            out["published"] = times.pop()
    return out


def dated(dates: dict | str | None) -> str:
    """"published 2024-03-11, 21 months ago" (the newest date counts for the age), "" when nothing is known."""
    if isinstance(dates, str):
        dates = {"published": dates} if dates else {}
    dates = dict(dates or {})
    if dates.get("updated") and dates.get("published", "") >= dates["updated"]:
        del dates["updated"]
    if not dates:
        return ""
    old = (datetime.date.today() - datetime.date.fromisoformat(max(dates.values()))).days
    age = "today" if old < 1 else f"{old} days ago" if old < 45 else f"{round(old / 30.4)} months ago" if old < 700 else f"{old / 365.25:.0f} years ago"
    return ", ".join(f"{k} {dates[k]}" for k in ("published", "updated") if k in dates) + f", {age}"


def structured_data(html: str) -> str:
    """Facts pages publish for search engines (JSON-LD): products with price and rating, places and businesses
    with address, phone and opening hours, articles with dates. Often the most exact part of a page."""
    lines = []
    for raw in re.findall(r'<script[^>]+application/ld\+json[^>]*>(.*?)</script>', html, re.S | re.I)[:6]:
        try:
            data = json.loads(raw.strip())
        except ValueError:
            continue
        items = data if isinstance(data, list) else data.get("@graph", [data]) if isinstance(data, dict) else []
        for it in items[:8]:
            if not isinstance(it, dict):
                continue
            kind = it.get("@type")
            kind = ", ".join(kind) if isinstance(kind, list) else str(kind or "")
            if not re.search(r"Product|Offer|Place|Business|Restaurant|Store|Hotel|Organization|Event|Article|Review|"
                             r"Recipe|Car|Vehicle", kind):
                continue
            facts = [f"{kind}: {it.get('name') or it.get('headline') or ''}".strip()]
            for k in ("brand", "model", "sku", "description", "telephone", "priceRange", "servesCuisine",
                      "openingHours", "datePublished", "startDate", "url"):
                v = it.get(k)
                if isinstance(v, dict):
                    v = v.get("name")
                if v and not isinstance(v, (dict, list)):
                    facts.append(f"{k}: {str(v)[:200]}")
            if isinstance(addr := it.get("address"), dict):
                facts.append("address: " + ", ".join(str(addr[k]) for k in ("streetAddress", "addressLocality",
                                                                             "addressRegion", "postalCode") if addr.get(k)))
            offers = it.get("offers")
            for o in (offers if isinstance(offers, list) else [offers])[:3]:
                if isinstance(o, dict) and (o.get("price") or o.get("lowPrice")):
                    facts.append(f"price: {o.get('price') or o.get('lowPrice')} {o.get('priceCurrency', '')}".strip())
            if isinstance(rating := it.get("aggregateRating"), dict):
                facts.append(f"rating: {rating.get('ratingValue')} / {rating.get('bestRating', 5)} "
                             f"({rating.get('reviewCount') or rating.get('ratingCount') or '?'} reviews)")
            if isinstance(geo := it.get("geo"), dict) and geo.get("latitude"):
                facts.append(f"location: {geo.get('latitude')},{geo.get('longitude')}")
            lines.append("; ".join(facts))
    return "\n".join(lines[:12])


async def _archived(url: str) -> tuple[str, str]:
    """The latest Wayback Machine copy of a page (raw original HTML) and its date, or ("", "")."""
    raw, _, day = await _archived_raw(url)
    return (raw.decode("utf-8", "replace"), day) if raw else ("", "")


async def _archived_raw(url: str) -> tuple[bytes, str, str]:
    """The latest Wayback Machine copy as (bytes, content type, date), or (b"", "", "")."""
    try:
        async with httpx.AsyncClient(timeout=15, follow_redirects=True, headers={"User-Agent": HONEST_UA}) as c:
            snap = (await c.get("https://archive.org/wayback/available", params={"url": url})).json()
            closest = (snap.get("archived_snapshots") or {}).get("closest") or {}
            if not closest.get("available"):
                return b"", "", ""
            ts = closest["timestamp"]
            r = await c.get(re.sub(r"/web/(\d+)/", r"/web/\1id_/", closest["url"], count=1))
            if r.status_code < 400:
                return r.content, r.headers.get("content-type", ""), f"{ts[:4]}-{ts[4:6]}-{ts[6:8]}"
    except (httpx.HTTPError, ValueError, KeyError):
        pass
    return b"", "", ""


def _js_built(html: str) -> bool:
    """The page is an app shell filled in by scripts (React/Vue/Next root, many scripts, a 'enable JavaScript'
    notice), so a browser render shows more than the raw HTML."""
    head = html[:200_000]
    return bool(re.search(r'id=["\'](root|app|__next|__nuxt)["\']|<noscript|data-reactroot|ng-version', head, re.I)) \
        or len(re.findall(r"<script\b", head, re.I)) >= 8


_API_LINK = re.compile(r"^https?://api\.|\{[/?&]?\w")


def compact_json(text: str) -> str:
    """A large JSON API answer for the model: without API link templates ("https://api.github.com/repos/x/y/
    {archive_format}{/ref}", forty per repository), node ids and gravatar ids, and without indentation. Values with
    information (names, numbers, dates, html_url, text) stay. Measured on api.github.com/repos/psf/requests:
    6,676 -> 1,775 characters (2026-12-15)."""
    try:
        data = json.loads(text)
    except ValueError:
        return text

    def prune(v):
        if isinstance(v, dict):
            return {k: prune(x) for k, x in v.items()
                    if not (k in ("node_id", "gravatar_id") or (k.endswith("_url") or k == "url")
                            and isinstance(x, str) and _API_LINK.search(x))}
        if isinstance(v, list):
            return [prune(x) for x in v]
        return v
    return json.dumps(prune(data), ensure_ascii=False, separators=(",", ":"))


def is_local(url: str) -> bool:
    """An address of this computer or its network: the model's own site, which changes between two reads."""
    host = (urlparse(url).hostname or "").lower()
    return host in ("localhost", "0.0.0.0", "::1") or host.endswith((".localhost", ".local", ".test")) or \
        re.match(r"(127|10|192\.168|172\.(1[6-9]|2\d|3[01]))\.", host) is not None


def is_blocked(status: int, text: str) -> bool:
    head = text[:4000]
    if status in (401, 403, 429, 503):
        return bool(BLOCK_MARKERS.search(head))
    if len(text) >= 3000:
        return False
    # a short page that answered: only what it SHOWS counts, and a sign-in form loading reCAPTCHA is a page (finding 1300)
    shown = re.sub(r"<(script|style|noscript)\b.*?</\1>|<[^>]+>", " ", head, flags=re.S | re.I)
    # the bare words "captcha" / "access denied" on a page that answered prove nothing (an article about captchas, a sign-in
    # form loading reCAPTCHA: findings 1152, 1300); a challenge page says more than that word
    return bool({m[0].lower() for m in BLOCK_MARKERS.finditer(shown)} - {"captcha", "access denied"})


class _WarmBrowser:
    """One headless Chromium kept running in the background while it is used (started on first need, closed
    after IDLE seconds without use), so a browser search or page render costs a page load, not a browser start.
    Images, media and fonts are not loaded (text only, much faster)."""
    IDLE = 300

    def __init__(self):
        self.lock = asyncio.Lock()
        self.pw = self.browser = None
        self.ua = UA
        self.last = 0.0
        self.reaper: asyncio.Task | None = None

    async def context(self):
        async with self.lock:
            if not (self.browser and self.browser.is_connected()):
                from playwright.async_api import async_playwright
                from .browser import HIDDEN_ARGS
                await self._end()  # it crashed: its driver program is still there
                self.pw = await async_playwright().start()
                try:  # the full Chromium in its new headless mode (the old headless shell crashed on heavy pages)
                    self.browser = await self.pw.chromium.launch(headless=True, channel="chromium", args=HIDDEN_ARGS)
                except Exception:
                    self.browser = await self.pw.chromium.launch(headless=True, args=HIDDEN_ARGS)
                major = (self.browser.version or "").split(".")[0]
                self.ua = re.sub(r"Chrome/[\d.]+", f"Chrome/{major}.0.0.0", UA) if major.isdigit() else UA
            self.last = time.monotonic()
            if not self.reaper or self.reaper.done():
                self.reaper = asyncio.create_task(self._reap())
        ctx = await self.browser.new_context(user_agent=self.ua, locale="tr-TR", viewport={"width": 1280, "height": 900},
                                             extra_http_headers={"Accept-Language": HEADERS["Accept-Language"]})
        await ctx.route("**/*", lambda route: route.abort() if route.request.resource_type in ("image", "media", "font")
                        else route.continue_())
        return ctx

    async def _reap(self):
        while True:
            await asyncio.sleep(30)
            async with self.lock:
                if time.monotonic() - self.last > self.IDLE:
                    await self._end()
                    return

    async def _end(self) -> None:
        b, pw = self.browser, self.pw
        self.pw = self.browser = None
        for end in (b and b.close, pw and pw.stop):  # each on its own: the driver ends when the browser is gone too
            try:
                if end:
                    await asyncio.wait_for(end(), 15)
            except Exception:  # noqa: BLE001
                pass

    async def render(self, url: str, settle: float = 6) -> tuple[int, str, object]:
        """(status, html, context): the caller may read more from the page, then closes the context."""
        ctx = await self.context()
        page = await ctx.new_page()
        resp = await page.goto(url, wait_until="domcontentloaded", timeout=25000)
        try:
            await page.wait_for_load_state("networkidle", timeout=settle * 1000)
        except Exception:
            pass
        self.last = time.monotonic()
        return (resp.status if resp else 0), await page.content(), ctx


BROWSER = _WarmBrowser()


async def _browser_fetch(url: str) -> tuple[int, str]:
    """Render with the background browser (for JS-built pages). Does not attempt to solve challenges."""
    status, html, ctx = await BROWSER.render(url)
    await ctx.close()
    return status, html


async def _browser_engine(url: str, item: str, title: str, snippet: str) -> list[dict]:
    """Results of a search page rendered in the background browser, read from its DOM."""
    status, html, ctx = await BROWSER.render(url, settle=4)
    try:
        page = ctx.pages[0]
        rows = await page.eval_on_selector_all(item, """(els, sel) => els.map(e => {
            const a = e.querySelector(sel[0]); const s = e.querySelector(sel[1]);
            return a ? {url: a.href, title: a.innerText.trim(), snippet: s ? s.innerText.trim() : ""} : null;
        }).filter(Boolean)""", [title, snippet])
    finally:
        await ctx.close()
    out = [{**r, "url": _clean_url(r["url"])} for r in rows if r["url"].startswith("http")]
    if not out and (status in (202, 403, 429) or BLOCK_MARKERS.search(html[:20000])
                    or re.search(r"anomaly|home-error", html[:200000])):
        raise EngineBlocked(f"HTTP {status}")
    return out[:10]


def BROWSER_ENGINES(q: str) -> list:  # noqa: N802 (a list factory, like api_engines)
    k = quote_plus(q)
    return [
        ("browser-duckduckgo", lambda c: _browser_engine(f"https://duckduckgo.com/?q={k}&kl=tr-tr&ia=web",
                                                         "article[data-testid=result]", "a[data-testid=result-title-a]",
                                                         "[data-result=snippet]")),
        ("browser-bing", lambda c: _browser_engine(f"https://www.bing.com/search?q={k}&setlang=tr", "li.b_algo",
                                                   "h2 a", ".b_caption p, p")),
        ("browser-brave", lambda c: _browser_engine(f"https://search.brave.com/search?q={k}&source=web",
                                                    "div.snippet[data-type=web]", ".result-content a, a",
                                                    ".snippet-description, .generic-snippet, .content")),
    ]


DOC_TYPES = re.compile(r"pdf|msword|officedocument|opendocument|ms-excel|ms-powerpoint|text/csv|"
                       r"tab-separated|rtf|image/(png|jpe?g|tiff|bmp|webp)", re.I)
MAX_DOC_BYTES = 40_000_000


def _too_large_to_read(url: str, status: int, size: int) -> dict:
    what = f"{size / 1024 ** 3:.1f} GB" if size >= 1024 ** 3 else f"{size / 1024 ** 2:.0f} MB" if size else "over 40 MB"
    name = re.sub(r"[?#].*", "", url).rstrip("/").rsplit("/", 1)[-1] or "file"
    return {"ok": False, "url": url, "status": status, "error":
            f"too large to read ({what}; reading takes 40 MB at most): this is a file to download, nothing was read. "
            f"Up to 500 MB: fetch_url save=\"{name}\". Bigger: run with notify=true, command curl.exe -L --fail -o "
            f"\"{name}\" \"{url}\" (it shows its progress)."}


async def read_doc_bytes(data: bytes, name: str, query: str = "", max_chars: int = 14000) -> tuple[str, str]:
    """A downloaded document as page-labelled text (OCR for scans), plus its title."""
    from . import docread
    doc = await asyncio.to_thread(docread.extract, data, name)
    return docread.render(doc, query, budget=max_chars)[:max_chars], doc.title


# A page or document read a moment ago: the next query= / start_index= call on the same URL reads this copy instead
# of downloading a 20 MB PDF again (or rendering a JS page in the browser again) for every passage it asks for.
PAGE_CACHE_SECONDS = 600
PAGE_CACHE_BYTES = 80 * 1024 * 1024
_PAGES: dict[str, tuple[float, tuple]] = {}


def _page_get(url: str):
    hit = _PAGES.get(url)
    if hit and time.monotonic() - hit[0] < PAGE_CACHE_SECONDS:
        return hit[1]
    _PAGES.pop(url, None)
    return None


def _page_put(url: str, entry: tuple) -> None:
    if is_local(url):
        return  # the model's own server changes between two reads: always read it live
    _PAGES.pop(url, None)
    _PAGES[url] = (time.monotonic(), entry)
    size = lambda e: sum(len(x) for x in e[1] if isinstance(x, (bytes, str)))  # noqa: E731
    while len(_PAGES) > 12 or sum(size(e) for e in _PAGES.values()) > PAGE_CACHE_BYTES:
        if len(_PAGES) == 1:
            break
        _PAGES.pop(next(iter(_PAGES)))


async def _cached_page(url: str, max_chars: int, query: str, start_index: int) -> dict | None:
    entry = _page_get(url)
    if not entry:
        return None
    if entry[0] == "doc":
        _, content, name, final, status = entry
        if start_index:
            return {"ok": False, "url": final, "status": status,
                    "error": "Use query= to select passages in this document. Offset paging is for web text."}
        text, title = await read_doc_bytes(content, name, query, max(max_chars, 6000))
        return {"ok": bool(text.strip()), "url": final, "title": title or name, "text": text, "via": "document",
                "status": status, "blocked": False, "cached": True}
    _, status, content, title, via, dates = entry
    end = start_index + max_chars
    return {"ok": True, "url": url, "status": status, "title": title, "text": content[start_index:end], "via": via,
            "next_index": end if end < len(content) else None, "blocked": False, "cached": True, "dates": dates}


async def fetch(url: str, max_chars: int = 8000, query: str = "", start_index: int = 0) -> dict:
    """Returns {ok, url, title, text, blocked, via, status}. Documents (PDF, Word, Excel, PowerPoint, OpenDocument,
    CSV, images) are read with page numbers; query picks the matching passages of a long document."""
    if not re.match(r"https?://", url):
        return {"ok": False, "url": url, "error": "Only http(s) URLs are supported"}
    try:
        if (hit := await _cached_page(url, max_chars, query, start_index)) is not None:
            return hit
    except Exception:
        _PAGES.pop(url, None)
    status, html, via = 0, "", "http"
    from .docread import DOC_EXTS
    ext = Path(urlparse(url).path).suffix.lower()
    try:
        async with httpx.AsyncClient(timeout=30, follow_redirects=True, headers=headers_for(url)) as c:
            # Streamed with a cap: the whole answer used to be read into memory first and its size checked after,
            # so a link to a multi-GB file (a model, a disk image) without a telling extension filled the RAM.
            async with c.stream("GET", url) as r:
                ctype = r.headers.get("content-type", "")
                try:
                    total = int(r.headers.get("content-length") or 0)
                except ValueError:
                    total = 0
                if total > MAX_DOC_BYTES and "html" not in ctype and r.status_code < 400:
                    return _too_large_to_read(url, r.status_code, total)
                buf = bytearray()
                async for chunk in r.aiter_bytes(1 << 16):
                    buf += chunk
                    if len(buf) > MAX_DOC_BYTES:
                        if "html" not in ctype and r.status_code < 400:
                            return _too_large_to_read(url, r.status_code, total)
                        break  # a huge HTML page: the first 40 MB are plenty
                r._content = bytes(buf)  # r.text / r.content below read this
            status, html = r.status_code, r.text
            if status < 400 and (DOC_TYPES.search(ctype) or (ext in DOC_EXTS and "html" not in ctype)):
                if start_index:
                    return {"ok": False, "url": str(r.url), "status": status,
                            "error": "Use query= to select passages in this document. Offset paging is for web text."}
                if len(r.content) > MAX_DOC_BYTES:
                    return {"ok": False, "url": url, "status": status, "error": "Document too large (over 40 MB)"}
                name = Path(urlparse(str(r.url)).path).name or "document"
                if "." not in name:  # no extension in the URL: take it from the content type
                    name += next((e for k, e in (("pdf", ".pdf"), ("wordprocessingml", ".docx"), ("spreadsheetml", ".xlsx"),
                                                  ("presentationml", ".pptx"), ("opendocument.text", ".odt"),
                                                  ("opendocument.spreadsheet", ".ods"), ("opendocument.presentation", ".odp"),
                                                  ("csv", ".csv"), ("png", ".png"), ("jpeg", ".jpg")) if k in ctype), "")
                try:
                    text, title = await read_doc_bytes(r.content, name, query, max(max_chars, 6000))
                except Exception as e:
                    return {"ok": False, "url": url, "status": status, "error": f"Document not readable: {str(e)[:200]}"}
                if text.strip():
                    _page_put(url, ("doc", r.content, name, str(r.url), status))
                return {"ok": bool(text.strip()), "url": str(r.url), "title": title or name, "text": text, "via": "document",
                        "status": status, "blocked": False}
            if "html" not in ctype and "xml" not in ctype and ctype:
                text = r.text if ctype.startswith("text") or re.search(r"json|javascript|ecmascript|yaml|toml|graphql|\bsql|x-sh\b|x-httpd-php|x-www-form", ctype) else ""
                if not text and "octet-stream" in ctype and r.content and b"\x00" not in r.content[:8192]:
                    try:  # a server that knows no type for .yaml/.cfg says octet-stream; valid UTF-8 without NUL bytes is text (finding 1153)
                        text = r.content.decode("utf-8")
                    except UnicodeDecodeError:
                        pass
                if "json" in ctype and len(text) > 3000 and status < 400:
                    text = compact_json(text)
                err_text = (f"HTTP {status}: {text[:2000]}" if status >= 400 else
                            "" if text else f"HTTP {status}: the answer is empty" if not r.content else f"Binary content ({ctype}); not readable as text")
                if status in (403, 429) and "api.github.com" in url:
                    err_text += (" (GitHub API limit without a token: 60 requests per hour. Get the whole repository "
                                 "in one step instead: git clone, or fetch_url the ZIP https://github.com/<owner>/<repo>"
                                 "/archive/HEAD.zip)")
                end = start_index + max_chars
                return {"ok": status < 400 and bool(text), "url": str(r.url), "title": "", "text": text[start_index:end],
                        "next_index": end if end < len(text) else None,
                        "via": "http", "status": status, "blocked": False, **({"error": err_text} if err_text else {})}
    except httpx.HTTPError as e:
        html, status = "", 0
        err = str(e)
    else:
        err = ""
    title, text = html_to_text(html) if html else ("", "")
    if is_local(url) and html and (status >= 400 or is_blocked(status, html)):
        # the site under work: its error page says what is wrong (it was thrown away for "missing or refused" and looked for in the web archive, 2026-12-26)
        if status >= 400:
            return {"ok": False, "url": url, "status": status, "error": f"HTTP {status}\n{text[:max_chars]}"}
        return {"ok": True, "url": url, "status": status, "title": title, "text": text[start_index:start_index + max_chars], "via": via, "blocked": False,
                "next_index": start_index + max_chars if start_index + max_chars < len(text) else None}
    # Thin, script-built or blocked pages: try a real browser render once. A short page that is simply short
    # (plain HTML, no app shell) or a plain HTTP error is not re-rendered: that cost 1-3 s for nothing.
    if not html or is_blocked(status, html) or (len(text) < 400 and status < 400 and _js_built(html)):
        try:
            status2, html2 = await asyncio.wait_for(_browser_fetch(url), 40)
            t2, x2 = html_to_text(html2)
            if len(x2) > len(text) and not is_blocked(status2, html2):
                status, html, title, text, via = status2, html2, t2, x2, "browser"
            elif is_blocked(status2, html2):
                status, html, via = status2, html2, "browser"
        except Exception as e:
            err = err or str(e)
    blocked = bool(html and is_blocked(status, html))
    if (blocked or not text or status >= 400) and (ext in DOC_EXTS and ext not in (".html", ".htm", ".xml", ".txt")):
        # A document that cannot be downloaded live: its archived copy, read as a document and clearly dated.
        raw, ctype, day = await _archived_raw(url)
        if raw and (raw[:5] == b"%PDF-" or DOC_TYPES.search(ctype) or not raw.lstrip()[:1] == b"<"):
            try:
                text, title = await read_doc_bytes(raw, Path(urlparse(url).path).name, query, max(max_chars, 6000))
                return {"ok": True, "url": url, "status": 200, "title": title, "via": "archive", "blocked": False,
                        "archived": day, "text": f"[Archived copy from {day} (web.archive.org); the live document could "
                                                 f"not be read]\n{text}"}
            except Exception:
                pass
    if blocked or not text or status >= 400:
        # The live page cannot be read (blocked, gone, empty): the latest archived copy, clearly dated.
        old, day = await _archived(url)
        t3, x3 = html_to_text(old) if old else ("", "")
        if len(x3) >= 200:
            facts = structured_data(old)
            return {"ok": True, "url": url, "status": 200, "title": t3, "via": "archive", "blocked": False, "archived": day,
                    "text": (f"[Archived copy from {day} (web.archive.org); the live page could not be read]\n"
                             + (f"[Structured data]\n{facts}\n\n" if facts else "") + x3)[:max_chars]}
    if blocked:
        return {"ok": False, "blocked": True, "url": url, "status": status, "via": via,
                "error": "BLOCKED: this site's bot protection refused automated access and no archived copy exists. "
                         "Do not retry this URL; use other sources (search snippets, other sites, official APIs) and "
                         "say the site could not be read."}
    if not text or status >= 400:
        return {"ok": False, "url": url, "status": status,
                "error": f"HTTP {status}: the page is missing or refused" + (f". It says: {text[:1000]}" if text else "") if status >= 400
                         else err or f"No readable content (HTTP {status})"}
    facts, dates = structured_data(html), page_dates(html)
    meta = re.search(r'<meta[^>]+name=["\']description["\'][^>]+content=["\']([^"\']{40,400})', html, re.I)
    head = (f"[Structured data]\n{facts}\n\n" if facts else "") + (f"{unescape(meta.group(1))}\n\n" if meta else "")
    content = head + text
    if status < 400:
        _page_put(url, ("page", status, content, title, via, dates))
    end = start_index + max_chars
    return {"ok": status < 400, "url": url, "status": status, "title": title, "text": content[start_index:end], "via": via,
            "next_index": end if end < len(content) else None, "blocked": False, "dates": dates}


MIN_SOURCE_CHARS = 300  # a page with less readable text is a stub, a parked domain or a cookie wall, not a source
RESEARCH_DEADLINE = 25  # seconds for reading sources: slow sites are left out instead of holding up the answer


def _domain(url: str) -> str:
    return re.sub(r"^www\.", "", urlparse(url).hostname or "").lower()


_SITE_IN_Q = re.compile(r"(?<![\w@/.-])((?:www\.)?(?:[a-z0-9](?:[a-z0-9-]*[a-z0-9])?\.)+"
                        r"(?:com|net|org|io|ai|app|dev|co|tr|info|biz|xyz|me|edu|gov|store|shop|site|online|tech)"
                        r"(?:\.[a-z]{2})?)(?![\w-])", re.I)


def site_in_query(query: str) -> str:
    """The one site a question is about ("guidexy.com nedir" -> guidexy.com), or "" (none, or several)."""
    found = {m.group(1).lower().removeprefix("www.") for m in _SITE_IN_Q.finditer(query or "")}
    return next(iter(found)) if len(found) == 1 else ""


def _about_site(r: dict, site: str) -> bool:
    """A search hit on that site, or one that names it."""
    name = site.split(".")[0]
    return _domain(r.get("url", "")).endswith(site) or any(
        site in str(r.get(k) or "").lower() or (len(name) >= 5 and name in str(r.get(k) or "").lower())
        for k in ("title", "snippet", "url"))


def _canon(url: str) -> str:
    """One spelling of an address for "already read" (url_key: no scheme, www, fragment, slash, tracking tail)."""
    return url_key(url)


def _by_weight(results: list[dict], terms: set[str]) -> tuple[list[dict], list[dict]]:
    """(hits about the question, the rest), both in search order. A query word weighs more the fewer hits contain it
    (inverse document frequency over these results); a hit is about the question when its weight is at least half of
    the best hit's. Short queries (under 3 words) and small result sets are left as they are."""
    if len(terms) < 3 or len(results) < 3:
        return results, []
    found = [{w for w in terms if w in (hay := f"{r.get('title', '')} {r.get('snippet', '')} {r.get('url', '')}".lower())
              or (len(w) > 4 and w[:5] in hay)} for r in results]  # stem match as _relevance: tarifi ~ tarif
    n = len(results)
    weight = {w: math.log((n + 1) / (sum(w in f for f in found) + 0.5)) for w in terms}
    scores = [sum(weight[w] for w in f) for f in found]
    best = max(scores)
    if best <= 0:
        return results, []
    keep = [r for r, sc in zip(results, scores) if sc >= best / 2]
    return keep, [r for r, sc in zip(results, scores) if sc < best / 2]


async def research(query: str, sources: int = 4, deadline: float | None = None, claimed: set | None = None,
                   report: dict | None = None, first: str = "") -> dict:
    """Search, then read the top sources in parallel; returns excerpts with their URLs. Sources are spread over
    different sites (one page per site first), stubs and blocked pages are skipped and replaced by the next
    results, and reading stops at a deadline with whatever arrived. claimed: the addresses this task has already read
    or is reading (shared by parallel calls) - they are not read again, and the ones read here are added.
    first: the same question without the names only the model's memory gave (web_tools.todays_query); it is searched at the
    same time, its pages lead and the pages to read are weighed by it."""
    if first:
        (results, engines), (own, more) = await asyncio.gather(search(first, limit=10, report=report), search(query, limit=10))
        have = {_canon(r["url"]) for r in results}
        results = results[:7] + [r for r in own if _canon(r["url"]) not in have][:3] if results else own
        engines, query = list(dict.fromkeys([*engines, *more])), first
    else:
        results, engines = await search(query, limit=10, report=report)
    blocked, pages, failed = [], [], []
    # Documents (PDF, Office, OpenDocument, CSV) are sources too: their passages about the question come with page numbers.
    candidates = [r for r in results if not re.search(r"\.(zip|rar|7z|exe|msi|dmg|iso)(\?|$)", r["url"], re.I)]
    if claimed is not None:
        # F4-4: two parallel searches both read the same two unrelated pages (aiiq.org, artificialanalysis.ai)
        candidates = [r for r in candidates if _canon(r["url"]) not in claimed]
    if site := site_in_query(query):
        # A question about one site ("guidexy.com nedir"): the site itself is read first, and only results about it
        # are read for the answer - the engines returned "what is a map", Wix and ChatGPT pricing, and the ChatGPT
        # page was read "for you" into the context (2026-12-09). Unrelated hits stay as snippets at the end.
        related = [r for r in candidates if _about_site(r, site)]
        results = related + [r for r in results if r not in related]
        candidates = ([{"url": f"https://{site}", "title": site, "snippet": ""}]
                      if not any(_domain(r["url"]).endswith(site) for r in related[:1]) else []) + related
    # F4-4: the pages read are the hits about THIS question. Every query word counted the same, so a page matching
    # only the common words ("python", "library", "release") passed: the Wikipedia "Scikit-learn" page was read for
    # "Python requests library latest version PyPI release date". Words found in most hits weigh little, rare ones
    # ("requests", "pypi") much; hits under half of the best weight are read only when the others are not enough.
    preferred, backup = _by_weight(candidates, _terms(query)) if not site else (candidates, [])

    def spread(rs: list[dict]) -> list[dict]:  # one page per site first (diverse sources, not 3 pages of one site)
        seen: set[str] = set()
        first, later = [], []
        for r in rs:
            (first if _domain(r["url"]) not in seen else later).append(r)
            seen.add(_domain(r["url"]))
        return first + later
    queue = (spread(preferred) + spread(backup))[: sources * 2 + 2]
    n_pref = sum(1 for r in queue if r in preferred)
    waiting = list(queue)
    tasks: dict = {}
    held: set[str] = set()

    def launch(n: int) -> None:
        while n > 0 and waiting:
            r = waiting.pop(0)
            tasks[asyncio.create_task(fetch(r["url"], 3500, query))] = r
            if claimed is not None and (u := _canon(r["url"])) not in claimed:
                claimed.add(u)  # held while it is read, so a parallel search picks other pages
                held.add(u)
            n -= 1
    # the relevant pages first; backups start only when a read fails (a fast unrelated page no longer wins the race)
    launch(max(sources, n_pref))
    deadline = time.monotonic() + (deadline or RESEARCH_DEADLINE)
    try:
        while tasks and len(pages) < sources and (left := deadline - time.monotonic()) > 0:
            done, _ = await asyncio.wait(tasks, timeout=left, return_when=asyncio.FIRST_COMPLETED)
            for t in done:
                r = tasks.pop(t)
                f = t.result() if not t.exception() else {"ok": False, "error": str(t.exception())}
                if f.get("ok") and len(f.get("text", "")) >= MIN_SOURCE_CHARS and len(pages) < sources:
                    pages.append({"url": r["url"], "title": f.get("title") or r["title"], "excerpt": f["text"],
                                  "dates": f.get("dates") or r.get("date") or "",
                                  "rank": queue.index(r)})
                else:
                    (blocked if f.get("blocked") else failed).append(r["url"])
                    launch(1)  # a failed read is replaced by the next page in line
            if not tasks and len(pages) < sources:
                launch(sources - len(pages))
    finally:
        for t in tasks:
            t.cancel()
    pages.sort(key=lambda p: p.pop("rank"))  # search order (fusion rank), not arrival order
    if claimed is not None:
        got = {_canon(p["url"]) for p in pages}
        claimed.difference_update(held - got)  # held but not read (slow, blocked): a later search may still read it
        claimed.update(got)
    return {"query": query, "engines": engines, "results": results[:10], "pages": pages, "blocked": blocked,
            **({"unreadable": failed} if failed else {})}
