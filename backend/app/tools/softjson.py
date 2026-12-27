"""JSON as models write it: one reader for every tool that takes a list or an object.

A long nested argument (a team's parts, browser steps, a workflow) often has one bracket too many or too few. Refused with
"wrong shape", the model wrote the same again and gave up its plan: a ten-page site for a team was started alone by the lead
because of one stray "]" (Nemotron 3.5 Super, 2026-12-24). What can only mean one thing is put right; what cannot is told with
its place."""
from __future__ import annotations

import json
import re

_CLOSER = {"[": "]", "{": "}"}


def _balance(s: str, whole: bool = False) -> str:
    """Outside of strings: brackets made to fit (a closer that nothing opened goes, one that is missing is added), a key
    that lost its quotes gets them (,new": or ,new:), a \\n written between two parts goes. whole: a text that ends in the
    middle stays an error, it was cut off."""
    out, stack, i, quoted = [], [], 0, False
    while i < len(s):
        ch = s[i]
        if quoted:
            if ch == "\\":
                out.append(s[i:i + 2])
                i += 2
                continue
            quoted = ch != '"'
        elif ch == '"':
            quoted = True
        elif ch == "\\":
            i += 2
            continue
        elif (key := re.match(r'([A-Za-z_]\w*)"?\s*:', s[i:])) and "".join(out).rstrip()[-1:] in "{,":
            out.append(f'"{key.group(1)}":')
            i += key.end()
            continue
        elif ch in "[{":
            stack.append(ch)
        elif ch in "]}":
            if not stack:
                i += 1
                continue
            if _CLOSER[stack[-1]] != ch:
                after = s[i + 1:].lstrip()
                # {"task": "..."], "need": 1}: still inside the object, its next key follows - the closer is one too many
                stray = stack[-1] == "{" and re.match(r',\s*"[^"\n]{1,60}"\s*:|\}', after)
                if stray or _CLOSER[stack[-1]] != ch and ch not in (_CLOSER[x] for x in stack):
                    i += 1
                    continue
                while stack and _CLOSER[stack[-1]] != ch:  # the inner one was left open
                    out.append(_CLOSER[stack.pop()])
            stack.pop()
        out.append(ch)
        i += 1
    if whole and (quoted or stack):
        return s
    return "".join(out) + ('"' if quoted else "") + "".join(_CLOSER[x] for x in reversed(stack))


def _inner_quotes(s: str) -> str:
    """Quotes that stand inside a text without their backslash ("write <h2 class="title"> below") get it. A quote ends the text
    only where the notation goes on behind it: a colon, a closing bracket, or a comma and then the next value or key."""
    out, quoted, i = [], False, 0
    while i < len(s):
        ch = s[i]
        if quoted and ch == "\\":
            out.append(s[i:i + 2])
            i += 2
            continue
        if ch == '"':
            if not quoted:
                quoted = True
            elif re.match(r'\s*(?:$|:|[\]}]\s*(?:$|[,\]}])|,\s*(?:["{\[]|-?\d|true\b|false\b|null\b))', s[i + 1:i + 80]):
                quoted = False
            else:
                ch = '\\"'
        out.append(ch)
        i += 1
    return "".join(out)


def beside(text: str) -> dict:
    """What the call's own object left behind the value: '[...], "agent": "claude"}' -> {"agent": "claude"}."""
    s = str(text or "").strip()
    try:
        rest = s[json.JSONDecoder(strict=False).raw_decode(s)[1]:].strip()
        got = json.loads("{" + rest.lstrip(",").strip().rstrip("}").strip() + "}", strict=False) if rest.startswith(",") else {}
        return got if isinstance(got, dict) else {}
    except ValueError:
        return {}


def read(text: str, whole: bool = False):
    """The value, or ValueError that names the place. whole: the arguments of a call that may write a file: nothing in its
    texts is guessed, only the notation around them is put right."""
    s = re.sub(r"^```[\w-]*\s*\n?|\n?```\s*$", "", str(text or "").strip()).strip()
    first: json.JSONDecodeError | None = None
    comma = lambda x: re.sub(r",\s*([\]}])", r"\1", x)  # noqa: E731
    for fix in (lambda x: x, comma, lambda x: comma(_balance(x, whole)), *(() if whole else (_inner_quotes, lambda x: comma(_balance(_inner_quotes(x)))))):
        try:
            return json.loads(fix(s), strict=False)  # raw line breaks inside a string are fine
        except json.JSONDecodeError as e:
            first = first or e
    if s[:1] in "[{":
        try:  # a whole value, and behind it the end of the object it stood in
            value, end = json.JSONDecoder(strict=False).raw_decode(s)
            if re.fullmatch(r'[\]}\s]*|,\s*"[^"\n]{1,60}"\s*:.*\}\s*', s[end:].strip(), re.S):
                return value
        except json.JSONDecodeError:
            pass
    assert first is not None
    raise json.JSONDecodeError(f"not valid JSON at character {first.pos} of {len(s)} ({first.msg}). It stands here: "
                               f"…{s[max(0, first.pos - 70):first.pos]}⟪HERE⟫{s[first.pos:first.pos + 40]}…", s, first.pos) from None
