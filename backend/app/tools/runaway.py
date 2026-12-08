"""Structural signs of a generation that ran away inside a file (every provider, every file type).

Not a fixed line length: SQL inserts, regexes, SVG paths, minified bundles, base64 images and data lines are long and
valid. What a runaway leaves is different: one "identifier" thousands of characters long built from the same few
pieces (benchmark: an 8,483-character name in invoice.py), or one character repeated for a whole screen. Both
compress to almost nothing; real long tokens (hashes, base64, keys) do not.
"""
from __future__ import annotations

import re
import zlib

_LONG_WORD = re.compile(r"[A-Za-z_][A-Za-z0-9_]{255,}")
_CHAR_RUN = re.compile(r"([^\s])\1{999,}")
REPEAT_RATIO = 0.3  # compressed / raw: repeats of a short piece land far below, random-looking data at ~0.6-0.8


def _ratio(s: str) -> float:
    raw = s.encode("utf-8", errors="replace")
    return len(zlib.compress(raw, 6)) / max(1, len(raw))


def degenerate(text: str) -> str:
    """'' for normal text, else what is wrong (shown to the model so it rewrites that part)."""
    if not text or len(text) < 256:
        return ""
    for m in _LONG_WORD.finditer(text):
        word = m.group(0)
        if _ratio(word) < REPEAT_RATIO:
            line = text.count("\n", 0, m.start()) + 1
            return (f"line {line} holds one name {len(word):,} characters long made of the same pieces repeated "
                    f"({word[:60]}…) - a generation loop, not code")
    if m := _CHAR_RUN.search(text):
        line = text.count("\n", 0, m.start()) + 1
        return f"line {line} repeats {m.group(1)!r} {len(m.group(0)):,} times - a generation loop"
    return ""


def cut_before(text: str) -> str:
    """The text up to the line where a runaway starts (the whole text when there is none): a salvaged part never
    keeps the endless name or the repeated characters."""
    for rx, ok in ((_LONG_WORD, lambda w: _ratio(w) < REPEAT_RATIO), (_CHAR_RUN, lambda w: True)):
        for m in rx.finditer(text):
            if ok(m.group(0)):
                return text[:text.rfind("\n", 0, m.start()) + 1]
    return text
