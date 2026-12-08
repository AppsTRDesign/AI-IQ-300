"""Stabilization round 2026-12-06, section 8 (code quality, every provider): after a Python file is written or
edited, the run-time bugs a linter sees (undefined names, a name used before it is set) come back as a note with the
line - never a refusal, and harmless lint (unused imports) is left out so a model does not spend turns on it."""
import asyncio

from app.tools import registry
from app.tools.file_tools import edit_file, write_file
from app.tools.registry import ToolContext


def _ctx(tmp_path):
    return ToolContext("t", tmp_path, "full", asyncio.Event())


def test_an_undefined_name_is_reported_after_a_write_and_the_file_is_saved(tmp_path):
    res = asyncio.run(write_file(_ctx(tmp_path), {"path": "app.py"},
                                 "import os\n\n\ndef total(items):\n    return sum(itms)\n"))
    assert res.ok and (tmp_path / "app.py").is_file()
    assert "Code check (ruff)" in res.output and "line 5: F821" in res.output and "itms" in res.output
    assert "F401" not in res.output  # the unused import is not nagged about


def test_a_clean_python_file_gets_no_note(tmp_path):
    res = asyncio.run(write_file(_ctx(tmp_path), {"path": "ok.py"}, "def total(items):\n    return sum(items)\n"))
    assert res.ok and "Code check" not in res.output


def test_an_edit_that_brings_in_an_undefined_name_is_reported(tmp_path):
    (tmp_path / "m.py").write_text("def f(x):\n    return x\n", encoding="utf-8")
    res = asyncio.run(edit_file(_ctx(tmp_path), {"path": "m.py", "old_string": "return x", "new_string": "return y"}, ""))
    assert res.ok and "F821" in res.output


def test_no_ruff_means_no_note(tmp_path, monkeypatch):
    monkeypatch.setattr(registry, "RUFF_ARGS", ["no-such-subcommand"])
    f = tmp_path / "a.py"
    f.write_text("print(undefined_name)\n", encoding="utf-8")
    assert asyncio.run(registry.ruff_note(f)) == ""


def test_other_languages_are_not_sent_to_ruff(tmp_path):
    f = tmp_path / "a.js"
    f.write_text("console.log(undefinedName)\n", encoding="utf-8")
    assert "ruff" not in asyncio.run(registry._syntax_note(f))
