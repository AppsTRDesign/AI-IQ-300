"""Fixes of the benchmark run 2 findings (2026-12-10). One test (or more) per finding number."""
import asyncio

from app.agents.stream_parser import ToolCall, join_split_edits, parse_tool, strip_param_tail
from app.tools.registry import TOOLS, ToolContext

NAMES = {"write_file", "edit_file", "run", "todo", "read_file"}

USERS = ('import sqlite3\n\n\ndef find_user(con, name):\n'
         '    rows = con.execute(f"select id from users where name = \'{name}\'").fetchall()\n'
         '    return rows\n')


def _tool(tmp_path, name, args, body="", text=None, file="users.py"):
    f = tmp_path / file
    if text is not None:
        f.write_text(text, encoding="utf-8")
    res = asyncio.run(TOOLS[name].fn(ToolContext("t", tmp_path, "full", asyncio.Event()), {"path": file, **args}, body))
    return res, (f.read_text(encoding="utf-8") if f.exists() else None)


# --- F1: native XML-dialect tail never reaches a file -----------------------------------------------------------------

def test_f1_bare_parameter_tail_is_lifted_not_written():
    raw = ('<tool name="write_file" path="tests/t.py">import x\n\ndef test():\n    assert 1\n</parameter>\n'
           '<parameter>\ncwd\nC:\\Users\\a\\appdata\\chat\\1\n</parameter>\n</tool>')
    c = parse_tool(raw, NAMES)
    assert c.name == "write_file" and c.args["path"] == "tests/t.py"
    assert c.body == "import x\n\ndef test():\n    assert 1\n"
    assert "parameter" not in c.body and c.args["cwd"].endswith("chat\\1")


def test_f1_equals_form_tail_and_lone_closer():
    c = parse_tool('<tool name="run" shell="cmd">python -m pytest -q</parameter>\n<parameter=cwd>.</parameter></tool>',
                   NAMES)
    assert c.body.strip() == "python -m pytest -q" and c.args["cwd"] == "."
    c = parse_tool('<tool name="write_file" path="a.py">x = 1\n</parameter></tool>', NAMES)
    assert c.body == "x = 1\n"


def test_f1_real_xml_content_is_untouched():
    xml = '<root>\n  <parameter name="a">1</parameter>\n</root>\n'
    assert strip_param_tail(xml) == (xml, {})
    tail = '<config>\n<parameter name="a">1</parameter>'
    assert strip_param_tail(tail) == (tail, {})  # balanced: the file's own element
    assert strip_param_tail("plain\n") == ("plain\n", {})


# --- F7: unquoted attribute values --------------------------------------------------------------------------------------

def test_f7_unquoted_attributes_are_a_call():
    c = parse_tool('<tool name=todo>[{"content": "a"}]</tool>', NAMES)
    assert c.name == "todo" and c.body.startswith("[")
    c = parse_tool("<tool name=run shell=python>print(1)</tool>", NAMES)
    assert c.name == "run" and c.args == {"shell": "python"} and c.body == "print(1)"
    c = parse_tool('<tool name="read_file" path=api/x.py/>', NAMES)
    assert c.name == "read_file" and c.args["path"] == "api/x.py"


def test_f1_write_file_never_writes_the_dialect_tail(tmp_path):
    res, text = _tool(tmp_path, "write_file", {}, "x = 1\n</parameter>\n<parameter>\ncwd\nC:/a\n</parameter>\n",
                      file="a.py")
    assert res.ok and text == "x = 1\n" and "not written" in res.output


# --- F2: a SEARCH-only half block is never applied as a deletion --------------------------------------------------------

def test_f2_search_only_half_changes_nothing(tmp_path):
    half = ('<<<<<<< SEARCH\ndef find_user(con, name):\n'
            '    rows = con.execute(f"select id from users where name = \'{name}\'").fetchall()\n')
    res, text = _tool(tmp_path, "edit_file", {}, half, USERS)
    assert not res.ok and text == USERS and "only the OLD text" in res.output


def test_f2_a_guess_that_drops_a_definition_is_refused(tmp_path):
    block = ('<<<<<<< SEARCH\ndef find_user(con, name):\n'
             '    rows = con.execute(f"select id from users where name = \'{name}\'").fetchall()\n'
             '    rows = con.execute("select id from users where name = ?", (name,)).fetchall()\n>>>>>>> REPLACE\n')
    res, text = _tool(tmp_path, "edit_file", {}, block, USERS)
    assert not res.ok and "def find_user" in text


def test_f2_a_real_missing_divider_pair_still_works(tmp_path):
    block = ('<<<<<<< SEARCH\n    return rows\n    return [r[0] for r in rows]\n>>>>>>> REPLACE\n')
    res, text = _tool(tmp_path, "edit_file", {}, block, USERS)
    assert res.ok and "return [r[0] for r in rows]" in text and "def find_user" in text


# --- F3: an edit that breaks the syntax is not saved --------------------------------------------------------------------

def test_f3_syntax_breaking_edit_is_not_saved(tmp_path):
    res, text = _tool(tmp_path, "edit_file", {"old": "def find_user(con, name):\n", "new": ""}, "", USERS)
    assert not res.ok and text == USERS and "Not saved" in res.output and "line" in res.output


def test_f3_a_broken_file_can_still_be_fixed_in_steps(tmp_path):
    broken = USERS.replace("def find_user(con, name):\n", "")
    res, text = _tool(tmp_path, "edit_file", {"old": "    return rows\n", "new": "    return list(rows)\n"}, "", broken)
    assert res.ok and "list(rows)" in text


# --- F4: one block split over two edit_file calls is joined -------------------------------------------------------------

def test_f4_split_block_is_joined(tmp_path):
    a = ToolCall("edit_file", {"path": "users.py"}, "<<<<<<< SEARCH\n    return rows\n")
    b = ToolCall("edit_file", {"path": "users.py"}, "=======\n    return list(rows)\n>>>>>>> REPLACE\n")
    r = ToolCall("run", {"shell": "cmd"}, "pytest")
    out = join_split_edits([a, b, r])
    assert len(out) == 2 and out[1] is r
    res, text = _tool(tmp_path, "edit_file", {}, out[0].body, USERS)
    assert res.ok and "return list(rows)" in text


def test_f4_two_whole_blocks_are_not_joined():
    a = ToolCall("edit_file", {"path": "u.py"}, "<<<<<<< SEARCH\na\n=======\nb\n>>>>>>> REPLACE")
    b = ToolCall("edit_file", {"path": "u.py"}, "<<<<<<< SEARCH\nc\n=======\nd\n>>>>>>> REPLACE")
    assert join_split_edits([a, b]) == [a, b]
    c = ToolCall("edit_file", {"path": "other.py"}, "=======\nx\n>>>>>>> REPLACE")
    a2 = ToolCall("edit_file", {"path": "u.py"}, "<<<<<<< SEARCH\na\n")
    assert len(join_split_edits([a2, c])) == 2  # another file: not one edit


# --- F5 / F6: old file snapshots and carried reasoning leave the history ------------------------------------------------

def test_f5_old_file_copy_is_dropped_from_history():
    from app.agents import history
    copy = "x = 1\n" * 400
    old = {"role": "user", "content": 'Tool results:\n<result tool="edit_file" ok="false">\nNot changed: SEARCH text not '
           f'found.\nCurrent content of a.py (copy SEARCH text exactly from here):\n{copy}\n</result>'}
    msgs = [{"role": "system", "content": "s"}, old] + [{"role": "user", "content": f"m{i}"} for i in range(8)]
    history.shrink_old_steps(msgs, 1)
    assert "x = 1\nx = 1" not in msgs[1]["content"] and "out of date" in msgs[1]["content"]
    assert "SEARCH text not found" in msgs[1]["content"]
    native = {"role": "tool", "name": "edit_file", "content": "Not changed.\nCurrent content of b.py (copy SEARCH text "
              f"exactly from here):\n{copy}"}
    msgs = [{"role": "system", "content": "s"}, native] + [{"role": "user", "content": f"m{i}"} for i in range(8)]
    history.shrink_old_steps(msgs, 1)
    assert len(msgs[1]["content"]) < 300 and "b.py" in msgs[1]["content"]


def test_f6_carried_reasoning_is_shortened_once_acted_on():
    from app.agents import history
    carry = {"role": "user", "content": history.CARRY_HEAD + "\n" + "I will write the file like this... " * 200}
    msgs = [{"role": "system", "content": "s"}, carry] + [{"role": "user", "content": f"m{i}"} for i in range(8)]
    history.shrink_old_steps(msgs, 1)
    assert len(msgs[1]["content"]) < 1500 and msgs[1]["content"].startswith(history.CARRY_HEAD)
    again = msgs[1]["content"]
    history.shrink_old_steps(msgs, 1)
    assert msgs[1]["content"] == again  # done once: prompt caches stay valid


def test_f6_stream_closed_mid_answer_is_an_error(monkeypatch):
    import pytest
    from app.llm import providers as pv
    events = [{"choices": [{"delta": {"reasoning_content": "thinking about the file " * 20}}]}]
    _transport(monkeypatch, events)
    p = pv.OpenAICompatProvider("nvidia", {"base_url": "https://integrate.api.nvidia.com/v1"}, pv.Capabilities())
    with pytest.raises(pv.ProviderError) as e:
        _stream(p, "nvidia/nemotron-3.5-super-vl-120b-a12b")
    assert e.value.code == "network" and "mid-answer" in str(e.value)
    ok = events + [{"choices": [{"delta": {"content": "done"}, "finish_reason": "stop"}]}, {"_done": True}]
    _transport(monkeypatch, ok)
    assert any(e.get("type") == "text" for e in _stream(p, "nvidia/nemotron-3.5-super-vl-120b-a12b"))


# --- F8: a file whose edits keep failing gets one clear way out ---------------------------------------------------------

def test_f8_fourth_failed_edit_of_a_file_asks_for_one_write_file():
    from types import SimpleNamespace
    from app.agents.tooling import edit_fail_note
    from app.tools.registry import ToolResult
    run = SimpleNamespace()
    out = [edit_fail_note(run, "edit_file", {"path": "a.py"}, ToolResult(False, "Not changed")).output for _ in range(6)]
    assert ["ONE write_file" in o for o in out] == [False, False, False, True, False, True]
    assert edit_fail_note(run, "edit_file", {"path": "b.py"}, ToolResult(True, "ok")).output == "ok"
    assert run.edit_fail_count == {"a.py": 6}


# --- F9: a native-preferring family gets native calls where arguments arrive whole --------------------------------------

def test_f9_nemotron_gets_native_tools_on_nvidia(monkeypatch):
    from app.llm import families, router
    monkeypatch.setattr(router, "_NO_NATIVE_TOOLS", set())
    monkeypatch.setattr(router, "_NO_NATIVE_TOOLS_FAILED", set())
    monkeypatch.setattr(router, "profile", lambda m: {})
    monkeypatch.setattr(router, "is_local", lambda m: False)

    class P:
        native_tools = True
    monkeypatch.setattr(router, "get_provider", lambda n: P())
    assert families.prefers_native("nvidia/nemotron-3.5-super-vl-120b-a12b")
    assert router.native_tools("nvidia:nvidia/nemotron-3.5-super-vl-120b-a12b", {})
    # a family without the preference keeps the text protocol where arguments do not stream
    assert not router.native_tools("nvidia:meta/llama-3.3-70b-instruct", {})
    # learned "sends calls at the end" does not switch it off; a real failure does
    router._NO_NATIVE_TOOLS.add("nvidia:*")
    assert router.native_tools("nvidia:nvidia/nemotron-3-ultra-550b-a55b", {})
    router._NO_NATIVE_TOOLS_FAILED.add("nvidia:nvidia/nemotron-3-ultra-550b-a55b")
    router._NO_NATIVE_TOOLS.add("nvidia:nvidia/nemotron-3-ultra-550b-a55b")
    assert not router.native_tools("nvidia:nvidia/nemotron-3-ultra-550b-a55b", {})


# --- F10: a changed Python file that does not compile holds the final answer ---------------------------------------------

def test_f10_broken_files_finds_python_that_does_not_compile(tmp_path):
    from app.tools.file_tools import broken_files
    (tmp_path / "ok.py").write_text("x = 1\n", encoding="utf-8")
    (tmp_path / "bad.py").write_text("def f(:\n    pass\n", encoding="utf-8")
    (tmp_path / "tsconfig.json").write_text("{ // comment\n}", encoding="utf-8")
    found = broken_files(tmp_path, ["ok.py", "bad.py", "tsconfig.json", "gone.py"])
    assert [f[0] for f in found] == ["bad.py"] and found[0][1] == 1


# --- F13: the trace keeps what a command printed -------------------------------------------------------------------------

def test_f13_trace_keeps_command_output_head_and_tail():
    from app.agents import trace
    out = "line\n" * 200 + "4 passed"
    ev = trace.events([{"t0": 1, "kind": "tool", "status": "done", "title": "run",
                        "data": {"tool": "run", "args": {"shell": "python"}, "command": "python -m pytest",
                                 "output": out}}], None)[0]
    assert ev["command"] == "python -m pytest" and ev["out_head"].startswith("line") and ev["out_tail"].endswith("4 passed")


# --- F14 / F17b / F23 / F28: the family drives the request, whichever host serves it -------------------------------------

def _transport(mp, events, headers=None, sent=None):
    from app.llm import providers as pv

    class R:
        status_code = 200

        def __init__(self):
            self.headers = headers or {}

    class C:
        def stream(self, method, url, json=None, headers=None):
            if sent is not None:
                sent.append(json)

            class S:
                async def __aenter__(s):
                    return R()

                async def __aexit__(s, *e):
                    return False
            return S()

    class Pool:
        def __init__(self, **k):
            pass

        async def __aenter__(self):
            return C()

        async def __aexit__(self, *e):
            return False

    async def sse(r):
        for e in events:
            yield e

    async def ok(*a, **k):
        return None
    mp.setattr(pv, "_sse", sse)
    mp.setattr(pv, "pooled", Pool)
    mp.setattr(pv, "_raise_for", ok)


_END = [{"choices": [{"delta": {"content": "ok"}, "finish_reason": "stop"}]}, {"_done": True}]
_TOOLS = [{"name": "run", "description": "d", "parameters": {"type": "object"}}]


def _stream(p, model, messages=None, opts=None):
    p.key = lambda **k: "k"

    async def go():
        return [e async for e in p.stream(model, messages or [{"role": "user", "content": "x"}], opts or {})]
    return asyncio.run(go())


def _body(mp, base, model, messages=None, opts=None, name="prov", headers=None):
    from app.llm import providers as pv
    sent = []
    _transport(mp, _END, headers=headers, sent=sent)
    events = _stream(pv.OpenAICompatProvider(name, {"base_url": base}, pv.Capabilities()), model, messages, opts)
    return sent[0], events


_LOOP = [{"role": "user", "content": "do it"},
         {"role": "assistant", "content": "", "reasoning": "I should run the tests",
          "tool_calls": [{"id": "c1", "name": "run", "arguments": {"shell": "cmd"}}]},
         {"role": "tool", "tool_call_id": "c1", "content": "ok"}]


def test_f14_reasoning_goes_back_by_family_not_by_host(monkeypatch):
    body, _ = _body(monkeypatch, "https://openrouter.ai/api/v1", "moonshotai/kimi-k2.6", _LOOP, {"tools": _TOOLS})
    assert body["messages"][1]["reasoning_content"] == "I should run the tests"
    body, _ = _body(monkeypatch, "https://openrouter.ai/api/v1", "minimax/minimax-m2", _LOOP, {"tools": _TOOLS})
    assert body["messages"][1]["content"].startswith("<think>I should run the tests</think>")
    body, _ = _body(monkeypatch, "https://api.together.xyz/v1", "meta-llama/Llama-3.3-70B-Instruct-Turbo", _LOOP,
                    {"tools": _TOOLS})
    assert "reasoning_content" not in body["messages"][1] and "_reasoning" not in body["messages"][1]


def test_f17b_qwen4_thinking_off_uses_its_effort_key(monkeypatch):
    body, _ = _body(monkeypatch, "https://integrate.api.nvidia.com/v1", "qwen/qwen4-35b-a3b", opts={"no_think": True})
    assert body["chat_template_kwargs"] == {"reasoning_effort": "off"}
    body, _ = _body(monkeypatch, "https://integrate.api.nvidia.com/v1", "qwen/qwen4-35b-a3b",
                    opts={"effort": "medium", "tools": _TOOLS})
    assert body["chat_template_kwargs"]["reasoning_effort"] == "high"  # alias: the template rejects "medium"
    assert body["chat_template_kwargs"]["preserve_thinking"] is True and "reasoning_effort" not in body


def test_f28_evren_thinking_off_is_the_documented_field(monkeypatch):
    body, _ = _body(monkeypatch, "https://evren.ssyz.org.tr/v1", "deepseek-v4.1-flash", opts={"no_think": True},
                    name="evren")
    assert body["thinking"] is False and body["chat_template_kwargs"] == {"thinking": False}


def test_f23_deepseek_think_tags_escaped_and_answer_limit(monkeypatch):
    msgs = [{"role": "user", "content": "explain the <think> tag"}]
    body, _ = _body(monkeypatch, "https://evren.ssyz.org.tr/v1", "deepseek-v4.1-flash", msgs, {"max_tokens": 512},
                    name="evren")
    assert "<think>" not in body["messages"][0]["content"] and body["max_tokens"] == 2048


def test_llama_nemotron_tools_turn_reasoning_off_by_system_line(monkeypatch):
    body, _ = _body(monkeypatch, "https://integrate.api.nvidia.com/v1", "nvidia/llama-3.3-nemotron-super-49b-v1.5",
                    [{"role": "system", "content": "S"}, {"role": "user", "content": "x"}], {"tools": _TOOLS})
    assert body["messages"][0]["content"].startswith("detailed thinking off")


# --- F26 / F29 / F30: EVREN headers and error codes ------------------------------------------------------------------------

def test_f26_routed_model_header_sets_the_family(monkeypatch):
    from app.llm import providers as pv
    pv.ROUTED.clear()
    _, events = _body(monkeypatch, "https://evren.ssyz.org.tr/v1", "auto", name="evren",
                      headers={"x-evren-routed-model": "qwen4-35b-a3b", "x-evren-images-dropped": "2"})
    assert {"type": "routed", "model": "qwen4-35b-a3b"} in events
    assert any(e.get("type") == "notice" and e.get("code") == "images_dropped" for e in events)
    body, _ = _body(monkeypatch, "https://evren.ssyz.org.tr/v1", "auto", opts={"no_think": True}, name="evren")
    assert body["chat_template_kwargs"] == {"reasoning_effort": "off"}  # the routed model's (Qwen4) own switch
    pv.ROUTED.clear()


def test_f29_evren_error_codes_map_to_actions():
    from app.llm.providers import classify_error
    assert classify_error(429, '{"error": {"code": "daily", "message": "limit"}}') == "quota"
    assert classify_error(429, '{"error": {"code": "fair_share", "message": "wait"}}') == "rate_limit"
    assert classify_error(503, '{"error": {"code": "auto_pool_exhausted"}}') == "overloaded"
    assert classify_error(403, '{"error": {"code": "terms_not_accepted"}}') == "terms"


def test_f30_images_over_the_cap_are_dropped_and_said(monkeypatch):
    from app.llm import providers as pv
    pv.MODEL_CAPS["evren:qwen-vl"] = {"max_images": 2}
    msgs = [{"role": "user", "content": "look", "images": ["a", "b", "c"]}]
    body, events = _body(monkeypatch, "https://evren.ssyz.org.tr/v1", "qwen-vl", msgs, name="evren")
    parts = body["messages"][0]["content"]
    assert sum(1 for p in parts if p["type"] == "image_url") == 2
    assert any(e.get("type") == "notice" for e in events)
    pv.MODEL_CAPS.pop("evren:qwen-vl", None)


# --- F15-F24: family table --------------------------------------------------------------------------------------------------

def test_family_table_2026_12():
    from app.llm import families as f
    assert f.family("nvidia:nvidia/nemotron-3.5-super-vl-120b-a12b")[0] == "nemotron"
    assert f.family("nvidia:nvidia/llama-3.3-nemotron-super-49b-v1.5")[0] == "llama-nemotron"
    assert f.family("x:nvidia/nemotron-3.5-bolt-e2b")[0] == "nemotron-bolt"
    assert f.family("ollama:gemma4:12b")[0] == "gemma4" and f.native_ok("gemma4:12b") is True
    assert f.family("ollama:gemma3:12b")[0] == "gemma" and f.native_ok("gemma3:12b") is False
    assert f.family("evren:qwen4-35b-a3b")[0] == "qwen4" and f.family("x:Qwen/Qwen3.6-27B")[0] == "qwen3.5"
    assert f.family("x:qwen/qwen3-coder-480b")[0] == "qwen-coder" and f.family("ollama:qwen3:8b")[0] == "qwen3"
    assert f.family("x:XiaomiMiMo/MiMo-V2-Flash")[0] == "mimo" and f.family("openai:gpt-6")[0] == "gpt-6"
    assert f.family("x:moonshotai/kimi-k3")[0] == "kimi-k3" and f.family("x:minimax/minimax-m3")[0] == "minimax-m3"
    assert f.sampling("qwen4-35b-a3b", thinking=False)["presence_penalty"] == 1.5
    r = f.resolve("auto", routed="qwen4-35b-a3b")
    assert r["family"] == "qwen4" and r["think_effort"]["off"] == "off" and r["reasoning_back"] == "field"
    assert f.resolve("unknown-x")["family"] == "" and f.frontier("openai:gpt-6")


# --- 25a / 25h: every family dialect reaches the same call (a fixture per dialect) --------------------------------------

DIALECTS = {
    "inkling": '<|content_invoke_tool_json|>{"name":"run", "args":{"shell":"cmd"}}<|end_message|>',
    "qwen_xml": "<tool_call>\n<function=run>\n<parameter=shell>\ncmd\n</parameter>\n</function>\n</tool_call>",
    "hermes": '<tool_call>{"name": "run", "arguments": {"shell": "cmd"}}</tool_call>',
    "glm": "<tool_call>run<arg_key>shell</arg_key><arg_value>cmd</arg_value></tool_call>",
    "kimi": '<|tool_call_begin|>functions.run:0<|tool_call_argument_begin|>{"shell": "cmd"}<|tool_call_end|>',
    "minimax": '<invoke name="run"><parameter name="shell">cmd</parameter></invoke>',
    "dsml": '<｜DSML｜invoke name="run"><｜DSML｜parameter name="shell" string="true">cmd</｜DSML｜parameter></｜DSML｜invoke>',
    "harmony": '<|channel|>commentary to=functions.run <|constrain|>json<|message|>{"shell": "cmd"}<|call|>',
    "gemma4": '<|tool_call>call:run{"shell": "cmd"}<tool_call|>',
    "tag": '<tool name="run" shell="cmd"></tool>',
}


def test_25a_every_family_dialect_parses_to_the_same_call():
    from app.llm import families
    used = {p.get("dialect") for _, _, p in families.FAMILIES if p.get("dialect")}
    for d in used - {"mistral", "llama", "pythonic"}:  # JSON-list / python-call dialects have their own tests
        assert d in DIALECTS, f"no fixture for dialect {d}"
    for d, raw in DIALECTS.items():
        c = parse_tool(raw, NAMES)
        assert c and c.name == "run" and (c.args.get("shell") == "cmd" or c.arguments.get("shell") == "cmd"), d


def test_22_gemini_thought_signature_goes_back_on_the_openai_layer():
    from app.llm import providers as pv
    out = pv.OpenAICompatProvider._messages([{"role": "assistant", "content": "", "tool_calls": [
        {"id": "c", "name": "run", "arguments": {}, "extra": {"google": {"thought_signature": "sig"}}}]}])
    assert out[0]["tool_calls"][0]["extra_content"] == {"google": {"thought_signature": "sig"}}


# --- 25b: one tool contract, read the same on the native and the text path ---------------------------------------------

def _all_tools():
    import app.agents.orchestrator  # noqa: F401 - registers every tool
    from app.tools.registry import TOOLS
    return TOOLS


def _sample(p: dict, quoted: bool):
    t = p.get("type")
    if t == "integer" or t == "number":
        return 3
    if t == "boolean":
        return True
    if t == "array":
        return ["a", 'b "c"']
    if t == "object":
        return {"k": 'v "w"'}
    if p.get("enum"):
        return p["enum"][0]
    return 'say "hi" now' if quoted else "x"


def test_25b_every_usage_line_is_a_valid_call_of_its_own_tool():
    tools = _all_tools()
    for t in tools.values():
        usage = t.usage.split("\n</tool>")[0] if "</tool>" not in t.usage else t.usage
        c = parse_tool(usage if "</tool>" in usage else usage + "</tool>", set(tools))
        assert c and c.name == t.name, t.name
        unknown = set(c.args) - set(t.params) - {"name", "type"}  # make_doc's type= is read from the path
        assert not unknown, (t.name, unknown)


def test_25b_native_arguments_survive_the_text_path():
    from app.agents.history import _tag_call
    from app.tools.registry import split_args
    tools = _all_tools()
    for t in tools.values():
        args = {k: _sample(p, True) for k, p in t.params.items()}
        if t.main and t.main in args and isinstance(args[t.main], str):
            args[t.main] = "line 1\nline \"2\"\n"
        want_args, want_body = split_args(t.name, args)
        c = parse_tool(_tag_call({"name": t.name, "arguments": args}), set(tools))
        assert c and c.name == t.name, t.name
        got = {k: v for k, v in c.args.items()}
        body, want = c.body or "", want_body
        if t.name != "write_file":  # a file's content is byte-exact; elsewhere the last line break means nothing
            body, want = body.rstrip("\n"), want.rstrip("\n")
        assert got == want_args and body == want, (t.name, got, want_args, body, want)


# --- 25f: arguments decoded once on both paths -------------------------------------------------------------------------

def test_25f_windows_path_in_native_json_is_not_a_cut_call():
    from app.llm.providers import _args
    raw = r'{"path": "C:\Users\a\x.py", "content": "print(1)\n"}'
    got = _args(raw)
    assert got["path"] == r"C:\Users\a\x.py" and got["content"] == "print(1)\n"
    assert "_raw" in _args(r'{"path": "C:\Users\a", "content": "cut her')  # a real cut stays a cut


def test_25f_whole_file_escaped_twice_is_decoded_once_but_data_is_kept():
    from app.tools.registry import split_args
    _all_tools()
    one_line = r'import os\n\ndef main():\n    print(\"hi\")\n\nmain()\n' + "# pad " * 10
    _, body = split_args("write_file", {"path": "a.py", "content": one_line})
    assert body.startswith('import os\n\ndef main():\n    print("hi")')
    data = r'{"a": "x\ny", "b": "p\nq", "c": "0123456789012345678901234567890123456789012345678901234567890"}'
    assert split_args("write_file", {"path": "d.json", "content": data})[1] == data


# --- 25g: the MCP server a request is about comes as native functions with its own schema ------------------------------

def test_25g_mcp_tools_of_the_named_server_are_native_functions(monkeypatch):
    import json
    from app import mcp_client
    from app.agents.tooling import mcp_route
    tools = [("github", {"name": "search_repositories", "description": "Search repos. More text.",
                         "inputSchema": {"type": "object", "properties": {"query": {"type": "string"}},
                                         "required": ["query"]}}),
             ("github", {"name": "bad.name", "inputSchema": {}}),
             ("notion", {"name": "search", "inputSchema": {}})]
    monkeypatch.setattr(mcp_client, "available_tools", lambda: tools)
    monkeypatch.setattr(mcp_client, "hidden_servers", lambda: set())
    monkeypatch.setattr(mcp_client, "named_servers", lambda r: ["github"] if "github" in r.lower() else [])
    monkeypatch.setattr(mcp_client, "servers_cfg", lambda: {"github": {}, "notion": {}})
    specs = mcp_client.native_specs("GitHub depolarımı listele")
    assert [s["name"] for s in specs] == ["github__search_repositories"]  # named server only, valid names only
    assert specs[0]["parameters"]["required"] == ["query"] and specs[0]["description"].startswith("[MCP github]")
    assert mcp_client.native_specs("merhaba") == []  # nothing named: the generic mcp tool, as before
    name, args, _ = mcp_route("github__search_repositories", {"query": "ai iq"}, "")
    assert name == "mcp" and args["server"] == "github" and json.loads(args["arguments"]) == {"query": "ai iq"}


# --- 20: OpenAI's Responses API when Chat Completions refuses tools -------------------------------------------------------

def test_20_responses_api_fallback_when_chat_completions_refuses_tools(monkeypatch):
    from app.llm import providers as pv
    sent = []

    class R:
        status_code = 200
        headers = {}

        def __init__(self, url):
            self.url = url

    class C:
        def stream(self, method, url, json=None, headers=None):
            sent.append((url, json))

            class S:
                async def __aenter__(s):
                    return R(url)

                async def __aexit__(s, *e):
                    return False
            return S()

    class Pool:
        def __init__(self, **k):
            pass

        async def __aenter__(self):
            return C()

        async def __aexit__(self, *e):
            return False

    async def raise_for(r, name):
        if r.url.endswith("/chat/completions"):
            raise pv.ProviderError("bad_request", "openai · HTTP 400: Function tools with reasoning_effort are not "
                                                  "supported for gpt-5.5 in /v1/chat/completions. Please use /v1/responses.")

    async def sse(r):
        for e in [{"type": "response.output_item.added", "output_index": 0,
                   "item": {"type": "function_call", "call_id": "call_1", "name": "run"}},
                  {"type": "response.function_call_arguments.delta", "output_index": 0, "delta": '{"shell": '},
                  {"type": "response.function_call_arguments.delta", "output_index": 0, "delta": '"cmd"}'},
                  {"type": "response.completed", "response": {"usage": {"input_tokens": 10, "output_tokens": 5}}}]:
            yield e
    monkeypatch.setattr(pv, "pooled", Pool)
    monkeypatch.setattr(pv, "_raise_for", raise_for)
    monkeypatch.setattr(pv, "_sse", sse)
    pv.RESPONSES_API.clear()
    p = pv.OpenAICompatProvider("openai", {"base_url": "https://api.openai.com/v1"}, pv.Capabilities())
    msgs = [{"role": "system", "content": "S"}] + _LOOP
    events = _stream(p, "gpt-5.5", msgs, {"tools": _TOOLS, "effort": "high"})
    call = next(e for e in events if e["type"] == "tool_call")
    assert call["name"] == "run" and call["arguments"] == {"shell": "cmd"} and call["id"] == "call_1"
    url, body = sent[-1]
    assert url.endswith("/responses") and body["instructions"] == "S" and body["reasoning"]["effort"] == "high"
    assert body["tools"][0]["name"] == "run" and {"type": "function_call_output", "call_id": "c1", "output": "ok"} in body["input"]
    assert "openai:gpt-5.5" in pv.RESPONSES_API  # learned: the next request goes there directly
    sent.clear()
    _stream(p, "gpt-5.5", msgs, {"tools": _TOOLS})
    assert len(sent) == 1 and sent[0][0].endswith("/responses")
    pv.RESPONSES_API.clear()


# --- 27: per-model info from any cloud server that offers /models/{id} ----------------------------------------------------

def test_27_model_info_from_models_endpoint_is_read_once(monkeypatch):
    from app.llm import providers as pv
    calls = []

    class Resp:
        status_code = 200

        def json(self):
            return {"id": "m", "context_length": 65536, "default_max_output_tokens": 8192,
                    "capabilities": {"tools": True, "vision": False, "max_images_per_request": 4}}

    class C:
        async def get(self, url, headers=None):
            calls.append(url)
            return Resp()

    class Pool:
        def __init__(self, **k):
            pass

        async def __aenter__(self):
            return C()

        async def __aexit__(self, *e):
            return False

    async def base(self, model):
        return {"context": None}
    monkeypatch.setattr(pv, "pooled", Pool)
    monkeypatch.setattr(pv.Provider, "model_info", base)
    pv.MODEL_CAPS.pop("gw:m", None)
    p = pv.OpenAICompatProvider("gw", {"base_url": "https://gw.example/v1"}, pv.Capabilities())
    p.key = lambda **k: "k"
    info = asyncio.run(p.model_info("m"))
    info2 = asyncio.run(p.model_info("m"))
    assert info["context"] == 65536 and info["max_output"] == 8192 and info["max_images"] == 4 and info == info2
    assert calls == ["https://gw.example/v1/models/m"]
    pv.MODEL_CAPS.pop("gw:m", None)


# --- 25h: family x path x mode matrix (mock provider) ---------------------------------------------------------------------

SAMPLE_MODELS = {  # one real id per family entry that changes a request
    "deepseek-v3": "deepseek-ai/DeepSeek-V3.2", "qwen4": "qwen/qwen4-35b-a3b", "qwen3.5": "Qwen/Qwen3.6-27B",
    "qwen3": "Qwen/Qwen3-235B-A22B", "qwen-coder": "qwen/qwen3-coder-480b-a35b-instruct", "glm": "zai-org/GLM-5.3",
    "kimi": "moonshotai/kimi-k2.6", "kimi-k3": "moonshotai/kimi-k3", "minimax": "minimax/minimax-m2",
    "minimax-m3": "minimax/minimax-m3", "mimo": "XiaomiMiMo/MiMo-V2.6-Pro", "gpt-oss": "openai/gpt-oss-120b",
    "gemma4": "google/gemma-4-31b-it", "nemotron": "nvidia/nemotron-3.5-super-vl-120b-a12b",
    "llama-nemotron": "nvidia/llama-3.3-nemotron-super-49b-v1.5", "llama": "meta/llama-3.3-70b-instruct",
}


def test_25h_family_matrix_on_a_template_server(monkeypatch):
    from app.llm import families
    for fam_name, model in SAMPLE_MODELS.items():
        prof = families.resolve(model)
        assert prof["family"] == fam_name, (model, prof["family"])
        for native in (True, False):
            opts = {"tools": _TOOLS} if native else {}
            body, _ = _body(monkeypatch, "https://integrate.api.nvidia.com/v1", model, _LOOP, opts)
            tool_turn = body["messages"][1]
            back = prof["reasoning_back"] if native else None
            # reasoning goes back only on native tool turns of the families that need it, in their own form
            assert ("reasoning_content" in tool_turn or "reasoning" in tool_turn) == (back == "field"), (fam_name, native)
            assert str(tool_turn.get("content") or "").startswith("<think>") == (back == "content_think"), fam_name
            assert ("tools" in body) == native
        off, _ = _body(monkeypatch, "https://integrate.api.nvidia.com/v1", model, opts={"no_think": True})
        if prof["think_line"]:
            assert off["messages"][0]["content"].startswith("detailed thinking off"), fam_name
        elif prof["always_thinks"]:
            assert "chat_template_kwargs" not in off, fam_name  # no switch to send
        elif prof["think_effort"] and prof["think_effort"].get("off"):
            assert off["chat_template_kwargs"] == {prof["think_effort"]["key"]: prof["think_effort"]["off"]}, fam_name
        elif prof["think_key"]:
            assert off["chat_template_kwargs"] == {prof["think_key"]: False}, fam_name


def test_25h_switch_mid_task_native_history_reads_back_on_the_text_path():
    from app.agents.history import _for_model
    import app.agents.orchestrator  # noqa: F401
    from app.tools.registry import TOOLS
    hist = [{"role": "user", "content": "go"},
            {"role": "assistant", "content": "", "by": "nvidia:a", "reasoning": "plan",
             "tool_calls": [{"id": "c1", "name": "write_file", "extra": {"sig": 1},
                             "arguments": {"path": 'say "x".py', "content": "print(1)\n"}}]},
            {"role": "tool", "tool_call_id": "c1", "name": "write_file", "content": "Wrote it."}]
    as_text = _for_model(hist, "ollama:qwen3:8b", native=False)
    assert not any(m.get("tool_calls") or m["role"] == "tool" for m in as_text)
    tag = next(m["content"] for m in as_text if m["role"] == "assistant")
    c = parse_tool(tag[tag.index("<tool"):tag.index("</tool>") + 7], set(TOOLS))
    assert c.name == "write_file" and c.args["path"] == 'say "x".py' and c.body == "print(1)\n"
    native_other = _for_model(hist, "openai:gpt-5", native=True)
    assert "extra" not in native_other[1]["tool_calls"][0]  # another model's signature is never sent


# --- 25c / 25d: prompt and skills follow the protocol and the family ------------------------------------------------------

def test_25d_skills_name_tools_and_arguments_never_one_protocol():
    from app.agents import catalog
    for name, skill in catalog.skills().items():
        text = str(skill.get("body") or skill.get("prompt") or "")
        assert "<tool " not in text and "<<<<<<< SEARCH" not in text, name  # readable on the native and text path


def test_25c_prompt_follows_protocol_and_family(tmp_path):
    from app.agents.prompting import _system_prompt
    native, _ = _system_prompt("default", tmp_path, "a25c0000", None, [], None, True, "qwen3.6-27b", "en")
    text, _ = _system_prompt("default", tmp_path, "a25c0000", None, [], None, False, "qwen3.6-27b", "en")
    assert "SEARCH/REPLACE" not in native and "old = a few exact lines" in native
    assert "never your own call format" in text and "Qwen3-Coder XML" in text
    plain, _ = _system_prompt("default", tmp_path, "a25c0000", None, [], None, False, "claude-sonnet-5-5", "en")
    assert "never your own call format" not in plain
