"""Stabilization round 2026-12-06, bugs found by the real Nemotron eval run (skill_review): the deliverable check
named a file in a folder the request only named as what to read; the todo list grew twins of open items; long text
written after the last tool call filled the history."""
import time

from app.agents import checks
from app.agents.streaming import AFTER_CALL_KEEP, after_calls_cut
from app.tools.agent_tools import todo_patch


REVIEW = ("Review the Python code in the app/ folder for bugs and security problems. Write every problem you find to "
          "review.md sorted by severity: file:line, the problem, what failure it causes and the suggested fix. Do not "
          "change the code, only report.")


def test_a_file_named_in_another_sentence_is_not_put_in_the_folder(tmp_path):
    assert checks.in_named_folder(REVIEW) == []
    (tmp_path / "app").mkdir()
    (tmp_path / "review.md").write_text("# Review\n", encoding="utf-8")
    assert checks.missing_deliverables(REVIEW, "Wrote review.md.", tmp_path, time.time()) == []


def test_files_listed_with_the_folder_still_go_in_it():
    req = "Build a small to-do web app in the todo/ folder: index.html, style.css and app.js. Then test it."
    assert checks.in_named_folder(req) == ["todo/index.html", "todo/style.css", "todo/app.js"]
    tr = "todo/ klasöründe küçük bir web uygulaması yap: index.html, style.css ve app.js. Bitince test et."
    assert checks.in_named_folder(tr) == ["todo/index.html", "todo/style.css", "todo/app.js"]


def test_adding_items_the_list_already_has_makes_no_twins():
    cur = [{"content": "List app/ folder contents", "status": "completed"},
           {"content": "Read all Python files in app/", "status": "in_progress"},
           {"content": "Analyze code for bugs and security problems", "status": "pending"},
           {"content": "Write review.md sorted by severity", "status": "pending"}]
    out = todo_patch(cur, {"add": '["Analyze code for bugs and security problems", "Write review.md sorted by '
                                  'severity.", "Report findings to user", "report findings to user"]'})
    assert [t["content"] for t in out] == [t["content"] for t in cur] + ["Report findings to user"]


def test_a_long_tail_after_the_last_call_stays_out_of_the_history():
    call = '<tool name="read_file" path="a.py"></tool>'
    raw = ["I will read it. ", call]
    at = len(raw)
    long_tail = raw + ["The file shows that everything passes. " * 100]
    assert after_calls_cut(long_tail, at) == "I will read it. " + call
    short = raw + ["Waiting for the result."]
    assert after_calls_cut(short, at) == "".join(short)
    assert len("The file shows that everything passes. " * 100) > AFTER_CALL_KEEP
    assert after_calls_cut(["plain answer"], None) == "plain answer"


# --- EVREN eval (fix_python): `python test_stats.py` on a file of pytest functions ran no test, exited 0, and the
# answer said "the tests pass" while one failed. A test run is judged by its OUTPUT (the runner's report), not by
# how the command was written.
from app.agents.evidence import BLOCKED, FAILED, PASSED, Evidence  # noqa: E402


def test_exit_0_without_a_test_report_is_not_a_pass():
    ev = Evidence()
    c = ev.record("python test_stats.py", True, "", 0)  # file of pytest functions run as a script: silent, exit 0
    assert c is not None and c.state == BLOCKED and "no test result" in c.note
    assert ev.overall(0) == BLOCKED


def test_the_report_decides_whatever_the_command_looked_like():
    # tests started from a script: no runner name in the command, the output has the report
    script = "import pytest\nraise SystemExit(pytest.main(['-q', 'test_stats.py']))"
    assert Evidence().record(script, True, "....\n4 passed in 0.03s", 0).state == PASSED
    assert Evidence().record(script, False, "F...\n1 failed, 3 passed in 0.05s", 0).state == FAILED
    # a known runner with a report
    assert Evidence().record("python -m pytest test_stats.py", True, "1 passed in 0.01s", 0).state == PASSED
    assert Evidence().record("npm test", True, "Tests:       12 passed, 12 total", 0).state == PASSED
    assert Evidence().record("go test ./...", True, "ok  \texample.com/x\t0.012s", 0).state == PASSED
    # a plain command with no report is not a check at all
    assert Evidence().record("python seed.py", True, "seeded 10 rows", 0) is None


def test_a_runner_that_ran_nothing_is_not_a_pass():
    for out in ("collected 0 items\n\n=== no tests ran in 0.01s ===", "Ran 0 tests in 0.000s\n\nOK"):
        c = Evidence().record("python -m pytest", True, out, 0)
        assert c.state == BLOCKED and "no test ran" in c.note


def test_silent_checkers_keep_the_exit_code_as_the_verdict():
    assert Evidence().record("npx tsc --noEmit", True, "", 0).state == PASSED
    assert Evidence().record("ruff check app.py", True, "", 0).state == PASSED


def test_the_request_asks_for_tests():
    from app.agents.checks import ASKS_TESTS
    assert ASKS_TESTS.search("Find and fix the bugs in stats.py, then run the tests and show they pass.")
    assert ASKS_TESTS.search("hataları düzelt, sonra testleri çalıştır")
    assert not ASKS_TESTS.search("Write a short report on Python.")


# --- EVREN eval (skill_git): the app's .session/ folder (ledger written every turn) sits in the work folder, so
# `git status` was never clean and the model committed "Clean up session files" 30 times.
import shutil  # noqa: E402
import subprocess  # noqa: E402

import pytest  # noqa: E402


def _git(cwd, *a):
    return subprocess.run(["git", *a], cwd=cwd, capture_output=True, text=True, check=True).stdout


@pytest.mark.skipif(not shutil.which("git"), reason="git is not installed")
def test_the_apps_folders_stay_out_of_a_repository_in_the_work_folder(tmp_path):
    from app import sessions
    (tmp_path / ".session").mkdir()
    (tmp_path / ".session" / "ledger.json").write_text("{}", encoding="utf-8")
    (tmp_path / ".aiiq" / "scripts").mkdir(parents=True)
    (tmp_path / ".aiiq" / "scripts" / "a.py").write_text("print(1)", encoding="utf-8")
    (tmp_path / "app.py").write_text("print('hi')\n", encoding="utf-8")
    _git(tmp_path, "init", "-q")
    assert sessions.git_exclude(tmp_path) is True
    assert sessions.git_exclude(tmp_path) is False  # listed once
    _git(tmp_path, "add", ".")
    assert _git(tmp_path, "diff", "--cached", "--name-only").split() == ["app.py"]
    (tmp_path / ".session" / "ledger.json").write_text('{"turn": 2}', encoding="utf-8")
    assert ".session" not in _git(tmp_path, "status", "--porcelain")
    assert ".gitignore" not in _git(tmp_path, "status", "--porcelain")  # the user's .gitignore is not touched


@pytest.mark.skipif(not shutil.which("git"), reason="git is not installed")
def test_a_work_folder_inside_a_bigger_repository_gets_its_own_paths(tmp_path):
    from app import sessions
    work = tmp_path / "chats" / "c1"
    (work / ".session").mkdir(parents=True)
    _git(tmp_path, "init", "-q")
    assert sessions.git_exclude(work)
    text = (tmp_path / ".git" / "info" / "exclude").read_text(encoding="utf-8")
    assert "/chats/c1/.session/" in text and "/chats/c1/.aiiq/" in text


def test_no_repository_no_change(tmp_path):
    from app import sessions
    assert sessions.git_exclude(tmp_path / "nowhere") is False


def test_a_failed_command_keeps_its_error_in_the_trace():
    # nemotron 550B, eval multi_file: 13 failed commands, each traced only as "exit_code=1 state=failed"
    from app.agents.trace import _first_error
    out = "exit_code=1 state=failed\nTraceback (most recent call last):\n  File \"shop/cli.py\", line 3\n" \
          "    from .inventory import Inventory\nSyntaxError: unexpected character after line continuation character"
    err = _first_error({"status": "error", "data": {"tool": "run", "output": out}})
    assert err.startswith("exit_code=1") and "SyntaxError: unexpected character" in err


# EVREN rerun 2026-12-06 (multi_file): `python -m shop.cli` passed after a fix, and its third identical (passing)
# result came back with "work out why the result is not what you expect" - the model re-read five files and re-ran it
# ten more times hunting an error fixed long before, until the tools were closed.
def test_a_call_that_keeps_working_is_confirmed_not_questioned(tmp_path, monkeypatch):
    import asyncio as _a
    from app.agents import tooling
    from app.agents.runstate import Run
    from app.tools.registry import ToolContext, ToolResult
    monkeypatch.setattr(tooling, "_emit", lambda *a, **k: None)
    outs = {"ok": True}

    async def fake(*a, **k):
        return ToolResult(outs["ok"], "INVENTORY\nTOTAL 122.55" if outs["ok"] else "Traceback: boom")
    monkeypatch.setattr(tooling, "_run_tool", fake)
    run, c = Run(id="r", session={"id": "s"}), ToolContext("t", tmp_path, "full", _a.Event())
    res = [_a.run(tooling._exec(run, c, "run", {"command": "python -m shop.cli"}, "")) for _ in range(3)]
    assert "is confirmed" in res[-1].output and "not what you expect" not in res[-1].output
    assert res[-1].data.get("repeat_ok")  # the command itself worked: never held as "the last command failed"
    outs["ok"] = False
    bad = [_a.run(tooling._exec(run, c, "run", {"command": "python -m other"}, "")) for _ in range(3)]
    assert all("is confirmed" not in r.output for r in bad)


# The same run: the fixed AttributeError stayed in the ledger and every later prompt listed it as a recent failure.
def test_a_failure_fixed_in_the_same_task_is_not_kept_as_a_chat_failure(tmp_path):
    import uuid
    from app.agents import ledger

    def st(status, cmd, out=""):
        return {"kind": "command", "title": cmd, "status": status, "detail": "",
                "data": {"tool": "run", "command": cmd, "output": out}}
    sid = uuid.uuid4().hex[:16]
    steps = [st("error", "python -m shop.cli", "AttributeError: 'Product' object has no attribute 'price'"),
             st("done", "python -m shop.cli"), st("error", "python deploy.py", "ConnectionError")]
    ledger.record(sid, tmp_path, request="rename", answer="done", status="ok", steps=steps, files=[], commands=[],
                  todos=[])
    fails = ledger.load(sid)["failures"]
    assert [f["error"][:15] for f in fails] == ["ConnectionError"]
    assert "AttributeError" not in ledger.view(sid)


def test_requests_that_ask_for_a_worked_out_number():
    from app.agents.checks import ASKS_CALC
    for s in ("How many days are there between the two release dates?", "calculate the total cost",
              "İki tarih arasında kaç gün var?", "ortalamayı hesapla"):
        assert ASKS_CALC.search(s), s
    for s in ("On what date was Python 3.13.0 released?", "Under what licence is SQLite distributed?",
              "Write a calculator app in calc/"):
        assert not ASKS_CALC.search(s), s
