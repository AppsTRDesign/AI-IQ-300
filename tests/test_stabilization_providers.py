"""Stabilization round 2026-12-06, section 10 (provider regression, addendum 11): the same scenarios through the four
provider paths - OpenAI-compatible, Anthropic, Gemini, Ollama. Each must: stream text, deliver a complete tool call
with parsed arguments, report a cut at the output limit as 'truncated' (never as a finished answer), report usage,
and (where the protocol streams arguments) hand the argument pieces to the loop checks with index + delta."""
import asyncio
import json

import pytest

from app.llm import providers as pv


class _Resp:
    status_code = 200

    def __init__(self, lines):
        self._lines = lines

    async def aiter_lines(self):
        for ln in self._lines:
            yield ln


def _transport(mp, sse_events=(), lines=()):
    class FakeClient:
        def stream(self, method, url, json=None, headers=None):
            class C:
                async def __aenter__(s):
                    return _Resp(list(lines))

                async def __aexit__(s, *e):
                    return False
            return C()

    class Pool:
        def __init__(self, **k):
            pass

        async def __aenter__(self):
            return FakeClient()

        async def __aexit__(self, *e):
            return False

    async def fake_sse(r):
        for e in sse_events:
            yield e

    async def ok(*a, **k):
        return None
    mp.setattr(pv, "_sse", fake_sse)
    mp.setattr(pv, "pooled", Pool)
    mp.setattr(pv, "_raise_for", ok)


def _run(p, model, opts=None):
    p.key = lambda **k: "k"

    async def go():
        return [e async for e in p.stream(model, [{"role": "user", "content": "x"}], opts or {})]
    return asyncio.run(go())


def _openai(mp, events):
    _transport(mp, sse_events=events)
    return _run(pv.OpenAICompatProvider("nvidia", {"base_url": "https://integrate.api.nvidia.com/v1"}, pv.Capabilities()),
                "nvidia/nemotron-3.5-super-vl-120b-a12b", {"tools": [{"name": "write_file", "description": "d",
                                                                      "parameters": {"type": "object"}}]})


def _anthropic(mp, events):
    _transport(mp, sse_events=events)
    return _run(pv.AnthropicProvider("anthropic", {"base_url": "https://api.anthropic.com/v1"}, pv.Capabilities()),
                "claude-sonnet-4-20250514")


def _gemini(mp, events):
    _transport(mp, sse_events=events)
    return _run(pv.GeminiProvider("gemini", {"base_url": "https://generativelanguage.googleapis.com/v1beta"},
                                  pv.Capabilities()), "gemini-2.5-pro")


def _ollama(mp, lines):
    _transport(mp, lines=[json.dumps(x) for x in lines])
    return _run(pv.OllamaProvider("ollama", {"base_url": "http://localhost:11434"}, pv.Capabilities()), "qwen2.5-coder:7b")


def _types(out):
    return [e["type"] for e in out]


def _text(out):
    return "".join(e["text"] for e in out if e["type"] == "text")


# ---- text + usage

def test_text_and_usage_on_every_path(monkeypatch):
    o = _openai(monkeypatch, [{"choices": [{"delta": {"content": "Hel"}}]}, {"choices": [{"delta": {"content": "lo"},
                              "finish_reason": "stop"}]}, {"choices": [], "usage": {"prompt_tokens": 10, "completion_tokens": 2}}])
    a = _anthropic(monkeypatch, [{"type": "message_start", "message": {"usage": {"input_tokens": 10}}},
                                 {"type": "content_block_delta", "index": 0, "delta": {"type": "text_delta", "text": "Hello"}},
                                 {"type": "message_delta", "delta": {"stop_reason": "end_turn"}, "usage": {"output_tokens": 2}}])
    g = _gemini(monkeypatch, [{"candidates": [{"content": {"parts": [{"text": "Hello"}]}, "finishReason": "STOP"}],
                               "usageMetadata": {"promptTokenCount": 10, "candidatesTokenCount": 2}}])
    l = _ollama(monkeypatch, [{"message": {"content": "Hel"}}, {"message": {"content": "lo"}, "done": True,
                               "done_reason": "stop", "prompt_eval_count": 10, "eval_count": 2}])
    for out in (o, a, g, l):
        assert _text(out) == "Hello" and "usage" in _types(out) and "truncated" not in _types(out)
        assert _types(out)[-1] == "done"


# ---- a cut at the output limit is never a finished answer

def test_a_cut_at_the_output_limit_is_truncated_on_every_path(monkeypatch):
    o = _openai(monkeypatch, [{"choices": [{"delta": {"content": "half"}, "finish_reason": "length"}]}])
    a = _anthropic(monkeypatch, [{"type": "content_block_delta", "index": 0, "delta": {"type": "text_delta", "text": "half"}},
                                 {"type": "message_delta", "delta": {"stop_reason": "max_tokens"}}])
    g = _gemini(monkeypatch, [{"candidates": [{"content": {"parts": [{"text": "half"}]}, "finishReason": "MAX_TOKENS"}]}])
    l = _ollama(monkeypatch, [{"message": {"content": "half"}, "done": True, "done_reason": "length"}])
    for out in (o, a, g, l):
        cut = [e for e in out if e["type"] == "truncated"]
        assert cut and cut[0]["reason"] == "length", out


# ---- tool calls

def test_a_complete_tool_call_on_every_native_path(monkeypatch):
    o = _openai(monkeypatch, [
        {"choices": [{"delta": {"tool_calls": [{"index": 0, "id": "c1", "function": {"name": "write_file", "arguments": '{"path": '}}]}}]},
        {"choices": [{"delta": {"tool_calls": [{"index": 0, "function": {"arguments": '"a.py", "content": "x=1"}'}}]},
                      "finish_reason": "tool_calls"}]}])
    a = _anthropic(monkeypatch, [
        {"type": "content_block_start", "index": 0, "content_block": {"type": "tool_use", "id": "c1", "name": "write_file"}},
        {"type": "content_block_delta", "index": 0, "delta": {"type": "input_json_delta", "partial_json": '{"path": "a.py", '}},
        {"type": "content_block_delta", "index": 0, "delta": {"type": "input_json_delta", "partial_json": '"content": "x=1"}'}},
        {"type": "content_block_stop", "index": 0}])
    l = _ollama(monkeypatch, [{"message": {"tool_calls": [{"function": {"name": "write_file",
                                                                        "arguments": {"path": "a.py", "content": "x=1"}}}]},
                               "done": True, "done_reason": "stop"}])
    for out in (o, a, l):
        calls = [e for e in out if e["type"] == "tool_call"]
        assert len(calls) == 1 and calls[0]["name"] == "write_file"
        assert calls[0]["arguments"] == {"path": "a.py", "content": "x=1"}


def test_streamed_arguments_reach_the_loop_checks_with_index_and_delta(monkeypatch):
    o = _openai(monkeypatch, [
        {"choices": [{"delta": {"tool_calls": [{"index": 0, "id": "c1", "function": {"name": "write_file", "arguments": '{"pa'}}]}}]},
        {"choices": [{"delta": {"tool_calls": [{"index": 0, "function": {"arguments": 'th": "a.py"}'}}]}, "finish_reason": "tool_calls"}]}])
    a = _anthropic(monkeypatch, [
        {"type": "content_block_start", "index": 2, "content_block": {"type": "tool_use", "id": "c1", "name": "write_file"}},
        {"type": "content_block_delta", "index": 2, "delta": {"type": "input_json_delta", "partial_json": '{"pa'}},
        {"type": "content_block_delta", "index": 2, "delta": {"type": "input_json_delta", "partial_json": 'th": "a.py"}'}},
        {"type": "content_block_stop", "index": 2}])
    for out in (o, a):
        pieces = [e for e in out if e["type"] in ("tool_call_start", "tool_call_progress")]
        assert all("index" in e for e in pieces) and "".join(e.get("delta", "") for e in pieces) == '{"path": "a.py"}'


def test_a_tool_call_cut_mid_arguments_is_never_run(monkeypatch):
    o = _openai(monkeypatch, [{"choices": [{"delta": {"tool_calls": [{"index": 0, "id": "c1", "function": {
        "name": "write_file", "arguments": '{"path": "a.py", "content": "def f(:'}}]}, "finish_reason": "length"}]}])
    a = _anthropic(monkeypatch, [
        {"type": "content_block_start", "index": 0, "content_block": {"type": "tool_use", "id": "c1", "name": "write_file"}},
        {"type": "content_block_delta", "index": 0, "delta": {"type": "input_json_delta", "partial_json": '{"path": "a.py", "con'}},
        {"type": "message_delta", "delta": {"stop_reason": "max_tokens"}}])
    for out in (o, a):
        assert not [e for e in out if e["type"] == "tool_call"]
        assert [e for e in out if e["type"] == "truncated" and e["name"] == "write_file"]


def test_gemini_tools_go_through_the_text_protocol(monkeypatch):
    # Gemini's native path uses the app's tag protocol: the call arrives as text and the stream parser handles it
    # (with the same loop checks and salvage as every text-protocol model).
    g = _gemini(monkeypatch, [{"candidates": [{"content": {"parts": [{"text": '<tool name="read_file" path="a.py"></tool>'}]},
                                               "finishReason": "STOP"}]}])
    assert '<tool name="read_file"' in _text(g) and "truncated" not in _types(g)


# ---- refusals are errors with their own code, not empty answers

@pytest.mark.parametrize("path", ["anthropic", "gemini"])
def test_refusals_are_reported(monkeypatch, path):
    with pytest.raises(pv.ProviderError) as e:
        if path == "anthropic":
            _anthropic(monkeypatch, [{"type": "message_delta", "delta": {"stop_reason": "refusal"}}])
        else:
            _gemini(monkeypatch, [{"candidates": [{"finishReason": "SAFETY"}]}])
    assert e.value.code == "refused"
