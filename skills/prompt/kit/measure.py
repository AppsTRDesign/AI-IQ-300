"""A prompt read before it is used: how long it is, what is still open, what contradicts or says nothing, and what the model could not know.
Usage: <prompt.txt | "text"> [--for text|image|video]   |   diff <old.txt> <new.txt>

Finds certain things only: open marks, variables, vague words, "do not" without what to do instead, a result without a form, two different numbers for one thing.
Whether it works is shown by running it on three real inputs, one of them awkward.
"""
from __future__ import annotations

import difflib
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "_lib"))
import webkit as wk  # noqa: E402

VAGUE = re.compile(r"\b(good|nice|appropriate|proper(?:ly)?|relevant|high.quality|professional|as needed|etc\.?|and so on|some|various|better|best possible|güzel|iyi|uygun|kaliteli|profesyonel|gerekirse|vb\.?|vs\.?|çeşitli|bazı|gut|schön|passend|usw\.?|bon|approprié)\b", re.I)
SHOUT = re.compile(r"\b(IMPORTANT|CRITICAL|MUST|NEVER|ALWAYS|ÇOK ÖNEMLİ|ASLA|MUTLAKA|HER ZAMAN)\b")
EMPTYIMG = re.compile(r"\b(8k|4k|ultra.?detailed|masterpiece|best quality|trending on artstation|hyper.?realistic|award.?winning)\b", re.I)


def text_of(x: str) -> str:
    return Path(x).read_text(encoding="utf-8") if len(x) < 260 and "\n" not in x and Path(x).is_file() else x


def main(argv: list[str]) -> None:
    plain, o = wk.args(argv)
    if not plain:
        print(__doc__)
        raise SystemExit(2)
    if plain[0] == "diff" and len(plain) > 2:
        a, b = text_of(plain[1]), text_of(plain[2])
        print("\n".join(x for x in difflib.unified_diff(a.splitlines(), b.splitlines(), "old", "new", lineterm="", n=1)) or "the same")
        print(f"\n{len(a.split())} -> {len(b.split())} words")
        return
    t, say = text_of(plain[0]), []
    latin = len(re.findall(r"[\x00-\x7f]", t)) / max(1, len(t))
    print(f"{len(t.split())} words, about {round(len(t) / (4 if latin > .97 else 3 if latin > .7 else 1.3))} tokens")
    if m := list(dict.fromkeys(re.findall(r"\[\[.*?\]\]|\bTODO\b|\bXXX\b", t))):
        say.append("still open: " + ", ".join(m[:6]))
    if m := list(dict.fromkeys(re.findall(r"\{\{?\s*(\w+)\s*\}?\}", t))):
        print("filled at run time: " + ", ".join(m))
    if m := list(dict.fromkeys(x.lower() for x in VAGUE.findall(t))):
        say.append("words everybody reads differently: " + ", ".join(m[:8]) + " - put a measure or an example there")
    if o.get("for") in ("image", "video"):
        if m := list(dict.fromkeys(x[0] for x in EMPTYIMG.finditer(t))):
            say.append("adds nothing today: " + ", ".join(m) + " - say light, lens, material instead")
        if len(t.split()) > 160:
            say.append("long for a picture: the later half is mostly ignored")
        if re.search(r"\b(no|not|without|don't|olmasın|yok|ohne|kein\w*)\b", t, re.I):
            say.append("says what must not be there: many picture models draw it all the more; describe what is there")
        if o["for"] == "video" and len(re.findall(r"\b(pan|tilt|zoom|push|dolly|orbit|tracking|crane)\b", t, re.I)) > 1:
            say.append("several camera movements in one scene: one is safe")
    else:
        nots = [s.strip() for s in re.split(r"[.\n]", t) if re.match(r"\s*(?:[-*\d.)]+\s*)?(do not|don't|never|avoid)\b", s, re.I)]
        if len(nots) > 4:
            say.append(f"{len(nots)} rules say only what not to do: turn the main ones into what to do")
        if len(SHOUT.findall(t)) > 4:
            say.append(f"{len(SHOUT.findall(t))} words in capitals: when all is important nothing is; give the reason instead")
        if not re.search(r"\b(json|table|list|bullet|markdown|words?|sentences?|paragraphs?|format|return|output|only|tablo|liste|madde|kelime|cümle|biçim|yalnız|sadece|döndür)\b", t, re.I):
            say.append("no form or length of the result is named")
        if len(t) > 3000 and not re.search(r"<\w+>|^#+ ", t, re.M):
            say.append("long without parts: set input, rules and examples apart with headings or <tags>")
        nums = {}
        for n, u in re.findall(r"\b(\d+)\s+(words?|sentences?|items?|points?|bullets?|kelime|cümle|madde)\b", t, re.I):
            nums.setdefault(u.lower().rstrip("s"), set()).add(n)
        say += [f"different numbers of {u}: {', '.join(sorted(v))}" for u, v in nums.items() if len(v) > 1]
        same = [s for s in {x.strip().lower() for x in re.split(r"[.\n]", t) if len(x.split()) > 5} if t.lower().count(s) > 1]
        if same:
            say.append(f"said twice: \"{same[0][:70]}\"")
    print("- " + "\n- ".join(say) if say else "nothing certain to put right; try it on three real inputs")


if __name__ == "__main__":
    wk.utf8()
    main(sys.argv[1:])
