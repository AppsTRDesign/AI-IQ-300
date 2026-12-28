"""A text measured before it is handed over: length, reading time, sentences too long, words said too often, passive, filler, heading order, how easy it reads, places left open.
Usage: <text.md|.txt|.html|.docx> [--lang tr|en|de|fr|pt|es] [--words 800] [--key "main word"]   |   diff <old> <new>

Says where, not how to write: a long sentence may be right. --words: the length asked for. diff: what was taken out and put in, sentence by sentence.
"""
from __future__ import annotations

import difflib
import html
import re
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "skills" / "_lib"))
import webkit as wk  # noqa: E402

COMMON = set("""ve bir bu için ile olarak daha çok gibi kadar olan ama ancak değil veya hem her en da de ki mi ne o şu biz siz onlar var yok sonra önce göre üzere ise bile diye
the and for that with this from are was were you your our have has not but can will they their its into more than what when which who how all any out about also there been would
der die das und ist nicht mit ein eine für auf von den dem des sich auch als wie bei oder wird sind les des une est pas pour que qui dans sur avec par plus son ses para com uma não que dos das por como mais los las una con del""".split())
FILL = {"tr": r"\b(aslında|adeta|oldukça|gerçekten|kesinlikle|tabii ki|bir nevi|söz konusu|bu bağlamda|günümüzde|bilindiği üzere|şüphesiz)\b", "en": r"\b(very|really|quite|basically|actually|simply|just|in order to|it is important to note|in today's|delve|leverage|seamless(?:ly)?|game.changer|unlock|elevate|robust)\b", "de": r"\b(eigentlich|sozusagen|grundsätzlich|quasi|im Endeffekt|durchaus|heutzutage)\b", "fr": r"\b(en fait|vraiment|tout à fait|effectivement|de nos jours|au niveau de)\b", "pt": r"\b(na verdade|realmente|basicamente|hoje em dia|a nível de)\b", "es": r"\b(realmente|básicamente|hoy en día|en realidad)\b"}
PASSIVE = {"tr": r"\b\w+(?:ılmış|ilmiş|ulmuş|ülmüş|ılmakta|ilmekte|ulmakta|ülmekte|ılır|ilir|ulur|ülür|ınmış|inmiş)\w*\b", "en": r"\b(?:is|are|was|were|been|being|be)\s+(?:\w+ly\s+)?\w+(?:ed|en)\b", "de": r"\b(?:wird|werden|wurde|wurden)\b[^.!?]{3,60}?\bge\w+t\b"}


def load(f: str) -> str:
    p = Path(f)
    if p.suffix == ".docx":
        import docx
        return "\n\n".join(("#" * int(x.style.name[-1]) + " " if x.style.name.startswith("Heading ") and x.style.name[-1].isdigit() else "") + x.text for x in docx.Document(str(p)).paragraphs if x.text.strip())
    t = p.read_text(encoding="utf-8-sig")
    if p.suffix in (".html", ".htm"):
        t = re.sub(r"(?is)<(script|style|nav|footer).*?</\1>", "", t)
        t = re.sub(r"(?is)<h([1-6])[^>]*>(.*?)</h\1>", lambda m: "\n\n" + "#" * int(m[1]) + " " + m[2] + "\n\n", t)
        t = html.unescape(re.sub(r"<[^>]+>", "", re.sub(r"(?i)</(p|li|div|td)>|<br\s*/?>", "\n\n", t)))
    return t


def sentences(t: str) -> list[str]:
    t = re.sub(r"```.*?```", "", t, flags=re.S)
    t = "\n".join(x for x in t.split("\n") if not re.match(r"\s*(#|\||!\[)", x))
    t = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", re.sub(r"[*_`>]", "", t))
    return [" ".join(s.split()) for p in re.split(r"\n\s*\n|\n\s*[-+•]\s|\n\s*\d+\.\s", t) for s in re.split(r"(?<=[.!?…])\s+(?=[A-ZÇĞİÖŞÜÄÉÀ\"“«\d])", p) if s.strip()]


def main(argv: list[str]) -> None:
    plain, o = wk.args(argv)
    if not plain or plain[0] == "diff" and len(plain) < 3:
        print(__doc__)
        raise SystemExit(2)
    if plain[0] == "diff":
        a, b = sentences(load(plain[1])), sentences(load(plain[2]))
        d = [x for x in difflib.ndiff(a, b) if x[:1] in "+-"]
        print(f"{sum(len(x.split()) for x in a)} -> {sum(len(x.split()) for x in b)} words; {sum(x[0] == '-' for x in d)} sentences out or changed, {sum(x[0] == '+' for x in d)} in")
        print("\n".join(x[:220] for x in d[:60]))
        return
    t = load(plain[0])
    s = sentences(t)
    words = re.findall(r"[^\W\d_]+(?:['’-][^\W\d_]+)*", " ".join(s))
    if len(words) < 5:
        raise SystemExit("hardly any text in it")
    low = [w.lower().replace("i̇", "i") for w in words]
    lang = o.get("lang") or ("tr" if re.search(r"[ığşİ]", t) else "de" if re.search(r"\b(und|nicht|ist)\b", t) else "fr" if re.search(r"\b(est|les|dans)\b", t) else "pt" if re.search(r"\b(não|uma|são)\b", t) else "en")
    n, per = len(words), len(words) / len(s)
    syl = sum(max(1, len(re.findall(r"[aeıioöuüâîûáéíóúàèãõê]" if lang == "tr" else r"[aeiouyäöüáéíóúàèâêîôûãõ]+", w))) for w in low) / n
    ease = {"tr": 198.825 - 40.175 * syl - 2.61 * per, "de": 180 - per - 58.5 * syl, "en": 206.835 - 1.015 * per - 84.6 * syl, "fr": 207 - 1.015 * per - 73.6 * syl, "es": 206.84 - 60 * syl - 1.02 * per, "pt": 248.835 - 1.015 * per - 84.6 * syl}.get(lang, 0)
    print(f"{n} words, {len(s)} sentences of {per:.0f} words, {n / 210:.0f}-{n / 180 + 1:.0f} min to read, {n / 140:.1f} min to say; {lang}: {ease:.0f} of 100 ({'easy' if ease > 65 else 'medium' if ease > 40 else 'hard'})")
    say = []
    if w := o.get("words"):
        if abs(n - int(w)) > int(w) * .1:
            say.append(f"{n} words, asked for {w} ({n - int(w):+d})")
    say += [f"{len(x.split())} words in one sentence: \"{x[:90]}...\"" for x in sorted(s, key=lambda x: -len(x.split()))[:5] if len(x.split()) > (24 if lang == "tr" else 32)]
    say += [f"long paragraph ({len(p.split())} words): \"{' '.join(p.split())[:60]}...\"" for p in re.split(r"\n\s*\n", t) if len(p.split()) > 130 and not p.lstrip().startswith(("|", "```"))][:4]
    if f := Counter(m.group(0).lower() for m in re.finditer(FILL.get(lang, r"(?!)"), " ".join(s), re.I)):
        say.append("says nothing: " + ", ".join(f"{k} {v}x" for k, v in f.most_common(8)))
    if lang in PASSIVE and (k := sum(bool(re.search(PASSIVE[lang], x, re.I)) for x in s)) > max(2, len(s) * .22):
        say.append(f"passive in {k} of {len(s)} sentences: who does it?")
    if r := [f"{w} {c}x" for w, c in Counter(w for w in low if len(w) > 3 and w not in COMMON).most_common(6) if c > max(4, n * .022) and w not in o.get("key", "").lower().split()]:
        say.append("said often: " + ", ".join(r))
    first = Counter(x.split()[0].lower() for x in s if x.split())
    if len(s) > 8 and (f := first.most_common(1)[0])[1] > len(s) * .22:
        say.append(f'{f[1]} of {len(s)} sentences begin with "{f[0]}"')
    if len({len(x.split()) // 4 for x in s}) <= 2 and len(s) > 10:
        say.append("all sentences are about the same length")
    hs = [(len(m[1]), m[2].strip()) for m in re.finditer(r"(?m)^(#{1,6})\s+(.+)$", t)]
    say += [f"heading level left out: h{a} -> h{b} \"{x}\"" for (a, _), (b, x) in zip(hs, hs[1:]) if b > a + 1]
    say += [f'two headings are the same: "{k}"' for k, c in Counter(x for _, x in hs).items() if c > 1]
    if n > 500 and len(hs) < n / 400:
        say.append(f"{len(hs)} headings for {n} words")
    if q := re.findall(r"\[\[.*?\]\]|\bTODO\b|\bTBD\b|\bXXX+\b|lorem ipsum|\[(?:name|ad|isim|date|tarih)[^\]]*\](?!\()", t, re.I):
        say.append("left open: " + ", ".join(dict.fromkeys(q[:6])))
    if key := o.get("key"):
        c = " ".join(low).count(key.lower())
        say.append(f'"{key}": {c}x' + (", not in the first 100 words" if key.lower() not in " ".join(low[:100]) else "") + (", in no heading" if hs and not any(key.lower() in x.lower() for _, x in hs) else ""))
    if d := re.findall(r"\b(\w{2,}) \1\b", " ".join(s), re.I):
        d = [x for x in d if not (lang == "tr" and x.lower() in ("yavaş", "zaman", "ayrı", "tek", "sık", "çeşit", "güzel", "hızlı", "bol", "adım", "kendi", "teker"))]
        if d:
            say.append("the same word twice: " + ", ".join(dict.fromkeys(d)))
    print("- " + "\n- ".join(say) if say else "nothing stands out")


if __name__ == "__main__":
    wk.utf8()
    main(sys.argv[1:])
