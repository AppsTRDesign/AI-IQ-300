"""Stabilization round 2026-12-06, section 4 (runaway output, every provider): structural signs of a generation loop
(an endless name made of repeats, one character repeated for a screen) instead of a fixed line length - valid long
lines (SQL, base64, SVG paths, minified code, hashes) are written as they are; streamed tool arguments reach the loop
checks on Claude too; Gemini's finishReason says when an answer was cut; Claude's reply limit is the model's own."""
import asyncio
import base64
import hashlib
import os

import pytest

from app.agents.runstate import Run
from app.llm import providers as pv
from app.llm.providers import ProviderError
from app.tools.registry import ToolContext
from app.tools.runaway import cut_before, degenerate

from test_round_1122b import _capture, _claude


RUNAWAY_NAME = "def calculate_invoice_" + "total_with_tax_" * 560 + "(x):\n    return x\n"  # ~8,400 characters


def test_an_endless_name_made_of_repeats_is_a_runaway():
    why = degenerate("import os\n\n" + RUNAWAY_NAME)
    assert "line 3" in why and "generation loop" in why


def test_one_character_repeated_for_a_screen_is_a_runaway():
    assert "repeats ')'" in degenerate("x = f(" + ")" * 1500 + "\n")


@pytest.mark.parametrize("text", [
    "INSERT INTO t (a, b) VALUES " + ", ".join(f"({i}, 'name {i}')" for i in range(400)) + ";\n",  # long SQL line
    "img = '" + base64.b64encode(os.urandom(6000)).decode() + "'\n",  # base64 data
    '<path d="' + " ".join(f"M{i} {i * 2} L{i + 3} {i * 5}" for i in range(500)) + '"/>\n',  # SVG path
    "!function(e){" + ";".join(f"var a{i}=e.b{i}||{i}" for i in range(600)) + "}(window);\n",  # minified JS
    "KEY = '" + "".join(hashlib.sha256(str(i).encode()).hexdigest() for i in range(20)) + "'\n",  # 1,280 hex chars
    "=" * 120 + "\n# heading\n" + "-" * 900 + "\n",  # separators below the repeat limit
])
def test_valid_long_lines_are_not_runaways(text):
    assert degenerate(text) == ""


def test_a_salvaged_part_stops_before_the_runaway():
    good = "import os\n\ndef ok():\n    return 1\n\n"
    assert cut_before(good + RUNAWAY_NAME) == good
    assert cut_before(good) == good


def _ctx(tmp_path):
    return ToolContext("t", tmp_path, "full", asyncio.Event())


def test_write_file_refuses_a_runaway_and_keeps_the_file(tmp_path):
    from app.tools.file_tools import write_file
    f = tmp_path / "invoice.py"
    f.write_text("x = 1\n", encoding="utf-8")
    res = asyncio.run(write_file(_ctx(tmp_path), {"path": "invoice.py"}, "import os\n" + RUNAWAY_NAME))
    assert not res.ok and "unchanged" in res.output and f.read_text(encoding="utf-8") == "x = 1\n"


def test_edit_file_refuses_a_new_runaway_but_allows_removing_an_old_one(tmp_path):
    from app.tools.file_tools import edit_file
    f = tmp_path / "a.py"
    f.write_text("x = 1\ny = 2\n", encoding="utf-8")
    bad = asyncio.run(edit_file(_ctx(tmp_path), {"path": "a.py", "old_string": "y = 2", "new_string": RUNAWAY_NAME}, ""))
    assert not bad.ok and f.read_text(encoding="utf-8") == "x = 1\ny = 2\n"
    f.write_text("x = 1\n" + RUNAWAY_NAME, encoding="utf-8")  # damage from before: the repair must go through
    old = RUNAWAY_NAME.splitlines()[0]
    fix = asyncio.run(edit_file(_ctx(tmp_path), {"path": "a.py", "old_string": old, "new_string": "def total(x):"}, ""))
    assert fix.ok and "total_with_tax_total" not in f.read_text(encoding="utf-8")


def test_the_stream_loop_check_cuts_a_runaway_name_on_any_provider():
    from app.agents.continuity import _file_loop_check
    run = Run(id="r", session={"id": "s"})
    run.partial_args = {0: {"name": "write_file", "args": ['{"path": "invoice.py", "content": "',
                                                           ("import os\\n" + RUNAWAY_NAME.replace("\n", "\\n"))]}}
    with pytest.raises(ProviderError) as e:
        _file_loop_check(run, [0, 0])
    assert e.value.code == "looping" and "invoice.py" in str(e.value) and run.file_loops == 1


def test_claude_streams_tool_arguments_with_index_and_delta(monkeypatch):
    events = [
        {"type": "content_block_start", "index": 1, "content_block": {"type": "tool_use", "id": "t1", "name": "write_file"}},
        {"type": "content_block_delta", "index": 1, "delta": {"type": "input_json_delta", "partial_json": '{"path": "a'}},
        {"type": "content_block_delta", "index": 1, "delta": {"type": "input_json_delta", "partial_json": '.py"}'}},
        {"type": "content_block_stop", "index": 1}]
    _, out = _claude(monkeypatch, "claude-sonnet-4-20250514", {}, events)
    prog = [e for e in out if e["type"] in ("tool_call_start", "tool_call_progress")]
    assert [e["index"] for e in prog] == [1, 1, 1] and "".join(e["delta"] for e in prog) == '{"path": "a.py"}'


def test_claude_reply_limit_is_the_models_own(monkeypatch):
    sent, _ = _claude(monkeypatch, "claude-sonnet-4-20250514", {})
    assert sent["max_tokens"] == 32000
    sent, _ = _claude(monkeypatch, "claude-3-5-sonnet-20241022", {})
    assert sent["max_tokens"] == 8192
    monkeypatch.setitem(pv.CLAUDE_MAX_OUT, "claude-opus-5-5", 128000)
    sent, _ = _claude(monkeypatch, "claude-opus-5-5", {})
    assert sent["max_tokens"] == 128000
    sent, _ = _claude(monkeypatch, "claude-opus-5-5", {"max_tokens": 900})
    assert sent["max_tokens"] == 900  # a caller's limit still wins


def _gemini(mp, events):
    _capture(mp, events)
    p = pv.GeminiProvider("gemini", {"base_url": "https://generativelanguage.googleapis.com/v1beta"}, pv.Capabilities())
    p.key = lambda **k: "k"

    async def go():
        return [e async for e in p.stream("gemini-2.5-pro", [{"role": "user", "content": "x"}], {})]
    return asyncio.run(go())


def test_gemini_finish_reasons(monkeypatch):
    cut = _gemini(monkeypatch, [{"candidates": [{"content": {"parts": [{"text": "half a fi"}]}, "finishReason": "MAX_TOKENS"}]}])
    assert any(e["type"] == "truncated" and e["reason"] == "length" for e in cut)
    done = _gemini(monkeypatch, [{"candidates": [{"content": {"parts": [{"text": "all"}]}, "finishReason": "STOP"}]}])
    assert not any(e["type"] == "truncated" for e in done)
    with pytest.raises(ProviderError) as e:
        _gemini(monkeypatch, [{"candidates": [{"finishReason": "SAFETY"}]}])
    assert e.value.code == "refused"
    with pytest.raises(ProviderError):
        _gemini(monkeypatch, [{"promptFeedback": {"blockReason": "PROHIBITED_CONTENT"}}])
