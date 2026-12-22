"""Stabilization round 2026-12-06, section 3 (loops, every provider): testing, verifying and debugging are not
loops. The loop guards fire only on the same calls on the same code: the real content of the task's files is the
state (not a write counter), so test -> fix -> test is progress while a rewrite with the same content or a file
flipped back (A -> B -> A) is not. Failure counts are progress; checks are never forbidden; a repetition cut is
not called a dropped connection."""
import asyncio

import pytest

from app.agents import tooling
from app.agents.progress import FileHistory, failure_key, state_fingerprint
from app.agents.runstate import Run
from app.tools.registry import ToolContext, ToolResult


def test_the_state_changes_with_the_code_and_comes_back_on_a_b_a(tmp_path):
    f = tmp_path / "app.py"
    f.write_text("A = 1\n", encoding="utf-8")
    a = state_fingerprint(tmp_path, ["app.py"])
    f.write_text("A = 2\n", encoding="utf-8")
    b = state_fingerprint(tmp_path, ["app.py"])
    f.write_text("A = 1\n", encoding="utf-8")
    assert a != b and state_fingerprint(tmp_path, ["app.py"]) == a  # A -> B -> A is the earlier state again


def test_a_rewrite_with_the_same_content_is_the_same_state(tmp_path):
    f = tmp_path / "app.py"
    f.write_text("x = 1\n", encoding="utf-8")
    one = state_fingerprint(tmp_path, ["app.py", "app.py"])
    f.write_text("x = 1\n", encoding="utf-8")  # written again, nothing changed
    assert state_fingerprint(tmp_path, ["app.py"]) == one


def test_file_history_verdicts():
    h = FileHistory()
    assert h.note("a.py", b"1") == "new"
    assert h.note("a.py", b"1") == "same"
    assert h.note("a.py", b"2") == "new"
    assert h.note("a.py", b"1") == "back"


def test_fewer_failures_is_not_the_same_error():
    assert failure_key("E: assert #", 3) != failure_key("E: assert #", 1)
    assert failure_key("E: assert #", 2) == failure_key("E: assert #", 2)


@pytest.fixture
def quiet(monkeypatch):
    monkeypatch.setattr(tooling, "_emit", lambda *a, **k: None)


def _exec_fail(monkeypatch, run, c, out="page has 2 console errors"):
    async def failing(*a, **k):
        return ToolResult(False, out)
    monkeypatch.setattr(tooling, "_run_tool", failing)
    return asyncio.run(tooling._exec(run, c, "browser_check", {"url": "http://localhost:8000"}, ""))


def test_checking_again_after_each_fix_never_switches_the_tool_off(tmp_path, monkeypatch, quiet):
    run, c = Run(id="r", session={"id": "s"}), ToolContext("t", tmp_path, "full", asyncio.Event())
    page = tmp_path / "index.html"
    for i in range(6):  # fix -> check -> still an error, six times: debugging, not a loop
        page.write_text(f"<p>{i}</p>", encoding="utf-8")
        c.files_changed.append("index.html")
        run.turn_idx += 1
        _exec_fail(monkeypatch, run, c)
    assert "browser_check" not in run.blocked


def test_the_same_error_only_blocks_the_identical_call(tmp_path, monkeypatch, quiet):
    run, c = Run(id="r", session={"id": "s"}), ToolContext("t", tmp_path, "full", asyncio.Event())
    for _ in range(3):
        run.turn_idx += 1
        res = _exec_fail(monkeypatch, run, c)
    assert "browser_check" in run.blocked
    same = asyncio.run(tooling._exec(run, c, "browser_check", {"url": "http://localhost:8000"}, ""))
    assert "same files" in same.output
    changed = asyncio.run(tooling._exec(run, c, "browser_check", {"url": "http://localhost:8001"}, ""))
    assert "same files" not in changed.output


def test_a_repetition_cut_is_not_a_dropped_connection():
    from app.agents import continuity, orchestrator
    src = open(orchestrator.__file__, encoding="utf-8").read()
    assert continuity.LOOP_TAG != continuity.CONTINUE_TAG and "connection" not in continuity.LOOP_TAG
    assert 'broke(e.code)' in src and 'e.code != "looping"' in src  # never a provider switch for a loop


def test_debug_hints_never_forbid_running_the_checks():
    from app.agents import orchestrator
    src = open(orchestrator.__file__, encoding="utf-8").read()
    assert "if not is_check(c)" in src and src.lower().count("run the test again") == 2
    assert "do not run any of them again" not in src
