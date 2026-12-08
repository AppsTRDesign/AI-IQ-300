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
    for i, (old, new) in enumerate(pairs or [], 1):
        fo, fn = _flat(old), _flat(new)
        label = f"block {i}" if len(pairs) > 1 else "the edit"
        if fn and fn not in flat:
            findings.append(Finding("PATCH_NEW_MISSING", "error", fn[:120], "not in the file",
                                    f"{target}: the replacement text of {label} is not in the file"))
        if fo and fo not in fn and fo in flat:
            gone_down = flat_before is not None and flat.count(fo) < flat_before.count(fo)
            if not gone_down:
                findings.append(Finding("PATCH_OLD_STILL_THERE", "error", "the replaced text gone", fo[:120],
                                        f"{target}: the text {label} replaces is still in the file"))
        checked.append(label)
    for msg in (errs := parse_errors(path, text))[0]:
        findings.append(Finding("SYNTAX_ERROR", "error", "a file that parses", msg[:200], f"{target}: {msg}"))
    return Result.of("patch", findings, checked=checked + errs[1], target=target)
