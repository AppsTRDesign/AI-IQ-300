"""Text helpers.

slugify(text)            -> lower-case ASCII slug: Turkish letters mapped (ç->c, ğ->g, ı->i, İ->i, ö->o, ş->s, ü->u),
                            every run of other characters becomes one "-", no "-" at either end; "" for no letters/digits
wrap(text, width)        -> list of lines no longer than width, words never split unless a word is longer than width
                            (then it is cut into width-sized pieces); ValueError when width < 1
word_count(text)         -> dict word -> count, case-insensitive, words are runs of letters/digits/apostrophes
"""
import re

_TR = str.maketrans({"ç": "c", "ğ": "g", "ı": "i", "İ": "i", "ö": "o", "ş": "s", "ü": "u",
                     "Ç": "c", "Ğ": "g", "Ö": "o", "Ş": "s", "Ü": "u"})


def slugify(text):
    s = text.translate(_TR).lower()
    s = re.sub(r"[^a-z0-9]+", "-", s)
    return s.strip("-")


def wrap(text, width):
    if width < 1:
        raise ValueError("width must be >= 1")
    lines, cur = [], ""
    for word in text.split():
        while len(word) > width:
            if cur:
                lines.append(cur)
                cur = ""
            lines.append(word[:width])
            word = word[width:]
        if not word:
            continue
        if not cur:
            cur = word
        elif len(cur) + 1 + len(word) <= width:
            cur += " " + word
        else:
            lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


def word_count(text):
    out = {}
    for w in re.findall(r"[\w']+", text.lower()):
        out[w] = out.get(w, 0) + 1
    return out
