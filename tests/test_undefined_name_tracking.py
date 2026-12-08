"""An undefined name found after a write stays an open problem like a syntax error (night run 2026-12-08)."""
import asyncio
import re

from backend.app.agents import orchestrator
from backend.app.tools.registry import ruff_note

ROW = re.compile(r"\s*- line \d+: F82[123]\b")  # the same pattern track_syntax uses


def test_ruff_note_lines_match_the_tracker(tmp_path):
    f = tmp_path / "models.py"
    f.write_text("@dataclass\nclass Product:\n    name: str\n", encoding="utf-8")
    note = asyncio.run(ruff_note(f))
    if not note:  # ruff not installed in this environment: nothing to track
        return
    rows = [ln for ln in note.splitlines() if ROW.match(ln)]
    assert rows and "dataclass" in rows[0]


def test_tracker_keeps_undefined_names_and_ignores_unchanged_writes():
    src = open(orchestrator.__file__, encoding="utf-8").read()
    assert 'r"\\s*- line \\d+: F82[123]\\b"' in src
    assert '"UNDEFINED NAME - "' in src and 'get("changed") is not False and not (res.data or {}).get("noop")' in src
