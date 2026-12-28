"""What people really type about a subject: the search box's own completions, spread out and grouped into pages to make.
Usage: "seed word" ["second seed"] [--lang tr] [--country tr] [--deep] [--csv words.csv]  |  text <page or folder> ["keyword"]

Asks Google's completion list (no key) for the seed with question words, prepositions and, with --deep, each letter. Groups by what the asker
wants: to know, to compare, to buy, near them, a brand. It holds no search volumes and says so; numbers come only from Search Console, Ads or a
paid tool. text shows which words and pairs a page really uses and whether the keyword stands in title, heading, first 100 words.
"""
from __future__ import annotations

import csv
import re
import sys
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "_lib"))
import webkit as wk  # noqa: E402

MORE = {"tr": ["nasıl", "nedir", "neden", "kaç", "en iyi", "fiyat", "ücretsiz", "yakınımda", "ile", "için", "mı"], "en": ["how to", "what is", "why", "best", "vs", "price", "free", "near me", "for", "without"],
        "de": ["wie", "was ist", "beste", "kosten", "kostenlos", "in der nähe", "für"], "fr": ["comment", "pourquoi", "meilleur", "prix", "gratuit", "près de moi", "pour"],
        "pt": ["como", "o que é", "melhor", "preço", "grátis", "perto de mim", "para"]}
WANT = [("near them (LocalBusiness data, map, hours)", r"yakın|near me|nähe|près de|perto|\b(istanbul|ankara|izmir|bursa|antalya|berlin|london|paris)\b"),
        ("to buy (product, price or booking page)", r"fiyat|satın|sipariş|ucuz|indirim|kampanya|randevu|price|buy|order|cheap|deal|coupon|book|cost|kosten|kaufen|prix|acheter|preço|comprar"),
        ("to compare (table, honest pros and cons)", r"en iyi|\bvs\b|karşılaştır|hangi|yorum|best|review|alternative|compar|top \d|beste|vergleich|meilleur|avis|melhor"),
        ("to know (guide, answer first)", r"nasıl|nedir|neden|niye|kaç|ne zaman|ne kadar|how|what|why|when|can |is |wie|was |warum|comment|pourquoi|como|o que")]
STOP = set("ve ile bir bu da de için the a an and or of to in on for with is are was at by it as der die das und ist le la les et de du des que o os e um uma para com".split())


def ask(c, q: str, lang: str, country: str) -> list[str]:
    try:
        r = c.get("https://suggestqueries.google.com/complete/search", params={"client": "firefox", "q": q, "hl": lang, "gl": country, "ie": "utf8", "oe": "utf8"})
        return [str(x) for x in r.json()[1]]
    except Exception:  # noqa: BLE001 - one empty answer is no fault
        return []


def text(target: str, key: str) -> None:
    for p in wk.load(target, 15):
        words = [w for w in re.findall(r"[^\W\d_]{3,}", p.text.lower()) if w not in STOP]
        pairs = Counter(zip(words, words[1:]))
        print(f"\n{p.where}: {p.words} words\n  words: " + ", ".join(f"{w} {n}" for w, n in Counter(words).most_common(10)) + "\n  pairs: " + ", ".join(f"{' '.join(w)} {n}" for w, n in pairs.most_common(6) if n > 1))
        if key:
            k, body = key.lower(), p.text.lower()
            n = body.count(k)
            print(f'  "{key}": title {"yes" if k in p.title.lower() else "NO"}, main heading {"yes" if any(k in h[1].lower() for h in p.heads if h[0] == 1) else "NO"}, '
                  f'first 100 words {"yes" if k in " ".join(body.split()[:100]) else "NO"}, {n} times' + (" - reads like stuffing, use other words" if p.words and n * len(k.split()) / p.words > 0.03 and n > 4 else ""))


def main(argv: list[str]) -> None:
    plain, o = wk.args(argv)
    if not plain:
        print(__doc__)
        raise SystemExit(2)
    if plain[0] == "text" and len(plain) > 1:
        return text(plain[1], plain[2] if len(plain) > 2 else "")
    lang = o.get("lang", "tr")
    country = o.get("country", {"en": "us", "pt": "pt"}.get(lang, lang))
    qs = []
    for seed in plain:
        qs += [seed, seed + " "] + [f"{seed} {m}" for m in MORE.get(lang, MORE["en"])] + [f"{m} {seed}" for m in MORE.get(lang, MORE["en"])[:4]]
        if "deep" in o:
            qs += [f"{seed} {ch}" for ch in ("abcçdefgğhıiklmnoöprsştuüvyz" if lang == "tr" else "abcdefghijklmnopqrstuvwyz")]
    with wk.client() as c, ThreadPoolExecutor(6) as pool:
        got = Counter(w.lower().strip() for rows in pool.map(lambda q: ask(c, q, lang, country), qs) for w in rows)
    if not got:
        raise SystemExit("the completion list gave no answer (offline, or asked too often): use web search and write the questions found there")
    groups: dict[str, list[str]] = {}
    for w, _ in got.most_common():
        groups.setdefault(next((n for n, pat in WANT if re.search(pat, w, re.I)), "the subject itself, or a brand"), []).append(w)
    print(f"{len(got)} phrases people type ({lang}-{country}); no volumes here: how often each came back only shows how central it is")
    for name in [n for n, _ in WANT] + ["the subject itself, or a brand"]:
        if rows := groups.get(name):
            print(f"\n{name}: {len(rows)}\n  " + "\n  ".join(rows[:15]) + (f"\n  ... {len(rows) - 15} more (--csv keeps all)" if len(rows) > 15 else ""))
    if o.get("csv"):
        with open(o["csv"], "w", newline="", encoding="utf-8-sig") as f:
            csv.writer(f).writerows([("phrase", "wants", "came back"), *((w, n, got[w]) for n, ws in groups.items() for w in ws)])
        print("\nsaved: " + o["csv"])
    print("\nNext: one page for each group of phrases that one answer satisfies; two pages for the same phrase fight each other.")


if __name__ == "__main__":
    wk.utf8()
    main(sys.argv[1:])
