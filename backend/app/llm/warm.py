"""The start of a local model's prompt is read before the user presses send (2026-12-22).

A CPU reads ~36 prompt tokens a second. Every chat on a model starts with the same system text (agents/prompting.py
LOCAL_CORE), yet the first turn after a load read all of it while the user watched: 96 s of a 326 s task. Ollama keeps
what it has read, so the same text sent earlier with a one-token answer makes the real request read only its own
words. It runs when a local model is chosen and when the user starts typing (POST /api/local/warm); a real request
that comes meanwhile waits for the part both share, and nothing is read twice.

The text sent is the one the last real request started with, word for word (data/warm_prefix.json), and for a chat
that is still open in this process its whole last request - so a chat continued after the model was unloaded is ready
as well."""
from __future__ import annotations

import asyncio
import json
import time

from ..config import DATA_DIR, atomic_write
from .providers import pooled

FILE = DATA_DIR / "warm_prefix.json"
KEEP_CHATS = 6
_CHATS: dict[str, tuple[str, list[dict], dict]] = {}  # chat -> (model, its last request, options)
_LAST: dict[str, float] = {}  # model -> when the app last had it read a prompt (its cache holds that start)
_LOCKS: dict[str, asyncio.Lock] = {}


def _load() -> dict:
    try:
        d = json.loads(FILE.read_text(encoding="utf-8"))
        return d if isinstance(d, dict) else {}
    except (OSError, ValueError):
        return {}


def note_sent(model_id: str, sid: str, messages: list[dict], opts: dict, first: bool) -> None:
    """A real request goes out: its system text is what the next chat on this model will start with. first: the
    task's first turn (its thinking switch is the one the next task starts with)."""
    keep = {k: opts[k] for k in ("think", "effort", "num_ctx") if k in opts}
    _CHATS.pop(sid, None)
    _CHATS[sid] = (model_id, messages, keep)
    while len(_CHATS) > KEEP_CHATS:
        _CHATS.pop(next(iter(_CHATS)))
    _LAST[model_id] = time.time()
    if not first or not messages or messages[0].get("role") != "system":
        return
    text, d = messages[0].get("content"), _load()
    if isinstance(text, str) and (d.get(model_id) or {}).get("system") != text:
        d[model_id] = {"system": text, "opts": {k: v for k, v in keep.items() if k != "num_ctx"}}
        try:
            atomic_write(FILE, json.dumps(d, ensure_ascii=False))
        except OSError:
            pass


async def _send(model_id: str, messages: list[dict], opts: dict) -> dict:
    from .router import get_provider, split_model_id
    pid, model = split_model_id(model_id)
    out: dict = {}
    async for e in get_provider(pid).stream(model, messages, {**opts, "max_tokens": 1, "stream": False}):
        if e.get("type") == "usage":
            out.update(e)
    return out


async def _in_cache(model_id: str, model: str, pid: str, ctx: int) -> bool:
    """The model is loaded with the window the app uses and has read one of the app's prompts since: its start is in
    the server's cache. Sending it again would only push out the end of the last conversation."""
    if model_id not in _LAST:
        return False
    from .router import get_provider
    prov = get_provider(pid)
    try:
        async with pooled(timeout=5) as c:
            loaded = (await c.get(f"{prov.base_url}/api/ps")).json().get("models") or []
    except Exception:  # noqa: BLE001 - the server is starting: the request below loads the model
        return False
    return any(m.get("name") == model and m.get("context_length") in (None, ctx) for m in loaded)


def forget(model_id: str) -> None:
    """The model was unloaded or loaded anew: what it had read is gone."""
    _LAST.pop(model_id, None)


_PROBE_TOOL = {"name": "read_file", "description": "Read a file.", "parameters": {
    "type": "object", "properties": {"path": {"type": "string"}}, "required": ["path"]}}


async def _learn_switch(model_id: str, ctx: int, on: bool | None = True) -> None:
    """Does turning reasoning off make the server read the prompt again? Asked directly, once per model build: the
    same ~300-token text with reasoning on, again with it on, then off. A tool goes along, as in every task: some
    templates (qwen3.8, cyber-coder) write the switch into the tool instructions at the start of the prompt, and
    without a tool they looked harmless. on=None: a model the server does not list as thinking; it refuses the
    switch "on", and with none sent its template thinks by itself."""
    from ..agents import learning
    if learning.think_switch_known(model_id, ctx):
        return
    text = f"Check {int(time.time())}. " + "The app checks once how this model's chat template is written. " * 24

    async def ms(word: str, think: bool | None) -> float:
        msgs = [{"role": "system", "content": text}, {"role": "user", "content": word}]
        got = await _send(model_id, msgs, {"num_ctx": ctx, "tools": [_PROBE_TOOL],
                                           **({} if think is None else {"think": think})})
        return float(got.get("prompt_eval_duration") or 0)
    fresh, same, off = await ms("Say ok.", on), await ms("Say yes.", on), await ms("Say no.", False)
    if fresh:
        learning.record_think_switch(model_id, ctx, fresh, same, off)


async def warm(model_id: str, sid: str = "") -> dict:
    """Read this chat's (or a new chat's) known start now. Never while a task runs, never when RAM is short."""
    from ..agents.orchestrator import RUNS
    from ..config import load_settings
    from . import families, router
    pid, model = router.split_model_id(model_id)
    cfg = load_settings()["providers"].get(pid) or {}
    if cfg.get("kind") != "ollama" or not cfg.get("local"):
        return {"ok": False, "why": "not_ollama"}
    if RUNS:
        return {"ok": False, "why": "busy"}
    lock = _LOCKS.setdefault(model_id, asyncio.Lock())
    if lock.locked():
        return {"ok": True, "why": "running"}
    async with lock:
        info = await router.context_info(model_id)
        if (info.get("ram") or {}).get("short"):
            return {"ok": False, "why": "ram"}
        ctx = info["current"]
        if await _in_cache(model_id, model, pid, ctx):
            return {"ok": True, "why": "in_cache"}
        t0 = time.monotonic()
        # An imported model file may think although the server does not list it ("thinking" missing for gemma4-26b,
        # 2026-12-22): its family's switch counts too, or every task's second turn read the whole prompt again.
        if info.get("thinking") or families.think_key(model):
            try:
                await _learn_switch(model_id, ctx, True if info.get("thinking") else None)
            except Exception:  # noqa: BLE001 - the server refuses the switch: nothing to learn, the start is still read
                pass
            if RUNS:
                return {"ok": False, "why": "busy"}
        chat = _CHATS.get(sid)
        if chat and chat[0] == model_id:
            messages, opts = chat[1], dict(chat[2])
        elif known := _load().get(model_id):
            messages, opts = [{"role": "system", "content": known["system"]}, {"role": "user", "content": "."}], dict(known.get("opts") or {})
        else:
            return {"ok": False, "why": "nothing_known"}
        use = await _send(model_id, messages, {**opts, "num_ctx": ctx})
        _LAST[model_id] = time.time()
        return {"ok": True, "s": round(time.monotonic() - t0, 1), "tokens": use.get("input"),
                "read_ms": round(use.get("prompt_eval_duration") or 0)}


_RUNNING: dict[str, asyncio.Task] = {}  # model -> the head start being read now


def stop(keep: str = "") -> None:
    """Another model takes the memory: what is still being read for the old one is dropped."""
    for mid, task in list(_RUNNING.items()):
        if mid.partition(":")[2] != keep:
            task.cancel()


async def quietly(model_id: str, sid: str = "") -> None:
    task = asyncio.ensure_future(warm(model_id, sid))
    _RUNNING[model_id] = task
    try:
        await asyncio.wait({task})
        if not task.cancelled():
            task.exception()  # only a head start; the real request reads the prompt itself
    finally:
        if _RUNNING.get(model_id) is task:
            del _RUNNING[model_id]
