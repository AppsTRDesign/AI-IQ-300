"""edit_file: after the edit the replacement text is in the file, the replaced text is gone (where it should be),
and the file still parses.

Whitespace is not a difference (the edit tool re-indents a block to the file's style). The replaced text may stay
when the replacement contains it, or when it was in the file more often than it was replaced (with the file's text
before the edit known, the count must go down)."""
from __future__ import annotations

import re
from pathlib import Path

from .core import Finding, Result
from .file_check import TEXT_LIMIT, parse_errors


def _flat(text: str) -> str:
    return re.sub(r"\s+", " ", text or "").strip()


def _lines_in(old: str, new: str, text: str) -> bool:
    """The lines the edit really changes stand in the file. The edit tool also takes a passage whose untouched lines were quoted a little wrong
    and writes only the changed ones: such an edit was called failed, and its model doubted a file that was right (2026-12-26)."""
    was, now = {_flat(x) for x in (old or "").splitlines()}, {_flat(x) for x in text.splitlines()}
    changed = [x for x in map(_flat, (new or "").splitlines()) if x and x not in was]
    return bool(changed) and all(x in now for x in changed)


def verify(path: Path, pairs: list, before: str | None = None) -> Result:
    """pairs: [(old, new)] as sent to edit_file; before: the file's text before the edit, when known."""
    path = Path(path)
    target = path.name
    if not path.is_file():
        return Result.of("patch", [Finding("FILE_MISSING", "error", "the edited file", "no file",
                                           f"{target} is not on disk after the edit")], target=target)
    try:
        if path.stat().st_size > TEXT_LIMIT:
            return Result.of("patch", [], not_checked=["content (file too large)"], target=target)
        text = path.read_bytes().decode("utf-8", errors="replace")
    except OSError as e:
        return Result.of("patch", [Finding("FILE_UNREADABLE", "error", "a readable file", str(e)[:120],
                                           f"{target} cannot be read back: {e}")], target=target)
    flat, flat_before = _flat(text), _flat(before) if before is not None else None
    findings, checked = [], []
    blocks = [(_flat(o), _flat(n)) for o, n in pairs or []]
    for i, (fo, fn) in enumerate(blocks, 1):
        label = f"block {i}" if len(pairs) > 1 else "the edit"
        # The blocks of one edit are applied in order: a later block may rewrite what an earlier one wrote, or write
        # back text an earlier one replaced. Judged alone, such a correct edit was a FAILED call and the model did
        # the same edit again (a measured fault of the checker, not of the edit).
        later_old = " ".join(o for o, _ in blocks[i:])
        any_new = " ".join(n for _, n in blocks)
        if fn and fn not in flat and not _lines_in(*pairs[i - 1], text) and not (later_old and (fn in later_old or later_old in fn)):
            findings.append(Finding("PATCH_NEW_MISSING", "error", fn[:120], "not in the file",
                                    f"{target}: the replacement text of {label} is not in the file"))
        if fo and fo not in fn and fo not in any_new and fo in flat:
            gone_down = flat_before is not None and flat.count(fo) < flat_before.count(fo)
            if not gone_down:
                findings.append(Finding("PATCH_OLD_STILL_THERE", "error", "the replaced text gone", fo[:120],
                                        f"{target}: the text {label} replaces is still in the file"))
        checked.append(label)
    for msg in (errs := parse_errors(path, text))[0]:
        findings.append(Finding("SYNTAX_ERROR", "error", "a file that parses", msg[:200], f"{target}: {msg}"))
    return Result.of("patch", findings, checked=checked + errs[1], target=target)
