"""A selling page read the way a hurried visitor reads it: what stands first, what is asked of them, how it speaks, what is missing.
Usage: <http://address or file.html> [more pages of competitors ...]

Prints the page's bones (headline, line under it, buttons, proof, price, objections answered, form length, reading ease, you / we) and says what most
likely costs sales. With several pages the same facts stand side by side in one table. Facts only: what to write is marketing's work.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "_lib"))
import webkit as wk  # noqa: E402

EMPTY = re.compile(r"\b(leading|innovative|solutions?|best-in-class|cutting.edge|seamless|unlock|unleash|elevate|world.class|revolution\w*|synergy|lider|yenilikçi|çözüm ortağı|kaliteli hizmet|profesyonel ekip|müşteri memnuniyeti|en iyi hizmet|innovativ|führend|maßgeschneidert|innovant|inovador)\w*", re.I)
YOU = re.compile(r"\b(you|your|siz\w*|sen\w*|\w+(?:ınız|iniz|unuz|ünüz)|sie|ihr\w*|vous|votre|vos|você|seu|sua)\b", re.I)
WE = re.compile(r"\b(we|our|us|biz\w*|firmamız|şirketimiz|\w+(?:ımız|imiz|umuz|ümüz)|wir|unser\w*|nous|notre|nos|nós|nosso)\b", re.I)
PROOF = re.compile(r"(\d[\d.,]*\s*\+?\s*(?:customers?|users?|müşteri|kullanıcı|kunden|clients?|clientes)|★|testimonial|review|yorumlar?|said|diyor|\d[.,]\d\s*/\s*5)", re.I)
PRICE = re.compile(r"(?:[₺$€£]\s?\d|\d[\d.,]*\s?(?:₺|TL|USD|EUR|€|\$))")
SAFE = re.compile(r"(refund|money.back|cancel any|free trial|guarantee|warranty|iade|garanti|ücretsiz dene|iptal|taahhüt|rückgabe|kündbar|remboursé|garantia)", re.I)


def read(target: str) -> dict:
    p = wk.load(target, 1)[0]
    text = p.text
    h1 = next((h[1] for h in p.heads if h[0] == 1), "")
    after = [t for k, t in p.blocks if k == "text"]
    acts = [re.sub(r"<[^>]+>", " ", m[1]) for m in re.finditer(r"(?is)<(?:button|a)\b[^>]*(?:class=[\"'][^\"']*(?:btn|button|cta)[^\"']*[\"']|type=[\"']submit)[^>]*>(.*?)</(?:button|a)>", p.html)]
    acts = [" ".join(a.split()) for a in acts if a.strip()]
    fields = len(re.findall(r"(?i)<(?:input(?![^>]*type=[\"'](?:hidden|submit|checkbox|radio|search))|textarea|select)\b", p.html))
    sent = [s for s in re.split(r"[.!?]\s+|\n", " \n".join(after)) if len(s.split()) > 2]
    long = sum(len(s.split()) for s in sent) / max(1, len(sent))
    return {"page": target, "headline": h1, "under it": next((t for t in after if len(t.split()) > 4), "")[:120], "buttons": list(dict.fromkeys(acts))[:8], "main button seen": acts.count(max(acts, key=acts.count)) if acts else 0,
            "words": p.words, "words a sentence": round(long, 1), "you : we": f"{len(YOU.findall(text))} : {len(WE.findall(text))}", "proof": len(PROOF.findall(text)), "price on the page": "yes" if PRICE.search(text) else "no",
            "risk taken away": "yes" if SAFE.search(text) else "no", "questions answered": sum("?" in h[1] for h in p.heads) + p.html.lower().count("<summary"), "form fields": fields, "empty words": sorted({m[0].lower() for m in EMPTY.finditer(text)})[:6]}


def say(d: dict) -> list[str]:
    out, (you, we) = [], (int(x) for x in d["you : we"].split(" : "))
    if not d["headline"]:
        out.append("no main headline: say what it is and for whom")
    elif len(d["headline"].split()) > 14:
        out.append("the headline is long: under 12 words, the gain first")
    elif EMPTY.search(d["headline"]):
        out.append("the headline could stand on any company's page: a fact only this one can say")
    if not d["buttons"]:
        out.append("no button found: what should the visitor do?")
    elif len(d["buttons"]) > 4:
        out.append(f"{len(d['buttons'])} different buttons compete: one main action, repeated in the same words")
    if any(re.fullmatch(r"(?i)(submit|send|gönder|ok|click here|devam|learn more|daha fazla|absenden|envoyer|enviar)", b) for b in d["buttons"]):
        out.append("a button that does not say what happens: \"Get my price\", \"Masa ayır\"")
    if we > you and we > 3:
        out.append("speaks more of itself than of the visitor: turn \"we offer\" into \"you get\"")
    if not d["proof"]:
        out.append("no proof seen: a number, a name, a real sentence of a customer (only true ones)")
    if d["risk taken away"] == "no":
        out.append("the fear is not answered: return, cancel, trial, guarantee beside the button")
    if d["form fields"] > 6:
        out.append(f"{d['form fields']} fields: ask only what the next step needs")
    if d["words a sentence"] > 20:
        out.append("long sentences: under 15 words on average")
    if d["empty words"]:
        out.append("words that say nothing: " + ", ".join(d["empty words"]) + " - put the fact there")
    return out


def main(argv: list[str]) -> None:
    if not argv:
        print(__doc__)
        raise SystemExit(2)
    rows = [read(t) for t in argv]
    if len(rows) == 1:
        for k, v in rows[0].items():
            print(f"{k}: {', '.join(v) if isinstance(v, list) else v}")
    else:
        print("| | " + " | ".join(re.sub(r"https?://(www\.)?", "", r["page"])[:40] for r in rows) + " |\n|" + "---|" * (len(rows) + 1))
        for k in list(rows[0])[1:]:
            print(f"| {k} | " + " | ".join((", ".join(r[k]) if isinstance(r[k], list) else str(r[k])).replace("|", "/") for r in rows) + " |")
    if tips := say(rows[0]):
        print(f"\nMOST LIKELY COSTS SALES ({rows[0]['page']}):\n- " + "\n- ".join(tips))


if __name__ == "__main__":
    wk.utf8()
    main(sys.argv[1:])
