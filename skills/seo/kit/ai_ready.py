"""Whether AI search (ChatGPT, Gemini, Perplexity, Claude, Google's AI answers) can read a site and quote it, passage by passage.
Usage: <http://address or folder> [--max 25] [--write folder] [--name "Brand"]

Checks which AI crawlers robots.txt lets in, whether the text is in the sent HTML, who stands behind the site, and rates each section as an
answer: does it stand alone, answer first, carry a fact. --write makes llms.txt, a plain list of the pages with what they hold (few engines
read it yet; it costs nothing). Names the weakest sections first, with what to write differently.
"""
from __future__ import annotations

import re
import sys
import urllib.robotparser
from pathlib import Path
from urllib.parse import urlsplit

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "_lib"))
sys.path.insert(0, str(Path(__file__).parent))
import webkit as wk  # noqa: E402
from sitemap import SEARCH, TRAIN  # noqa: E402

LEAN = re.compile(r"^(this|that|these|those|it|they|he|she|as mentioned|also|but|and|however|bu|şu|o|bunlar|ayrıca|ancak|ama|bunun|dies|das|aber|cela|mais|isso|mas)\b", re.I)
ASK = re.compile(r"\?|^(what|how|why|when|where|which|who|can|is|are|do|does|nasıl|neden|ne |nedir|kaç|hangi|nerede|kim|was|wie|warum|wann|quel|comment|pourquoi|como|por que|quanto)\b|\b(nedir|nasıl|kaç|mı|mi|mu|mü)\b", re.I)


def sections(p: wk.Page) -> list[tuple[str, str]]:
    out, head, buf = [], p.title, []
    for kind, t in p.blocks:
        if kind == "h":
            if buf:
                out.append((head, " ".join(buf)))
            head, buf = t, []
        elif kind == "text":
            buf.append(t)
    if buf:
        out.append((head, " ".join(buf)))
    return [(h, b) for h, b in out if len(b.split()) >= 12]


def rate(head: str, text: str) -> tuple[int, list[str]]:
    words, say, n = len(text.split()), [], 0
    first = re.split(r"(?<=[.!?。！？])\s", text)[0]
    if 35 <= words <= 180:
        n += 25
    else:
        say.append(f"{words} words: 40-170 can be quoted whole" if words > 180 else f"only {words} words: answer it fully in 40 or more")
    if len(first.split()) <= 30 and not LEAN.match(first):
        n += 25
    else:
        say.append('begin with the answer itself, named ("Cold brew steeps 16 hours ..."), not with "this" or a run-up')
    if re.search(r"\d", text):
        n += 20
    else:
        say.append("no figure, date, price or measure: one checked fact makes it worth quoting")
    if ASK.search(head):
        n += 15
    else:
        say.append("a heading in the visitor's own question would match what is asked")
    if re.search(r"\b(is|are|means|dır|dir|dur|dür|tır|tir|denir|ist|sind|est|sont|é|são)\b|(dır|dir|dur|dür|tır|tir|tur|tür)[.\s]", text, re.I) or ":" in first:
        n += 15
    else:
        say.append("no plain defining sentence (X is ...)")
    return n, say


def main(argv: list[str]) -> None:
    plain, o = wk.args(argv)
    if not plain:
        print(__doc__)
        raise SystemExit(2)
    target = plain[0]
    pages = wk.load(target, int(o.get("max", 25)))
    rows, robots = [], ""
    if wk.is_url(target):
        base = "{0.scheme}://{0.netloc}".format(urlsplit(pages[0].final))
        with wk.client() as c:
            r = c.get(base + "/robots.txt")
            robots = r.text if r.status_code == 200 and "<html" not in r.text[:300].lower() else ""
            for f in ("/llms.txt",):
                r = c.get(base + f)
                if r.status_code != 200 or "<html" in r.text[:300].lower():
                    rows.append((3, "no llms.txt", "site", "--write makes it"))
    else:
        base, f = "https://example.com", Path(target) / "robots.txt"
        robots = f.read_text(encoding="utf-8") if f.is_file() else ""
    rp = urllib.robotparser.RobotFileParser()
    rp.parse(robots.splitlines())
    shut = [b for b in SEARCH if not rp.can_fetch(b, base + "/")]
    print("AI search crawlers let in: " + (", ".join(b for b in SEARCH if b not in shut) or "none"))
    print("training crawlers let in: " + (", ".join(b for b in TRAIN if rp.can_fetch(b, base + "/")) or "none") + " (the owner's choice; it does not change being quoted)")
    if shut:
        rows.append((1, "AI search is shut out: " + ", ".join(shut), "robots.txt", "seo/sitemap ... --ai no-training lets search read and keeps training out"))
    every = []
    for p in pages:
        if p.html and p.words < 60 and len(p.scripts) > 1:
            rows.append((1, "almost no text without scripts", p.where, "AI crawlers mostly do not run scripts: render the text on the server or at build time"))
        every += [(rate(h, b), h, p.where, b) for h, b in sections(p)]
    kinds = {str(d.get("@type")) for p in pages for d in p.ld if isinstance(d, dict)}
    if not kinds:
        rows.append((2, "nothing says who stands behind the site", "site", "seo/schema make Organization (or LocalBusiness) with social=... to the real profiles"))
    if not any(re.search(r"hakk|about|über|propos|sobre|kontakt|contact|iletişim", p.where, re.I) for p in pages):
        rows.append((3, "no page about the people or the company", "site", "who writes, since when, address: engines weigh a source by it"))
    if any(k in kinds for k in ("Article", "BlogPosting", "NewsArticle")) and not any(d.get("dateModified") for p in pages for d in p.ld if isinstance(d, dict)):
        rows.append((3, "articles without a date of change", "site", "dateModified in the data and on the page, only when really changed"))
    wk.report(rows)
    every.sort(key=lambda x: x[0][0])
    if every:
        print(f"\nSECTIONS AS ANSWERS: {len(every)} read, on average {sum(e[0][0] for e in every) // len(every)} of 100. Weakest:")
        for (n, say), h, where, _ in every[:8]:
            if n < 80:
                print(f"- {n:3} \"{h[:60]}\" [{where}]\n    -> " + "; ".join(say[:3]))
    if o.get("write"):
        first = pages[0]
        lines = [f"# {o.get('name') or first.title or base}", "", f"> {first.meta.get('description') or first.title}", "", "## Pages", ""]
        for p in pages:
            if p.html and "noindex" not in p.meta.get("robots", ""):
                lines.append(f"- [{p.title or p.where}]({p.final if wk.is_url(p.final) else p.where}): {p.meta.get('description') or (p.heads[0][1] if p.heads else '')}")
        out = Path(o["write"]) / "llms.txt"
        out.write_text("\n".join(lines) + "\n", encoding="utf-8")
        print(f"\nwritten: {out}" + ("" if wk.is_url(target) else " (put the domain before the addresses)"))


if __name__ == "__main__":
    wk.utf8()
    main(sys.argv[1:])
