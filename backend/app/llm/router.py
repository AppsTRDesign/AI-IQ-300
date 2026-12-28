"""Routes 'provider:model' IDs to adapters. No silent cloud fallback: cloud is used only when selected,
or when settings.cloud_fallback is explicitly enabled (and the switch is reported as an event)."""
from __future__ import annotations

import asyncio
import contextvars
import json
import os
import re
import shutil
import time
from pathlib import Path
from typing import AsyncIterator, Callable

import httpx

from ..config import DATA_DIR, get_secret, load_settings, save_settings
from ..events import bus
from . import modelstats, usage
from .providers import ADAPTERS, VISION_HINT, Capabilities, ColibriProvider, OllamaProvider, Provider, ProviderError

# Used only when a provider's API does not report a context window.
CONTEXT_FALLBACK = [
    (r"gemini", 1_048_576), (r"deepseek-v4|glm-5|gpt-4\.1", 1_000_000), (r"claude", 200_000),
    # NVIDIA NIM lists no window: Nemotron 3 / 3.5 (nano, super, ultra 550B) read up to 1M tokens (model cards).
    (r"nemotron-3(?!.*(embed|safety|parse|reward))", 1_000_000), (r"llama-3\.\d-nemotron", 128_000),
    (r"gpt-5", 400_000), (r"grok", 256_000), (r"qwen3\.8|gemma-4|qwen3-vl", 256_000),
    (r"gpt-4o|deepseek|mistral|llama-3|qwen", 128_000), (r"evren-llm-7b", 32_768),
]
DEFAULT_CONTEXT = 32_768
LOCAL_DEFAULT_CTX = 16_384  # local window when neither the user nor the model file sets one (fast on a CPU, light on RAM;
# grows only when a task really needs it, within what the free RAM allows)
_INFO_CACHE: dict[str, tuple[float, dict]] = {}
_NO_NATIVE_TOOLS: set[str] = set()  # models that rejected native tool calls (tag protocol is used)


def split_model_id(model_id: str) -> tuple[str, str]:
    provider, _, model = model_id.partition(":")
    if not model:
        raise ProviderError("bad_model", f"Model id must be 'provider:model', got {model_id!r}")
    return provider, model


def get_provider(name: str, require_enabled: bool = True) -> Provider:
    cfg = load_settings()["providers"].get(name)
    if not cfg:
        raise ProviderError("unknown_provider", f"Unknown provider: {name}")
    if require_enabled and not cfg.get("enabled"):
        raise ProviderError("disabled", f"Provider '{name}' is disabled in Settings")
    cls = ColibriProvider if cfg.get("colibri") else ADAPTERS.get(cfg.get("kind", name))
    if not cls:
        raise ProviderError("unknown_kind", f"Unsupported protocol: {cfg.get('kind')}")
    return cls(name, cfg, Capabilities(streaming=cfg.get("streaming", True)))


# A server's words for "this model takes no pictures here" (vLLM: "multimodal processing is not enabled")
IMAGE_REJECT = re.compile(r"multi-?modal|\bimages?\b|image_url|vision|content safety screening", re.I)
# Not about one picture (too large, a broken file): the address takes none at all
NO_IMAGES = re.compile(r"multi-?modal.{0,60}(not|disabled)|(not|n't) (support|accept|enable)\w*.{0,40}(image|vision|multi-?modal)"
                       r"|(image|vision)\w*.{0,40}(not|n't) (support|accept|enable)|content safety screening", re.I | re.S)
_REFUSES: dict[str, float] = {}  # model -> until when it is asked no picture


def note_refused(model_id: str, error: str) -> None:
    """Its address refused a picture: every task of the next while knows, instead of each one asking and being refused."""
    if NO_IMAGES.search(error or ""):
        _REFUSES[model_id] = time.time() + (900 if "temporar" in error.lower() or "content safety" in error.lower() else 86400)


def refuses_images(model_id: str) -> bool:
    return _REFUSES.get(model_id, 0) > time.time()


def supports_images(model_id: str) -> bool:
    """The user's profile first, then what the provider's API reported for the model (Ollama capabilities,
    OpenRouter modalities...), and only then the name."""
    if (v := profile(model_id).get("vision")) in ("on", "off"):
        return v == "on"
    if is_program(model_id):
        return True  # each of them opens the pictures it is handed (external_agents.ask)
    if refuses_images(model_id):
        return False
    cached = _INFO_CACHE.get(model_id)
    if cached and cached[1].get("vision") is not None:
        return bool(cached[1]["vision"])
    for m in (_MODEL_CACHE.get(model_id.partition(":")[0]) or (0, {}))[1].get("models", []):
        if m.get("id") == model_id.partition(":")[2] and m.get("vision") is not None:
            return bool(m["vision"])
    return any(h in model_id.lower() for h in VISION_HINT)


# Model profiles: the user's per-model overrides. "auto" (or a missing key) keeps what the provider reports.
PROFILE_CHOICES = {"thinking": ("auto", "on", "off"), "vision": ("auto", "on", "off"),
                   "streaming": ("auto", "on", "off"), "tools": ("auto", "native", "tags")}


# Reasoning effort. Levels a model really supports come from what its API reports; "api" sends the provider's
# own parameter, "prompt" adds an instruction for models whose API offers no such control (e.g. most local ones).
EFFORT_LEVELS = ("off", "on", "minimal", "low", "medium", "high", "xhigh", "max", "ultra")
PROMPT_EFFORTS = ["low", "medium", "high"]
EFFORT_PROMPT = {
    "low": "Reasoning effort: LOW. Answer directly and keep internal deliberation to a minimum.",
    "medium": "Reasoning effort: MEDIUM. Think as much as the task needs, then answer.",
    "high": "Reasoning effort: HIGH. Think step by step and carefully before answering; double-check code, edge "
            "cases and assumptions before you act.",
}
ANTHROPIC_BUDGET = {"low": 2048, "medium": 8192, "high": 24576}
GEMINI_BUDGET = {"off": 0, "low": 1024, "medium": 8192, "high": 24576}


def effort_spec(model_id: str, m: dict, settings: dict | None = None) -> dict:
    """_effort_spec with the level that is used while the user has chosen none ("effort_auto", for the menus)."""
    spec = _effort_spec(model_id, m, settings)
    if len(spec["efforts"]) > 1 and spec["effort_via"] == "api":
        from . import families
        # a model of this computer that cannot stop thinking: its lowest level, as the others plan once and then act. At its
        # own default gpt-oss 20B argued with itself for 150 s over one search box (2026-12-24).
        fixed = is_local(model_id) and families.think_fixed(split_model_id(model_id)[1])
        if (auto := "low" if fixed else families.resolve_id(model_id).get("run_effort")) in spec["efforts"]:
            spec["effort_auto"] = auto
    return spec


def _effort_spec(model_id: str, m: dict, settings: dict | None = None) -> dict:
    """{"efforts": supported levels, "effort_via": "api" | "prompt" | None} for a model, from its provider kind,
    address and the capabilities its API reported (m: list entry or context info)."""
    try:
        pname, model = split_model_id(model_id)
    except ProviderError:
        return {"efforts": [], "effort_via": None}
    cfg = (settings or load_settings())["providers"].get(pname) or {}
    kind, url, name, thinking = cfg.get("kind", pname), (cfg.get("base_url") or "").lower(), model.lower(), m.get("thinking")
    api = lambda levels: {"efforts": levels, "effort_via": "api"}  # noqa: E731
    from . import families
    own = m.get("effort_values") or []  # the server's own list for this very model
    if kind == "ollama":
        if own:
            return api([v for v in ("off", "on") if v in own and not (v == "on" and set(own) - {"on", "off"})] + [v for v in own if v not in ("off", "on")])
        if "gpt-oss" in name:
            return api(["low", "medium", "high"])  # Ollama: think="low"|"medium"|"high" for gpt-oss
        if thinking:
            return api(["off", "on"])  # other thinking models: think on / off only
    elif kind == "llamacpp" or cfg.get("colibri"):  # the switches of the model's own template
        if thinking:
            return api([v for v in families.effort_levels(model_id) if v != "max" or kind == "llamacpp"] or ["off", "on"])
    elif kind == "anthropic" and thinking:
        from .providers import claude_gen
        gen = claude_gen(model)
        return {**api(([] if gen == "always_on" else ["off"]) + ["low", "medium", "high"] + {"legacy": [], "4.6": ["max"]}.get(gen, ["xhigh", "max"])),
                **({"effort_auto": "low"} if gen == "always_on" else {})}
    elif kind == "gemini" and (levels := families.host_levels("generativelanguage.googleapis.com", name)):
        return api(levels)
    elif kind == "openai":
        if levels := families.host_levels(url, name):
            return api(levels)
        if "openrouter" in url and thinking:  # its listing names each model's levels ("none" = it can be switched off)
            own = own or families.OPENROUTER.get(model) or ["none", "minimal", "low", "medium", "high"]
            return api((["off"] if "none" in own else []) + [v for v in own if v != "none"])
        if "gpt-oss" in name and thinking is not False:
            return api(["low", "medium", "high"])
        if own:
            # F27: the server's own list for this model (EVREN /v1/models/{id} capabilities.reasoning_effort)
            vals = [v for v in own if v not in ("none", "off")]
            return api((["off"] if {"none", "off"} & set(own) or not families.always_thinks(name) else []) + vals)
        levels = families.effort_levels(m.get("id") or name)
        if levels and (pname == "evren" or "evren" in url or "ssyz.org.tr" in url or "integrate.api.nvidia.com" in url
                    or cfg.get("template_kwargs")):
            # F17b: the levels in the model's own chat template (Qwen4: off / low / high / xhigh)
            return api(levels)
    if thinking is False:
        return {"efforts": [], "effort_via": None}
    return {"efforts": list(PROMPT_EFFORTS), "effort_via": "prompt"}


def with_effort_prompt(messages: list[dict], effort: str, model_id: str) -> list[dict]:
    """Prompt-based effort: one line appended to the system prompt (qwen3-style models also get their switch)."""
    line = EFFORT_PROMPT.get(effort)
    if not line:
        return messages
    if re.search(r"qwen3|qwq", model_id, re.I) and effort in ("low", "high"):
        line += " /no_think" if effort == "low" else " /think"
    out = list(messages)
    if out and out[0]["role"] == "system":
        out[0] = {**out[0], "content": out[0]["content"] + "\n\n" + line}
    else:
        out.insert(0, {"role": "system", "content": line})
    return out


def profile(model_id: str) -> dict:
    return (load_settings().get("model_profiles") or {}).get(model_id) or {}


def with_profile(model_id: str, m: dict, profiles: dict | None = None) -> dict:
    """Model info (list entry or context info) with the profile's capability overrides applied."""
    p = (profiles.get(model_id) or {}) if profiles is not None else profile(model_id)
    m = {**m, "can_think": m.get("can_think", m.get("thinking"))}  # the API's own answer, before any override
    if refuses_images(model_id):
        m["vision"] = False
    if not p:
        return m
    for k in ("vision", "thinking"):
        if p.get(k) in ("on", "off"):
            m[k] = p[k] == "on"
    if p.get("tools") in ("native", "tags"):
        m["native_tools"] = p["tools"] == "native"
    m["profile"] = p
    return m


def profile_opts(model_id: str, opts: dict) -> dict:
    """Request options from the profile; options set by the caller win."""
    p = profile(model_id)
    if p.get("temperature") is not None:
        opts.setdefault("temperature", p["temperature"])
    from . import families
    off = (opts.get("no_think") or opts.get("think") is False or opts.get("effort") == "off"
           or p.get("thinking") == "off")
    for k, v in families.sampling(split_model_id(model_id)[1], thinking=not off).items():
        # the model card's sampling when nothing else set one (provider rules still drop what a server rejects)
        opts.setdefault(k, v)
    if p.get("max_tokens"):
        opts.setdefault("max_tokens", p["max_tokens"])
    asked = opts.get("effort")  # by the caller (a person of the office, an automation's step): it wins over the model's own setting
    if p.get("thinking") in ("on", "off") and not (asked and asked != "off"):
        opts.setdefault("think", p["thinking"] == "on")
    if p.get("streaming") in ("on", "off"):
        opts.setdefault("stream", p["streaming"] == "on")
    if p.get("effort") and not opts.get("no_think") and opts.get("think") is not False:  # switched off is off, whatever level is kept for later
        opts.setdefault("effort", p["effort"])
    return opts


def usable(name: str, cfg: dict) -> bool:
    return bool(cfg.get("enabled")) and (bool(cfg.get("local")) or bool(get_secret(f"{name}_api_key")))


HEARTBEAT = 2.0  # seconds of silence after which an 'idle' event is emitted
# A cloud API streams continuously (also while it writes a tool call); minutes of silence mean a stalled request:
# give up and let the task retry (or switch model) instead of waiting for the 30-minute read timeout.
# Local servers stay silent while they read a long prompt on CPU, so they have no such limit.
CLOUD_SILENCE = float(os.environ.get("AIIQ_CLOUD_SILENCE") or 300)  # default of Settings > Agent and security > stream_timeout


def silence_limits(local: bool) -> tuple[float | None, float | None]:
    """(first token, between chunks) silence limits in seconds from Settings > Agent and security; None = no limit."""
    a = load_settings().get("agent") or {}
    if local:
        v = float(a.get("local_stream_timeout") or 0)
        return (v or None), (v or None)
    mid = float(a.get("stream_timeout") or CLOUD_SILENCE)
    first = float(a.get("first_token_timeout") or max(mid, 300))
    return max(30.0, first), max(30.0, mid)


_FIRST_FILE = DATA_DIR / "first_waits.json"  # kept: after a restart a silent request was waited for 300 s again (2026-12-21)
_FIRST_SAVED = 0.0


def _first_waits_load() -> dict[str, list[float]]:
    try:
        return {str(k): [float(x) for x in v][-30:] for k, v in json.loads(_FIRST_FILE.read_text(encoding="utf-8")).items()}
    except (OSError, ValueError, TypeError, AttributeError):
        return {}


_FIRST_WAITS: dict[str, list[float]] = _first_waits_load()  # model -> recent seconds until the first token (cloud)
# Models whose last request got no first token within its limit -> when. Kept on disk: five NVIDIA models answered not even
# a 16-token request (2026-12-22), and after every restart the pool chose them again and waited minutes.
_SILENT_FILE = DATA_DIR / "silent_models.json"
SILENT_KEEP = 6 * 3600


def _silent_load() -> dict[str, float]:
    try:
        return {str(k): float(v) for k, v in json.loads(_SILENT_FILE.read_text(encoding="utf-8")).items()
                if time.time() - float(v) < SILENT_KEEP}
    except (OSError, ValueError, TypeError, AttributeError):
        return {}


_SILENT_ONCE: dict[str, float] = _silent_load()


def _silent_save() -> None:
    try:
        _SILENT_FILE.write_text(json.dumps(_SILENT_ONCE), encoding="utf-8")
    except OSError:
        pass


def silent(model_id: str) -> bool:
    """Its last request stayed without a first word, within the last hours: chosen by the app only when nothing else
    is there (the user can still pick it; one answer clears it)."""
    return time.time() - _SILENT_ONCE.get(model_id, 0) < SILENT_KEEP


def note_first_token(model_id: str, seconds: float) -> None:
    waits = _FIRST_WAITS.setdefault(model_id, [])
    waits.append(seconds)
    del waits[:-30]
    if _SILENT_ONCE.pop(model_id, None):
        _silent_save()
    global _FIRST_SAVED
    if len(waits) <= 5 or time.monotonic() - _FIRST_SAVED > 60:
        _FIRST_SAVED = time.monotonic()
        try:
            _FIRST_FILE.write_text(json.dumps({k: [round(x, 1) for x in v] for k, v in _FIRST_WAITS.items()}), encoding="utf-8")
        except OSError:
            pass


def note_silent(model_id: str) -> None:
    _SILENT_ONCE[model_id] = time.time()
    _silent_save()


def first_token_limit(model_id: str, setting: float, tokens: int = 0) -> float:
    """Plan 18 (2026-12-09): the wait for a cloud model's first token follows its own measured waits - 3 x the 95th
    percentile of its last 30 (at least 60 s, at most the setting) - instead of a fixed 300 s, and a request right
    after one that stayed silent waits at most 90 s (the live test waited 3 x 300 s for a provider that never
    answered). Until 5 waits are measured, the setting. tokens: the request's size. The waits come mostly from short requests, and
    a 155,000-token one was cut off after 30 s and read by the provider all over again (2026-12-26): reading takes its own time."""
    limit = setting
    waits = sorted(_FIRST_WAITS.get(model_id) or [])
    if len(waits) >= 5:
        p95 = waits[min(len(waits) - 1, int(len(waits) * 0.95))]
        # 15 waits known: a model that always begins within 1-4 s is not waited for 60 s (a team sat twice 60 s, finding 538)
        limit = min(setting, max(30.0 if len(waits) >= 15 else 60.0, p95 * 3))
    elif not waits:
        limit = min(setting, 180.0)  # never answered here yet: the slowest first word measured was 69 s (2026-12-22)
    if silent(model_id):
        limit = min(limit, 90.0)
    return min(setting, limit + max(0, tokens - 20_000) / 1500)


def stall_floor() -> float:
    """Settings > Agent and security > stall_floor: the lowest stall limit of a steady stream that suddenly stops (default 90 s)."""
    try:
        return max(30.0, float((load_settings().get("agent") or {}).get("stall_floor") or 90))
    except (TypeError, ValueError):
        return 90.0


async def _heartbeat(gen: AsyncIterator[dict], name: str, max_silence: float | None = None,
                     first_silence: float | None = None, adaptive: bool = False) -> AsyncIterator[dict]:
    """Pass provider events through, adding {'type': 'idle', 'seconds'} while the provider is silent.
    Local servers stream nothing while a model writes a native tool call (a whole file can take minutes), so the
    UI shows live progress and cancellation still works. Network failures become ProviderErrors.
    first_silence: the limit before the first event (the provider reads the prompt first), max_silence after it."""
    it = gen.__aiter__()
    pending: asyncio.Future | None = None
    last_data = time.monotonic()  # the last real content (text, thinking, tool-call parts, usage)
    started = False
    chunks, max_gap = 0, 0.0
    last_kind = None  # type of the latest event (text, thinking, tool_call_progress...)
    last_ping = 0.0  # the latest SSE keep-alive: the server still holds this request open
    try:
        while True:
            if pending is None:
                pending = asyncio.ensure_future(it.__anext__())
            done, _ = await asyncio.wait({pending}, timeout=HEARTBEAT)
            if done and pending.exception() is None and (pending.result() or {}).get("type") == "ping":
                # A keep-alive (SSE comment) keeps the connection open but carries nothing: it must not reset the
                # silence clock, or a provider that pings while it writes a tool call never hits the stall limit.
                pending, done = None, set()
                last_ping = time.monotonic()
            if not done:
                idle = time.monotonic() - last_data
                limit = max_silence if started else (first_silence or max_silence)
                paced = False
                # Only while a tool call's arguments were streaming (a big file arriving chunk after chunk): after
                # reasoning or visible text the model may be composing a call the provider sends whole (EVREN), and
                # that normal silence was cut as a stall at 46-56 s.
                if adaptive and started and limit and chunks >= 30 and last_kind == "tool_call_progress":
                    # A steady cloud stream (a big file arriving chunk after chunk) that suddenly stops has stalled:
                    # waiting the full setting (300 s) after 10K characters made a fast model look frozen. The limit
                    # follows this stream's own pace: 10 x its longest gap so far, at least 45 s.
                    # Not after reasoning: a provider that sends a tool call only when it is complete (EVREN) is
                    # silent between the last thought and the call, and that silence was cut as a stall at 46 s.
                    # (EVREN sends file arguments in batches 5-12 s apart, more under load: at least 90 s.)
                    floor = stall_floor()
                    paced = max(floor, max_gap * 10) < limit
                    limit = min(limit, max(floor, max_gap * 10))
                if limit and idle >= limit:
                    # Mid-answer it is a stalled stream (what was written is kept and continued), not a busy provider
                    raise ProviderError("stalled" if started else "timeout", f"{name}: no data for {int(idle)} s "
                                        f"({'stalled mid-answer' if started else 'no first token'}; limit {int(limit)} s"
                                        + (", from this stream's own pace)" if paced else ", from this model's own answers so far)" if not started and first_silence and limit < silence_limits(False)[0] else
                                           " in Settings > Agent and security)"))
                yield {"type": "idle", "seconds": int(idle),
                       "keepalive": int(time.monotonic() - last_ping) if last_ping else None}
                continue
            fut, pending = pending, None
            if fut.exception() is None and isinstance(fut.result(), dict) and fut.result().get("type") in (
                    "routed", "notice"):
                yield fut.result()  # response headers (F26 / F30), not data: the silence clocks are not touched
                continue
            now = time.monotonic()
            if started:
                chunks += 1
                max_gap = max(max_gap, now - last_data)
            last_data = now
            started = True
            try:
                evt = fut.result()
            except StopAsyncIteration:
                return
            except httpx.TimeoutException as e:
                raise ProviderError("timeout", f"{name}: no response in time ({type(e).__name__})")
            except httpx.HTTPError as e:
                raise ProviderError("unavailable", f"{name}: connection lost ({type(e).__name__}: {e})")
            if isinstance(evt, dict):
                last_kind = evt.get("type")
            yield evt
    finally:
        if pending is not None:
            pending.cancel()
        try:
            await gen.aclose()
        except Exception:
            pass


class _Slots:
    """Requests in flight to one cloud provider. Providers limit parallel requests per key (evren answers a second
    one with HTTP 503 "model is busy"); the app itself sends several at once (title, summary, vision, team members,
    a second chat), so they wait here for a free slot instead of failing. After a busy/rate-limit answer the
    provider gets one request at a time for a while (adaptive), then the normal limit again."""

    def __init__(self, limit: int):
        self.limit, self.busy, self.low_until = max(1, limit), 0, 0.0
        self.cond = asyncio.Condition()

    def cap(self) -> int:
        return 1 if time.monotonic() < self.low_until else self.limit


_SLOTS: dict[str, _Slots] = {}
DEFAULT_CONCURRENCY = 3  # per cloud provider; Settings > provider "concurrency" overrides it
SERIAL_AFTER_BUSY = 300  # seconds of one-at-a-time after a busy / rate-limit answer


async def _take_slot(pname: str, cfg: dict, cancel: asyncio.Event | None) -> _Slots | None:
    if cfg.get("local"):
        return None  # local servers queue by themselves
    s = _SLOTS.get(pname)
    limit = max(1, int(cfg.get("concurrency") or DEFAULT_CONCURRENCY))
    if s is None:
        s = _SLOTS[pname] = _Slots(limit)
    s.limit = limit  # Settings > provider "parallel requests" applies at once (it was read only on first use)
    async with s.cond:
        while s.busy >= s.cap():
            if cancel and cancel.is_set():
                raise asyncio.CancelledError
            try:
                await asyncio.wait_for(s.cond.wait(), 1.0)
            except asyncio.TimeoutError:
                pass
        s.busy += 1
    return s


async def _free_slot(s: _Slots | None) -> None:
    if s is None:
        return
    async with s.cond:
        s.busy = max(0, s.busy - 1)
        s.cond.notify_all()


_MAIN_ACTIVE: dict[str, int] = {}  # provider -> task requests streaming now (side jobs wait for 0)


def provider_busy(pname: str) -> None:
    """A busy / rate-limit answer: one request at a time to this provider for a while."""
    if s := _SLOTS.get(pname):
        s.low_until = time.monotonic() + SERIAL_AFTER_BUSY


async def stream_chat(model_id: str, messages: list[dict], opts: dict | None = None,
                      cancel: asyncio.Event | None = None,
                      on_fallback: Callable[[str], None] | None = None) -> AsyncIterator[dict]:
    caller = dict(opts or {})  # without this model's profile: a fallback model applies its own
    # lane "side": a background job (chat title) that must never overlap a task's own request on that provider.
    lane = caller.pop("lane", "main")
    retired_retry = caller.pop("_retired_retry", False)  # already the successor of a retired model: no second hop
    opts = dict(caller)
    from .. import external_agents
    if ext := external_agents.main_agent(model_id):
        # Codex CLI / Claude Code / Antigravity CLI picked for a side call (a workflow drafted from a sentence, a
        # workflow step, a summary, a helper or planner model): one read-only run of the program itself. They are no
        # API provider, so this router had none for them ("Unknown provider: claude-code", 2026-12-16). A chat turn
        # with them never comes here (agents/external_main.py), and the app's tool schemas do not apply to them.
        try:
            side = opts.get("no_think") or opts.get("think") is False
            res = await external_agents.ask(ext[0], ext[1], messages, cancel, effort="off" if side else str(opts.get("effort") or ""))
        except RuntimeError as e:
            raise ProviderError("cli_error", str(e)) from None
        u = res.get("usage") or {}
        yield {"type": "text", "text": res["text"]}
        yield {"type": "usage", "input": u.get("input_tokens") or u.get("prompt_tokens") or 0,
               "output": u.get("output_tokens") or u.get("completion_tokens") or 0}
        yield {"type": "done"}
        return
    pname, model = split_model_id(model_id)
    if "num_ctx" not in opts and (n := load_settings()["context"]["num_ctx"].get(model_id)):
        opts["num_ctx"] = n
    profile_opts(model_id, opts)
    effort = opts.pop("effort", None)
    if not effort and opts.get("think") is False and not opts.get("no_think"):
        effort = "off"  # switched off in the model's settings: the same road
    if effort:
        from . import families
        spec = await context_info(model_id)  # cached
        if effort == "off":
            opts["think"] = False  # a model that cannot stop thinking gets its lowest level (families.no_reasoning)
        effort = effort if effort == "off" and effort not in (spec.get("efforts") or []) else families.nearest(effort, spec.get("efforts") or [])
        if effort not in (spec.get("efforts") or []):
            if effort == "off" and spec.get("effort_via") == "prompt":
                messages = with_effort_prompt(messages, "low", model_id)  # no switch at this address: at least it is told
        elif spec.get("effort_via") == "api":
            opts["effort"] = effort
        elif effort in EFFORT_PROMPT:  # no API control: say it in the system prompt
            messages = with_effort_prompt(messages, effort, model_id)
    hide_thinking = opts.get("think") is False  # profile: thinking off (also hides it if the API still sends some)
    prov, written = None, False
    tokens = {"input": 0, "output": 0}
    try:
        prov = get_provider(pname)
        if prov.cfg.get("local"):
            await _switch_done(pname, cancel)
            from . import localservers
            await localservers.wake(pname, prov.cfg)
            if not await _lms_ready(model_id, cancel):
                return
        else:
            from . import template_facts
            template_facts.want(model)  # an open model's own template, read once in the background
        if prov.cfg.get("local") and (isinstance(prov, (OllamaProvider, ColibriProvider))
                                      or prov.cfg.get("kind") == "llamacpp") and "num_ctx" not in opts:
            # Every request to a local model carries the same window. A side call without one (a summary, a language
            # fix, a title, a probe) made Ollama fall back to its own default size: the model was reloaded for that
            # call and again for the next task turn - twice tens of seconds on a CPU, with a RAM spike each time.
            opts["num_ctx"] = (await context_info(model_id))["current"]
        # A provider with a known requests-per-minute cap (NVIDIA NIM free: 40) is paced instead of answering 429s.
        # free_rpm: a cap only the provider's free models have (OpenRouter ":free": 20 per minute).
        free = model.endswith(":free") and int(prov.cfg.get("free_rpm") or 0)
        if rpm := int(free or prov.cfg.get("rpm") or 0):
            await usage.pace(f"{pname}:free" if free else pname, rpm, cancel, model=model)
        elif not prov.cfg.get("local"):
            usage.mark_sent(pname, model)
        first, mid = silence_limits(bool(prov.cfg.get("local")))
        if first and not prov.cfg.get("local"):
            first = first_token_limit(model_id, first, sum(len(str(m.get("content") or "")) for m in messages) // 4)
        if lane == "side":
            for _ in range(180):  # waits while a task streams on this provider (90 s at most)
                if not _MAIN_ACTIVE.get(pname):
                    break
                await asyncio.sleep(0.5)
            if prov.cfg.get("local"):
                from . import localservers
                held = await localservers.loaded(pname, prov.cfg)
                if held is not None and model not in held:  # another model was picked meanwhile: a chat title or a note
                    raise ProviderError("not_loaded", f"{model} is no longer in memory")  # never loads the old one again
        slot = await _take_slot(pname, prov.cfg, cancel)
        if lane != "side":
            _MAIN_ACTIVE[pname] = _MAIN_ACTIVE.get(pname, 0) + 1
        t_sent, got_first = time.monotonic(), False
        try:
            async for evt in _heartbeat(prov.stream(model, messages, opts), pname, mid, first,
                                         adaptive=not prov.cfg.get("local")):
                if cancel and cancel.is_set():
                    raise asyncio.CancelledError
                if not got_first and evt.get("type") not in ("idle", "ping"):
                    got_first = True
                    note_first_token(model_id, time.monotonic() - t_sent)
                if evt["type"] == "thinking" and hide_thinking:
                    continue
                if evt["type"] == "usage":
                    tokens["input"] = evt.get("input") or tokens["input"]
                    tokens["output"] = evt.get("output") or tokens["output"]
                written = written or evt["type"] in ("text", "thinking", "tool_call", "tool_call_start")
                yield evt
        finally:
            await _free_slot(slot)
            if lane != "side":
                _MAIN_ACTIVE[pname] = max(0, _MAIN_ACTIVE.get(pname, 1) - 1)
        usage.record(model_id, tokens["input"], tokens["output"])  # quota windows (5 h / week)
    except ProviderError as e:
        if any(m.get("images") for m in messages):
            note_refused(model_id, str(e))
        if e.code == "timeout" and "no first token" in str(e):
            note_silent(model_id)  # plan 18: the next try of this model waits 90 s at most
        if e.code == "rate_limit" and prov is not None:
            free = model.endswith(":free") and int(prov.cfg.get("free_rpm") or 0)
            if rpm := int(free or prov.cfg.get("rpm") or 0):  # paced and still a 429: less room than the cap
                usage.note_rate_limit(f"{pname}:free" if free else pname, rpm, model=model)
            if not e.retry_at and not prov.cfg.get("local"):
                # the server did not say when: wait once until the per-minute window has room (usage.window_free_at)
                e.retry_at = usage.window_free_at(f"{pname}:free" if free else pname, model, rpm)
                e.guessed = bool(e.retry_at)  # our own estimate, not the server: no reason to switch models
        if e.code == "model_retired" and prov is not None and not retired_retry:
            # The provider retired this model for new users and usually names the successor ("Please update your
            # code to use models/gemini-3.8-flash"): it is hidden from the lists, the request goes to the successor,
            # and an active-model choice of the old name is moved to it - the user never sees a dead model again.
            from .providers import mark_retired
            m = re.search(r"\buse\s+(?:models/)?([A-Za-z0-9][\w.\-]+[\w])", str(e))
            successor = m.group(1) if m and m.group(1) != model.removeprefix("models/") else ""
            mark_retired(prov.cfg, model, successor)
            invalidate_models(pname)
            if successor:
                new_id = f"{pname}:{successor}"
                if load_settings().get("active_model") == model_id:
                    save_settings({"active_model": new_id})
                if on_fallback:
                    on_fallback(new_id)
                async for evt in stream_chat(new_id, messages, {**caller, "lane": lane, "_retired_retry": True}, cancel,
                                             on_fallback):
                    yield evt
                return
        if (e.code == "bad_request" and re.search(r"reasoning is mandatory|cannot be disabled|thinking.*(required|cannot)", str(e), re.I)
                and (caller.get("think") is False or caller.get("effort") == "off" or caller.get("no_think"))):
            # A model whose reasoning cannot be switched off (OpenRouter: "Reasoning is mandatory for this endpoint"):
            # the same request again with its reasoning left on, instead of a failed turn.
            fixed = {k: v for k, v in caller.items() if k not in ("think", "no_think")}
            if fixed.get("effort") == "off":
                fixed.pop("effort")
            async for evt in stream_chat(model_id, messages, {**fixed, "lane": lane}, cancel, on_fallback):
                yield evt
            return
        # a picture question the provider has no room for says nothing about the model's text work: one 503 for a look at the
        # pages and the user's next task began on another model than the chosen one (2026-12-25)
        eyes_only = e.code in ("overloaded", "unavailable") and any(isinstance(m, dict) and m.get("images") for m in messages)
        if e.code in ("overloaded", "rate_limit") and not eyes_only:
            provider_busy(pname)
        if not eyes_only:
            usage.fail(model_id, e.code, str(e), usage.reset_hint(prov.base_url) if prov else None)
        fb = fallback()
        if on_fallback and is_program(fb):  # a task of its own needs its tools: the whole chat goes over (agents/backup.py)
            fb = ""
        # The fallback model (Settings > Models) answers when the chosen provider cannot be reached or is
        # overloaded; quota, key and request errors are the user's to fix and are reported instead. Not in the middle of
        # an answer: its text went on inside the half-written file; the caller keeps that part and has it continued.
        if not written and e.code in ("unavailable", "overloaded", "bad_gateway", "server", "model_down", "model_closed") and fb and fb != model_id:
            if on_fallback:
                on_fallback(fb)
            async for evt in stream_chat(fb, messages, caller, cancel):
                yield evt
            return
        raise


async def ping(model_id: str, timeout: float = 20.0) -> dict:
    """Liveness probe while a task's stream is silent: a separate, tiny request (1 token, no reasoning) to the same
    model on a NEW connection. It tells the cases apart that silence alone cannot:
      alive - the provider answers a new request at once (also with 429 / quota: it is there): our stream is stuck
              (a dropped connection a proxy / NAT never closed, or a generation the server lost);
      slow  - no answer within `timeout`: the provider is overloaded, the model may still be working - keep waiting;
      sick  - it answers with a server error (5xx): our stream will not come back either;
      down  - it cannot be reached (connection / DNS): this computer or the provider is offline.
    Returns {"state": ..., "ms": int, "error": str}. Bypasses the provider's slot limit on purpose (it must not wait
    for the very stream it checks)."""
    pname, model = split_model_id(model_id)
    t0 = time.monotonic()
    try:
        prov = get_provider(pname)
    except Exception as e:  # noqa: BLE001
        return {"state": "down", "ms": 0, "error": str(e)}

    async def one() -> None:
        async for evt in prov.stream(model, [{"role": "user", "content": "ping"}],
                                     {"max_tokens": 1, "think": False, "no_think": True, "effort": "off"}):
            if evt.get("type") in ("text", "thinking", "usage", "tool_call", "tool_call_start", "done"):
                return
    try:
        await asyncio.wait_for(one(), timeout)
        state, err = "alive", ""
    except asyncio.TimeoutError:
        state, err = "slow", f"no answer to a 1-token request in {int(timeout)} s"
    except ProviderError as e:
        err = str(e)
        state = ("alive" if e.code in ("rate_limit", "quota", "payment", "auth", "plan_required", "bad_request",
                                      "context", "invalid")
                 else "sick" if e.code in ("server", "bad_gateway", "overloaded")
                 else "slow" if e.code == "timeout" else "down")
    except httpx.TimeoutException as e:
        state, err = "slow", type(e).__name__
    except httpx.HTTPError as e:
        state, err = "down", f"{type(e).__name__}: {e}"
    except Exception as e:  # noqa: BLE001 - a probe never breaks the task
        state, err = "slow", f"{type(e).__name__}: {e}"
    return {"state": state, "ms": int((time.monotonic() - t0) * 1000), "error": err[:300]}


async def complete(model_id: str, messages: list[dict], opts: dict | None = None,
                   cancel: asyncio.Event | None = None, meter: dict | None = None, within: float | None = None) -> str:
    """One-shot text (summaries, language fixes, delegated answers): reasoning the model wrote inline (<think>,
    harmony analysis channel, a lone </think>) is removed, so it never ends up in a summary or an answer.
    meter: filled with the request's input / output tokens when the provider reports them and the time to the first
    token (first_ms).
    within: seconds; what is written by then is the answer (TimeoutError only when that is next to nothing)."""
    from ..agents.stream_parser import StreamSplitter
    parts: list[str] = []
    t0 = time.monotonic()
    try:
        async with asyncio.timeout(within):
            async for e in stream_chat(model_id, messages, opts, cancel):
                if meter is not None and "first_ms" not in meter and e["type"] in ("text", "thinking"):
                    meter["first_ms"] = round((time.monotonic() - t0) * 1000, 1)
                if e["type"] == "text":
                    parts.append(e["text"])
                elif e["type"] == "usage" and meter is not None:
                    meter["input"] = e.get("input") or meter.get("input") or 0
                    meter["output"] = e.get("output") or meter.get("output") or 0
                    meter["cached"] = e.get("cached") or meter.get("cached") or 0
                    meter["prefill_ms"] = e.get("prompt_eval_duration") or meter.get("prefill_ms") or 0
    except TimeoutError:
        if len("".join(parts).strip()) < 40:
            raise
    raw = "".join(parts)
    sp = StreamSplitter()
    out: list[str] = []
    for kind, text in sp.feed(raw) + sp.flush():
        if kind == "retract":
            out.clear()
        elif kind == "visible":
            out.append(text)
    return "".join(out)


_MODEL_CACHE: dict[str, tuple[float, dict]] = {}
MODEL_CACHE_TTL = 300


def invalidate_models(provider: str | None = None) -> None:
    """Called whenever a provider's URL, key or switch changes, so its model list is re-queried at once."""
    if provider:
        _MODEL_CACHE.pop(provider, None)
        for k in [k for k in _INFO_CACHE if k.startswith(provider + ":")]:
            _INFO_CACHE.pop(k, None)
    else:
        _MODEL_CACHE.clear()
        _INFO_CACHE.clear()


async def models_for(name: str, refresh: bool = False) -> dict:
    cfg = load_settings()["providers"].get(name) or {}
    if refresh and cfg.get("local"):
        from . import localservers
        await localservers.settled(name)  # the switch was just moved: its server is starting
    cached = _MODEL_CACHE.get(name)
    if cached and not refresh and time.monotonic() - cached[0] < MODEL_CACHE_TTL:
        return _profiled(name, cached[1])
    out = {"name": cfg.get("name", name), "local": bool(cfg.get("local")), "models": [], "error": None, "code": None}
    try:
        out["models"] = await asyncio.wait_for(get_provider(name).list_models(), 12)
    except ProviderError as e:
        out["error"], out["code"] = str(e), e.code
    except asyncio.TimeoutError:
        out["error"], out["code"] = "timeout", "timeout"
    except (httpx.HTTPError, ValueError, KeyError, TypeError) as e:  # unreachable, or an answer in another shape
        out["error"], out["code"] = f"{name}: {type(e).__name__}: {e}", "unavailable"
    if out["local"]:
        from . import localservers
        if out["code"] == "unavailable" and localservers.asleep(name, cfg):
            # closed until a model of it is asked for: the list comes from the disk, and is asked again once it runs
            if rows := await asyncio.to_thread(localservers.known, name, cfg):
                return _profiled(name, {**out, "models": rows, "error": None, "code": None})
        elif not out["error"] and localservers.kind_of(name, cfg) in ("ollama", "lmstudio"):
            await asyncio.to_thread(localservers.remember, name, out["models"])
    for m in out["models"]:
        m["context"] = m.get("context") or fallback_context(m["id"]) if not out["local"] else m.get("context")
    if not out["error"]:  # failures are not cached: the next request retries immediately
        _MODEL_CACHE[name] = (time.monotonic(), out)
    return _profiled(name, out)


def _profiled(name: str, out: dict) -> dict:
    """A copy of a provider's model list with the user's model profiles and effort levels (the cache stays raw)."""
    settings = load_settings()  # read once for the whole list (OpenRouter lists hundreds of models)
    profiles = settings.get("model_profiles") or {}
    models = []
    for m in out["models"]:
        mid = f"{name}:{m['id']}"
        raw = m
        m = with_profile(mid, m, profiles)
        # Effort levels follow what the API offers, not the user's on/off choice (the buttons must not vanish).
        # How this model answered lately: its usual wait for the first token, and why it cannot be used right now
        cd = usage.cooldown(mid)
        models.append({**m, **effort_spec(mid, raw, settings), "first_ms": modelstats.first_ms(mid),
                       **({"down": cd["code"]} if cd else {})})
    return {**out, "models": models}


_QUICK: dict[str, tuple[float, dict]] = {}


async def fast_alternative(model_id: str) -> dict:
    """A cloud model that answers right now, for the button beside a slow or broken one: the user's pool first, then the
    same provider's chat models. Each is really asked (one token); the quickest answer wins. {} when none answers."""
    if (hit := _QUICK.get(model_id)) and time.monotonic() - hit[0] < 120:
        return hit[1]
    pid = model_id.partition(":")[0]
    own = [f"{pid}:{m['id']}" for m in (await models_for(pid)).get("models") or [] if m.get("tools") is not False]
    own.sort(key=lambda m: (modelstats.first_ms(m) is None, modelstats.first_ms(m) or 0))
    cands = [m for m in dict.fromkeys([*(e["model"] for e in pool()), *own])
             if m != model_id and not is_local(m) and not m.startswith(modelstats.CLI_PREFIXES) and availability(m)[0]]
    cands = [m for m in cands if (modelstats.first_ms(m) or 0) < 15_000][:5]
    asked = {asyncio.create_task(ping(m, 6.0)): (i, m) for i, m in enumerate(cands)}
    alive, wait = [], set(asked)
    while wait and not alive:  # the first that answers is the one: nobody waits for the slow ones
        done, wait = await asyncio.wait(wait, return_when=asyncio.FIRST_COMPLETED)
        alive = sorted((t.result()["ms"], *asked[t]) for t in done if not t.exception() and t.result()["state"] == "alive")
    for t in wait:
        t.cancel()
    out = {"model": alive[0][2], "ms": alive[0][0]} if alive else {}
    _QUICK[model_id] = (time.monotonic(), out)
    return out


def usable_providers() -> dict[str, dict]:
    return {k: {"name": v.get("name", k), "local": bool(v.get("local"))}
            for k, v in load_settings()["providers"].items() if usable(k, v)}


async def list_all_models() -> dict[str, dict]:
    providers = usable_providers()
    results = await asyncio.gather(*(models_for(k) for k in providers), return_exceptions=True)
    # One provider that fails in an unexpected way no longer takes the whole model list down with it.
    return {k: (r if isinstance(r, dict) else {"name": providers[k]["name"], "local": providers[k]["local"], "models": [],
                                               "error": f"{type(r).__name__}: {r}", "code": "error"})
            for k, r in zip(providers, results, strict=True)}


def fallback_context(model: str) -> int:
    return next((n for pat, n in CONTEXT_FALLBACK if re.search(pat, model, re.I)), DEFAULT_CONTEXT)


_INFO_REFRESH: set[str] = set()
_TASKS: set[asyncio.Task] = set()


async def _refresh_info(model_id: str) -> dict:
    pname, model = split_model_id(model_id)
    try:
        info = await asyncio.wait_for(get_provider(pname).model_info(model), 10)
        _INFO_CACHE[model_id] = (time.monotonic(), info)
        return info
    except Exception:
        return {"context": None}
    finally:
        _INFO_REFRESH.discard(model_id)


async def warm_info() -> None:
    """At start: the active model's and the pool models' details, fetched before the first task needs them."""
    s = load_settings()
    models = {s.get("active_model") or ""} | {e.get("model", "") for e in (s.get("multi_model") or {}).get("pool") or []}
    await asyncio.gather(*(_refresh_info(m) for m in models if ":" in m), return_exceptions=True)


async def context_info(model_id: str) -> dict:
    """max = what the model/API allows; current = the window actually used for requests."""
    pname, model = split_model_id(model_id)
    from .. import external_agents
    if ext := external_agents.main_agent(model_id):
        # Codex CLI / Claude Code as the main model: the window the program reports for this model
        # the same row the model picker shows (window, efforts), so the context meter and the picker agree
        pid = next((p for p, a in external_agents.MAIN_PIDS.items() if a == ext[0]), "")
        row = next((m for m in external_agents.picker_models(pid).get("models") or [] if m["id"] == model), {})
        from ..cli_agents import REGISTRY as _cli
        win = int(row.get("context") or _cli[ext[0]].default_window)  # no window reported yet (Antigravity reports none)
        # the user's compression threshold (Settings > Context) holds for them too: external_main compresses the
        # program's session in the background once a turn ends above it (2026-12-15; before, 100 = never, while the
        # panel still drew a 90% buffer)
        thr = int((load_settings().get("context") or {}).get("compress_threshold") or 80)
        return {"model": model_id, "max": win, "current": win, "local": False, "adjustable": False, "ram": None,
                "threshold": thr, "tools": True, "vision": True, "thinking": True, "native_tools": True,
                "rewind": False, "family": ext[0], "efforts": row.get("efforts") or [],
                "effort_via": row.get("effort_via"), "external_agent": ext[0]}
    settings = load_settings()
    cached = _INFO_CACHE.get(model_id)
    if cached:
        # An older answer is still used at once and refreshed in the background: a task never waits for this
        # network call (it cost 0.3-0.5 s at the start of a task after every restart or every 30 minutes).
        info = cached[1]
        if time.monotonic() - cached[0] >= 1800 and model_id not in _INFO_REFRESH:
            _INFO_REFRESH.add(model_id)
            task = asyncio.create_task(_refresh_info(model_id))
            _TASKS.add(task)  # a reference until it ends (an unreferenced task can be collected mid-flight)
            task.add_done_callback(_TASKS.discard)
    else:
        info = await _refresh_info(model_id)
    p_cfg = settings["providers"].get(pname, {})
    max_ctx = info.get("context") or (p_cfg.get("context") or fallback_context(model))
    local = bool(p_cfg.get("local"))
    override = settings["context"]["num_ctx"].get(model_id)
    current = min(override or info.get("default_ctx") or (LOCAL_DEFAULT_CTX if local else max_ctx), max_ctx)
    if local and not override and (settings.get("local_profile") or {}).get("fixed_ctx"):
        # H2: the recommended profile pins the window of each local model at its first use: every other size made
        # Ollama reload the whole model.
        from ..config import save_settings
        save_settings({"context": {"num_ctx": {model_id: current}}})
    ram = None
    # Colibri streams the model's experts from disk on purpose (the weights never fit in RAM): the RAM guard, which
    # measures Ollama's model files, must neither shrink its window nor refuse it.
    guarded = local and not p_cfg.get("colibri")
    if guarded:
        # RAM guard: the window (and any automatic growth) stays within what the free memory can hold, so a big
        # local model never pushes the computer into swapping or a crash.
        from . import memguard
        # llama.cpp is not a server the guard can ask: its files are measured in the shared pool
        g_url = "pool" if p_cfg.get("kind") == "llamacpp" else get_provider(pname, require_enabled=False).base_url
        ram = await asyncio.to_thread(memguard.safe_window, g_url, model, info.get("kv_per_token"))
        if ram and not ram["short"]:
            binding = current > ram["max"]
            max_ctx = max(2048, min(max_ctx, ram["max"]))
            current = min(current, max_ctx)
            # The same window as the last request while it still fits: free RAM moving by a few megabytes must not
            # change num_ctx, because every other size makes the server reload the whole model.
            current = memguard.steady(model, current, ram["max"], binding)
            max_ctx = max(max_ctx, current)
        elif ram and memguard.load_check() == "warn":
            # The weights do not fit and the user chose "load with a warning": at least the KV cache stays small.
            max_ctx = min(max_ctx, 4096)
            current = min(current, max_ctx)
    if guarded:
        from . import memguard
        if (cap := memguard.cap(model)) and cap < max_ctx:
            # Memory ran low and the guard made this model's window smaller (the model stays loaded): nothing grows
            # past it until memory is comfortable again.
            max_ctx, current = cap, min(current, cap)
    out = with_profile(model_id, {
        "model": model_id, "max": max_ctx, "current": current, "local": local, "adjustable": local, "ram": ram,
        "threshold": settings["context"]["compress_threshold"], "tools": info.get("tools"),
        "vision": info.get("vision"), "thinking": info.get("thinking"), "native_tools": native_tools(model_id, info),
        # B12: the server can reuse a prompt up to where an earlier request ended (not Ollama with a hybrid model)
        "rewind": local and not info.get("hybrid"),
        "family": __import__("app.llm.families", fromlist=["family"]).family(model)[0]})
    return {**out, **effort_spec(model_id, {**out, "thinking": info.get("thinking"),
                                        "effort_values": info.get("effort_values")})}


def native_tools(model_id: str, info: dict) -> bool:
    """Use the provider's function calling unless the model is known not to support it."""
    pname, _ = split_model_id(model_id)
    try:
        prov = get_provider(pname)
    except ProviderError:
        return False
    forced = profile(model_id).get("tools")
    if forced == "tags":
        return False
    from . import families
    if forced != "native" and families.native_ok(split_model_id(model_id)[1]) is False:
        # The model family has no reliable function calling (R1, Gemma, small Llama, Phi) on any provider: the
        # text protocol, which every model can write and which streams live (model profile "native" overrides)
        return False
    if forced != "native" and is_local(model_id):
        # Local servers (Ollama) send a native tool call only when the whole call is generated: a page written by a
        # CPU model was 5-10 minutes of silence (nothing visible, everything lost on a drop). The text protocol streams
        # the file as it is written (live progress, resumable). Model profile "native" turns function calling back on.
        # A family that writes its own call form whatever it is told gets its function calling here too (gpt-oss).
        return families.native_local(split_model_id(model_id)[1])
    # Everywhere else the model is spoken to in its own call form, the one it was trained on. Until 2026-12-26 a provider that
    # sends a call's arguments only at the end, or a mere rate limit after a long silence, moved the model (and every other of
    # that provider, also in later tasks) to the text protocol so that a file could be watched while it is written: the prompt
    # grew from 28K to 63K characters and from then on edits came malformed. A look at the stream is not worth a weaker model.
    # Only the provider's own refusal of function calling changes the form (disable_native_tools).
    # X1 (FINDINGS2 §A, 2026-12-11): a listing's `tools: false` is no refusal. EVREN's /v1/models/auto says tools:false; the app
    # trusted it and every request (119 of 119) went to qwen3-vl-30b, while programs that always send `tools` got the flash model.
    return prov.native_tools and model_id not in _NO_NATIVE_TOOLS


def disable_native_tools(model_id: str) -> None:
    """The provider rejected function calling for this model: the text protocol until the app starts again."""
    _NO_NATIVE_TOOLS.add(model_id)


# Models seen streaming native tool-call arguments piece by piece (data/streams_args.json). Their silences are pauses on the
# provider's side (a queue, a preempted request), not a call that is sent only when complete.
_STREAMS_ARGS_FILE = DATA_DIR / "streams_args.json"
try:
    _STREAMS_ARGS: set[str] = set(json.loads(_STREAMS_ARGS_FILE.read_text(encoding="utf-8"))) \
        if _STREAMS_ARGS_FILE.exists() else set()
except (OSError, ValueError):
    _STREAMS_ARGS = set()
# Known from the start: EVREN (measured: 2,289 chunks in one file, longest gap 2.7 s) and the first-party APIs (Anthropic with
# eager_input_streaming, OpenAI, Gemini's OpenAI endpoint, xAI, DeepSeek, Mistral).
_ARGS_KNOWN = {"evren", "anthropic", "openai", "gemini", "xai", "deepseek", "mistral"}


# A provider that ends every request after a fixed time (NVIDIA's hosted API: ~300 s; a file streaming at 35 tok/s
# stopped at 35-60K characters again and again and the stream then sat silent until the stall cut). Learned from the
# requests that broke off after streaming for a long time: two such breaks close to each other are a limit, not chance.
_CAPS_FILE = DATA_DIR / "request_caps.json"
try:
    _CAPS: dict[str, dict] = json.loads(_CAPS_FILE.read_text(encoding="utf-8")) if _CAPS_FILE.exists() else {}
except (OSError, ValueError):
    _CAPS = {}


def note_request_break(model_id: str, secs: float) -> float | None:
    """A request that streamed for `secs` and then stopped sending. Returns the learned limit when there is one."""
    if secs < 120 or is_local(model_id):
        return request_cap(model_id)
    # Learned per provider (its gateway ends the request, whichever model streams): one rule for all of its models.
    d = _CAPS.setdefault(model_id.partition(":")[0], {"obs": []})
    d["obs"] = (d.get("obs", []) + [round(secs)])[-6:]
    obs = sorted(d["obs"])
    if round_cap := next((r for r in (120, 180, 240, 300, 360, 600, 900) if abs(secs - r) <= r * 0.025), None):
        # Gateways end requests at round numbers (NVIDIA: 300 s, measured directly: 44.6K characters, then silence
        # with the connection left open): a break right at one is that limit at once, not after a second lost file.
        d["cap"] = min(d.get("cap") or round_cap, round_cap)
    for a, b in zip(obs, obs[1:]):
        if b - a <= max(25, a * 0.12):  # two breaks at about the same elapsed time
            d["cap"] = min(d.get("cap") or a, a)
            break
    try:
        _CAPS_FILE.write_text(json.dumps(_CAPS), encoding="utf-8")
    except OSError:
        pass
    return request_cap(model_id)


def request_cap(model_id: str) -> float | None:
    """Seconds after which this model's provider ends a request (learned per provider, shared by all its models)."""
    cap = (_CAPS.get(model_id.partition(":")[0]) or {}).get("cap")
    return float(cap) if cap else None


def streams_tool_args(model_id: str) -> bool:
    """This model's tool-call arguments come piece by piece. One host runs another parser for each model: DeepSeek on NVIDIA streams, Nemotron sends a
    call only when it is complete, and "nothing has come from the provider, it may be busy" stood there while it wrote a document (2026-12-26)."""
    return model_id.partition(":")[0] in _ARGS_KNOWN or model_id in _STREAMS_ARGS


def mark_streams_tool_args(model_id: str) -> None:
    if streams_tool_args(model_id):
        return
    _STREAMS_ARGS.add(model_id)
    try:
        _STREAMS_ARGS_FILE.write_text(json.dumps(sorted(_STREAMS_ARGS)), encoding="utf-8")
    except (OSError, ValueError):
        pass


def _lms() -> str | None:
    """LM Studio's `lms` command. It is copied to ~/.lmstudio/bin only when the program is opened for the first time; the
    program folder has it from the install on."""
    inside = Path("resources") / "app" / ".webpack"
    return shutil.which("lms") or next((str(p) for p in [
        Path.home() / ".lmstudio" / "bin" / "lms.exe", Path.home() / ".lmstudio" / "bin" / "lms",
        Path(os.environ.get("LOCALAPPDATA") or "~") / "Programs" / "LM Studio" / inside / "lms.exe",
        Path(os.environ.get("ProgramFiles") or "C:/Program Files") / "LM Studio" / inside / "lms.exe",
        Path("/Applications/LM Studio.app/Contents/Resources/app/.webpack/lms")] if p.exists()), None)


def lmstudio_exe() -> Path | None:
    """The LM Studio program itself."""
    spots = (Path(os.environ.get("LOCALAPPDATA") or "~") / "Programs" / "LM Studio" / "LM Studio.exe",
             Path(os.environ.get("ProgramFiles") or "C:/Program Files") / "LM Studio" / "LM Studio.exe",
             Path("/Applications/LM Studio.app"))
    return next((p for p in spots if p.exists()), None)


def lmstudio_app() -> bool:
    """LM Studio is on this computer: the program or its headless form. `lms` alone stays behind in ~/.lmstudio when
    the program is removed."""
    return bool(lmstudio_exe()) or (Path.home() / ".lmstudio" / "llmster").exists()


def local_programs() -> dict[str, bool]:
    """Local providers served by this computer -> whether their program is installed here. One that points at another
    computer, or a server the user runs, is not in the list: nothing is known about it."""
    from . import colibri, llamacpp, local_runtime
    out = {}
    for pid, cfg in (load_settings().get("providers") or {}).items():
        if not cfg.get("local") or (cfg.get("kind") != "llamacpp" and not re.search(
                r"//(?:localhost|127\.|\[::1\]|0\.0\.0\.0)", cfg.get("base_url") or "")):
            continue
        if cfg.get("kind") == "llamacpp":
            out[pid] = bool(llamacpp.server_exe())
        elif cfg.get("kind") == "ollama":
            out[pid] = any(local_runtime._ollama_exe())
        elif cfg.get("colibri"):
            out[pid] = bool(colibri.launcher())
        elif pid == "lmstudio":
            out[pid] = lmstudio_app()
    return out


async def _run(*argv: str, timeout: float = 600) -> tuple[int, str]:
    p = await asyncio.create_subprocess_exec(*argv, stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.STDOUT,
                                             env={**os.environ, "NO_COLOR": "1"})
    try:
        out, _ = await asyncio.wait_for(p.communicate(), timeout)
    except asyncio.TimeoutError:  # every local model waits while this one is being changed: not for ever
        from ..process_manager import kill_tree
        await asyncio.to_thread(kill_tree, p.pid)
        return -1, f"no answer in {int(timeout)} s"
    # `lms` clears its progress line with terminal codes even without a terminal
    return p.returncode or 0, re.sub(r"\x1b\[[0-9;?]*[A-Za-z]|\r", "", out.decode(errors="replace")).strip()


async def _lms_rest_load(prov, body: dict) -> bool:
    """LM Studio 0.4+: POST /api/v1/models/load with load options. False when the endpoint is missing (older app)."""
    import httpx
    root = prov.base_url.rstrip("/").removesuffix("/v1")
    try:
        async with httpx.AsyncClient(timeout=httpx.Timeout(600, connect=5)) as c:
            r = await c.post(f"{root}/api/v1/models/load", json=body, headers=prov.headers())
    except httpx.HTTPError:
        return False
    if r.status_code in (404, 405):
        return False
    if r.status_code >= 400:
        raise ProviderError("load_failed", r.text[:400])
    return True


async def reload_local(model_id: str, num_ctx: int) -> bool:
    """LM Studio fixes the window when a model loads (Ollama takes num_ctx with each request): the memory guard's
    smaller window takes effect by loading the same model again at that size. Only this model is touched; the chat
    and the task go on (the next request waits for the load). False when it could not be done."""
    pname, model = split_model_id(model_id)
    cfg = load_settings()["providers"].get(pname, {})
    if not cfg.get("local"):
        return False
    prov = get_provider(pname)
    if isinstance(prov, OllamaProvider) or cfg.get("kind") == "llamacpp":
        return True  # the next request carries the new num_ctx (llama-server restarts at that size)
    from . import local_runtime
    try:
        rt = local_runtime.clean_lms(cfg.get("runtime") or {})
    except ValueError:
        rt = {}
    import httpx
    root = prov.base_url.rstrip("/").removesuffix("/v1")
    try:  # LM Studio 0.4+ REST: unload this instance, load it again at the new size
        async with httpx.AsyncClient(timeout=30) as c:
            r = await c.post(f"{root}/api/v1/models/unload", json={"instance_id": model}, headers=prov.headers())
        if r.status_code < 400 and await _lms_rest_load(prov, local_runtime.lms_rest_body(model, num_ctx, rt)):
            _forget_ctx(model_id)
            return True
    except (httpx.HTTPError, ProviderError):
        pass
    if lms := _lms():
        await _run(lms, "unload", model, timeout=60)
        code, _out = await _run(lms, "load", model, "--yes", "--context-length", str(num_ctx), *local_runtime.lms_cli_args(rt))
        _forget_ctx(model_id)
        return code == 0
    return False


def _forget_ctx(model_id: str) -> None:
    """The cached window info of a model that was just loaded at another size."""
    _INFO_CACHE.pop(model_id, None)


NO_RAM_WARN = ("{model} needs about {need} GB of RAM for its weights, but only {free} GB is free (of {total} GB, after "
               "the reserve). It is loaded anyway because the memory guard is set to warn only: the computer may slow "
               "down a lot or freeze. The window is kept at 4K.")


async def free_others(model_id: str, in_use: set[str], cancel: asyncio.Event | None = None) -> None:
    """A task starts on a local model: other models that sit in memory without a task are unloaded, those of the other
    local programs too (within Ollama: when this one still has to be loaded or memory is nearly full). Picking a model
    in the list did this (activate); a message sent straight to another local model did not, and two 23 GB models in
    32 GB halved the speed (2026-12-22)."""
    pname, model = split_model_id(model_id)
    try:
        from . import localservers
        await _switch_done(pname, cancel)  # the model just picked is still being loaded: its memory is not "missing"
        freed = False
        for pid, c in load_settings()["providers"].items():
            if (pid != pname and localservers.kind_of(pid, c)
                    and not any(m.startswith(f"{pid}:") for m in in_use) and await localservers.loaded(pid, c)):
                await localservers.unload(pid, c)
                freed = True
        if freed:
            await _memory_back()
        prov = get_provider(pname)
        if not isinstance(prov, OllamaProvider) or not prov.local:
            return
        running = await prov.running()
        import psutil
        if model in running and psutil.virtual_memory().percent < 88:
            return
        idle = [name for name in running if name != model and f"{pname}:{name}" not in in_use]
        for name in idle:
            await prov.unload(name)
        free, still = psutil.virtual_memory().available, 0
        for _ in range(30 if idle else 0):  # Ollama answers at once and frees the memory a few seconds later
            await asyncio.sleep(0.5)
            now = psutil.virtual_memory().available
            still = still + 1 if now - free < 200e6 else 0
            free = now
            if still >= 4 and not set(idle) & set(await prov.running()):
                break
    except Exception:  # noqa: BLE001 - freeing memory never stops the task
        pass


_SWITCH = asyncio.Lock()  # one change of the local model at a time


async def _switch_done(pname: str, cancel: asyncio.Event | None) -> None:
    """A request waits while the picked local model is being loaded or its server starts. Sent into the change, it made
    LM Studio load the model for it, and the change's "unload the others" then cut that load (2026-12-22)."""
    from . import localservers
    while (_SWITCH.locked() or localservers.STATE.get(pname) == "starting") and not (cancel and cancel.is_set()):
        await asyncio.sleep(0.1)


async def _lms_load(prov, cfg: dict, model: str, num_ctx: int | None) -> bool:
    """LM Studio holds this model, at this window, and no other one. False: its `lms` program is not there."""
    from . import local_runtime
    try:
        rt = local_runtime.clean_lms(cfg.get("runtime") or {})
    except ValueError:
        rt = {}
    lms = _lms()
    if lms:
        await _run(lms, "unload", "--all", timeout=60)
    body = local_runtime.lms_rest_body(model, num_ctx, rt)
    if body and await _lms_rest_load(prov, body):
        return True  # its own REST load takes the flash-attention / KV / batch options
    if not lms:
        return False
    code, out = await _run(lms, "load", model, "--yes", *(["--context-length", str(num_ctx)] if num_ctx else []),
                           *local_runtime.lms_cli_args(rt))
    if code:
        raise ProviderError("load_failed", out[-400:])
    return True


async def _lms_ready(model_id: str, cancel: asyncio.Event | None) -> bool:
    """A request to an LM Studio model that is not in memory loads it first at the window the app counts with: loaded by
    the request itself it got LM Studio's own default (8K while the app counted with 16K, 2026-12-22). False: stopped."""
    from . import localservers
    pname, model = split_model_id(model_id)
    cfg = load_settings()["providers"].get(pname) or {}
    if localservers.kind_of(pname, cfg) != "lmstudio" or not _lms():
        return True

    async def load() -> None:
        async with _SWITCH:
            names = await localservers.loaded(pname, cfg)
            if names is not None and model not in names and await get_provider(pname)._lms_models():
                await _lms_load(get_provider(pname), cfg, model, (await context_info(model_id))["current"])
    task = asyncio.ensure_future(load())
    while not task.done():
        if cancel and cancel.is_set():
            task.add_done_callback(lambda t: t.cancelled() or t.exception())  # the load ends by itself
            return False
        await asyncio.wait({task}, timeout=0.2)
    task.result()
    return True


async def activate(model_id: str) -> None:
    async with _SWITCH:
        if load_settings().get("active_model") not in ("", None, model_id):
            return  # another model was picked while this one waited
        warm_up = await _activate(model_id)
        from . import localservers, memguard
        memguard._forget_sizes()  # what is in memory changed: the next message must not be judged by the old list
        pid = split_model_id(model_id)[0]
        now = load_settings()["providers"].get(pid) or {}
        if now.get("local") and not now.get("enabled") and not localservers.STATE.get(pid):
            await localservers.unload(pid, now)  # switched off while its model was being loaded
            return
    if warm_up:
        from . import warm
        await warm.quietly(model_id)  # the prompt's fixed start is read before the first message


async def _memory_back(seconds: float = 12) -> None:
    """After an unload: a server answers at once and gives the memory back a few seconds later."""
    import psutil
    from . import memguard
    free, still, end = psutil.virtual_memory().available, 0, time.monotonic() + seconds
    while still < 3 and time.monotonic() < end:
        await asyncio.sleep(0.4)
        now = psutil.virtual_memory().available
        still = still + 1 if now - free < 200e6 else 0
        free = now
    memguard._forget_sizes()


async def _activate(model_id: str) -> bool | None:
    """Local models: unload every other local model and preload the selected one, so VRAM/RAM is not shared between idle
    models. Progress is published as 'model' events. True: the model can read the prompt's fixed start now."""
    pname, model = split_model_id(model_id)
    settings = load_settings()
    cfg = settings["providers"].get(pname, {})
    if not cfg.get("local"):
        return
    emit = lambda state, msg="": bus.publish("model", state, {"model": model_id, "message": msg})
    emit("switching")
    from . import localservers, memguard
    # The others leave the memory first, then the check: a model that was refused left the old one in the RAM, and the
    # free memory was an estimate instead of the real one.
    freed = False
    for name, c in settings["providers"].items():
        if not (c.get("local") and (c.get("enabled") or localservers.STATE.get(name) == "stopping")):
            continue
        try:
            held = await localservers.loaded(name, c)
            freed = freed or any(name != pname or m != model for m in held or [])
            if name == pname and not (c.get("kind") == "ollama" or c.get("colibri")):
                if held and model not in held:
                    await localservers.unload(name, c)
                continue
            await localservers.unload(name, c, keep=model if name == pname else "")
        except Exception:  # noqa: BLE001 - a server that does not answer never stops the choice
            pass
    if freed:
        await _memory_back()
    info = await context_info(model_id)
    num_ctx = info["current"]
    if (ram := info.get("ram") or {}).get("short") and memguard.load_check() == "warn":
        # The user chose "load with a warning" (Settings > Providers > local model memory): say it, then load.
        from ..agents.checks import ui_text
        emit("memory", ui_text(settings.get("language") or "tr", "ai_warn_no_ram", NO_RAM_WARN, model=model,
                               need=ram.get("need_gb") or ram["weights_gb"], free=ram["free_gb"], total=ram["total_gb"]))
    elif (ram := info.get("ram") or {}).get("short"):
        # The weights alone do not fit in the free RAM. Ollama reads a CPU model fully into memory (mmap off), so
        # loading it anyway pushed the computer into heavy paging and a blue screen (0xBE while a 21.8 GB model
        # loaded with 17.2 GB free). Selecting the model never loads it then; the task start says the same.
        from ..agents.checks import ui_text
        emit("memory", ui_text(
            settings.get("language") or "tr", "ai_err_no_ram", model=model,
            need=ram.get("need_gb") or ram["weights_gb"], free=ram["free_gb"], total=ram["total_gb"], parallel=ram["parallel"]))
        return
    try:
        if (kind := localservers.kind_of(pname, cfg)) in ("ollama", "lmstudio") and not (up := await localservers.start(pname, cfg)).get("ok"):
            raise ProviderError("unavailable", f"{cfg.get('name') or kind}: {up.get('error')}")
        if cfg.get("colibri"):
            from . import colibri
            await colibri.ensure(model, int(num_ctx or 0))
            emit("ready")
            return
        if cfg.get("kind") == "llamacpp":
            from . import llamacpp
            await llamacpp.prepare(model, int(num_ctx or llamacpp.config()["ctx"]))
            emit("ready")
            return
        prov = get_provider(pname)
        if isinstance(prov, OllamaProvider):
            from . import warm
            if model not in await prov.running():
                warm.forget(model_id)
            await prov.load(model, num_ctx)
            emit("ready")
            return True
        if kind == "lmstudio" and not await _lms_load(prov, cfg, model, num_ctx):
            emit("ready", "lms_missing")
            return
        emit("ready")
    except Exception as e:
        emit("error", str(e))


# --- multi-model ------------------------------------------------------------------------------------------
# A pool of cloud models the user enabled (Settings > Multi-model). Local models never take part: running a second
# local model next to the first can freeze the computer, so a local model may call cloud models but never another
# local one, and the system is only active when cloud models are in the pool.

CAPS = ("code", "reasoning", "fast", "vision", "long_context", "writing")


def multi_settings() -> dict:
    return load_settings().get("multi_model") or {}


def is_program(model_id: str | None) -> bool:
    """A subscription program (Codex CLI, Claude Code, Antigravity CLI) named as a model."""
    return (model_id or "").partition(":")[0] in modelstats.CLI_PREFIXES


def program_on(model_id: str) -> bool:
    from .. import external_agents as ext
    agent = (ext.main_agent(model_id) or ("",))[0]
    return bool(agent and (ext._cfg().get(agent) or {}).get("enabled") and ext.find(agent))


def helper_on(model_id: str | None) -> str:
    """A model chosen in the settings for a job of its own (vision, fallback): its id while its provider is on and has
    its key, else "". The choice itself stays saved. A subscription program (Codex, Claude Code, Antigravity) can have
    either job too, while it is switched on and installed (the user, 2026-12-28)."""
    if is_program(model_id):
        return model_id if program_on(model_id) else ""
    pid = (model_id or "").partition(":")[0]
    return model_id if model_id and usable(pid, load_settings()["providers"].get(pid) or {}) else ""


def pool_eyes(model: str) -> list[str]:
    """"Automatic": the models that see pictures (their eye icon is on), the soonest to answer first; the pool's before the
    others of the providers that are switched on. For every main model, a local one too (user decision 2026-12-25: whoever
    sees looks, so that no model works blind; before, a local one got nobody unless a vision model was chosen)."""
    if not model:
        return []
    speed = lambda m: modelstats.first_ms(m) or 5000  # noqa: E731
    mine = sorted([m for m in (e["model"] for e in pool()) if m != model and supports_images(m) and availability(m)[0]], key=speed)
    providers = load_settings()["providers"]
    rest = [f"{pid}:{m['id']}" for pid, (_, data) in list(_MODEL_CACHE.items()) if usable(pid, cfg := providers.get(pid) or {}) and not cfg.get("local")
            for m in data.get("models", []) if m.get("vision") and supports_images(f"{pid}:{m['id']}")]
    return mine + sorted([m for m in dict.fromkeys(rest) if m != model and m not in mine and availability(m)[0]], key=speed)[:3]


def eyes(model: str) -> list[str]:
    """Who looks at a picture a tool made (a screenshot, a PDF page) or was asked about, first choice first: the model of the task
    when it sees, a local one too (the user's decision, 2026-12-26: "a model that sees checks its own work, only one that cannot asks a
    helper"), else the vision model of Settings > Models, else whoever sees (pool_eyes). The pages of a site are looked at once, when they
    are finished, so a model on a processor has a few pictures to read, not one for each step."""
    own = [model] if model and supports_images(model) else []
    chosen = helper_on(load_settings().get("vision_model"))
    return list(dict.fromkeys([*own, *([chosen] if chosen else []), *pool_eyes(model)]))


# What a helper is told to write: the request first, so that a cut answer has what was asked
LOOK = ("Look at this picture for someone who cannot see it. First what the request needs from it, then every visible text "
        "word for word with its numbers, then in a few short lines the layout, shapes, colours and what else matters. "
        "No introduction, no formatting, nothing twice.")


def fallback() -> str:
    """The fallback model, when that switch is on and one is chosen that can be used."""
    s = load_settings()
    return helper_on(s.get("fallback_model")) if s.get("cloud_fallback") else ""


def side_model() -> str:
    """A cloud model for small side jobs (chat titles) while a local model works: the vision model, the fallback
    model (only while the fallback is switched on) or the first pool model the user set up, if it is usable now.
    Empty when there is none."""
    s = load_settings()
    for mid in [s.get("vision_model"), fallback(),
                *[e["model"] for e in pool()]]:
        if not mid or ":" not in mid or is_local(mid) or is_program(mid):  # a whole program for a title: too slow, and it uses up the plan
            continue
        pid = mid.partition(":")[0]
        if usable(pid, s["providers"].get(pid) or {}) and availability(mid)[0]:
            return mid
    return ""


def is_local(model_id: str) -> bool:
    cfg = load_settings()["providers"].get(model_id.partition(":")[0]) or {}
    return bool(cfg.get("local"))


# The members the user picked for one task (Multi-agent mode, the office): inside its team they are the pool, also when a
# model is not in the saved pool or the pool is off (2026-12-24, user: every active cloud model can be chosen). See team.run_team
CHOSEN: contextvars.ContextVar[list[str] | None] = contextvars.ContextVar("aiiq_team_choice", default=None)


def pool() -> list[dict]:
    """Enabled cloud pool entries: {model, tags}. Never a local model."""
    ms = multi_settings()
    if (chosen := CHOSEN.get()) is not None:
        tags = {e.get("model"): list(e.get("tags") or []) for e in ms.get("pool") or [] if isinstance(e, dict)}
        known = load_settings()["providers"]
        return [{"model": m, "tags": tags.get(m, [])} for m in dict.fromkeys(chosen)
                if (cfg := known.get(m.partition(":")[0])) and not cfg.get("local") and usable(m.partition(":")[0], cfg)]
    if not ms.get("enabled"):
        return []
    providers = load_settings()["providers"]
    out = []
    for e in ms.get("pool") or []:
        mid = e.get("model") if isinstance(e, dict) else e
        if not mid or ":" not in mid:
            continue
        name = mid.partition(":")[0]
        cfg = providers.get(name)
        if cfg and not cfg.get("local") and usable(name, cfg):
            out.append({"model": mid, "tags": list(e.get("tags") or []) if isinstance(e, dict) else []})
    return out


def find_pool(name: str) -> tuple[str | None, str]:
    """A pool model named the way a person or another program writes it (2026-12-18, "ask_model doesn't know the pool
    models"): its exact id, its id without the provider, or words of it ("nemotron 120b"). (id, '') or (None, why)."""
    want = str(name or "").strip().lower()
    ids = [e["model"] for e in pool()]
    if not want:
        return None, "no model named"
    if not ids:
        return None, "the multi-model pool is off or empty (Settings > Models > Multi-model)"
    for test in (lambda m: m.lower() == want, lambda m: m.partition(":")[2].lower() == want,
                 lambda m: m.lower().rsplit("/", 1)[-1] == want.rsplit("/", 1)[-1]):
        if hits := [m for m in ids if test(m)]:
            return hits[0], ""
    words = [w for w in re.split(r"[\s,]+", want) if w]
    hits = [m for m in ids if all(w in m.lower() for w in words)]
    if len(hits) == 1:
        return hits[0], ""
    if hits:
        return None, f"'{name}' fits several pool models: {', '.join(hits)}"
    return None, f"'{name}' is not in the multi-model pool. Pool models: {', '.join(ids)}"


def availability(model_id: str) -> tuple[bool, str]:
    """(usable now, reason) from cooldowns and the user's own 5 h / weekly limits."""
    if cd := usage.cooldown(model_id):
        if cd["code"] in ("model_closed", "plan_required", "auth"):  # no hour of ours opens these
            return False, {"model_closed": "not open to this account", "plan_required": "needs a paid plan", "auth": "the key is not accepted"}[cd["code"]]
        return False, f"{cd['code']} until {time.strftime('%H:%M', time.localtime(cd['until']))}"
    if win := usage.over_limit(model_id, multi_settings().get("limits") or {}):
        return False, f"{win} limit reached"
    return True, ""


async def pick(need: str | None = None, need_ctx: int = 0, exclude: set[str] | None = None,
               tools: bool = False, avoid: set[str] | None = None, kind: str = "") -> tuple[str | None, str]:
    """The most available pool model for a capability: not cooling down, within limits, with room for the
    context, tagged for the capability when possible. kind (modelstats.KINDS): among those the one that has done this
    kind of work best so far, with a try for one that has hardly been asked. Ties go to the most headroom left, then
    pool order.
    Returns (model_id or None, explanation)."""
    exclude = exclude or set()
    limits = multi_settings().get("limits") or {}
    ranked = []
    skipped = []
    measured = multi_settings().get("prefer_fast", True)
    worth = modelstats.choice([e["model"] for e in pool()], kind) if measured and kind else {}
    for i, e in enumerate(pool()):
        mid = e["model"]
        if mid in exclude:
            continue
        ok, why = availability(mid)
        if not ok:
            skipped.append(f"{mid} ({why})")
            continue
        info = await context_info(mid)
        if need_ctx and info["max"] and need_ctx > info["max"] * 0.9:
            skipped.append(f"{mid} (context {info['max']})")
            continue
        if tools and info.get("tools") is False:
            continue
        if need == "vision" and not (info.get("vision") or "vision" in e["tags"]):
            continue
        match = 0 if not need or need in e["tags"] else 1
        # The provider's own per-minute token cap (reported in its headers, e.g. Groq free: 8000): a request that
        # can never fit is skipped; one that would have to wait for the window ranks after models that are free
        # now. Members of a team also spread over providers (avoid), so they do not queue on one rate limit.
        pcfg = load_settings()["providers"].get(mid.partition(":")[0]) or {}
        tok = (usage.reported(pcfg.get("base_url") or "") or {}).get("tokens") or {}
        if tok.get("limit") and need_ctx and need_ctx > tok["limit"]:
            skipped.append(f"{mid} (per-minute cap {tok['limit']} tokens)")
            continue
        waiting = 1 if (tok.get("remaining") is not None and (tok.get("reset_at") or 0) > time.time()
                        and tok["remaining"] < max(need_ctx, 3000)) else 0
        waiting += 2 if silent(mid) else 0
        crowded = 1 if avoid and mid.partition(":")[0] in avoid else 0
        # Proven fast, reliable models first (measured first-token time and failure rate, Settings > Models);
        # with prefer_fast off the pool order decides, as before.
        rel, speed = modelstats.rank_key(mid) if measured else (0, 0)
        if worth:  # steps of five points: a hair's breadth in the grade does not outweigh a model twice as fast
            rel = -round(worth[mid] / 5)
            g = modelstats.grade(mid, kind)
            if g["n"] >= 4 and g["grade"] < 45:
                match += 1  # tagged for it, but it has failed at it again and again
        ranked.append((waiting, crowded, match, rel, speed, -usage.headroom(mid, limits), i, mid))
    if not ranked:
        return None, "no available model in the pool" + (f": {', '.join(skipped)}" if skipped else "")
    ranked.sort()
    return ranked[0][-1], ""


ROLES = ("planner", "coder", "debugger", "tester")
ROLE_KIND = {"planner": "analysis", "coder": "code", "debugger": "code", "tester": "tests"}
_FAST = re.compile(r"flash|haiku|mini|nano|lite|small|bolt|lightning|turbo|instant|\b[1-9]b\b|-[1-9]b-|\be\db\b", re.I)
_CODE = re.compile(r"cod(?:er|e|ex|estral)|devstral|laguna|starcoder|qwen.*coder|kimi|glm|deepseek|minimax|nemotron|mistral-large", re.I)
_REASON = re.compile(r"reason|think|\br1\b|ultra|opus|fable|pro\b|-pro|o\d\b|magistral|step-\d|deepseek-v", re.I)
_WRITE = re.compile(r"claude|gpt|gemini|grok|mistral-large|kimi|glm|qwen", re.I)


async def suggest_tags(model_id: str) -> list[str]:
    """Pool tags read from what the provider reports about the model (vision, tool calling, thinking, window) and
    from its family and name (a flash / haiku / mini model is fast, a coder model codes). The user can change them."""
    try:
        info = await context_info(model_id)
    except Exception:  # noqa: BLE001 - a model the provider does not describe gets name-based tags only
        info = {}
    name = model_id.partition(":")[2] or model_id
    fam = info.get("family") or ""
    frontier_ = fam in ("claude", "gpt", "gpt-6", "gemini", "grok")
    tags: list[str] = []
    tools = info.get("tools") is not False
    if tools and (_CODE.search(name) or frontier_):
        tags.append("code")
    if info.get("thinking") or info.get("can_think") or _REASON.search(name) or (frontier_ and not _FAST.search(name)):
        tags.append("reasoning")
    if _FAST.search(name):
        tags.append("fast")
    if info.get("vision"):
        tags.append("vision")
    if (info.get("max") or 0) >= 200_000:
        tags.append("long_context")
    if frontier_ or _WRITE.search(name):
        tags.append("writing")
    # agent roles from the capabilities: planning wants reasoning, the coder code, debugging both, testing tools + speed
    if "reasoning" in tags:
        tags.append("planner")
    if "code" in tags:
        tags.append("coder")
    if "code" in tags and "reasoning" in tags:
        tags.append("debugger")
    if tools and ("fast" in tags or "code" in tags):
        tags.append("tester")
    return tags


def agent_model(role: str, main: str) -> str:
    """The model for an agent role (1.3.6): a pool model tagged with the role. The main model stays when it carries
    the tag itself, when no tagged model is usable now, or when the system is off. A local main model keeps every role:
    one failed command handed the local task to a cloud model and it stood still at the approval card (2026-12-22).
    Several tagged models: the proven
    fast, reliable one first (as pick), then pool order."""
    ms = multi_settings()
    if not ms.get("enabled") or is_local(main):
        return main
    tagged = [e["model"] for e in pool() if role in e["tags"]]
    if not tagged or main in tagged:
        return main
    if ms.get("prefer_fast", True):  # stable: pool order breaks ties
        worth = modelstats.choice(tagged, ROLE_KIND[role])
        tagged.sort(key=lambda m: (-round(worth[m] / 5), modelstats.rank_key(m)))
    return next((m for m in tagged if not is_local(m) and availability(m)[0]), main)
