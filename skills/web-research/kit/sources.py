"""Pages read for one question: the sentences that answer it, with date, author and kind of source; what several say the same, where the figures differ.
Usage: "question or key words" <url> [url ...] [--most 6]

For pages already found (research, web_search give them). Shows quotes with their address, not a summary: the judging is yours. A page that says nothing on it is named.
"""
from __future__ import annotations

import re
import sys
import unicodedata
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import urlsplit

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "_lib"))
import webkit as wk  # noqa: E402

FIRST = re.compile(r"\.(gov|edu|mil|int)(\.\w\w)?$|\.(gov|edu|ac|k12)\.\w\w$|(^|\.)(who\.int|europa\.eu|oecd\.org|worldbank\.org|tuik\.gov\.tr|w3\.org|ietf\.org|iso\.org|arxiv\.org|nature\.com|nih\.gov)$")
TALK = re.compile(r"(^|\.)(reddit|quora|medium|blogspot|wordpress|eksisozluk|facebook|x|twitter|tiktok|pinterest|youtube|substack|stackexchange|stackoverflow)\.")
STOP = set("the and for with that this from are was were what which when how many much does did have has bir ile için olan nedir kaç hangi nasıl kadar daha çok und der die das ist sind wie viele les des une que est sont comment para com uma quanto".split())


def fold(s: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", s.lower().replace("ı", "i")) if not unicodedata.combining(c))


def when(h: str) -> str:
    for p in (r'"dateModified"\s*:\s*"([\d-]{10})', r'property=["\']article:modified_time["\'][^>]*content=["\']([\d-]{10})', r'"datePublished"\s*:\s*"([\d-]{10})', r'property=["\']article:published_time["\'][^>]*content=["\']([\d-]{10})', r'<time[^>]*datetime=["\']([\d-]{10})'):
        if m := re.search(p, h):
            return m[1]
    return "no date"


def main(argv: list[str]) -> None:
    plain, o = wk.args(argv)
    if len(plain) < 2:
        print(__doc__)
        raise SystemExit(2)
    ask, urls = plain[0], list(dict.fromkeys(plain[1:]))[:12]
    words = [w for w in re.findall(r"\w{3,}", fold(ask)) if w not in STOP]
    c = wk.client()

    def read(u):
        try:
            return wk.get(c, u)
        except Exception as e:  # noqa: BLE001
            return f"{type(e).__name__}"
    with ThreadPoolExecutor(6) as ex:
        pages = list(ex.map(read, urls))
    figures: dict[str, set] = {}
    seen: dict[str, str] = {}
    for u, p in zip(urls, pages):
        host = urlsplit(u).hostname or u
        if isinstance(p, str) or not 0 < p.status < 400:
            print(f"\n{u}\n  NOT READ ({p if isinstance(p, str) else p.status or p.error}): not a source; web_fetch or the browser may still read it")
            continue
        kind = "first hand / official" if FIRST.search(host) else "talk or blog: a hint, no proof" if TALK.search("." + host) else "site"
        who = m[1][:60] if (m := re.search(r'<meta[^>]*name=["\']author["\'][^>]*content=["\']([^"\']+)', p.html)) else ""
        print(f"\n{p.title or host}\n  {u}\n  {kind}; {when(p.html)}" + (f"; {who}" if who else ""))
        hits = []
        for _, t in p.blocks:
            for s in re.split(r"(?<=[.!?])\s+(?=[A-ZÇĞİÖŞÜ\d])", t):
                f = fold(s)
                n = sum(w[:max(4, len(w) - 2)] in f for w in words)
                if n and 25 < len(s) < 600:
                    hits.append((n + 0.5 * bool(re.search(r"\d", s)), s.strip()))
        hits.sort(key=lambda x: -x[0])
        good = [h for h in dict.fromkeys(hits) if h[0] >= max(1, len(words) / 3)][:int(o.get("most", 6))]
        if not good:
            print("  says nothing on it" + (" (the text may come by script: web_screenshot or the browser)" if p.words < 80 else ""))
        for _, s in good:
            print(f"  > {s}")
            k = re.sub(r"\W+", "", fold(s))[:80]
            if k in seen and seen[k] != host:
                print(f"    the same words as {seen[k]}: one source, not two")
            seen.setdefault(k, host)
            for n, unit in re.findall(r"(\d[\d.,]*)\s*(%|percent|yüzde|million|milyon|billion|milyar|km|kg|TL|₺|€|\$|years?|yıl|people|kişi)", s):
                figures.setdefault(unit, set()).add((n.rstrip(".,"), host))
    clash = {u: v for u, v in figures.items() if len({n for n, _ in v}) > 1 and len({h for _, h in v}) > 1}
    if clash:
        print("\nFIGURES THAT ARE NOT THE SAME EVERYWHERE (other year, other thing, or a contradiction?)")
        for u, v in clash.items():
            print(f"- {u}: " + ", ".join(f"{n} ({h})" for n, h in sorted(v, key=lambda x: x[1])[:10]))


if __name__ == "__main__":
    wk.utf8()
    main(sys.argv[1:])
