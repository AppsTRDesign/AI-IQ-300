"""Dead source links in a delivered answer or report.

Big test 2026-12-08 (B20): a research answer cited `sqlite.org/copyright.html/` (a "/" added, 404) and a local model
cited two URLs it made up. The task ended "ok"; nothing opened the links. Before the final answer of a task that read
web sources, the cited http(s) links are opened once (HEAD, GET when HEAD is refused). Only clear deaths count: 404,
410 and an address that does not resolve. 401 / 403 / 429 / 5xx are a site refusing robots or a passing fault, not a
dead link."""
from __future__ import annotations

import asyncio
import re
from pathlib import Path

URL = re.compile(r"https?://[^\s<>\"'`)\]}|]+", re.I)
DEAD = {404, 410}
MAX_LINKS = 12


def cited_urls(text: str) -> list[str]:
    out = []
    for m in URL.finditer(text or ""):
        u = m.group(0).rstrip(".,;:!?*_")
        host = re.match(r"https?://([^/:?#]+)", u, re.I)
        h = (host.group(1) if host else "").lower()
        if not h or h in ("localhost", "127.0.0.1", "0.0.0.0") or h.endswith((".localhost", ".local", ".test")) \
                or h.startswith(("192.168.", "10.")) or "example." in h:
            continue
        out.append(u)
    return list(dict.fromkeys(out))[:MAX_LINKS]


def delivered_text(answer: str, root: Path, files: list[str]) -> str:
    """The answer plus the text files the task wrote (a report.md holds the sources more often than the answer)."""
    parts = [answer or ""]
    for f in files[-20:]:
        p = root / f
        if p.suffix.lower() in (".md", ".txt", ".html", ".htm", ".csv", ".json") and p.is_file():
            try:
                text = p.read_text(encoding="utf-8", errors="replace")[:60000]
                if p.suffix.lower() in (".html", ".htm"):  # what a reader can click: two preconnect hints were "dead links" and taken out of a good page (2026-12-26)
                    text = "\n".join(re.findall(r"""<a\b[^>]*?\bhref\s*=\s*["']([^"']+)""", text, re.I))
                parts.append(text)
            except OSError:
                pass
    return "\n".join(parts)


async def dead_links(urls: list[str], timeout: float = 8.0) -> list[tuple[str, str]]:
    """(url, why) for each link that is clearly dead."""
    if not urls:
        return []
    import httpx

    async def one(c, u):
        try:
            r = await c.head(u)
            if r.status_code in (405, 403, 400, 501) or r.status_code >= 500:
                r = await c.get(u)
            if r.status_code in DEAD:
                return u, str(r.status_code)
        except (httpx.ConnectError, httpx.UnsupportedProtocol) as e:
            if re.search(r"getaddrinfo|Name or service|nodename|No address|resolve", str(e), re.I):
                return u, "no such site"
        except Exception:  # noqa: BLE001 - timeouts and resets are not proof of a dead link
            return None
        return None
    headers = {"User-Agent": "Mozilla/5.0 (link check)"}
    async with httpx.AsyncClient(follow_redirects=True, timeout=timeout, headers=headers) as c:
        found = await asyncio.gather(*(one(c, u) for u in urls))
    return [x for x in found if x]
