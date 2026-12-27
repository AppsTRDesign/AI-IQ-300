"""Partial file edits (edit_file) and project-wide code search (search_code).

Edits replace an exact snippet instead of rewriting the whole file: on slow local models a change takes seconds,
not minutes, and the context does not fill up with full file copies. Matching is forgiving about what models get
wrong most (CRLF, trailing spaces, indentation) but never guesses between several places."""
from __future__ import annotations

import difflib
import fnmatch
import os
import re
from pathlib import Path

from ..workspace import IGNORED

# Aider-style blocks, which most models already know:  <<<<<<< SEARCH / ======= / >>>>>>> REPLACE. Variants weak
# models write are accepted too: ORIGINAL / OLD / FIND / BEFORE ... UPDATED / NEW / AFTER, 3-9 marker characters,
# a block inside a ``` fence.
# Every marker must stand on a line of its own: unanchored, the '===' of a JavaScript comparison (if (a === b)) was
# taken for the divider, the old text ended mid-line and the "new" text carried the real divider into the file
# (seen live: '=======' lines written into app.js, then a syntax error the model could not find).
BLOCK = re.compile(r"(?m)^[ \t]*<{3,9} ?(?:SEARCH|ORIGINAL|OLD|FIND|BEFORE)\b[^\n]*\n(.*?)\n?^[ \t]*={3,9}[ \t]*"
                   r"(?:(?:REPLACE|UPDATED|NEW|AFTER|DIVIDER)\b[^\n]*)?\n(.*?)\n?^[ \t]*>{3,9} ?"
                   r"(?:REPLACE|UPDATED|NEW|AFTER)", re.S | re.I)
MARKER_LINE = re.compile(r"(?m)^[ \t]*(?:<{7} ?(?:SEARCH|ORIGINAL|HEAD)\b|>{7} ?(?:REPLACE|UPDATED)\b|={7}[ \t]*$)")


class EditError(Exception):
    pass


def collapse_repeats(text: str) -> tuple[str, int]:
    """A generation loop inside a file (the same <script> block written thousands of times): every run of one block
    of 1-25 lines repeated back to back is kept once. Returns (text, blocks removed). Short or blank lines that may
    legitimately repeat (</div>, }, empty lines) do not count: a block must hold at least 40 characters, and a single
    line repeats at least 10 times, a larger block 6 times, and the copies hold 1,200+ characters."""
    lines = text.split("\n")
    out: list[str] = []
    removed = 0
    i, n = 0, len(lines)
    # Running sums of the line lengths (stripped and as written): the size of any block in O(1). Joining every
    # candidate block of every line again made one check of a 30K-character file ~190 ms, and it runs every 3,000
    # characters while a file streams in, so the app read the stream slower than the model wrote it (benchmark
    # 2026-12-09: AI IQ's speed fell with the length of the output, Cline's did not).
    bare, full = [0], [0]
    for x in lines:
        bare.append(bare[-1] + len(x.strip()))
        full.append(full[-1] + len(x))
    while i < n:
        best = None
        for k in range(1, 26):
            if i + 2 * k > n:
                break
            if lines[i + k] != lines[i] or bare[i + k] - bare[i] < 40:
                continue  # the next copy must start the same way (most lines: no repeat at all)
            block = lines[i:i + k]
            reps = 1
            while i + (reps + 1) * k <= n and lines[i + reps * k:i + (reps + 1) * k] == block:
                reps += 1
            # Only real loops: many back-to-back copies holding a lot of text (a generated table or seed list with a
            # few equal rows stays as written).
            size = (full[i + k] - full[i] + k - 1) * reps
            if reps >= (10 if k == 1 else 6) and size >= 1200 and (best is None or reps * k > best[0] * best[1]):
                best = (reps, k)
        if best:
            reps, k = best
            out.extend(lines[i:i + k])
            removed += reps - 1
            i += reps * k
        else:
            out.append(lines[i])
            i += 1
    return "\n".join(out), removed


def norm_key(k: str) -> str:
    """oldText / old_text / OldString / old-str -> oldtext / oldstring ...: models spell the same argument many ways."""
    return re.sub(r"[^a-z]", "", str(k).lower())


def pick(d: dict, keys) -> str | None:
    """The first string value of d under any spelling of keys."""
    want = [norm_key(k) for k in keys]
    by = {norm_key(k): v for k, v in d.items()}
    for w in want:
        if isinstance(by.get(w), str):
            return by[w]
    return None


def parse_blocks(body) -> list[tuple[str, str]]:
    """Edits from the body: SEARCH/REPLACE blocks (and their variants), a JSON list of {old, new} (any key spelling,
    also nested under edits / changes / replacements), or a unified diff."""
    if isinstance(body, (list, dict)):
        import json
        body = json.dumps(body, ensure_ascii=False)
    body = body or ""
    pairs = line_blocks(body)
    if pairs:
        return pairs
    pairs = [(m.group(1), m.group(2)) for m in BLOCK.finditer(body)]
    if pairs:
        return pairs
    s = body.strip()
    if s[:1] in "[{":
        import json
        try:
            data = json.loads(s)
        except ValueError:
            data = None
        items = data if isinstance(data, list) else [data]
        if isinstance(data, dict):
            nested = next((v for k, v in data.items() if norm_key(k) in LIST_KEYS and isinstance(v, list)), None)
            items = nested if nested is not None else [data]
        for it in items or []:
            if isinstance(it, dict):
                old = pick(it, [k for k in OLD_KEYS])
                new = pick(it, NEW_KEYS) or ""
                if old:
                    pairs.append((old, new))
        if pairs:
            return pairs
    if re.search(r"^@@ ", body, re.M):
        return unified_pairs(body)
    return alt_divider_blocks(body)


# A divider other models write between the old and the new text (only used when there is no ======= line at all and
# the block has both its SEARCH and its REPLACE marker, so ordinary code lines are never taken for one).
_ALT_DIV = re.compile(r"^[ \t]*(?:-{3,}|\+{3,}|={3,}.*|#{2,}\s*(?:REPLACE|NEW|UPDATED)\b.*|(?:REPLACE|NEW|WITH)\s*:?)"
                      r"[ \t]*$", re.I)


def alt_divider_blocks(body: str) -> list[tuple[str, str]]:
    rows = body.replace("\r\n", "\n").split("\n")
    if not any(_OPEN.match(r) for r in rows) or not any(_CLOSE.match(r) for r in rows) \
            or any(_DIV.match(r) for r in rows):
        return []
    out, state, old, new = [], None, [], []
    for line in rows:
        if _OPEN.match(line):
            state, old, new = "old", [], []
        elif state == "old" and _ALT_DIV.match(line):
            state = "new"
        elif state in ("old", "new") and _CLOSE.match(line):
            if state == "new":
                out.append(("\n".join(old), "\n".join(new)))
            state = None
        elif state == "old":
            old.append(line)
        elif state == "new":
            new.append(line)
    return [(o, n) for o, n in out if o.strip()]


MARKERS = re.compile(r"^[ \t]*(?:<{3,9} ?(?:SEARCH|ORIGINAL|OLD|FIND|BEFORE)|@@ )", re.I | re.M)
BLOCK_KEYS = ("content", "code", "diff", "patch", "text", "body", "change", "edit", "search_replace", "blocks_text")


def blocks_body(args: dict, body: str, skip_args: bool = False) -> str:
    """The edit text wherever a model put it (every provider, native or text calls): the body; else an argument that
    holds SEARCH markers or a diff (content, code, diff, patch...); unwrapped from an argument tag; and a block sent
    as one line with literal \\n (JSON escaped twice) decoded once."""
    from .registry import unwrap_content_tag
    text = body or ""
    if not text.strip() and not skip_args:
        want = {norm_key(k) for k in BLOCK_KEYS}
        text = next((v for k, v in args.items() if norm_key(k) in want and isinstance(v, str) and MARKERS.search(
            unwrap_content_tag(v).replace("\\n", "\n"))), "")
    text = unwrap_content_tag(text)
    if "\n" not in text.strip() and "\\n" in text and re.search(r"<{3,9} ?(?:SEARCH|ORIGINAL|OLD|FIND|BEFORE)|@@ ",
                                                                text, re.I):
        text = text.replace("\\r\\n", "\n").replace("\\n", "\n").replace("\\t", "\t").replace('\\"', '"')
    return text


_OPEN = re.compile(r"^[ \t]*<{3,9} ?(?:SEARCH|ORIGINAL|OLD|FIND|BEFORE)\b", re.I)
_DIV = re.compile(r"^[ \t]*={3,9}[ \t]*(?:(?:REPLACE|UPDATED|NEW|AFTER|DIVIDER)\b.*)?$", re.I)
# (">>>>>>> SEARCH" and a bare ">>>>>>>" close a block too: DeepSeek V4.1 wrote the first, and the edit was refused)
_CLOSE = re.compile(r"^[ \t]*(?:>{3,9} ?(?:REPLACE|UPDATED|NEW|AFTER)\b|>{5,9} ?(?:SEARCH|END|EDIT)?[ \t]*$)", re.I)
_FENCE = re.compile(r"^[ \t]*```[\w.+-]*[ \t]*$")


def tidy_blocks(body: str, text: str) -> str:
    """The blocks with each marker on a line of its own. "x: 9;>>>>>>> REPLACE" and a block closed with "<<<<<<< REPLACE" were
    taken for new text and the marker stood in the file (2026-12-26)."""
    rows, out, new = body.replace("\r\n", "\n").split("\n"), [], False
    if not any(_OPEN.match(r) for r in rows):
        return body
    for r in rows:
        if m := re.match(r"^([ \t]*<{5,9} ?(?:SEARCH|ORIGINAL|OLD|FIND|BEFORE))\b[ \t]?(.*\S.*)$", r, re.I):
            new = False
            out += [m[1], m[2]] if m[2].strip() in text else [r]
        elif new and re.match(r"^[ \t]*<{5,9} ?(?:REPLACE|UPDATED|NEW|AFTER|END)\b", r, re.I):
            out.append(">>>>>>> REPLACE")
            new = False
        elif new and not _CLOSE.match(r) and (m := re.match(r"^(.*?[^\s>])[ \t]*>{5,9} ?(?:REPLACE|UPDATED|NEW|AFTER)[ \t]*$", r, re.I)):
            out += [m[1], ">>>>>>> REPLACE"]
            new = False
        else:
            new = True if _DIV.match(r) else False if _OPEN.match(r) or _CLOSE.match(r) else new
            out.append(r)
    return "\n".join(out)


def block_chunks(body: str) -> list[str]:
    """Each block from its opening marker to the next one."""
    rows = body.replace("\r\n", "\n").split("\n")
    at = [i for i, r in enumerate(rows) if _OPEN.match(r)]
    return ["\n".join(rows[i:j]) for i, j in zip(at, [*at[1:], len(rows)])]


def line_blocks(body: str) -> list[tuple[str, str]]:
    """SEARCH/REPLACE blocks read line by line. A block whose '>>>>>>> REPLACE' was left out ended at the NEXT block's
    closing marker with the regex: the next block's '<<<<<<< SEARCH ... =======' became replacement text and the edit
    was refused as "would write markers" (live, several blocks in one call). Here a new SEARCH marker closes the block
    before it, and the last block may end without its marker."""
    out: list[tuple[str, str]] = []
    state, old, new = None, [], []
    for line in body.replace("\r\n", "\n").split("\n"):
        if _OPEN.match(line):
            if state == "new":
                out.append(("\n".join(old), "\n".join(_trim_fence(new))))
            state, old, new = "old", [], []
        elif state == "old" and _DIV.match(line):
            state = "new"
        elif state == "new" and _CLOSE.match(line):
            out.append(("\n".join(old), "\n".join(new)))
            state, old, new = None, [], []
        elif state == "old":
            old.append(line)
        elif state == "new":
            new.append(line)
    if state == "new":
        out.append(("\n".join(old), "\n".join(_trim_fence(new))))
    return [(o, n) for o, n in out if o.strip()]


def _trim_fence(lines: list[str]) -> list[str]:
    """A ``` closing the fence the blocks were written in, caught at the end of a block left without its marker."""
    while lines and (not lines[-1].strip() or _FENCE.match(lines[-1])):
        lines = lines[:-1]
    return lines


OLD_KEYS = ("old", "old_string", "old_text", "old_str", "search", "find", "original", "before", "from", "target",
            "old_code", "existing")
NEW_KEYS = ("new", "new_string", "new_text", "new_str", "replace", "replacement", "updated", "after", "to", "content",
            "new_code")
LIST_KEYS = {"edits", "changes", "replacements", "patches", "diffs", "modifications", "blocks"}


def unified_pairs(patch: str) -> list[tuple[str, str]]:
    """Each @@ hunk of a unified diff as (old lines, new lines): context and '-' lines, context and '+' lines."""
    out, old, new, inside = [], [], [], False
    for line in patch.replace("\r\n", "\n").split("\n"):
        if line.startswith("@@"):
            if inside and (old or new):
                out.append(("\n".join(old), "\n".join(new)))
            old, new, inside = [], [], True
            continue
        if not inside or line.startswith(("--- ", "+++ ", "\\ No newline")):
            continue
        if line.startswith("-"):
            old.append(line[1:])
        elif line.startswith("+"):
            new.append(line[1:])
        else:
            ctx = line[1:] if line.startswith(" ") else line
            old.append(ctx)
            new.append(ctx)
    if inside and (old or new):
        out.append(("\n".join(old), "\n".join(new)))
    return [(o, n) for o, n in out if o.strip()]


def _line_spans(text: str) -> list[tuple[int, int]]:
    """(start, end) offsets of every line, end without the newline."""
    spans, pos = [], 0
    for line in text.split("\n"):
        spans.append((pos, pos + len(line)))
        pos += len(line) + 1
    return spans


def _find_lines(text: str, old: str, norm) -> list[tuple[int, int]]:
    """Places where the old snippet matches whole lines after normalising each line with norm()."""
    want = [norm(x) for x in old.strip("\n").split("\n")]
    lines = text.split("\n")
    spans = _line_spans(text)
    n = len(want)
    hits = []
    for i in range(len(lines) - n + 1):
        if all(norm(lines[i + k]) == want[k] for k in range(n)):
            hits.append((spans[i][0], spans[i + n - 1][1]))
    return hits


def _indent(line: str) -> int:
    return len(line) - len(line.lstrip(" \t"))


def _style(lines: list[str]) -> tuple[int, int, str]:
    """(base indent of the first line, indent step per level, indent char) of a block of lines."""
    body = [l for l in lines if l.strip()]
    if not body:
        return 0, 0, " "
    base = _indent(body[0])
    steps = [_indent(l) - base for l in body if _indent(l) > base]
    char = "\t" if any(l.startswith("\t") for l in body) else " "
    return base, min(steps) if steps else 0, char


def _reindent(new: str, old: str, found: str) -> str:
    """The snippet matched with a different indentation (2 vs 4 spaces, nested deeper, tabs): re-indent the
    replacement in the file's style, level by level."""
    base_o, step_o, _ = _style(old.split("\n"))
    base_f, step_f, char = _style(found.split("\n"))
    step_f = step_f or step_o or (1 if char == "\t" else 4)
    out = []
    for line in new.split("\n"):
        if not line.strip():
            out.append(line)
            continue
        rel = _indent(line) - base_o
        if rel < 0:
            out.append(line)
            continue
        levels, rest = divmod(rel, step_o) if step_o else (0, rel)
        width = base_f + levels * step_f + rest
        out.append(char * width + line.lstrip(" \t"))
    return "\n".join(out)


def _written_out(text: str) -> str:
    return text.replace("\\r\\n", "\n").replace("\\n", "\n").replace("\\t", "\t").replace('\\"', '"')


def apply_edit(text: str, old: str, new: str, replace_all: bool = False) -> tuple[str, int]:
    """Returns (new text, replacements). Raises EditError with a hint the model can act on."""
    if not old.strip():
        raise EditError("The text to replace is empty. Give a unique snippet copied from the file "
                        "(use write_file to create a new file).")
    count = text.count(old)
    if count:
        if count > 1 and not replace_all:
            raise EditError(f"The snippet occurs {count} times. Add surrounding lines so it is unique, "
                            "or set replace_all to change every occurrence." + _places(text, old))
        return text.replace(old, new) if replace_all else text.replace(old, new, 1), count if replace_all else 1
    # The snippet with its line ends written out as \\n (JSON escaped once too often): a correct edit was refused three
    # times (glm4.7-flash, 2026-12-22). Taken only when the file really holds the lines it stands for.
    if "\\n" in old and "\n" not in old.strip("\n"):
        lines = _written_out(old)
        if any(_find_lines(text, lines, norm) for norm in (str.rstrip, str.strip)):
            return apply_edit(text, lines, _written_out(new) if "\n" not in new.strip("\n") else new, replace_all)
    # Forgiving passes: trailing spaces, then indentation (whole lines only).
    for norm in (str.rstrip, str.strip):
        hits = _find_lines(text, old, norm)
        if hits:
            if len(hits) > 1 and not replace_all:
                raise EditError(f"The snippet matches {len(hits)} places (ignoring whitespace). Add surrounding "
                                "lines so it is unique, or set replace_all.")
            for start, end in reversed(hits if replace_all else hits[:1]):
                found = text[start:end]
                repl = _reindent(new.strip("\n"), old.strip("\n"), found) if norm is str.strip else new.strip("\n")
                text = text[:start] + repl + text[end:]
            return text, len(hits) if replace_all else 1
    # Any whitespace differences, also inside a line or in a fragment ("a  =  b" vs "a = b", tabs vs spaces).
    words = old.split()
    if words:
        rx = re.compile(r"\s+".join(re.escape(w) for w in words))
        found = list(rx.finditer(text))
        if len(found) == 1 or (found and replace_all):
            for m in reversed(found if replace_all else found[:1]):
                text = text[:m.start()] + new.strip("\n") + text[m.end():]
            return text, len(found) if replace_all else 1
    # A model that retyped the snippet from memory (a quote changed, a word missing): one region that is almost the
    # same and clearly better than any other is the place. It looped on "not found" before.
    if (part := _changed_part(text, old, new)) is not None:  # first: it touches the changed lines alone
        return part, 1
    if (spot := _near_unique(text, old)) is not None:
        start, end = spot
        repl = _reindent(new.strip("\n"), old.strip("\n"), text[start:end])
        return text[:start] + repl + text[end:], 1
    raise EditError("The snippet was not found in the file." + _closest(text, old))


def _places(text: str, old: str, limit: int = 4) -> str:
    """Where a snippet that is not unique stands: each line number with the line above it, the one that tells them apart."""
    rows, out, at = text.split("\n"), [], text.find(old)
    while at >= 0 and len(out) < limit:
        n = text.count("\n", 0, at)
        above = next((f"{i + 1}: {rows[i].strip()[:120]}" for i in range(n - 1, -1, -1) if rows[i].strip(" \t{}")), "start of the file")
        out.append(f"at line {n + 1}, below \"{above}\"")
        at = text.find(old, at + len(old))
    return " It stands " + "; ".join(out) + ". Begin the snippet with the line above the one you mean."


def _changed_part(text: str, old: str, new: str) -> str | None:
    """The lines a model left unchanged around its edit are only there to show the place. When one of them is wrong (a
    closing </section> that really comes three lines later) the changed lines alone still name one place in the file: they are
    replaced there. And a one-line snippet remembered wrongly while the new text repeats the real line: that line is the place.
    Both only when the file holds the text exactly once (10 of 266 edits failed, most of them this way, 2026-12-25)."""
    was, will = old.strip("\n").split("\n"), new.strip("\n").split("\n")
    top = next((i for i, (a, b) in enumerate(zip(was, will)) if a.strip() != b.strip()), min(len(was), len(will)))
    end = next((i for i, (a, b) in enumerate(zip(reversed(was), reversed(will))) if a.strip() != b.strip()), min(len(was), len(will)))
    cuts = sorted(((i, k) for i in range(top + 1) for k in range(end + 1) if 0 < i + k < len(was) and i + k <= len(will)),
                  key=lambda c: (c[0] + c[1], c[0]))
    for i, k in cuts:
        core = "\n".join(was[i:len(was) - k])
        if len(core.strip()) < 12:
            continue
        hits = _find_lines(text, core, str.strip)
        if len(hits) > 1:
            continue
        if hits:
            a, b = hits[0]
            return text[:a] + _reindent("\n".join(will[i:len(will) - k]), core, text[a:b]) + text[b:]
    if len(was) == 1 and len(was[0].strip()) >= 12:
        same = [x for x in will if len(x.strip()) >= 12 and difflib.SequenceMatcher(None, x.strip(), was[0].strip()).ratio() >= 0.7
                and len(_find_lines(text, x, str.strip)) == 1]
        if len(same) == 1:
            a, b = _find_lines(text, same[0], str.strip)[0]
            return text[:a] + _reindent("\n".join(will), same[0], text[a:b]) + text[b:]
    return None


def one_divider(old: str, new: str) -> str:
    """A second ======= line inside the new text of a code file is a slip, not text: it is left out (and what stood before it, when
    that is the old text written again)."""
    rows = new.split("\n")
    at = [i for i, r in enumerate(rows) if re.fullmatch(r"[ \t]*={7}[ \t]*", r)]
    if len(at) != 1:
        return new
    before, after = rows[:at[0]], rows[at[0] + 1:]
    return "\n".join(after if "\n".join(before).strip() == old.strip() else before + after)


def _near_unique(text: str, old: str, need: float = 0.9) -> tuple[int, int] | None:
    """(start, end) of the only line window at least `need` similar to old (and 0.05 better than the next one)."""
    lines = text.split("\n")
    want = old.strip("\n").split("\n")
    n = len(want)
    if n < 2 and len(old.strip()) < 25:  # too short to place by similarity
        return None
    target = "\n".join(x.strip() for x in want)
    spans = _line_spans(text)
    scored = []
    for size in {n, max(1, n - 1), n + 1}:
        for i in range(0, max(0, len(lines) - size) + 1):
            window = "\n".join(x.strip() for x in lines[i:i + size])
            sm = difflib.SequenceMatcher(None, target, window)
            if sm.quick_ratio() < need:
                continue
            scored.append((sm.ratio(), i, size))
    if not scored:
        return None
    scored.sort(reverse=True)
    best, i, size = scored[0]
    # windows overlapping the best one are the same place, not a rival
    rivals = [r for r, j, s in scored[1:] if j + s <= i or j >= i + size]
    if best < need or (rivals and rivals[0] > best - 0.05):
        return None
    window = lines[i:i + size]
    # The window must hold the same definitions as the old text and start / end where it does. A long SEARCH retyped
    # from memory (a few lines missing) matched a window that stopped short of the real end: the rest of the old
    # code stayed below the new one and app.js had addTask / toggleDone twice (live).
    if _defs("\n".join(window)) != _defs(old) or not _same_line(window[0], want[0]) or not _same_line(window[-1], want[-1]):
        return None
    # A line of the file the old text does not know would be deleted without a word (<p>Alt</p> between the heading and
    # </section>, 2026-12-25): then this is not a retyped snippet, and nothing is replaced.
    if any(x.strip() and not any(_same_line(x, w) for w in want if w.strip()) for x in window):
        return None
    return spans[i][0], spans[i + size - 1][1]


_DEF = re.compile(r"\b(?:function\s*\*?\s*([A-Za-z_$][\w$]*)|def\s+(\w+)|class\s+(\w+)|(?:const|let|var)\s+([A-Za-z_$][\w$]*)\s*=\s*"
                  r"(?:async\s*)?(?:function\b|\([^)]*\)\s*=>|[A-Za-z_$][\w$]*\s*=>))")


def _defs(text: str) -> dict[str, int]:
    """How many times each function / class / arrow-function name is defined in a piece of code."""
    out: dict[str, int] = {}
    for m in _DEF.finditer(text or ""):
        name = next(g for g in m.groups() if g)
        out[name] = out.get(name, 0) + 1
    return out


def _same_line(a: str, b: str) -> bool:
    a, b = a.strip(), b.strip()
    return a == b or difflib.SequenceMatcher(None, a, b).ratio() >= 0.8


def _closest(text: str, old: str) -> str:
    """Point the model at the most similar lines so the retry copies the real text."""
    lines = text.split("\n")
    want = old.strip("\n").split("\n")
    n = max(1, len(want))
    target = "\n".join(x.strip() for x in want)
    best, best_i = 0.0, -1
    for i in range(0, max(1, len(lines) - n + 1)):
        r = difflib.SequenceMatcher(None, target, "\n".join(x.strip() for x in lines[i:i + n])).quick_ratio()
        if r > best:
            best, best_i = r, i
    if best_i < 0 or best < 0.5:
        return " Read the file again (read_file) and copy the exact text."
    snippet = "\n".join(lines[best_i:best_i + n])
    return (f" Most similar text (lines {best_i + 1}-{best_i + n}), copy it exactly if this is the place:\n"
            f"{snippet[:1500]}")


def diff(before: str, after: str, path: str, limit: int = 6000) -> str:
    out = "".join(difflib.unified_diff(before.splitlines(True), after.splitlines(True),
                                       f"a/{path}", f"b/{path}", n=2))
    return out if len(out) <= limit else out[:limit] + "\n... (diff truncated)"


# --- search_code -----------------------------------------------------------------------------------------

SKIP_EXT = {".png", ".jpg", ".jpeg", ".gif", ".webp", ".ico", ".bmp", ".pdf", ".zip", ".gz", ".7z", ".rar", ".exe",
            ".dll", ".so", ".dylib", ".woff", ".woff2", ".ttf", ".otf", ".mp3", ".mp4", ".wav", ".mov", ".db",
            ".sqlite", ".pyc", ".class", ".jar", ".lock", ".min.js", ".map", ".docx", ".xlsx", ".pptx"}
MAX_FILE = 1_000_000


# hidden folders people write themselves: "actions/checkout" was "in no file" while it stood in .github/workflows (2026-12-26)
SEEN_HIDDEN = {".github", ".gitlab", ".circleci", ".husky", ".vscode", ".devcontainer", ".storybook", ".config"}


def _walk(base: Path):
    """Files under base; dependency, build and hidden folders are pruned before descending (fast on big repos)."""
    if base.is_file():
        yield base
        return
    for d, dirs, files in os.walk(base):
        dirs[:] = sorted(x for x in dirs if x not in IGNORED and (not x.startswith(".") or x in SEEN_HIDDEN))
        for f in sorted(files):
            yield Path(d) / f


def search(root: Path, base: Path, query: str, regex: bool = False, glob: str = "", case: bool = False,
           limit: int = 120, skipped: list | None = None) -> tuple[list[str], int, int]:
    """Lines matching query under base. Returns (lines 'path:line: text', files scanned, total matches)."""
    flags = 0 if case else re.I
    try:
        pat = re.compile(query if regex else re.escape(query), flags)
    except re.error as e:
        raise EditError(f"Invalid regular expression: {e}") from e
    globs = [g.strip() for g in glob.split(",") if g.strip()]
    out: list[str] = []
    scanned = total = 0
    for p in _walk(base):
        if total > 2000 or scanned > 20000:
            if skipped is not None:
                skipped.append("the search stopped here, more files follow: narrow it with path or glob")
            break
        name = p.name.lower()
        if any(name.endswith(x) for x in SKIP_EXT):
            continue
        if globs and not any(fnmatch.fnmatch(p.name, g) or fnmatch.fnmatch(p.relative_to(base).as_posix(), g)
                             for g in globs):
            continue
        try:
            if p.stat().st_size > MAX_FILE:
                if skipped is not None:
                    skipped.append(f"{p.relative_to(base).as_posix() if p != base else p.name} is over 1 MB and was not searched")
                continue
            data = p.read_bytes()
        except OSError:
            continue
        if b"\0" in data[:2048]:  # binary
            continue
        scanned += 1
        text = data.decode("utf-8", errors="replace")
        try:
            rel = p.relative_to(root).as_posix()
        except ValueError:
            rel = str(p)
        for i, line in enumerate(text.split("\n"), 1):
            if pat.search(line):
                total += 1
                if len(out) < limit:
                    out.append(f"{rel}:{i}: {line.strip()[:200]}")
    return out, scanned, total
