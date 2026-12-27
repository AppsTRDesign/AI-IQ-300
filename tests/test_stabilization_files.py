"""Stabilization round 2026-12-06, section 1 (file tools, every provider): a read refused after its text was cut
from the history, kept reads destroyed by context relief, line ranges in other forms read from line 1, team reads cut
in the middle, a write cut by the output limit run as if whole, appends that skipped the syntax check."""
import asyncio
import json

import pytest

from app.agents import history, tooling
from app.agents.runstate import Run
from app.tools.file_tools import line_range
from app.tools.registry import TOOLS, ToolContext


@pytest.fixture
def quiet(monkeypatch):
    monkeypatch.setattr(tooling, "_emit", lambda *a, **k: None)


def ctx(tmp_path):
    return ToolContext("t", tmp_path, "full", asyncio.Event())


def once(run, c, name, args, body=""):
    return asyncio.run(tooling._run_tool_once(run, c, name, args, body))


# ------------------------------------------------------------------------------------------------ re-read refusal
def test_same_read_is_refused_only_while_its_result_is_whole(tmp_path, quiet):
    (tmp_path / "style.css").write_text("a { color: red }\n", encoding="utf-8")
    run, c = Run(id="r", session={"id": "s"}), ctx(tmp_path)
    assert "color: red" in once(run, c, "read_file", {"path": "style.css"}).output
    again = once(run, c, "read_file", {"path": "style.css"})
    assert again.ok and "color: red" not in again.output  # nothing changed, result still in history: no fault, only not sent twice
    run.ctx_epoch += 1  # the history was trimmed / summarized: the earlier text is gone
    res = once(run, c, "read_file", {"path": "style.css"})
    assert res.ok and "color: red" in res.output


def test_a_skill_can_be_loaded_again_after_its_text_was_trimmed(tmp_path, quiet):
    run = Run(id="r", session={"id": "s"})
    key = f"use_skill:{json.dumps({'name': 'x'}, sort_keys=True)}:"
    run.seen.add(f"{key}@0")
    assert "already ran this exact call" in once(run, ctx(tmp_path), "use_skill", {"name": "x"}).output
    run.ctx_epoch = 1
    assert "already ran this exact call" not in once(run, ctx(tmp_path), "use_skill", {"name": "x"}).output


def test_shrinking_old_reads_reports_that_lookups_were_lost():
    msgs = [{"role": "user", "content": "task"}]
    for i in range(4):
        msgs.append({"role": "assistant", "content": "", "tool_calls": [
            {"id": f"r{i}", "name": "read_file", "arguments": {"path": f"f{i}.py"}}]})
        msgs.append({"role": "tool", "tool_call_id": f"r{i}", "name": "read_file", "content": "x" * 30000})
    msgs += [{"role": "user", "content": "go"}] * 8
    assert history.shrink_old_steps(msgs, 1, keep_reads=8000) > 0  # not all four fit the read budget
    assert history.shrink_old_steps(msgs, 1, keep_reads=8000) == 0  # already shortened: nothing new lost


# ------------------------------------------------------------------------------------------- kept reads on relief
def test_context_relief_keeps_the_newest_unchanged_reads():
    css = "c" * 5000
    msgs = [{"role": "user", "content": "task"},
            {"role": "assistant", "content": "", "tool_calls": [
                {"id": "r", "name": "read_file", "arguments": {"path": "a.css"}}]},
            {"role": "tool", "tool_call_id": "r", "name": "read_file", "content": css},
            {"role": "assistant", "content": "", "tool_calls": [
                {"id": "x", "name": "run", "arguments": {"command": "ls"}}]},
            {"role": "tool", "tool_call_id": "x", "name": "run", "content": "o" * 5000}]
    msgs += [{"role": "user", "content": "go"}] * 4
    assert history.shrink_messages(msgs, keep_last=4, keep_reads=40000)
    assert msgs[2]["content"] == css  # the read stays whole
    assert len(msgs[4]["content"]) < 2000  # the command output is clipped


def test_context_relief_keeps_reads_in_text_protocol_results():
    body = "r" * 5000
    msgs = [{"role": "user", "content": "task"},
            {"role": "assistant", "content": '<tool name="read_file" path="a.py"></tool>'},
            {"role": "user", "content": f'Tool results:\n<result tool="read_file" ok="true">\n{body}\n</result>'}]
    msgs += [{"role": "user", "content": "go"}] * 4
    history.shrink_messages(msgs, keep_last=4, keep_reads=40000)
    assert body in msgs[2]["content"]


# ------------------------------------------------------------------------------------------------------ line ranges
@pytest.mark.parametrize("given", ["40-120", "40:120", "40..120", "L40-L120", "40 - 120", "40–120", "40 to 120"])
def test_line_range_forms(given):
    assert line_range({"path": "a", "lines": given})["lines"] == "40-120"


def test_unknown_line_range_is_an_error_not_line_1(tmp_path):
    (tmp_path / "a.py").write_text("\n".join(f"l{i}" for i in range(200)), encoding="utf-8")
    res = asyncio.run(TOOLS["read_file"].fn(ctx(tmp_path), {"path": "a.py", "lines": "middle part"}, ""))
    assert not res.ok and "40-120" in res.output


def test_read_from_a_start_line(tmp_path):
    # a file bigger than half a read (a small file comes whole whatever range is asked, see test_stabilization_reads)
    (tmp_path / "a.py").write_text("\n".join(f"l{i} " + "x" * 80 for i in range(1, 201)), encoding="utf-8")
    res = asyncio.run(TOOLS["read_file"].fn(ctx(tmp_path), {"path": "a.py", "lines": "L150"}, ""))
    assert res.ok and res.output.splitlines()[1].startswith("l150 ")


# ------------------------------------------------------------------------------------------------------- team reads
def test_team_member_reads_come_in_pages_with_the_next_range(tmp_path):
    from app.agents import team
    (tmp_path / "big.py").write_text("\n".join(f"line_{i:05d} = {i}" for i in range(2000)), encoding="utf-8")
    c = ctx(tmp_path)
    c.read_limit = team.MEMBER_READ
    res = asyncio.run(TOOLS["read_file"].fn(c, {"path": "big.py"}, ""))
    assert len(res.output) < 4000 and "omitted" not in res.output and "the rest: read_file lines=" in res.output


# ---------------------------------------------------------------------------------------------------------- appends
def test_an_append_that_breaks_the_file_reports_a_syntax_error(tmp_path):
    (tmp_path / "m.py").write_text("def a():\n    return 1\n", encoding="utf-8")
    res = asyncio.run(TOOLS["write_file"].fn(ctx(tmp_path), {"path": "m.py", "append": "true"},
                                             "def b(:\n    return 2\n"))
    assert res.ok and "SYNTAX ERROR -" in res.output


def test_an_append_that_completes_the_file_has_no_error(tmp_path):
    (tmp_path / "m.py").write_text("def a():\n    return 1\n", encoding="utf-8")
    res = asyncio.run(TOOLS["write_file"].fn(ctx(tmp_path), {"path": "m.py", "append": "true"},
                                             "def b():\n    return 2\n"))
    assert res.ok and "SYNTAX ERROR" not in res.output


# ----------------------------------------------------------------------------------------- write cut by the limit
def test_a_text_write_cut_by_the_output_limit_is_not_run_as_whole(monkeypatch):
    """The provider reports the cut (finish_reason length): the unclosed write must not be closed and executed."""
    from app.agents import streaming
    from app.llm import router

    async def fake_stream(model, messages, opts, cancel=None, **_):
        yield {"type": "text", "text": '<tool name="write_file" path="big.py">def a():\n    return 1\ndef b(\n'}
        yield {"type": "truncated", "name": ""}
    monkeypatch.setattr(router, "stream_chat", fake_stream)
    monkeypatch.setattr(streaming, "_emit", lambda *a, **k: None)
    monkeypatch.setattr(streaming, "_step", lambda *a, **k: 1)
    run = Run(id="r", session={"id": "s"})
    raw, tags, calls = asyncio.run(streaming._stream_turn(run, "mock:x", [{"role": "user", "content": "x"}], [],
                                                          {"tools": False}))
    assert tags == [] and run.truncated and run.truncated.get("name") == "write_file"
    assert run.partial_tag.startswith('<tool name="write_file"')


# ------------------------------------------------------------------------------- staged partial writes (addendum 1)
WORKING = "".join(f"def f{i}():\n    return {i}\n\n" for i in range(60))


def _cut(tmp_path, content, append=False, path="app.py"):
    from app.agents.continuity import save_partial
    return save_partial(tmp_path, "write_file", {"path": path, "content": content}, append)


def test_a_cut_rewrite_never_touches_the_working_file(tmp_path):
    from app.tools import staging
    (tmp_path / "app.py").write_text(WORKING, encoding="utf-8")
    rewrite = "".join(f"def g{i}():\n    return {i}\n\n" for i in range(90))[:3000]  # longer than half, cut
    assert _cut(tmp_path, "def f0():\n    return 0\n\n" + rewrite)[2] == "staged"
    assert (tmp_path / "app.py").read_text(encoding="utf-8") == WORKING
    assert staging.pending(tmp_path)[0]["path"] == "app.py"


def test_the_continuation_commits_base_part_and_rest_atomically(tmp_path):
    from app.tools import staging
    (tmp_path / "app.py").write_text(WORKING, encoding="utf-8")
    part = "".join(f"def h{i}():\n    return {i}\n\n" for i in range(20))
    _cut(tmp_path, part, append=True)
    res = asyncio.run(TOOLS["write_file"].fn(ctx(tmp_path), {"path": "app.py", "append": "true"}, "def last():\n    return 1\n"))
    text = (tmp_path / "app.py").read_text(encoding="utf-8")
    assert res.ok and text.startswith(WORKING) and part in text and text.endswith("def last():\n    return 1\n")
    assert staging.pending(tmp_path) == []


def test_a_target_changed_after_the_cut_is_not_overwritten(tmp_path):
    (tmp_path / "app.py").write_text(WORKING, encoding="utf-8")
    _cut(tmp_path, "".join(f"def h{i}():\n    return {i}\n\n" for i in range(20)), append=True)
    (tmp_path / "app.py").write_text(WORKING + "x = 1\n", encoding="utf-8")  # someone changed it meanwhile
    res = asyncio.run(TOOLS["write_file"].fn(ctx(tmp_path), {"path": "app.py", "append": "true"}, "y = 2\n"))
    assert not res.ok and (tmp_path / "app.py").read_text(encoding="utf-8") == WORKING + "x = 1\n"


def test_a_tampered_stage_is_not_committed(tmp_path):
    from app.tools import staging
    (tmp_path / "app.py").write_text(WORKING, encoding="utf-8")
    _cut(tmp_path, "".join(f"def h{i}():\n    return {i}\n\n" for i in range(20)), append=True)
    staging.stage_file(tmp_path, "app.py").write_text("garbage\n", encoding="utf-8")  # hash no longer matches
    res = asyncio.run(TOOLS["write_file"].fn(ctx(tmp_path), {"path": "app.py", "append": "true"}, "y = 2\n"))
    assert not res.ok and (tmp_path / "app.py").read_text(encoding="utf-8") == WORKING


def test_a_second_cut_joins_the_staged_parts(tmp_path):
    from app.tools import staging
    one = "".join(f"def a{i}():\n    return {i}\n\n" for i in range(15))
    two = "".join(f"def b{i}():\n    return {i}\n\n" for i in range(15))
    _cut(tmp_path, one, path="new.py")
    _cut(tmp_path, two, append=True, path="new.py")
    assert not (tmp_path / "new.py").exists() and staging.load(tmp_path, "new.py")["text"] == one + two


def test_starting_the_file_over_drops_the_stage(tmp_path):
    from app.tools import staging
    (tmp_path / "app.py").write_text(WORKING, encoding="utf-8")
    _cut(tmp_path, "".join(f"def h{i}():\n    return {i}\n\n" for i in range(20)), append=True)
    fresh = WORKING + "def extra():\n    return 9\n"
    c = ctx(tmp_path)
    asyncio.run(TOOLS["write_file"].fn(c, {"path": "app.py"}, fresh))  # R3: refused once (given file, not read)
    res = asyncio.run(TOOLS["write_file"].fn(c, {"path": "app.py"}, fresh))
    assert res.ok and (tmp_path / "app.py").read_text(encoding="utf-8") == fresh and staging.pending(tmp_path) == []


def test_a_closing_tag_of_an_element_opened_earlier_is_kept():
    from app.tools.file_tools import repair_seam
    old = "<html>\n<body>\n" + "<p>x</p>\n" * 30
    assert repair_seam(old, "</body>\n</html>\n") == "</body>\n</html>\n"
    fixed = repair_seam("<table><tr><td>a</td></tr>\n", "content</h2>\n<p>b</p>\n")
    assert "content" not in fixed and fixed.endswith("<p>b</p>\n")  # a fragment of a tag never opened still goes
