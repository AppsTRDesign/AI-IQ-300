"""Pages read the same way by every kit: from an address or from a folder of files, parsed once (title, metas, links, headings, pictures,
structured data, text). Not a tool of its own; the kits import it."""
from __future__ import annotations

import json
import re
import sys
import time
from collections import deque
from concurrent.futures import ThreadPoolExecutor
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urldefrag, urljoin, urlsplit

AGENT = "page-reader/1.0"  # says what it is; a made-up browser name is turned away more often
SKIP = {"node_modules", ".git", "vendor", "dist", "build", ".next", ".venv", "__pycache__", ".aiiq", ".tmp"}
NO_FOLLOW = re.compile(r"(log-?out|sign-?out|cikis|delete|remove|unsubscribe|add-to-cart|wp-admin)", re.I)
QUIET = {"script", "style", "noscript", "template", "svg"}


class Page(HTMLParser):
    """One page: where, status, title, meta {name/property: content}, links, heads [(level, text)], pics, ld (parsed JSON-LD), text, words."""

    def __init__(self, where: str, html: str, status: int = 200, headers: dict | None = None, ms: int = 0, final: str = ""):
        super().__init__(convert_charrefs=True)
        self.where, self.html, self.status, self.headers, self.ms, self.final = where, html, status, {k.lower(): v for k, v in (headers or {}).items()}, ms, final or where
        self.title, self.lang, self.canonical, self.meta, self.links, self.heads = "", "", "", {}, [], []
        self.pics, self.alternates, self.ld_raw, self.scripts, self.blocks, self.forms = [], [], [], [], [], 0
        self._open: list[str] = []
        self._buf, self._head, self._ld, self._link = [], None, None, None
        self.nav_words = 0
        try:
            self.feed(html)
            self.close()
        except Exception as e:  # noqa: BLE001 - a broken page is still a page
            print(f"  ({where}: could not be read to its end: {e})", file=sys.stderr)
        self._flush()
        self.ld, self.ld_bad = [], []
        for line, raw in self.ld_raw:
            try:
                d = json.loads(raw)
                self.ld += d if isinstance(d, list) else d.get("@graph", [d]) if isinstance(d, dict) else []
            except ValueError as e:
                self.ld_bad.append((line, str(e)))
        self.text = "\n".join(b for _, b in self.blocks)
        self.words = len(re.findall(r"\w+", self.text))

    def handle_starttag(self, tag, attrs):
        a = {k: (v or "") for k, v in attrs}
        line = self.getpos()[0]
        if tag == "html":
            self.lang = a.get("lang", "")
        elif tag == "meta":
            if k := (a.get("name") or a.get("property") or a.get("http-equiv") or "").lower():
                self.meta.setdefault(k, a.get("content", "").strip())
        elif tag == "link":
            rel = a.get("rel", "").lower().split()
            if "canonical" in rel:
                self.canonical = a.get("href", "")
            if "alternate" in rel and a.get("hreflang"):
                self.alternates.append((a["hreflang"], a.get("href", "")))
        elif tag == "a" and a.get("href"):
            self._link = [a["href"], "", line, a.get("rel", "")]
            self.links.append(self._link)
        elif tag == "img":
            self.pics.append({"src": a.get("src") or a.get("data-src", ""), "alt": a.get("alt"), "w": a.get("width"), "h": a.get("height"), "lazy": a.get("loading") == "lazy", "line": line})
            if self._link and a.get("alt"):
                self._link[1] += a["alt"]
        elif tag == "form":
            self.forms += 1
        elif tag == "script":
            if "ld+json" in a.get("type", ""):
                self._ld = [line, ""]
            elif a.get("src"):
                self.scripts.append(a["src"])
        if tag in ("p", "li", "td", "th", "dd", "dt", "blockquote", "figcaption", "div", "section", "article", "h1", "h2", "h3", "h4", "h5", "h6", "title", "br"):
            self._flush()
        if re.fullmatch(r"h[1-6]", tag):
            self._head = [int(tag[1]), "", line]
        if tag not in ("meta", "link", "img", "br", "hr", "input", "source", "area", "base", "col", "embed", "track", "wbr"):
            self._open.append(tag)

    def handle_endtag(self, tag):
        if tag in self._open:
            while self._open and self._open.pop() != tag:
                pass
        if self._ld is not None and tag == "script":
            self.ld_raw.append(tuple(self._ld))
            self._ld = None
        if tag == "a":
            self._link = None
        if self._head and tag == f"h{self._head[0]}":
            self.heads.append((self._head[0], " ".join(self._head[1].split()), self._head[2]))
            self._flush("h")
            self._head = None
        elif tag in ("p", "li", "td", "th", "dd", "dt", "blockquote", "figcaption", "div", "section", "article"):
            self._flush()

    def handle_data(self, data):
        if self._ld is not None:
            self._ld[1] += data
        elif "title" in self._open and "svg" not in self._open:
            self.title = (self.title + data).strip()
        elif not QUIET & set(self._open):
            if self._link:
                self._link[1] += data
            if self._head:
                self._head[1] += data
            if "body" in self._open or "html" not in self._open:
                self._buf.append(data)

    def _flush(self, kind: str = ""):
        t = " ".join("".join(self._buf).split())
        self._buf = []
        if t:
            here = "nav" if {"nav", "footer", "header"} & set(self._open) else "text"
            self.blocks.append((kind or here, t))


def is_url(x: str) -> bool:
    return bool(re.match(r"https?://", x))


def is_local(url: str) -> bool:
    h = (urlsplit(url).hostname or "").lower()
    return h in ("localhost", "127.0.0.1", "::1", "0.0.0.0") or h.endswith((".localhost", ".test"))


def client(**kw):
    import httpx
    return httpx.Client(follow_redirects=True, timeout=20, headers={"User-Agent": AGENT, "Accept-Language": "tr,en;q=0.8"}, **kw)


def get(c, url: str) -> Page:
    t = time.perf_counter()
    try:
        r = c.get(url)
        kind = r.headers.get("content-type", "")
        return Page(url, r.text if "html" in kind or not kind else "", r.status_code, dict(r.headers), int((time.perf_counter() - t) * 1000), str(r.url))
    except Exception as e:  # noqa: BLE001 - named in the report
        p = Page(url, "", 0)
        p.error = f"{type(e).__name__}: {e}"[:160]
        return p


def crawl(start: str, most: int = 40) -> list[Page]:
    """The start page and what it links to on the same site, breadth first, 6 at a time."""
    host = urlsplit(start).netloc.removeprefix("www.")
    pages, seen, todo = [], {start.rstrip("/")}, deque([start])
    with client() as c, ThreadPoolExecutor(6) as pool:
        while todo and len(pages) < most:
            now = [todo.popleft() for _ in range(min(6, len(todo), most - len(pages)))]
            for p in pool.map(lambda u: get(c, u), now):
                pages.append(p)
                if len(pages) == 1 and p.final:
                    host = urlsplit(p.final).netloc.removeprefix("www.")
                for href, *_ in p.links:
                    u = urldefrag(urljoin(p.final, href))[0]
                    if is_url(u) and urlsplit(u).netloc.removeprefix("www.") == host and u.rstrip("/") not in seen and not NO_FOLLOW.search(u) \
                            and not re.search(r"\.(jpe?g|png|gif|webp|svg|pdf|zip|mp4|css|js|xml|ico|docx?|xlsx?)$", urlsplit(u).path, re.I):
                        seen.add(u.rstrip("/"))
                        todo.append(u)
    return pages


def folder(root: Path, most: int = 400) -> list[Page]:
    files = [root] if root.is_file() else sorted(f for f in root.rglob("*") if f.suffix.lower() in (".html", ".htm") and not SKIP & set(f.relative_to(root).parts))[:most]
    base = root.parent if root.is_file() else root
    return [Page(f.relative_to(base).as_posix(), f.read_text(encoding="utf-8", errors="replace")) for f in files]


def load(target: str, most: int = 40) -> list[Page]:
    """Every page of an address or a folder (or one file); ends with a plain sentence when there is none."""
    if is_url(target):
        pages = crawl(target, most)
        if not pages or not pages[0].status:
            raise SystemExit(f"{target} did not answer: {getattr(pages[0], 'error', '') if pages else ''}")
        return pages
    p = Path(target)
    if not p.exists():
        raise SystemExit(f"{target}: neither a file, a folder nor an address (http://...)")
    if not (pages := folder(p)):
        raise SystemExit(f"no .html file in {target}. A PHP, Node or Python site is read at its running address: http://127.0.0.1:PORT")
    return pages


def args(argv: list[str]) -> tuple[list[str], dict[str, str]]:
    """(plain arguments, {option: value}); an option without a value holds "1"."""
    plain, opts, i = [], {}, 0
    while i < len(argv):
        if argv[i].startswith("--"):
            k, eq, v = argv[i][2:].partition("=")
            if not eq:
                v = argv[i + 1] if i + 1 < len(argv) and not argv[i + 1].startswith("--") else "1"
                i += v != "1" or (i + 1 < len(argv) and argv[i + 1] == "1")
            opts[k] = v
        else:
            plain.append(argv[i])
        i += 1
    return plain, opts


def utf8() -> None:
    for s in (sys.stdout, sys.stderr):
        if hasattr(s, "reconfigure"):
            s.reconfigure(encoding="utf-8", errors="replace")


def report(rows: list[tuple[int, str, str, str]], most: int = 6) -> None:
    """rows: (weight 1 first .. 3 last, what is wrong, where, what to do). The same fault on many pages is one line with its places."""
    groups: dict[tuple, list[str]] = {}
    for w, what, where, do in rows:
        groups.setdefault((w, what, do), []).append(where)
    names = {1: "HARMS RESULTS NOW", 2: "WORTH PUTTING RIGHT", 3: "GOOD TO HAVE"}
    last = 0
    for (w, what, do), at in sorted(groups.items(), key=lambda g: (g[0][0], -len(g[1]))):
        if w != last:
            print(f"\n{names[w]}")
            last = w
        at = list(dict.fromkeys(at))
        print(f"- {what}  [{', '.join(at[:most])}{f' and {len(at) - most} more' if len(at) > most else ''}]\n    -> {do}")
