"""docs/NIHAI_DUZELTME_PLANI_2026-12-09: a finished task is not "not finished" (H), PARTIAL documents are made (1/29),
approval is a whole message (10), test files by name (22), runner families (35), long skills in parts (25)."""
import types

from app.agents import checks, evidence, tooling
from app.verification.core import made


def test_approval_is_only_a_whole_verdict():
    assert checks.user_approves("amam lan herşey doğru")
    assert checks.user_approves("tamam oldu")
    assert checks.user_approves("looks good, thanks")
    assert not checks.user_approves("Tamam, başlığı mavi yap")
    assert not checks.user_approves("bu doğru mu?")
    assert not checks.user_approves("doğru ama eksik")


def test_only_test_file_names_are_test_runs():
    for cmd in ("python latest.py", "python contest.py", "python attestation.py"):
        assert evidence.runner_of(cmd) is None, cmd
    for cmd in ("python test_app.py", "python app_test.py", "python tests.py", "python tests/check_x.py"):
        assert evidence.runner_of(cmd) == "py-test-file", cmd


def test_a_pass_of_the_same_tests_with_another_runner_closes_the_failure():
    ev = evidence.Evidence(changed=[])
    ev.record("python test_app.py", False, "FAILED (failures=1)\nRan 2 tests", 0)
    ev.record("python -m pytest test_app.py", True, "2 passed in 0.1s", 0)
    assert ev.open_failures() == []
    ev2 = evidence.Evidence(changed=[])
    ev2.record("npm test", False, "Tests: 1 failed, 2 total", 0)
    ev2.record("npx jest", True, "Tests: 2 passed, 2 total", 0)
    assert ev2.open_failures() == []


def test_made_counts_everything_but_a_measured_failure():
    assert made("PASS") and made("PARTIAL") and made("UNVERIFIED")
    assert not made("FAILED") and not made(None) and not made("")


def _run(todos):
    return types.SimpleNamespace(todos=todos, evidence=evidence.Evidence(changed=[]), auto_ticked=0, written_names=set(),
                                 steps=[], todo_closed=False)


def test_a_test_item_reopens_only_while_its_failure_is_open():
    run = _run([{"content": "Testleri çalıştır", "status": "in_progress", "kind": "test"},
                {"content": "Hatayı düzelt", "status": "pending", "kind": "fix"}])
    tooling._emit = lambda *a, **k: None
    failed = run.evidence.record("python -m pytest", False, "1 failed in 0.1s", 0)
    tooling.evidence_todo(run, failed, 0)
    run.todos[0]["status"] = "completed"  # the model ticked it
    assert [t["state"] for t in tooling.todo_states(run, 0)][0] == "pending"
    passed = run.evidence.record("python -m pytest", True, "3 passed in 0.1s", 0)
    tooling.evidence_todo(run, passed, 0)
    assert [t["state"] for t in tooling.todo_states(run, 0)][0] == "completed"


def test_todo_line_follows_the_list_states_and_never_asks_for_todo_when_closed():
    from app.agents.continuity import todo_line
    run = _run([{"content": "a", "status": "completed"}, {"content": "b", "status": "in_progress"}])
    assert "1/2" in todo_line(run) and "todo advance=true" in todo_line(run)
    run.todo_closed = True
    assert "kept by the app" in todo_line(run) and "todo advance" not in todo_line(run)


def test_a_long_skill_comes_in_parts_with_its_rules():
    from app.tools.agent_tools import SKILL_CORE_MAX, skill_text
    prompt = "Intro.\n" + "".join(f"## {i}. Step {i}\n" + "x" * 900 + "\n" for i in range(1, 7)) \
        + "## Always ask first\npush, delete\n"
    out = skill_text("demo", prompt)
    assert len(out) < SKILL_CORE_MAX + 600 and "Always ask first" in out and "part=" in out and "6. Step 6" in out
    assert skill_text("demo", prompt, "Step 6").startswith("## 6. Step 6")


def test_a_usage_placeholder_is_no_promised_file(tmp_path):
    # benchmark 2026-12-09, l1_json_csv: `<target.csv>` in the usage line was taken for a missing file
    (tmp_path / "out").mkdir()
    (tmp_path / "out" / "users.csv").write_text("id\n", encoding="utf-8")
    (tmp_path / "export.py").write_text("print(1)\n", encoding="utf-8")
    req = ("Write export.py that converts data/users.json to CSV, and run it. Output out/users.csv. `python export.py` "
           "uses those default files, `python export.py <source.json> <target.csv>` works with other files.")
    ans = ("Files created: `export.py` and `out/users.csv` (confirmed on disk).\nUsage: `python export.py "
           "<source.json> <target.csv>` for custom files, or [input.json] [output.csv].")
    assert checks.missing_deliverables(req, ans, tmp_path, 0) == []
    assert checks.missing_deliverables(req, ans + " Also wrote out/report.csv.", tmp_path, 0) == ["out/report.csv"]


def test_a_file_the_request_talks_about_is_no_deliverable(tmp_path):
    # benchmark 2026-12-09, l3_migrate_storage: books.json was at the root from the start
    import os
    import time as _t
    (tmp_path / "library").mkdir()
    (tmp_path / "library" / "storage.py").write_text("x = 1\n", encoding="utf-8")
    seed = tmp_path / "books.json"
    seed.write_text("[]", encoding="utf-8")
    old = _t.time() - 3600
    os.utime(seed, (old, old))
    req = ("The Storage class in the library/ package keeps books in books.json. Move it to SQLite: the default file "
           "is library.db. Write a migrate.py and run it. Do not delete books.json. Run the tests.")
    (tmp_path / "migrate.py").write_text("print(1)\n", encoding="utf-8")
    (tmp_path / "library.db").write_bytes(b"x")
    assert checks.missing_deliverables(req, "Done: migrate.py ran, library.db made.", tmp_path, _t.time() - 60) == []


def test_a_call_left_as_text_is_a_leak():
    from app.agents.stream_parser import LEAK
    assert LEAK.search('call tool="read_file" path="calc.py"argumentcall tool="read_file" path="test_calc.py"')
    assert not LEAK.search("I will call the tool once the file is read.")


def test_an_endless_plain_reply_is_cut(monkeypatch):
    # benchmark 2026-12-09, l4_bug_report: one 20-minute, 8.6 MB reply without a tool call was never cut
    import asyncio
    import pytest
    from app.agents import streaming
    from app.agents.runstate import Run
    from app.llm import router
    from app.llm.providers import ProviderError

    async def fake_stream(model, messages, opts, cancel=None, **_):
        for i in range(20000):
            yield {"type": "text", "text": f"Line {i}: value {i * 7919 % 100003} checked against row {i * 31}. "}
    monkeypatch.setattr(router, "stream_chat", fake_stream)
    monkeypatch.setattr(streaming, "_emit", lambda *a, **k: None)
    monkeypatch.setattr(streaming, "_step", lambda *a, **k: 1)
    run = Run(id="r", session={"id": "s"})
    with pytest.raises(ProviderError) as e:
        asyncio.run(streaming._stream_turn(run, "mock:x", [{"role": "user", "content": "x"}], [], {"tools": False}))
    assert e.value.code == "looping" and run.overthought == 1


def _feed(monkeypatch, events, opts):
    import asyncio
    import time as _t
    from app.agents import streaming
    from app.agents.runstate import Run
    from app.llm import router

    async def fake_stream(model, messages, opts, cancel=None, **_):
        for e in events:
            yield e
    monkeypatch.setattr(router, "stream_chat", fake_stream)
    monkeypatch.setattr(streaming, "_emit", lambda *a, **k: None)
    monkeypatch.setattr(streaming, "_step", lambda *a, **k: 1)
    t = _t.perf_counter()
    try:
        asyncio.run(streaming._stream_turn(Run(id="r", session={"id": "s"}), "mock:x",
                                           [{"role": "user", "content": "x"}], [], opts))
    except Exception:  # noqa: BLE001 - only the time counts here
        pass
    return _t.perf_counter() - t


def test_reading_a_long_file_write_stays_linear(monkeypatch):
    # benchmark 2026-12-09: AI IQ's output speed fell with the length of the output (quadratic per-piece work: 12,000
    # pieces took 15 s as text and 32 s as a native call; now well under a second each)
    text = ([{"type": "text", "text": '<tool name="write_file" path="big.py">\n'}]
            + [{"type": "text", "text": f"line_{i} = {i * 31}\n"} for i in range(12000)]
            + [{"type": "text", "text": "</tool>"}])
    native = [{"type": "tool_call_start" if i == 0 else "tool_call_progress", "index": 0, "name": "write_file",
               "delta": f"line {i} = {i * 31}\\n", "chars": i * 14} for i in range(12000)]
    assert _feed(monkeypatch, text, {"tools": False}) < 5
    assert _feed(monkeypatch, native, {"tools": True}) < 5


def test_collapse_repeats_is_fast_and_still_finds_a_loop():
    import time as _t
    from app.tools.editing import collapse_repeats
    plain = "\n".join(f"    result_{i} = compute(value_{i}, factor={i % 17})" for i in range(700))
    t = _t.perf_counter()
    assert collapse_repeats(plain) == (plain, 0)
    assert _t.perf_counter() - t < 0.1
    block = "<script>console.log('the same block of code again and again');</script>"
    text, removed = collapse_repeats("start\n" + "\n".join([block] * 30) + "\nend")
    assert removed == 29 and text == f"start\n{block}\nend"


def test_an_endless_call_is_cut_at_the_ceiling():
    import pytest
    from app.agents import continuity
    from app.agents.runstate import Run
    from app.llm.providers import ProviderError
    run = Run(id="r", session={"id": "s"})
    run.partial_args = {0: {"name": "write_file", "args": ["x"], "n": continuity.CALL_CAP - 10}}
    continuity._file_loop_check(run, [0, continuity.CALL_CAP])  # below the ceiling: nothing
    run.partial_args[0]["n"] = continuity.CALL_CAP + 1
    with pytest.raises(ProviderError) as e:
        continuity._file_loop_check(run, [0, 0])
    assert e.value.code == "looping" and "written part is kept" in str(e.value)


def test_the_trace_keeps_the_end_of_a_stopped_stream(tmp_path, monkeypatch):
    from app.agents import trace
    monkeypatch.setattr(trace, "_dir", lambda sid, create=False: tmp_path)
    tail = "start " + "y" * 2000 + " the last words"
    trace.record("s", "run1", model="m", status="cancelled", request="r", started=0, timing={}, steps=[], perf={},
                 files=[], commands=[], end={"stream_tail": tail})
    text = next(tmp_path.glob("*")).read_text(encoding="utf-8")
    assert "the last words" in text


def test_unused_imports_are_removed_by_the_app_not_noted(tmp_path):
    """F11 (2026-12-10): the soft line was ignored by every model; no model text, the app removes them at task end."""
    import asyncio
    import pytest
    from app.tools import registry
    f = tmp_path / "m.py"
    f.write_text("import os\nfrom collections import defaultdict\n\n\ndef a():\n    return 1\n", encoding="utf-8")
    assert "Unused imports" not in asyncio.run(registry.ruff_note(f))
    init = tmp_path / "__init__.py"
    init.write_text("from .m import a\n", encoding="utf-8")
    n = asyncio.run(registry.drop_unused_imports([f, init]))
    if n == 0:
        pytest.skip("ruff not installed")
    assert n == 2 and "import os" not in f.read_text(encoding="utf-8") and "def a()" in f.read_text(encoding="utf-8")
    assert init.read_text(encoding="utf-8") == "from .m import a\n"  # a re-export is never touched


def test_first_token_limit_follows_measured_waits():
    from app.llm import router
    m = "test:model-x"
    router._FIRST_WAITS.pop(m, None)
    router._SILENT_ONCE.discard(m)
    assert router.first_token_limit(m, 300) == 300
    for s in (4, 5, 6, 5, 4, 6):
        router.note_first_token(m, s)
    assert router.first_token_limit(m, 300) == 60  # 3 x p95 (18 s) -> the 60 s floor
    router.note_silent(m)
    router._FIRST_WAITS.pop(m)
    assert router.first_token_limit(m, 300) == 90
