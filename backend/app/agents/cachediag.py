"""KV plan 1.5 (2026-12-10): why a task could not reuse the previous task's prompt cache.

A local server (Ollama, llama.cpp, LM Studio) keeps the KV cache of the last prompt and reuses its longest unchanged
START. A task's request is: system message, tool definitions (native calls), the earlier conversation, the new
request. When the first of these changes, everything after it is read again - on a CPU, minutes for a long chat.

compare() runs on the first request of a task and says what changed since the previous task of the same chat:
  "first"    no earlier task in this run of the app (nothing to compare)
  "model"    another model: its cache never held this chat
  "system"   the chat-wide system text changed (prompt mode, role, core tools, skills list ...)
  "tools"    the native tool list changed (an Ollama template renders it at the start of the prompt)
  "history"  an earlier message changed or the history window moved (summary, digest, dropped messages)
  "ok"       all of the previous prefix is still there: only the previous request, its answer and the new
             request are read (the expected minimum)
with "reuse" = how many of the earlier messages are still the same, in order. Nothing is sent anywhere: the result
goes into the task's trace next to the provider's cached / fresh token counts.
"""
from __future__ import annotations

import hashlib

_LAST: dict[str, dict] = {}  # session id -> what the previous task sent
_MAX = 400


def _h(text: str) -> str:
    return hashlib.sha1(text.encode("utf-8", "replace")).hexdigest()[:12]


def _msg_hash(m: dict) -> str:
    c = m.get("content")
    if not isinstance(c, str):
        c = repr(c)
    return _h(f"{m.get('role')}\x00{c}")


def compare(session_id: str, model: str, system_text: str, tool_names: list, history: list[dict]) -> dict:
    """history: the earlier conversation of this request (before the task's own request)."""
    now = {"model": model, "system": _h(system_text), "tools": _h(",".join(map(str, tool_names))),
           "history": [_msg_hash(m) for m in history]}
    prev = _LAST.get(session_id)
    _LAST[session_id] = now
    if len(_LAST) > _MAX:
        _LAST.pop(next(iter(_LAST)))
    if not prev:
        return {"reason": "first"}
    if prev["model"] != model:
        return {"reason": "model"}
    if prev["system"] != now["system"]:
        return {"reason": "system", "reuse": 0}
    if prev["tools"] != now["tools"]:
        return {"reason": "tools", "reuse": 0}
    same = 0
    for a, b in zip(prev["history"], now["history"]):
        if a != b:
            break
        same += 1
    if same < len(prev["history"]):
        return {"reason": "history", "reuse": same, "was": len(prev["history"])}
    return {"reason": "ok", "reuse": same}


_ORDER: dict[str, dict] = {}  # session id -> tool name -> position (the order tools were first offered in the chat)


def tool_order(session_id: str) -> dict:
    """The chat's tool order: tools keep the place they first had, tools offered later go at the end."""
    if session_id not in _ORDER and len(_ORDER) >= _MAX:
        _ORDER.pop(next(iter(_ORDER)))
    return _ORDER.setdefault(session_id, {})


def forget(session_id: str) -> None:
    _LAST.pop(session_id, None)
    _ORDER.pop(session_id, None)
