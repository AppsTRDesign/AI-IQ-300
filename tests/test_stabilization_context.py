"""Stabilization round 2026-12-06, section 5 (context, every provider): soft / adaptive / hard request budgets
instead of "fill the 1M window", tool output capped relative to the context, and a total task budget (tokens, tool
calls, minutes) set by the user."""
import time

import pytest

from app.agents import orchestrator
from app.agents.orchestrator import cap_results, request_cap, task_budget_left
from app.agents.runstate import Run
from app.tools.registry import ToolResult


@pytest.fixture
def ctx(monkeypatch):
    cfg = {"context": {"soft_request_tokens": 96000, "max_request_tokens": 200000}}
    monkeypatch.setattr(orchestrator, "load_settings", lambda: cfg)
    return cfg


def _run():
    return Run(id="r", session={"id": "s"})


def test_a_mid_window_does_not_mean_a_big_request(ctx):
    assert request_cap({"current": 200_000}, _run()) == 96000


def test_a_1m_window_carries_up_to_30_and_at_most_45_percent(ctx):
    # 2026-12-20: at 96K a 1M model lost the files it had written and went round in circles (the user's florist site)
    run = _run()
    assert request_cap({"current": 1_000_000}, run) == 300000
    run.budget_boost = 16
    assert request_cap({"current": 1_000_000}, run) == 450000


def test_the_cap_grows_when_trimming_could_not_get_under_it_but_never_past_the_hard_cap(ctx):
    run = _run()
    run.budget_boost = 1.25
    assert request_cap({"current": 200_000}, run) == 120000
    run.budget_boost = 16
    assert request_cap({"current": 200_000}, run) == 200000


def test_the_fixed_prompt_always_fits(ctx):
    assert request_cap({"current": 200_000}, _run(), fixed=90000) == 106000


def test_local_models_keep_their_window_rule(ctx):
    assert request_cap({"current": 32000, "local": True}, _run()) == float("inf")


def test_no_hard_cap_set_means_only_the_window_rule_above_the_soft_target(ctx):
    ctx["context"]["max_request_tokens"] = 0
    run = _run()
    run.budget_boost = 4
    assert request_cap({"current": 200_000}, run) == 384000


def test_one_result_is_capped_and_says_what_was_left_out():
    big = ToolResult(True, "x" * 200000)
    (out,) = cap_results([big], 100000)  # 350K characters of room -> one result <= 42K
    assert len(out.output) < 43000 and "more characters not shown" in out.output and out.ok


def test_results_past_the_reply_share_are_asked_for_again_not_pasted():
    outs = cap_results([ToolResult(True, "y" * 40000) for _ in range(30)], 100000)
    total = sum(len(o.output) for o in outs)
    assert total < 100000 * 3.5 * 0.30 + 45000  # about 30% of the context, not 1.2M characters
    assert "call this tool again on its own" in outs[-1].output


def test_small_results_and_non_text_results_pass_unchanged():
    small, other = ToolResult(True, "ok"), {"not": "a result"}
    out = cap_results([small, other], 100000)
    assert out[0] is small and out[1] is other


def test_task_budget_tokens_calls_and_minutes():
    run = _run()
    assert task_budget_left(run, {"max_task_tokens": 1000, "max_tool_calls": 3, "max_task_minutes": 0}) == ""
    run.perf["turns"] = [{"in_tokens": 800, "out_tokens": 300}]
    assert "tokens" in task_budget_left(run, {"max_task_tokens": 1000})
    run2 = _run()
    run2.perf["tools"] = [{"name": "read_file"}] * 3
    assert "3 of 3 tool calls" == task_budget_left(run2, {"max_tool_calls": 3})
    run3 = _run()
    run3.started = time.time() - 600
    assert "10 of 5 minutes" == task_budget_left(run3, {"max_task_minutes": 5})
    assert task_budget_left(run3, {"max_task_minutes": 0, "max_task_tokens": 0, "max_tool_calls": 0}) == ""


def test_the_budget_defaults_exist_and_the_note_is_in_both_languages():
    import json
    from pathlib import Path
    from app.config import DEFAULT_SETTINGS
    assert DEFAULT_SETTINGS["agent"]["max_task_tokens"] > 0 and DEFAULT_SETTINGS["agent"]["max_tool_calls"] > 0
    assert DEFAULT_SETTINGS["context"]["soft_request_tokens"] < DEFAULT_SETTINGS["context"]["max_request_tokens"]
    root = Path(orchestrator.__file__).resolve().parents[3] / "languages"
    for lang in ("en", "tr"):
        assert "{used}" in json.loads((root / f"{lang}.json").read_text(encoding="utf-8"))["ai_note_task_budget"]


def test_the_task_state_block_comes_from_the_engines_records():
    from app.agents.progress import state_block
    run = _run()
    assert state_block(run, 0) == ""
    run.done_calls = ["write_file app.py", "read_file README.md", "read_file app.py", "run pytest"]
    run.evidence.record("pytest tests/test_app.py", False, "1 failed, 2 passed", 1)
    run.todos = [{"content": "write app", "status": "completed"},
                 {"content": "tests pass", "status": "completed", "verify": "verified", "verified_at": 1},
                 {"content": "docs", "status": "pending"}]
    block = state_block(run, 2)
    assert "FAILED: pytest tests/test_app.py" in block and "overall FAILED" in block
    assert "[completed] write app" in block and "[completed] tests pass" in block and "[pending] docs" in block
    assert "Files written in this task (1)" in block and "app.py" in block
    assert "Files read in this task (1): README.md" in block  # a written file is not listed again as read


def test_a_passing_check_goes_stale_after_files_change():
    from app.agents.progress import state_block
    run = _run()
    run.evidence.record("pytest", True, "3 passed", 1)
    assert "overall PASSED" in state_block(run, 1)
    assert "overall STALE" in state_block(run, 4)


def test_the_progress_summary_carries_the_state_block_even_when_the_model_summary_fails(monkeypatch):
    import asyncio
    from app.llm.providers import ProviderError

    async def no_summary(*a, **k):
        raise ProviderError("down", "no model")
    monkeypatch.setattr(orchestrator.router, "complete", no_summary)
    monkeypatch.setattr(orchestrator, "_step", lambda *a, **k: "id")
    run = _run()
    run.evidence.record("pytest", False, "2 failed", 0)
    msgs = [{"role": "user", "content": "build it"}] + [
        {"role": "assistant" if i % 2 else "user", "content": f"step {i} " + "z" * 400} for i in range(12)]
    asyncio.run(orchestrator._summarize_progress(run, "x:y", msgs, 1, {}, {"role": "system", "content": ""}, 9999, 3))
    body = msgs[1]["content"]
    assert "[Task state" in body and "FAILED: pytest" in body


def test_working_memory_lists_files_a_command_made(tmp_path):
    import os
    from app.agents import workmem
    old = tmp_path / "old.txt"
    old.write_text("x", encoding="utf-8")
    os.utime(old, (1000, 1000))  # there long before the task
    (tmp_path / "node_modules").mkdir()
    (tmp_path / "node_modules" / "dep.js").write_text("x", encoding="utf-8")  # never listed
    run = _run()
    run.started = 5000
    (tmp_path / "package.json").write_text("{}", encoding="utf-8")  # made by "npm init" (no tool write)
    note = workmem.view(run, tmp_path, "no-such-session")
    assert "package.json" in note and "new or modified since this task began" in note
    assert "1 were there before" in note and "dep.js" not in note


def test_working_memory_stays_empty_without_files_of_the_chat(tmp_path):
    import os
    from app.agents import workmem
    f = tmp_path / "old.txt"
    f.write_text("x", encoding="utf-8")
    os.utime(f, (1000, 1000))
    run = _run()
    run.started = 5000
    assert workmem.view(run, tmp_path, "no-such-session") == ""


def test_the_project_tree_in_the_prompt_is_rebuilt_when_the_task_adds_files():
    src = open(orchestrator.__file__, encoding="utf-8").read()
    # Cloud models get the rebuilt tree; a local model keeps the task-start tree (its prompt-prefix cache) and sees
    # new files in the working-memory block at the tail of each request instead.
    assert "else len(set(ctx.files_changed))" in src and "topics, lean, tree_v)" in src
    assert "tree_v = 0 if not chat_only" in src  # H1: frozen for every model while it works on a task


def test_a_local_task_trims_only_past_three_quarters_of_its_window():
    local = orchestrator._budget({"current": 16384, "threshold": 80, "local": True})
    cloud = orchestrator._budget({"current": 16384, "threshold": 80})
    # The user's threshold counts locally too (the 75% cap made "80%" mean ~55% inside a task, 2026-12-09)
    assert local == cloud == 16384 * 0.80 - 16384 // 5
