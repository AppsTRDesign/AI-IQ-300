"""Stabilization round 2026-12-06, section 2 (truthful completion, every provider): check evidence per command and
scope (a failed test is not cleared by an unrelated pass or command, a pass goes STALE after changes), runner
summaries read through pipes, admits_failure without false positives, todos with engine-verified states."""
import pytest

from app.agents import tooling
from app.agents.checks import admits_failure
from app.agents.evidence import Evidence, failure_count, is_check, summary_failed
from app.agents.runstate import Run
from app.tools.registry import ToolResult


# ------------------------------------------------------------------------------------------------------- evidence
def test_an_unrelated_passing_test_does_not_clear_a_failed_one():
    ev = Evidence()
    ev.record("pytest tests/test_auth.py", False, "1 failed in 0.2s", 0)
    ev.record("pytest tests/test_utils.py", True, "3 passed in 0.1s", 0)
    assert [c.command for c in ev.open_failures()] == ["pytest tests/test_auth.py"]
    assert ev.overall(0) == "FAILED" and "test_auth" in ev.failure_text()


def test_a_non_check_command_never_clears_a_failed_test():
    ev = Evidence()
    ev.record("pytest", False, "2 failed in 1s", 0)
    assert ev.record("python seed.py", True, "ok", 0) is None and ev.record("pip install x", True, "", 0) is None
    assert ev.open_failures()


@pytest.mark.parametrize("cleared_by", ["pytest tests/test_auth.py", "pytest", "python -m pytest -q",
                                        "pytest tests/", "pytest tests/test_auth.py::test_login -q"])
def test_a_covering_pass_clears_the_failure(cleared_by):
    ev = Evidence()
    ev.record("pytest tests/test_auth.py::test_login", False, "1 failed in 0.2s", 0)
    ev.record(cleared_by, True, "1 passed in 0.1s", 0)
    assert not ev.open_failures()


def test_a_narrower_pass_does_not_clear_a_whole_suite_failure():
    ev = Evidence()
    ev.record("pytest", False, "2 failed, 10 passed in 1s", 0)
    ev.record("pytest tests/test_a.py", True, "4 passed in 0.1s", 0)
    assert ev.open_failures()


def test_another_runner_does_not_clear_a_failure():
    ev = Evidence()
    ev.record("npm test", False, "Tests: 1 failed", 0)
    ev.record("tsc --noEmit", True, "", 0)
    assert ev.open_failures()


def test_a_pass_is_stale_after_file_changes():
    ev = Evidence()
    ev.record("pytest", True, "5 passed in 1s", 2)
    assert ev.overall(2) == "PASSED"
    assert ev.overall(3) == "STALE"
    ev.record("pytest", True, "5 passed in 1s", 3)
    assert ev.overall(3) == "PASSED"


def test_a_missing_runner_is_blocked_not_failed_code():
    ev = Evidence()
    ev.record("pytest", False, "pytest : The term 'pytest' is not recognized as the name of a cmdlet", 0)
    assert ev.overall(0) == "BLOCKED" and not ev.open_failures()


def test_no_checks_is_pending():
    assert Evidence().overall(0) == "PENDING"


@pytest.mark.parametrize("out", ["===== 3 failed, 9 passed in 1.20s =====", "FAILED (failures=2)",
                                 "Tests:       1 failed, 4 passed, 5 total", "  2 failing", "--- FAIL: TestX (0.00s)",
                                 "test result: FAILED. 1 passed; 1 failed", "FAILURES!",
                                 "src/a.ts(3,5): error TS2322: Type 'x'", "Found 4 errors."])
def test_runner_summaries_read_through_a_pipe(out):
    assert summary_failed(out)
    ev = Evidence()
    ev.record("pytest | tail -5", True, out, 0)  # exit 0: the last program of the pipe
    assert ev.overall(0) == "FAILED"


@pytest.mark.parametrize("out", ["===== 12 passed in 0.50s =====", "Tests: 5 passed, 5 total", "OK",
                                 "All checks passed!", "Found 0 errors."])
def test_passing_summaries_are_not_failures(out):
    assert not summary_failed(out)


def test_failure_count():
    assert failure_count("=== 3 failed, 9 passed in 1s ===") == 3
    assert failure_count("all good") is None


def test_check_commands():
    for c in ("pytest -q", "python -m pytest tests", "npm test", "npm run test", "npx jest", "go test ./...",
              "cargo test", "tsc --noEmit", "ruff check .", "php -l index.php", "python tests/test_api.py"):
        assert is_check(c), c
    for c in ("pip install -r requirements.txt", "python seed.py", "curl http://localhost:8000", "php -v", "ls"):
        assert not is_check(c), c


# ------------------------------------------------------------------------------------------------ admits_failure
@pytest.mark.parametrize("text", ["All 12 tests pass, 0 failed.", "There are no failures.", "Ran without any errors.",
                                  "I could not find any issues in the code.", "12 passed, failed: 0",
                                  "Testler: 0 başarısız.", "Hiçbir hata yok."])
def test_success_reports_are_not_failure_admissions(text):
    assert not admits_failure(text)


@pytest.mark.parametrize("text", ["2 tests failed.", "The build failed.", "I could not fix the import error.",
                                  "Testler başarısız oldu.", "It did not work.", "❌ test_login"])
def test_real_failure_admissions(text):
    assert admits_failure(text)


# ---------------------------------------------------------------------------------------------------------- todos
@pytest.fixture
def run(monkeypatch):
    monkeypatch.setattr(tooling, "_emit", lambda *a, **k: None)
    r = Run(id="r", session={"id": "s"})
    r.todos = [{"content": "Write api.py", "status": "completed"},
               {"content": "Run the tests", "status": "in_progress"},
               {"content": "Write the README", "status": "pending"}]
    return r


def test_a_command_that_is_not_a_check_ticks_nothing(run):
    tooling._auto_todo(run, "run", {"command": "php -v"}, ToolResult(True, "PHP 8.3"))
    assert run.todos[1]["status"] == "in_progress"


def test_a_passing_check_ticks_and_verifies_the_item(run):
    ev = Evidence()
    tooling.evidence_todo(run, ev.record("pytest", True, "4 passed in 1s", 3), 3)
    assert run.todos[1]["status"] == "completed" and run.todos[1]["verify"] == "verified"
    states = [t["state"] for t in tooling.todo_states(run, 3)]
    assert states == ["completed", "completed", "in_progress"]  # v1.0.0: three plain states; the next one starts


def test_a_failing_check_marks_the_item_failed(run):
    ev = Evidence()
    tooling.evidence_todo(run, ev.record("pytest", False, "1 failed in 1s", 1), 1)
    assert run.todos[1]["status"] == "in_progress" and tooling.todo_states(run, 1)[1]["state"] == "in_progress"
    assert run.todos[1].get("verify") == "failed"  # the engine still keeps the verdict


def test_a_model_tick_without_proof_is_unverified(run):
    assert tooling.todo_states(run, 0)[0]["state"] == "completed"


def test_writing_a_later_file_does_not_close_earlier_items(monkeypatch):
    monkeypatch.setattr(tooling, "_emit", lambda *a, **k: None)
    r = Run(id="r", session={"id": "s"})
    r.todos = [{"content": "Collect the data", "status": "in_progress"},
               {"content": "Write report.md", "status": "pending"}]
    tooling._auto_todo(r, "write_file", {"path": "report.md"}, ToolResult(True, "created", {"path": "report.md"}))
    assert r.todos[0]["status"] == "in_progress" and r.todos[1]["status"] == "completed"
