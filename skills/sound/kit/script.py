"""Checks a text before it is read aloud: length per part, cues the voice cannot act, numbers and links that are read badly, sentences without breath.
Usage: <script.txt | "text"> [--for tags|direction|style|moods|intensity|prosody] [--lang tr] [--rate 1] [--seconds 30]

--for is the kind of voice from the skill's voice list (default prosody, the plain one). --seconds: the length wanted; it says how many words too many or too few.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _au import arg, clock, plain  # noqa: E402

WPM = {"tr": 135, "en": 155, "de": 135, "fr": 160, "pt": 150, "es": 155, "ar": 125, "it": 150, "ru": 125}
PER_SIGN = {"ja": 7.0, "zh": 4.3, "ko": 5.5}
MOODS = {"happy", "excited", "calm", "sad", "angry", "surprised", "whisper", "whispers", "curious", "mysterious", "sarcastic", "fearful", "tender", "serious"}
MADE = MOODS | {"sighs", "exhales", "gasps", "inhales", "pause", "short pause", "long pause"}
CAN = {"tags": None, "direction": None, "style": MOODS | {"laughs", "crying", "shouting"}, "moods": MADE, "intensity": MADE, "prosody": MADE}
TAG = re.compile(r"\[([^\]\n]{1,60})\]")


def main(a: list[str]) -> int:
    p, kind, lang = plain(a), arg(a, "--for", "prosody"), arg(a, "--lang", "tr")[:2].lower()
    if len(p) != 1 or kind not in CAN:
        print(__doc__)
        return 2
    text = Path(p[0]).read_text(encoding="utf-8-sig") if len(p[0]) < 250 and Path(p[0]).is_file() else p[0]
    rate, notes, total, words = float(arg(a, "--rate", "1")), [], 0.0, 0
    for n, line in enumerate((x.strip() for x in text.splitlines()), 1):
        if not line:
            total += .5
            continue
        tags = [t.strip().lower() for t in TAG.findall(line)]
        say = TAG.sub(" ", line)
        w = len(re.findall(r"\w+", say))
        digits = sum(len(x) for x in re.findall(r"\d+", say))
        s = (len(re.findall(r"\w", say)) / PER_SIGN[lang] if lang in PER_SIGN else (w + digits * .6) / WPM.get(lang, 145) * 60) / rate
        s += .28 * len(re.findall(r"[,;:]", say)) + .5 * len(re.findall(r"[.!?…。！？]+", say)) + sum({"pause": .6, "short pause": .35, "long pause": 1.2}.get(t, 0) for t in tags)
        print(f"{clock(total)} +{s:4.1f} s  {line[:90]}")
        total, words = total + s, words + w
        if CAN[kind] is not None and (bad := [t for t in tags if t not in CAN[kind]]):
            notes.append(f"line {n}: this kind of voice cannot act [{'] ['.join(bad)}]: left out when read; it acts {', '.join(sorted(CAN[kind]))}")
        if kind not in ("tags", "direction") and re.search(r"[^.!?…\s\]]\s*\[(?!pause|short pause|long pause)", say and line) and not line.startswith("["):
            notes.append(f"line {n}: a cue in the middle of a sentence counts only at its beginning; make it two sentences")
        for what, rx in (("a link", r"https?://\S+|www\.\S+"), ("a signed or long number", r"\d{5,}|\d+[.,]\d{3}"), ("a date or time in figures", r"\d{1,2}[./]\d{1,2}[./]\d{2,4}"),
                         ("an emoji or sign that is not read", r"[\U0001F300-\U0001FAFF☀-➿#*_~|<>{}=]"), ("capitals read letter by letter", r"\b[A-ZÇĞİÖŞÜ]{6,}\b")):
            if m := re.search(rx, say):
                notes.append(f"line {n}: {what} ({m[0][:40]}): write it as it is said")
        for q in re.split(r"[.!?…。！？]+", say):
            if len(re.findall(r"\w+", q)) > 26 and "," not in q:
                notes.append(f"line {n}: {len(re.findall(chr(92) + 'w+', q))} words without a breath: \"{q.strip()[:50]}...\"")
    print(f"about {clock(total)}, {words} words")
    if want := float(arg(a, "--seconds", "0")):
        d = round((total - want) * WPM.get(lang, 145) / 60 * rate)
        print("fits" if abs(total - want) < max(1, want * .06) else f"{abs(d)} words too {'many' if d > 0 else 'few'} for {want:g} s")
    print("\n".join(notes) or "nothing to change")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
