"""Provider adapters. Each adapter normalizes its wire format into a common stream of events:
{"type": "text"|"thinking", "text"} | {"type": "tool_call", "id", "name", "arguments": dict} |
{"type": "usage", ...} | {"type": "done"}. Errors raise ProviderError.

Internal message format (adapters convert it):
  {"role": "system"|"user"|"assistant", "content": str, "images"?: [b64], "tool_calls"?: [{"id","name","arguments"}]}
  {"role": "tool", "tool_call_id": str, "name": str, "content": str}
Tools are passed as opts["tools"] = [{"name", "description", "parameters": JSON schema}].
"""
from __future__ import annotations

import asyncio
import json
import hashlib
import re
import time
import uuid
from contextlib import asynccontextmanager
from dataclasses import dataclass, field
from typing import Any, AsyncIterator

import httpx

from ..config import DATA_DIR, get_secret

TIMEOUT = httpx.Timeout(connect=10, read=1800, write=60, pool=10)  # long silent tool-call generation (router heartbeat)

_POOL: tuple[asyncio.AbstractEventLoop, httpx.AsyncClient] | None = None
_METHODS = {"get", "post", "put", "patch", "delete", "request", "stream"}


class _Bound:
    """The shared client with a per-call timeout (each call site keeps its own limit)."""
    def __init__(self, client: httpx.AsyncClient, timeout) -> None:
        self._c, self._t = client, timeout

    def __getattr__(self, name: str):
        fn = getattr(self._c, name)
        return (lambda *a, **k: fn(*a, **{"timeout": self._t, **k})) if name in _METHODS else fn


async def _observe(resp: httpx.Response) -> None:
    """Rate-limit headers of every provider response feed the quota view (llm/usage.py)."""
    from . import usage
    usage.observe(str(resp.request.url), resp.headers)


class pooled:
    """`async with pooled(timeout=...) as c:` like httpx.AsyncClient, but on one shared keep-alive pool:
    every model turn reuses the open HTTPS connection instead of a new TCP + TLS handshake."""
    def __init__(self, timeout=None) -> None:
        self.timeout = timeout

    async def __aenter__(self) -> _Bound:
        global _POOL
        loop = asyncio.get_running_loop()
        if _POOL is None or _POOL[0] is not loop or _POOL[1].is_closed:
            _POOL = (loop, httpx.AsyncClient(limits=httpx.Limits(max_connections=50, max_keepalive_connections=20,
                                                                  keepalive_expiry=60),
                                             event_hooks={"response": [_observe]}))
        return _Bound(_POOL[1], self.timeout)

    async def __aexit__(self, *exc) -> bool:
        return False
CONTEXT_FIELDS = ("context_length", "context_window", "max_context_length", "max_model_len", "max_input_tokens",
                  "inputTokenLimit", "loaded_context_length")
KEEP_ALIVE = "30m"  # resident between tasks (no reload, the chat's KV cache kept), released after 30 idle minutes
KEEP_ALIVE_LOW = "10m"  # while free memory is short: the RAM goes back to the system sooner


def keep_alive() -> str | int:
    """The keep-alive of local requests. KV plan 1.3 (2026-12-10): 10 minutes was shorter than a user reading an
    answer and writing the next request - the model was unloaded, and the next task paid a reload plus reading the
    whole chat again (its KV cache went with it). Now 30 minutes, and 10 minutes when free memory is short (under 8% of
    the RAM with the model already loaded - holding it longer takes no more memory, it only returns it later). The
    value chosen in Settings > Providers > Ollama comes first: it is saved as OLLAMA_KEEP_ALIVE, and what a request
    carries wins over that variable, so the choice did nothing for this app (2026-12-22)."""
    try:
        from .local_runtime import read_vars
        chosen = read_vars().get("OLLAMA_KEEP_ALIVE") or ""
        if chosen.lstrip("-").isdigit():  # -1 = always; as text a number without a unit is refused by Ollama
            return int(chosen)
        if chosen[:1].isdigit() and chosen[-1] in "smh":
            return chosen
    except Exception:  # noqa: BLE001
        pass
    try:
        import psutil
        vm = psutil.virtual_memory()
        if vm.available < vm.total * 0.08:
            return KEEP_ALIVE_LOW
    except Exception:  # noqa: BLE001
        pass
    return KEEP_ALIVE


class ProviderError(Exception):
    def __init__(self, code: str, message: str, retry_at: float | None = None):
        super().__init__(message)
        self.code = code
        self.retry_at = retry_at  # when the provider said to try again (Retry-After / rate-limit reset)


def _ctx_from(d: dict) -> int | None:
    for k in CONTEXT_FIELDS:
        v = d.get(k) or (d.get("top_provider") or {}).get(k)
        if isinstance(v, int) and v > 0:
            return v
    return None


def _tools_from(d: dict) -> bool | None:
    caps = d.get("capabilities")
    if isinstance(caps, dict) and "tools" in caps:
        return bool(caps["tools"])
    if isinstance(d.get("supported_parameters"), list):
        return "tools" in d["supported_parameters"]
    return None


EFFORT_ORDER = ["none", "minimal", "low", "medium", "high", "xhigh", "max"]


def _caps_from(d: dict) -> dict:
    """Capabilities as reported by OpenAI-compatible model listings (OpenRouter, EVREN, gateways...)."""
    caps = d.get("capabilities") if isinstance(d.get("capabilities"), dict) else {}
    params = d.get("supported_parameters") if isinstance(d.get("supported_parameters"), list) else None
    mods = (d.get("architecture") or {}).get("input_modalities") or d.get("modalities") or d.get("input_modalities")
    vision = caps.get("vision")
    if vision is None and isinstance(mods, list):
        vision = "image" in mods
    if vision is None and d.get("task"):
        vision = d["task"] == "vision_chat"
    thinking = caps.get("thinking") if "thinking" in caps else (
        any(p in params for p in ("reasoning", "include_reasoning")) if params is not None else None)
    out = {"tools": _tools_from(d), "vision": vision, "thinking": thinking}
    # F27 (EVREN /v1/models/{id}): answer limit, image cap and the model's own reasoning_effort values
    if isinstance(v := d.get("default_max_output_tokens"), int) and v > 0:
        out["max_output"] = v
    if isinstance(v := caps.get("max_images_per_request"), int) and v > 0:
        out["max_images"] = v
    if isinstance(eff := caps.get("reasoning_effort"), dict) and eff.get("values"):
        out["effort_values"] = list(eff["values"])
    if isinstance(r := d.get("reasoning"), dict) and "mandatory" in r:  # OpenRouter: each model's own levels
        vals = [str(v) for v in r.get("supported_efforts") or []]
        out["effort_values"] = sorted(vals, key=EFFORT_ORDER.index) if vals and set(vals) <= set(EFFORT_ORDER) else ["on"] if r["mandatory"] else ["none", "on"]
    return out


def _args(raw: Any) -> dict:
    if isinstance(raw, dict):
        return raw
    try:
        v = json.loads(raw or "{}")
        return v if isinstance(v, dict) else {"_raw": raw}
    except (TypeError, json.JSONDecodeError):
        pass
    # 25f (2026-12-10): a Windows path written raw inside the JSON ("C:\Users\a") is an invalid escape, and the whole
    # call was taken as cut ("truncated") and never ran. A backslash that starts no valid JSON escape is kept as one
    # literal backslash; valid escapes (\n, \", \\, \u...) are untouched. A real cut (unclosed JSON) still fails.
    if isinstance(raw, str) and "\\" in raw:
        try:
            v = json.loads(re.sub(r'\\(?![\\"/bfnrtu])', r"\\\\", raw), strict=False)
            if isinstance(v, dict):
                return v
        except json.JSONDecodeError:
            pass
    if isinstance(raw, str) and raw.rstrip().endswith("}"):  # whole, with one slip in it (a key without its quote, a bracket too many)
        from ..tools import softjson
        try:
            v = softjson.read(raw, whole=True)
            if isinstance(v, dict):
                return v
        except ValueError as e:
            return {"_raw": raw, "_why": str(e).rsplit(": line ", 1)[0]}
    return {"_raw": raw}


@dataclass
class Capabilities:
    streaming: bool = True
    images: bool = False


@dataclass
class Provider:
    name: str
    cfg: dict[str, Any]
    caps: Capabilities = field(default_factory=Capabilities)
    native_tools = False

    @property
    def base_url(self) -> str:
        return (self.cfg.get("base_url") or "").rstrip("/")

    @property
    def local(self) -> bool:
        return bool(self.cfg.get("local"))

    def key(self, required: bool = True) -> str | None:
        k = get_secret(f"{self.name}_api_key")
        if required and not k and not self.local:
            raise ProviderError("missing_credentials", f"{self.name}: API key is not set (Settings > Providers)")
        return k

    def headers(self) -> dict:
        k = self.key(required=not self.local)
        if not k:
            return {}
        h = self.cfg.get("auth_header")
        return {h: k} if h else {"Authorization": f"Bearer {k}"}

    async def list_models(self) -> list[dict]:
        return [{"id": m, "context": None} for m in ([self.cfg["model"]] if self.cfg.get("model") else [])]

    async def model_info(self, model: str) -> dict:
        for m in await self.list_models():
            if m["id"] == model:
                return {k: m.get(k) for k in ("context", "tools", "vision", "thinking")}
        return {"context": None}

    async def test(self) -> dict:
        models = await self.list_models()
        return {"models": len(models)}

    def stream(self, model: str, messages: list[dict], opts: dict) -> AsyncIterator[dict]:
        raise NotImplementedError


async def _sse(resp: httpx.Response) -> AsyncIterator[dict]:
    """Server-sent events as dicts. A malformed or split line (a proxy cut a chunk, a keep-alive comment) is skipped
    instead of ending the whole task with an internal JSON error; a 'data:' payload split over several lines is
    joined until it parses."""
    buf = ""
    async for line in resp.aiter_lines():
        if line.startswith(":"):  # an SSE keep-alive comment: the server is alive (resets the stall timer)
            yield {"_ping": True}
            continue
        if not line.startswith("data:"):
            if buf and line.strip() and not line.startswith((":", "event:", "id:", "retry:")):
                buf += line  # continuation of a payload split by a proxy
            else:
                continue
        else:
            data = line[5:].strip()
            if data == "[DONE]":
                buf = ""
                yield {"_done": True}  # the stream's own end marker (F6: an end without it is a drop)
                continue
            if not data:
                buf = ""
                continue
            buf = data if not buf else buf + data
        try:
            d = json.loads(buf)
        except json.JSONDecodeError:
            if len(buf) > 200_000:  # never grows without bound on garbage
                buf = ""
            continue
        buf = ""
        if isinstance(d, dict):
            yield d


def stream_error(err: Any) -> ProviderError:
    """An error object sent inside a running stream (OpenRouter, EVREN, gateways: overloaded, rate limited,
    upstream timeout). Classified like an HTTP error, so busy/overloaded ones are retried instead of ending the task."""
    raw = json.dumps(err, ensure_ascii=False)[:2000] if not isinstance(err, str) else err[:2000]
    text = message_of(err) or raw[:500]
    if re.search(r"repeat limit|repetition|degenerat", text, re.I):
        # Ollama stopped a reply that repeated one token ("@@@@..."): the model or its runtime backend produced
        # garbage. Asking the same thing again gives the same garbage; the task loop handles it (see 'degenerate').
        return ProviderError("degenerate", text)
    status = 0
    if isinstance(err, dict):
        c = err.get("code") or err.get("status")
        status = c if isinstance(c, int) else int(c) if isinstance(c, str) and c.isdigit() else 0
    code = classify_error(status or 500, raw)
    return ProviderError(code if code != "http" else "server", text)


MODEL_CAPS: dict[str, dict] = {}  # "provider:model" -> capabilities its server reported (F27)
RESPONSES_API: set[str] = set()  # "provider:model" answered through OpenAI's Responses API (item 20)
_RESPONSES_HINT = re.compile(r"responses api|/v1/responses|function tools?.*(reasoning|effort)|"
                             r"(reasoning|effort).*function tools?|not supported (with|in) (the )?chat completions", re.I)


def _wants_responses(base_url: str, opts: dict, err: "ProviderError") -> bool:
    """Item 20: OpenAI refused a request with tools on Chat Completions and points at the Responses API / reasoning."""
    return ("api.openai.com" in base_url and bool(opts.get("tools")) and err.code in ("bad_request", "no_tools")
            and bool(_RESPONSES_HINT.search(str(err))))
ROUTED: dict[str, str] = {}  # "provider:model" -> the model an auto router last answered with (X-Evren-Routed-Model)

# Status -> normalized code, following the providers' documented errors (OpenAI, Anthropic, OpenRouter, Gemini,
# Ollama, EVREN). The UI translates codes (err_<code> in languages/*.json); the raw message is kept as detail.
STATUS_CODES = {400: "bad_request", 401: "auth", 402: "payment", 403: "forbidden", 404: "not_found", 408: "timeout",
                413: "too_large", 422: "bad_request", 429: "rate_limit", 500: "server", 502: "bad_gateway",
                503: "overloaded", 504: "timeout", 529: "overloaded"}
# Cloudflare Workers AI error codes (developers.cloudflare.com/workers-ai/platform/errors/), read from the body.
CF_CODES = {3036: "quota", 3040: "overloaded", 5035: "plan_required", 5016: "terms", 3023: "forbidden",
            5018: "forbidden", 3041: "forbidden", 5007: "model_not_found", 3042: "model_not_found", 3006: "too_large",
            3007: "timeout", 3008: "timeout", 3003: "bad_request", 5004: "bad_request", 3039: "bad_request",
            5005: "bad_request", 5019: "bad_request", 10000: "auth"}
BODY_PATTERNS = [  # more specific causes hidden behind generic statuses
    # NVIDIA (measured 2026-12-20): a model whose own server is broken answers 400 "DEGRADED function cannot be invoked" to
    # any request, and one that is not open to this account 404 "Function '...': Not found for account".
    (r"DEGRADED function|function cannot be invoked", "model_down"),
    (r"not found for account", "model_closed"),
    (r"workers paid plan|not available on the workers free plan|requires? (a )?paid plan|upgrade to access|"
     r"paid tier|not available on your plan", "plan_required"),
    (r"\bterms[ _](?:of (?:service|use)|and conditions|not[ _]accepted)|\b(?:accept|agree)\w*\b.{0,40}\bterms\b|"
     r"\bterms\b.{0,40}\baccept|şart", "terms"),  # not a tool's own "search_terms"
    # "No user query found" (Qwen chat templates in Ollama/llama.cpp): the prompt was longer than num_ctx, the
    # server cut the oldest messages (the user's request with them) and the template refused the rest.
    (r"context_length_exceeded|maximum context length|prompt is too long|context window|too many tokens|"
     r"exceeds the context|input is too long|no user query found|truncating input|"
     # Ollama 0.3x / llama.cpp server: "request (9297 tokens) exceeds the available context size (8192 tokens)"
     r"exceeds the available context|available context size|context size has been exceeded|n_ctx", "context_length"),
    (r"insufficient_quota|exceeded your current quota|quota|credit|(?<!load[ _-])balance(?!r)|kredi|RESOURCE_EXHAUSTED|neurons|"
     r"daily free allocation", "quota"),
    # X1: with listing flags no longer trusted, a provider's own refusal is what moves a model to the text protocol
    # (OpenRouter: "No endpoints found that support tool use" - before the generic "no endpoints found" below)
    (r"does not support tools|tool(s)? (is|are) not supported|tool_choice|function calling|support tool use|"
     r"tools? (are|is) not (available|enabled)", "no_tools"),
    # A model the provider retired ("gemini-2.5-flash is no longer available to new users. Please use ..."): not a typo
    (r"no longer available|has been deprecated|decommissioned|been retired|is deprecated", "model_retired"),
    (r"model .*not found|model_not_found|no such model|unknown model|does not exist", "model_not_found"),
    (r"invalid.api.key|incorrect api key|invalid x-api-key|authentication_error|authentication error|authorization failed|unauthorized|geçersiz api", "auth"),
    (r"moderation|flagged|content policy|safety", "moderation"),
    (r"overloaded|capacity|unavailable|no endpoints found|no providers", "overloaded"),
]


def _parse_any(text: str):
    """JSON, or the Python repr of it ({'error': {...}} with single quotes, as some SDK messages print it)."""
    try:
        return json.loads(text)
    except (json.JSONDecodeError, TypeError, ValueError):
        pass
    s = (text or "").strip()
    if s[:1] in "[{" and len(s) < 20000:
        import ast
        try:
            return ast.literal_eval(s)
        except (ValueError, SyntaxError, MemoryError, RecursionError):
            pass
    return None


def message_of(obj, depth: int = 0) -> str:
    """The human sentence inside any error shape: {"error": {"message"}}, [{"error": ...}] (Gemini sends a list),
    {"errors": [{"message"}]} (Cloudflare), {"detail": ...}, nested strings that are JSON again. Never raw JSON."""
    if depth > 4:
        return ""
    if isinstance(obj, str):
        inner = _parse_any(obj)
        if inner is not None and not isinstance(inner, str):
            return message_of(inner, depth + 1) or obj.strip()[:400]
        # "prefix: {json}" (a provider name or "HTTP 503" before the body)
        m = re.search(r"[\[{].*[\]}]\s*$", obj, re.S)
        if m and (inner := _parse_any(m.group(0))) is not None:
            found = message_of(inner, depth + 1)
            if found:
                head = obj[:m.start()].strip().rstrip(":").strip()
                return f"{head}: {found}" if head else found
        return obj.strip()[:400]
    if isinstance(obj, list):
        for x in obj:
            if found := message_of(x, depth + 1):
                return found
        return ""
    if isinstance(obj, dict):
        for k in ("error", "errors"):
            if obj.get(k) and (found := message_of(obj[k], depth + 1)):
                return found
        for k in ("message", "detail", "msg", "error_description", "title", "status"):
            v = obj.get(k)
            if isinstance(v, str) and v.strip():
                return message_of(v, depth + 1) if v.strip()[:1] in "[{" else v.strip()[:400]
            if isinstance(v, (dict, list)) and (found := message_of(v, depth + 1)):
                return found
        return ""
    return str(obj)[:400] if obj is not None else ""


def _error_message(body: str) -> str:
    """Pull the human-readable message out of the common JSON error shapes."""
    return message_of(body) or (body or "").strip()[:400]


def _cf_code(body: str) -> str | None:
    """Cloudflare puts its own numeric code in {"errors": [{"code": ...}]}."""
    try:
        errs = json.loads(body).get("errors") or []
    except (json.JSONDecodeError, TypeError, AttributeError):
        return None
    return next((CF_CODES[e["code"]] for e in errs if isinstance(e, dict) and e.get("code") in CF_CODES), None)


# F29: EVREN's documented error codes (EVREN API docs): what each means for the task - wait (rate_limit), switch model
# (overloaded), stop and say so (quota: the 25M-token daily allowance), accept the terms first (terms).
EVREN_CODES = {"daily": "quota", "concurrency": "rate_limit", "fair_share": "rate_limit", "rate": "rate_limit",
               "token_rate": "rate_limit", "model_capacity_exhausted": "overloaded", "auto_pool_exhausted": "overloaded",
               "execution_unknown": "server", "terms_not_accepted": "terms"}


def _named_code(body: str) -> str | None:
    """A documented error code in {"error": {"code" | "type": ...}} (or at the top level)."""
    obj = _parse_any(body)
    if not isinstance(obj, dict):
        return None
    for d in (obj.get("error") if isinstance(obj.get("error"), dict) else {}, obj):
        for k in ("code", "type", "reason"):
            if isinstance(v := d.get(k), str) and v.strip().lower() in EVREN_CODES:
                return EVREN_CODES[v.strip().lower()]
    return None


def classify_error(status: int, body: str) -> str:
    if code := _cf_code(body):
        return code
    if status in (403, 429, 503) and (code := _named_code(body)):
        return code
    code = STATUS_CODES.get(status, "server" if status >= 500 else "http")
    if status == 429 and re.search(r"per[\s_-]?min", body, re.I) and not re.search(r"per[\s_-]?day|daily", body, re.I):
        # A per-minute limit passes by waiting; its word "quota" named it a used-up plan (Gemini).
        return code
    if status in (400, 402, 403, 404, 413, 422, 429, 500, 503):
        for pattern, specific in BODY_PATTERNS:
            if specific == "moderation" and status >= 500:
                # A refused request is a 4xx. NVIDIA's 503 "content safety screening is temporarily unavailable" says that
                # its own filter is down: shown as "blocked by the safety policy", and the task ended (2026-12-22).
                continue
            if specific == "context_length" and status == 429:
                continue  # "too many tokens" there: for this minute, not for the window
            if re.search(pattern, body, re.I):
                if specific == "auth" and status not in (400, 401, 403):
                    continue
                return specific
    return code


async def _raise_for(resp: httpx.Response, name: str) -> None:
    if resp.status_code >= 400:
        body = (await resp.aread()).decode(errors="replace")[:2000]
        code = classify_error(resp.status_code, body)
        from . import usage
        when = None
        if code in ("rate_limit", "overloaded", "quota"):
            # the error's own headers first (Retry-After, x-ratelimit-reset-*), then its body, then the last reply's
            when = (usage.told_wait(resp.headers) or usage.retry_delay(body)
                    or usage.reset_hint(str(resp.request.url)))
        raise ProviderError(code, f"{name} · HTTP {resp.status_code}: {_error_message(body)}", when)


# Fields a request can do without. A server that refuses one names it in its error (400 / 422): the request goes out
# again without it and the model is remembered, so a model or a server the app does not know yet costs one refused
# request instead of a failed task (Bulgu 59, 2026-12-22). For this run of the app only: a server may learn the field.
_OPTIONAL = ("reasoning_effort", "reasoning_format", "reasoning", "thinking", "enable_thinking", "thinking_token_budget",
             "temperature", "top_p", "top_k", "min_p", "frequency_penalty", "presence_penalty", "response_format",
             "prompt_cache_key", "stream_options", "chat_template_kwargs")
REFUSED: dict[str, set[str]] = {}  # "provider:model" -> the fields its server refused


def _without(body: dict, names) -> dict:
    """The request without these fields, at the top level and in the template's own switches."""
    out = {k: v for k, v in body.items() if k not in names}
    if kw := out.get("chat_template_kwargs"):
        out["chat_template_kwargs"] = {k: v for k, v in kw.items() if k not in names}
        if not out["chat_template_kwargs"]:
            out.pop("chat_template_kwargs")
    return out


def refused_fields(body: dict, text: str) -> set[str]:
    """The optional fields of this request that the server's error names. A plain word (thinking, reasoning,
    temperature) counts only when it is written as a field: quoted, or with a value or a sub-field after it."""
    sent = [k for k in _OPTIONAL if k in body] + list(body.get("chat_template_kwargs") or {})
    hit = {k for k in sent if re.search(rf"(?<![\w-]){k}(?![\w-])" if "_" in k else
                                        rf"""['"`]{k}(?:\.\w+)?['"`]|(?<![\w-]){k}(?:\.[a-z]|\s*[=:])""", text or "")}
    return hit - {"chat_template_kwargs"} or hit  # one switch named inside it: only that one goes


async def _refusal(resp: httpx.Response, body: dict, key: str) -> dict | None:
    """The request to send instead after a refused field, else None (every other error is reported as before)."""
    if resp.status_code not in (400, 422):
        return None
    text = (await resp.aread()).decode(errors="replace")[:4000]
    if classify_error(resp.status_code, text) not in ("bad_request", "http"):
        return None
    if not (names := refused_fields(body, text)):
        return None
    REFUSED.setdefault(key, set()).update(names)
    return _without(body, names)


@asynccontextmanager
async def _stream_post(c, url: str, body: dict, headers: dict, key: str):
    """A streamed POST that is sent again, at most three times, without the fields its server refuses."""
    for _ in range(3):
        async with c.stream("POST", url, json=body, headers=headers) as r:
            if (less := await _refusal(r, body, key)) is None:
                yield r
                return
        body = less
    async with c.stream("POST", url, json=body, headers=headers) as r:
        yield r


def _cached_of(u: dict) -> int:
    """H1: prompt tokens the provider served from its prompt cache (OpenAI-style details, DeepSeek's own field)."""
    return int((u.get("prompt_tokens_details") or {}).get("cached_tokens") or u.get("prompt_cache_hit_tokens")
               or u.get("cached_tokens") or 0)


def _connect_error(name: str, e: Exception) -> ProviderError:
    return ProviderError("unavailable", f"{name} is unreachable: {e}")


# ---------------------------------------------------------------- Ollama
# Ollama 0.40+ runs llama.cpp's own server: prompt_eval_count is then the whole prompt, also the part reused from the
# cache (measured 2026-12-22: the same 5472-token prompt read again in 0.2 s, counted 5472). Older Ollama counted only
# the part it evaluated. The cached part is what this prompt has in common with the start of a recent one (the server keeps
# the last prompts); told by time alone, a prompt read from the cache for 1468 of 1644 tokens was shown as "0 cached".
_OLLAMA_FULL: dict[str, bool] = {}
_COLD_TPS: dict[str, float] = {}  # reading speed of a prompt with nothing in the cache
_SENT_TEXT: dict[str, list[str]] = {}
_SEEN_LOAD: set[str] = set()  # models loaded while the app was open: only then is everything in the cache known here


async def _ollama_counts_all(base_url: str) -> bool:
    if base_url not in _OLLAMA_FULL:
        try:
            async with pooled(timeout=4) as c:
                v = (await c.get(f"{base_url}/api/version")).json().get("version", "")
            nums = [int(x) for x in re.findall(r"\d+", v)[:2]]
            _OLLAMA_FULL[base_url] = tuple(nums) >= (0, 40)
        except Exception:  # noqa: BLE001 - unknown: the older meaning (a lower bound)
            _OLLAMA_FULL[base_url] = False
    return _OLLAMA_FULL[base_url]


def _prompt_text(body: dict) -> str:
    tools = json.dumps(body["tools"], ensure_ascii=False) if body.get("tools") else ""
    return tools + "".join(f"\0{m['role']}\0{m['content']}" for m in body["messages"])


def _ollama_cached(model: str, count: int, seconds: float, text: str, load_ms: float, reply: str = "") -> int:
    """How much of a counted prompt came from the cache: the part it shares with the start of one of the last prompts."""
    import os
    seen = _SENT_TEXT.setdefault(model, [])
    if load_ms > 1000:
        _SEEN_LOAD.add(model)
        seen.clear()  # the model was loaded for this request: nothing was in the cache
    shared = max((len(os.path.commonprefix((text, old))) for old in seen), default=0)
    hit = int(count * shared / max(len(text), 1))
    cold = _COLD_TPS.get(model)
    if count >= 256 and seconds > 0 and hit < count * 0.1:
        # A model that was already loaded when the app started may hold prompts this list does not know: one of them
        # read in 0.5 s was taken for the cold speed, and every later turn was shown as "0 cached" (2026-12-22).
        if model in _SEEN_LOAD:
            _COLD_TPS[model] = count / seconds
    elif cold and seconds * cold > 3 * (count - hit) + 200:
        hit = max(0, int(count - seconds * cold))  # read far longer than the new part needs: the cache was gone
    seen.append(text + (f"\0assistant\0{reply}" if reply else ""))
    del seen[:-4]
    return min(hit, count)


class OllamaProvider(Provider):
    native_tools = True

    async def list_models(self) -> list[dict]:
        try:
            async with pooled(timeout=8) as c:
                r = await c.get(f"{self.base_url}/api/tags", headers=self.headers())
                await _raise_for(r, self.name)
                models = [{"id": m["name"], "context": None, "size": m.get("size")} for m in r.json().get("models", [])]
        except httpx.HTTPError as e:
            raise _connect_error(self.name, e)
        infos = await asyncio.gather(*(self.model_info(m["id"]) for m in models[:40]), return_exceptions=True)
        for m, info in zip(models, infos):
            if isinstance(info, dict):
                m.update({k: info.get(k) for k in ("context", "default_ctx", "tools", "vision", "thinking", "kv_per_token", "hybrid")})
        return models

    async def model_info(self, model: str) -> dict:
        try:
            async with pooled(timeout=10) as c:
                r = await c.post(f"{self.base_url}/api/show", json={"model": model}, headers=self.headers())
        except httpx.HTTPError:  # closed: what is known of the model without it
            from . import localservers
            rows = await asyncio.to_thread(localservers.known, self.name, self.cfg) if localservers.asleep(self.name, self.cfg) else []
            return next((m for m in rows if m["id"] in (model, f"{model}:latest")), {"context": None})
        if r.status_code >= 400:
            return {"context": None}
        d = r.json()
        ctx = next((v for k, v in (d.get("model_info") or {}).items() if k.endswith(".context_length")), None)
        m = re.search(r"num_ctx\s+(\d+)", d.get("parameters") or "")
        caps = d.get("capabilities")
        families = (d.get("details") or {}).get("families") or []
        from .families import learn_model
        learn_model(f"{self.name}:{model}", d.get("template") or "", d.get("details"), d.get("model_info"))
        from .memguard import kv_per_token
        mi = d.get("model_info") or {}
        own = (d.get("thinking") or {}).get("values") if isinstance(d.get("thinking"), dict) else None
        own = ["off" if v is False else "on" if v is True else str(v) for v in own] if isinstance(own, list) else None
        OLLAMA_LEVELS[(self.base_url, model)] = own or []
        return {"context": ctx, "effort_values": own, "default_ctx": int(m.group(1)) if m else None,
                "kv_per_token": kv_per_token(mi),
                # B12: a hybrid (recurrent + attention) model: Ollama keeps only its latest state and cannot go back
                # to where an earlier request ended (qwen35moe: *.ssm.*, *.full_attention_interval)
                "hybrid": any(".ssm." in k or k.endswith(".full_attention_interval") or ".recurrent" in k
                              for k in mi),
                "tools": ("tools" in caps) if isinstance(caps, list) else None,
                "thinking": ("thinking" in caps) if isinstance(caps, list) else None,
                "vision": ("vision" in caps) if isinstance(caps, list) else ("clip" in families or None)}

    async def running(self) -> list[str]:
        async with pooled(timeout=5) as c:
            r = await c.get(f"{self.base_url}/api/ps")
            return [m["name"] for m in r.json().get("models", [])]

    async def unload(self, model: str) -> None:
        async with pooled(timeout=30) as c:
            await c.post(f"{self.base_url}/api/generate", json={"model": model, "keep_alive": 0})

    async def fresh(self, model: str) -> None:
        """Unload the model and wait until its memory is back: the next request loads it anew. After an error of its own the
        server went on with a broken cache, and every later request ended in one repeated token (2026-12-24)."""
        import psutil
        async with pooled(timeout=httpx.Timeout(60, connect=5)) as c:
            await c.post(f"{self.base_url}/api/generate", json={"model": model, "keep_alive": 0})
        last = 0
        for _ in range(30):
            await asyncio.sleep(1)
            now = psutil.virtual_memory().available
            if last and abs(now - last) < 64 * 2**20:
                break
            last = now

    async def load(self, model: str, num_ctx: int | None) -> None:
        # H3: the model file is read into the page cache first (in order, once), so the load reads memory
        try:
            from .local_runtime import prefetch
            await asyncio.to_thread(prefetch, model)
        except Exception:  # noqa: BLE001 - a prefetch never stops a load
            pass
        body: dict = {"model": model, "keep_alive": keep_alive()}
        if num_ctx:
            from .memguard import num_thread
            from .local_runtime import prefill_opts
            body["options"] = {**prefill_opts(), "num_ctx": num_ctx, **({"num_thread": n} if (n := num_thread()) else {})}
        async with pooled(timeout=httpx.Timeout(600, connect=10)) as c:
            r = await c.post(f"{self.base_url}/api/generate", json=body)
            await _raise_for(r, self.name)

    @staticmethod
    def _messages(messages: list[dict]) -> list[dict]:
        out = []
        for m in messages:
            if m["role"] == "tool":
                out.append({"role": "tool", "content": m["content"], "tool_name": m.get("name", "")})
                continue
            msg: dict = {"role": m["role"], "content": m.get("content") or ""}
            if m.get("images"):
                msg["images"] = m["images"]
            if m.get("tool_calls"):
                msg["tool_calls"] = [{"function": {"name": c["name"], "arguments": c["arguments"]}} for c in m["tool_calls"]]
                if m.get("reasoning"):
                    # Ollama docs: a tool turn goes back with its thinking (the model continues its own reasoning)
                    msg["thinking"] = m["reasoning"]
            out.append(msg)
        return out

    async def stream(self, model, messages, opts):
        options = {k: v for k, v in opts.items() if k in ("temperature", "num_ctx", "top_p", "top_k", "min_p", "repeat_penalty", "repeat_last_n")}
        if self.local or not self.base_url.startswith("https://ollama.com"):
            from .memguard import num_thread
            from .local_runtime import prefill_opts
            if n := num_thread():  # only when the user chose "leave one core free" (memory guard on)
                options.setdefault("num_thread", n)
            for k, v in prefill_opts().items():  # the measured best (tune_prefill), same as the preload
                options.setdefault(k, v)
        else:  # Ollama Cloud: its own hardware and window - no local CPU threads, no local num_ctx limit
            options.pop("num_ctx", None)
        if opts.get("max_tokens"):
            options["num_predict"] = opts["max_tokens"]
        body: dict = {"model": model, "messages": self._messages(messages), "stream": opts.get("stream", self.cfg.get("streaming", True)),
                      "options": options, "keep_alive": keep_alive()}
        if "think" in opts:  # model profile: thinking on / off
            body["think"] = opts["think"]
        if opts.get("no_think"):  # a side call or a step right after a finished plan (finding 518: it was not sent here)
            body["think"] = False
        elif e := opts.get("effort"):  # effort: a model with levels takes its own word for it, the others on / off
            if e not in ("off", "on") and e not in OLLAMA_LEVELS.get((self.base_url, model), ()):
                # Ollama hands the word to the model's template: "medium" ended every request to Qwen4 (low / high only)
                # with HTTP 500 "Unexpected reasoning effort" (measured 2026-12-22)
                from . import families
                e = families.effort_switch(families.family(model)[1], e).get("reasoning_effort") or e
            body["think"] = False if e == "off" else True if e == "on" else e
        if body.get("think") in (False, True):
            from . import families
            if families.think_fixed(model):  # "off" is no level of it: the lowest one; "on" is its own default
                body.pop("think")
                if not (opts.get("think") is True or opts.get("effort") == "on"):
                    body["think"] = "low"
        if opts.get("tools"):
            body["tools"] = [{"type": "function", "function": t} for t in opts["tools"]]
        if opts.get("json") and not opts.get("tools"):
            body["format"] = "json"  # constrained decoding: a workflow draft is one JSON object (big test 2026-12-08)
        said, thought = [], False
        own = None
        from . import families, harmony
        if (families.dialect(model) == "harmony" and "format" not in body and body["stream"]
                and not self.base_url.startswith("https://ollama.com") and not any(m.get("images") for m in messages)):
            # the model's own format, written and read by the app (see harmony.py); its stream is the plain words
            asked = body.get("think")  # nothing chosen: "low" here, the same as effort_spec shows in the menu
            level = asked if asked in ("low", "medium", "high") else "medium" if opts.get("effort") == "on" or opts.get("think") is True else "low"
            own = harmony.Reader()
            text = harmony.prompt(messages, opts.get("tools"), level)
            body = {"model": model, "prompt": text, "raw": True, "stream": True, "options": options, "keep_alive": body["keep_alive"]}
        try:
            async with pooled(timeout=TIMEOUT) as c, \
                    c.stream("POST", f"{self.base_url}/api/{'generate' if own else 'chat'}", json=body, headers=self.headers()) as r:
                await _raise_for(r, self.name)
                async for line in r.aiter_lines():
                    if not line.strip():
                        continue
                    try:
                        d = json.loads(line)
                    except json.JSONDecodeError:
                        continue  # a cut line never ends the task with an internal error
                    if d.get("error"):
                        raise ProviderError(classify_error(400, d["error"]) if "tool" in d["error"] else stream_error(d["error"]).code, d["error"])
                    if own:
                        for evt in own.feed(d.get("response") or "") + (own.end(d.get("done_reason") or "") if d.get("done") else []):
                            thought = thought or evt["type"] == "thinking"
                            if evt["type"] == "text":
                                said.append(evt["text"])
                            yield evt
                    msg = d.get("message", {})
                    if t := msg.get("thinking"):
                        thought = True
                        yield {"type": "thinking", "text": t}
                    if t := msg.get("content"):
                        said.append(t)
                        yield {"type": "text", "text": t}
                    for call in msg.get("tool_calls") or []:
                        fn = call.get("function", {})
                        yield {"type": "tool_call", "id": call.get("id") or uuid.uuid4().hex[:12],
                               "name": fn.get("name", ""), "arguments": _args(fn.get("arguments"))}
                    if d.get("done"):
                        if d.get("done_reason") == "length" and not own:
                            # The output limit (num_predict) or the end of the window stopped the model mid-answer:
                            # reported like a cloud provider's finish_reason "length", so the task keeps what was
                            # written and continues it instead of taking a cut answer or a half file as finished.
                            yield {"type": "truncated", "name": None, "chars": 0, "reason": "length"}
                        times = {key: d[key] / 1_000_000 for key in ("eval_duration", "prompt_eval_duration", "load_duration")
                                 if d.get(key)}
                        n = d.get("prompt_eval_count")
                        if n and await _ollama_counts_all(self.base_url):
                            # the whole prompt; the part reused from the cache is told by _ollama_cached
                            hit = int(d["prompt_eval_cached_count"]) if d.get("prompt_eval_cached_count") is not None else _ollama_cached(model, int(n), (d.get("prompt_eval_duration") or 0) / 1e9, body["prompt"] if own else _prompt_text(body),
                                                 times.get("load_duration", 0), "" if thought else "".join(said))
                            yield {"type": "usage", "input": n, "output": d.get("eval_count"), "cached": hit, **times}
                        else:
                            # older Ollama: prompt_eval_count leaves out the reused prefix - "partial" tells the
                            # context meter it is a lower bound, not the prompt's size.
                            yield {"type": "usage", "input": n, "output": d.get("eval_count"), "partial": True, **times}
        except httpx.ConnectError as e:
            raise _connect_error(self.name, e)
        yield {"type": "done"}


# ---------------------------------------------------------------- OpenAI-compatible
# OpenAI-style servers that accept response_format {"type": "json_object"} (their API docs); vLLM (EVREN) too.
JSON_MODE_HOSTS = ("api.openai.com", "integrate.api.nvidia.com", "openrouter.ai", "api.groq.com", "api.deepseek.com",
                   "api.mistral.ai", "generativelanguage.googleapis.com", "api.cerebras.ai", "api.together.xyz",
                   "api.fireworks.ai")


OLLAMA_LEVELS: dict[tuple[str, str], list[str]] = {}  # (Ollama address, model) -> the levels Ollama itself names for it
LMS_THINK_OFF: dict[tuple[str, str], bool] = {}  # (LM Studio address, model) -> its thinking can be switched off


class OpenAICompatProvider(Provider):
    """OpenAI and OpenAI-compatible servers (LM Studio, Groq, OpenRouter, EVREN, gateways...)."""
    native_tools = True
    own_template = False  # a server of this computer that takes the switches of the model's own chat template

    async def list_models(self) -> list[dict]:
        if "generativelanguage.googleapis.com" in self.base_url:
            # Gemini's OpenAI-compatible listing has no capabilities and lists image / video / embedding / TTS models
            # as chat models: the native listing says what each one does (methods, window, thinking).
            native = await _gemini_native_models(self.cfg, self.headers())
            if native:
                return [m for m in native if not retired(self.cfg, m["id"])]
        try:
            async with pooled(timeout=15) as c:
                r = await c.get(f"{self.base_url}/models", headers=self.headers())
                await _raise_for(r, self.name)
                data = r.json()
        except httpx.HTTPError as e:
            raise _connect_error(self.name, e)
        items = data.get("data", data if isinstance(data, list) else [])
        own = await self._lms_models() if self.local else {}
        if own:
            from . import localpool, template_facts
            for key, d in own.items():  # its files are in the shared pool: the family, the call form and the switches
                await asyncio.to_thread(localpool.learn_as, self.name, key)  # come from the file itself
                # "trained_for_tool_use" is false for a renamed model whose template has a call form (Cyber Coder)
                if template_facts.of(f"{self.name}:{key}").get("dialect"):
                    d["tools"] = True
        out = []
        for m in items:
            if not (isinstance(m, dict) and m.get("id")):
                continue
            if m.get("task") and m["task"] not in ("chat", "vision_chat"):  # EVREN: skip embedding/ocr/tts models
                continue
            if NOT_CHAT.search(m["id"]) or NOT_CHAT_EXTRA.search(m["id"].split("/")[-1]) or retired(self.cfg, m["id"]):  # embeddings, rerankers, speech, CLIP...
                continue
            outs = (m.get("architecture") or {}).get("output_modalities")
            if isinstance(outs, list) and outs and "text" not in outs:  # OpenRouter: image / audio-only output models
                continue
            if not _chat_by_meta(m):  # the listing's own type / capability fields say it is no chat model
                continue
            caps = _caps_from(m)
            # Listings without capabilities (NVIDIA NIM, Groq, Mistral, DeepSeek, Together...): from the model's name
            for k, v in infer_caps(m["id"]).items():
                if caps.get(k) is None:
                    caps[k] = v
            if "openrouter" in self.base_url and caps.get("effort_values"):
                from .families import OPENROUTER
                OPENROUTER[m["id"]] = caps["effort_values"]
            told = {k: v for k, v in own.get(m["id"], {}).items() if k in ("context", "tools", "vision", "thinking", "effort_values") and v is not None}
            out.append({"id": m["id"], "context": _ctx_from(m), **caps, **told})
        return out or await super().list_models()

    def _root(self) -> str:
        return re.sub(r"/v1$", "", self.base_url)

    async def _lms_models(self) -> dict[str, dict]:
        """LM Studio 0.4+: what its own listing says about each model (window, vision, tools, whether thinking can be
        switched). {} for every other local server."""
        try:
            async with pooled(timeout=5) as c:
                r = await c.get(f"{self._root()}/api/v1/models", headers=self.headers())
            rows = r.json().get("models") if r.status_code < 400 else None
        except (httpx.HTTPError, ValueError, AttributeError):
            return {}
        out = {}
        for m in rows if isinstance(rows, list) else []:
            caps = m.get("capabilities") or {}
            think = (caps.get("reasoning") or {}).get("allowed_options") or []
            loaded = next((i for i in m.get("loaded_instances") or [] if isinstance(i, dict)), {})
            out[m.get("key")] = {"context": m.get("max_context_length"), "tools": caps.get("trained_for_tool_use"),
                                 "default_ctx": (loaded.get("config") or {}).get("context_length"),
                                 "state": "loaded" if loaded else "not-loaded",
                                 "vision": caps.get("vision"), "thinking": bool(think) if caps else None,
                                 "effort_values": think or None}
            LMS_THINK_OFF[(self.base_url, m.get("key"))] = "off" in think
        return out

    async def model_info(self, model: str) -> dict:
        if self.local and (info := (await self._lms_models()).get(model)):
            from . import template_facts
            if template_facts.of(f"{self.name}:{model}").get("dialect"):  # as in list_models
                info["tools"] = True
            return info
        if self.local:  # LM Studio before 0.4: max / loaded context only
            try:
                async with pooled(timeout=5) as c:
                    r = await c.get(f"{self._root()}/api/v0/models/{model}")
                    if r.status_code < 400:
                        d = r.json()
                        return {"context": d.get("max_context_length"), "default_ctx": d.get("loaded_context_length"),
                                "state": d.get("state")}
            except httpx.HTTPError:
                pass
        if not self.local and "generativelanguage.googleapis.com" not in self.base_url:
            # F27: a server that describes each model at /models/{id} (EVREN: context, answer limit, tools, thinking,
            # effort values, vision, image cap; OpenRouter, vLLM and gateways: some of them) is read once per model
            # and kept - also when it says nothing (no second request) - and used before any guess from the name.
            if (key := f"{self.name}:{model}") not in MODEL_CAPS:
                MODEL_CAPS[key] = {}
                try:
                    async with pooled(timeout=8) as c:
                        r = await c.get(f"{self.base_url}/models/{model}", headers=self.headers())
                        d = r.json() if r.status_code < 400 else None
                        d = (d.get("data") if isinstance(d, dict) and isinstance(d.get("data"), dict) else d)
                        if isinstance(d, dict):
                            MODEL_CAPS[key] = {"context": _ctx_from(d), **_caps_from(d)}
                except (httpx.HTTPError, ValueError):
                    pass
            if info := {k: v for k, v in MODEL_CAPS.get(key, {}).items() if v is not None}:
                base = await super().model_info(model)
                return {**base, **{k: v for k, v in info.items() if v is not None}}
        return await super().model_info(model)

    @property
    def is_evren(self) -> bool:
        return "evren" in self.name or "ssyz.org.tr" in self.base_url

    async def test(self) -> dict:
        out: dict = {}
        if self.is_evren:  # EVREN: terms must be accepted before models/chat work
            async with pooled(timeout=15) as c:
                r = await c.get(f"{self._root()}/v1/terms/status", headers=self.headers())
                await _raise_for(r, self.name)
                out["terms"] = r.json()
                if not out["terms"].get("accepted"):
                    return {**out, "models": 0}
                q = await c.get(f"{self._root()}/v1/quota", headers=self.headers())
                if q.status_code < 400:
                    out["quota"] = q.json()
        return {**out, **(await super().test())}

    async def terms(self) -> dict:
        async with pooled(timeout=15) as c:
            st = await c.get(f"{self._root()}/v1/terms/status", headers=self.headers())
            await _raise_for(st, self.name)
            tx = await c.get(f"{self._root()}/v1/terms/text", headers=self.headers())
            await _raise_for(tx, self.name)
        return {**st.json(), **tx.json()}

    async def accept_terms(self, version: int) -> dict:
        async with pooled(timeout=15) as c:
            r = await c.post(f"{self._root()}/v1/terms/accept", json={"version": version}, headers=self.headers())
            await _raise_for(r, self.name)
            return r.json()

    def _tool_stream_failed(self, model: str, opts: dict, err: ProviderError) -> ProviderError:
        """A streamed tool request that the server's tool parser broke: the next try of this model's tool requests
        goes without streaming (NIM's documented workaround), the error is retried as usual."""
        if opts.get("tools") and "nvidia" in self.base_url and TOOL_PARSER_ERROR.search(str(err)):
            NO_TOOL_STREAM.add(f"{self.name}:{model}")
        return err

    @staticmethod
    def _messages(messages: list[dict]) -> list[dict]:
        out = []
        for m in messages:
            if m["role"] == "tool":
                out.append({"role": "tool", "tool_call_id": m["tool_call_id"], "content": m["content"]})
                continue
            if m.get("tool_calls"):
                out.append({"role": "assistant", "content": m.get("content") or None,
                            **({"_reasoning": m["reasoning"]} if m.get("reasoning") else {}), "tool_calls": [
                    {"id": c["id"], "type": "function",
                     "function": {"name": c["name"], "arguments": json.dumps(c["arguments"], ensure_ascii=False)},
                     # Gemini: the call's thought signature must come back with it, or the next request fails (400)
                     **({"extra_content": c["extra"]} if c.get("extra") else {})}
                    for c in m["tool_calls"]]})
                continue
            if not m.get("images"):
                out.append({"role": m["role"], "content": m["content"]})
                continue
            parts = [{"type": "text", "text": m["content"]}] + [
                {"type": "image_url", "image_url": {"url": f"data:image/png;base64,{b}"}} for b in m["images"]]
            out.append({"role": m["role"], "content": parts})
        return out

    def _answered_by(self, model: str, d: dict) -> dict | None:
        """X6 (FINDINGS2 §A): without a routing header, the `model` field of the response names the model that
        answered (OpenRouter `auto`, most OpenAI-compatible gateways, in the first stream chunk). Recorded only when
        its family differs from the requested name's: a dated or prefixed name of the same model changes nothing."""
        got = d.get("model") if isinstance(d, dict) else None
        if not isinstance(got, str) or not got.strip() or got.strip() == model:
            return None
        from . import families
        got = got.strip()
        if families.family(got)[0] == families.family(model)[0]:
            return None
        ROUTED[f"{self.name}:{model}"] = got
        return {"type": "routed", "model": got}

    def _route_headers(self, model: str, headers) -> list[dict]:
        """F26 / F30 (EVREN docs): the model an `auto` request was routed to, and images the server dropped."""
        out = []
        if routed := (headers.get("x-evren-routed-model") or "").strip():
            ROUTED[f"{self.name}:{model}"] = routed
            out.append({"type": "routed", "model": routed})
        if dropped := (headers.get("x-evren-images-dropped") or "").strip():
            out.append({"type": "notice", "code": "images_dropped", "text": dropped})
        return out

    async def stream(self, model, messages, opts):
        """Chat Completions; on OpenAI's own API a model that refuses function tools there (item 20: reported for
        GPT-5.5 with a reasoning effort) goes through the Responses API instead - once learned, for the session."""
        key = f"{self.name}:{model}"
        if key not in RESPONSES_API:
            produced = False
            try:
                async for evt in self._chat_stream(model, messages, opts):
                    produced = produced or evt.get("type") not in ("routed", "notice", "ping")
                    yield evt
                return
            except ProviderError as err:
                if produced or not _wants_responses(self.base_url, opts, err):
                    raise
                RESPONSES_API.add(key)
        async for evt in self._responses_stream(model, messages, opts):
            yield evt

    @staticmethod
    def _responses_input(messages: list[dict]) -> tuple[str, list[dict]]:
        """(instructions, input items) of the Responses API from the app's messages."""
        system, items = [], []
        for m in messages:
            role = m["role"]
            if role == "system":
                system.append(m.get("content") or "")
            elif role == "tool":
                items.append({"type": "function_call_output", "call_id": m["tool_call_id"],
                              "output": m.get("content") or ""})
            elif m.get("tool_calls"):
                if m.get("content"):
                    items.append({"role": "assistant", "content": m["content"]})
                items += [{"type": "function_call", "call_id": c["id"], "name": c["name"],
                           "arguments": json.dumps(c["arguments"], ensure_ascii=False)} for c in m["tool_calls"]]
            elif m.get("images") and role == "user":
                items.append({"role": "user", "content": [{"type": "input_text", "text": m.get("content") or ""}] + [
                    {"type": "input_image", "image_url": f"data:image/png;base64,{b}"} for b in m["images"]]})
            else:
                items.append({"role": role, "content": m.get("content") or ""})
        return "\n\n".join(s for s in system if s), items

    async def _responses_stream(self, model, messages, opts):
        instructions, items = self._responses_input(messages)
        body: dict = {"model": model, "input": items, "stream": True, "store": False}
        if instructions:
            body["instructions"] = instructions
        if opts.get("tools"):
            body["tools"] = [{"type": "function", "name": t["name"], "description": t.get("description") or "",
                              "parameters": t.get("parameters") or {"type": "object", "properties": {}}}
                             for t in opts["tools"]]
        if (e := opts.get("effort")) and e not in ("on", "off"):
            body["reasoning"] = {"effort": e, "summary": "auto"}
        if opts.get("max_tokens"):
            body["max_output_tokens"] = opts["max_tokens"]
        hint_body, hint_headers = cache_hints(self.base_url, opts)
        body.update(hint_body)
        calls: dict[int, dict] = {}
        try:
            async with pooled(timeout=TIMEOUT) as c:
                async with c.stream("POST", f"{self.base_url}/responses", json=body,
                                    headers={**self.headers(), **hint_headers}) as r:
                    await _raise_for(r, self.name)
                    async for d in _sse(r):
                        if d.get("_ping"):
                            yield {"type": "ping"}
                            continue
                        t = d.get("type") or ""
                        if t == "response.output_text.delta" and d.get("delta"):
                            yield {"type": "text", "text": d["delta"]}
                        elif t in ("response.reasoning_summary_text.delta", "response.reasoning_text.delta") \
                                and d.get("delta"):
                            yield {"type": "thinking", "text": d["delta"]}
                        elif t == "response.output_item.added" and (it := d.get("item") or {}).get("type") == "function_call":
                            idx = int(d.get("output_index") or len(calls))
                            calls[idx] = {"id": it.get("call_id") or it.get("id"), "name": it.get("name") or "",
                                          "args": it.get("arguments") or ""}
                            yield {"type": "tool_call_start", "name": calls[idx]["name"], "chars": 0, "index": idx,
                                   "delta": ""}
                        elif t == "response.function_call_arguments.delta":
                            idx = int(d.get("output_index") or 0)
                            slot = calls.setdefault(idx, {"id": d.get("item_id"), "name": "", "args": ""})
                            slot["args"] += d.get("delta") or ""
                            yield {"type": "tool_call_progress", "name": slot["name"], "chars": len(slot["args"]),
                                   "index": idx, "delta": d.get("delta") or ""}
                        elif t == "response.output_item.done" and (it := d.get("item") or {}).get("type") == "function_call":
                            idx = int(d.get("output_index") or 0)
                            slot = calls.setdefault(idx, {"id": None, "name": "", "args": ""})
                            slot.update(id=it.get("call_id") or slot["id"], name=it.get("name") or slot["name"],
                                        args=it.get("arguments") or slot["args"])
                        elif t in ("response.completed", "response.incomplete"):
                            resp = d.get("response") or {}
                            u = resp.get("usage") or {}
                            if u:
                                yield {"type": "usage", "input": u.get("input_tokens"), "output": u.get("output_tokens"),
                                       "reasoning": (u.get("output_tokens_details") or {}).get("reasoning_tokens"),
                                       "cached": (u.get("input_tokens_details") or {}).get("cached_tokens") or 0}
                            if t == "response.incomplete":
                                cut = next((s for s in calls.values() if "_raw" in _args(s["args"])), None)
                                yield {"type": "truncated", "name": cut["name"] if cut else None,
                                       "chars": len(cut["args"]) if cut else 0, "reason": "length"}
                                calls = {k: v for k, v in calls.items() if v is not cut}
                        elif t in ("error", "response.failed"):
                            err = d.get("error") or (d.get("response") or {}).get("error") or d
                            raise stream_error(err)
        except httpx.ConnectError as e:
            raise _connect_error(self.name, e)
        for slot in calls.values():
            args = _args(slot["args"])
            if "_raw" in args and slot["args"].strip():
                yield {"type": "truncated", "name": slot["name"], "chars": len(slot["args"]), "reason": "cut"}
                continue
            yield {"type": "tool_call", "id": slot["id"] or uuid.uuid4().hex[:12], "name": slot["name"],
                   "arguments": args}

    async def _chat_stream(self, model, messages, opts):
        streaming = opts.get("stream", self.cfg.get("streaming", True))
        if streaming and opts.get("tools") and f"{self.name}:{model}" in NO_TOOL_STREAM:
            streaming = False  # this model's tool parser broke while streaming (see _tool_stream_failed)
        if self.is_evren:
            # F30: at most the model's image cap (EVREN: 8 per request, data URLs); the oldest go first and it is said
            cap = (MODEL_CAPS.get(f"{self.name}:{model}") or {}).get("max_images") or 8
            total = sum(len(m.get("images") or []) for m in messages)
            if total > cap:
                drop, kept_msgs = total - cap, []
                for m in messages:
                    if drop and m.get("images"):
                        n = min(drop, len(m["images"]))
                        m, drop = {**m, "images": m["images"][n:]}, drop - n
                    kept_msgs.append(m)
                messages = kept_msgs
                yield {"type": "notice", "code": "images_dropped",
                       "text": f"{total - cap} of {total} images (this model takes at most {cap} per request)"}
        body: dict = {"model": model, "messages": self._messages(messages), "stream": streaming}
        if "mistral.ai" in self.base_url:
            body["messages"] = _mistral_ids(body["messages"])
        from . import families
        # F26: an `auto` model answers with the model EVREN routed it to (X-Evren-Routed-Model of the last answer)
        fam = families.resolve_id(f"{self.name}:{model}")
        back = fam["reasoning_back"]
        # F14 (2026-12-10): the reasoning goes back by FAMILY, not by host. DeepSeek V3.2/V4, Kimi K2.6/K3, MiniMax M3,
        # MiMo, GLM (preserved thinking), Qwen3.6/Qwen4 and gpt-oss need an assistant turn's reasoning with its tool
        # calls (HTTP 400 or a broken tool loop otherwise), whichever server runs them. Only in a native tool loop (the
        # rule's scope); MiniMax M2 keeps it as <think> in the content instead.
        give_back = back in ("field", "content_think") and (bool(opts.get("tools")) or "api.deepseek.com" in self.base_url)
        field = "reasoning" if fam["family"] == "gpt-oss" and "api.groq.com" not in self.base_url else "reasoning_content"
        for m in body["messages"]:
            r = m.pop("_reasoning", None)
            if not (r and give_back):
                continue
            if back == "content_think":
                m["content"] = f"<think>{r}</think>" + (m.get("content") or "")
            else:
                m[field] = r
        if fam["escape_think_tags"]:
            # A literal <think> / </think> in the prompt ends DeepSeek's reasoning (EVREN docs): written escaped.
            for m in body["messages"]:
                if m.get("role") in ("user", "tool", "system") and isinstance(m.get("content"), str) \
                        and "think>" in m["content"]:
                    m["content"] = re.sub(r"<(/?)think>", r"&lt;\1think&gt;", m["content"])
        if "temperature" in opts:
            body["temperature"] = opts["temperature"]
        # F17b / F24: the rest of the model card's sampling (top_p everywhere; top_k and presence_penalty only on vLLM /
        # SGLang / NIM servers, which take them - OpenAI itself rejects top_k)
        if "top_p" in opts:
            body["top_p"] = opts["top_p"]
        if self.is_evren or "integrate.api.nvidia.com" in self.base_url or self.cfg.get("template_kwargs"):
            for k in ("top_k", "min_p", "presence_penalty"):
                if k in opts:
                    body[k] = opts[k]
        if opts.get("repeat_penalty") and not _no_penalty(self.base_url, model):
            # The OpenAI-style counterpart of a repeat penalty: after a generation loop the next try repeats less.
            body["frequency_penalty"] = round(min(1.0, (float(opts["repeat_penalty"]) - 1) * 2.5), 2)
        if opts.get("max_tokens"):
            body["max_tokens"] = opts["max_tokens"]
        if _openai_reasoning(self.base_url, model):
            # o-series / gpt-5: the limit counts reasoning + answer and has its own name; sampling is fixed
            if "max_tokens" in body:
                body["max_completion_tokens"] = body.pop("max_tokens")
            body.pop("temperature", None)
            body.pop("top_p", None)
        if _fixed_sampling(self.base_url, model):
            body.pop("temperature", None)
            body.pop("top_p", None)
        off = opts.get("no_think") or opts.get("think") is False or opts.get("effort") == "off"
        # the level: the user's, else the one real runs showed to be enough for this family (families.run_effort)
        level = opts.get("effort") or (None if off else fam["run_effort"])
        host = families.host_effort(self.base_url, model, "off" if off else level or "on") if off or level or opts.get("think") else None
        if level and level not in ("on", "off") and "openrouter" not in self.base_url and (sw := families.effort_switch(fam, level)):
            level = sw.get("reasoning_effort") or level  # the model's own word for it (Kimi K3 has no "medium")
        if host is None and off and "gpt-oss" in model.lower() and "openrouter" not in self.base_url:
            host = {"reasoning_effort": "low"}  # it always thinks: its lowest level
        if host is not None:  # this provider documents its own field for it
            body.update(host)
        elif "openrouter" in self.base_url and off:
            # a model that cannot stop thinking takes its lowest level: "enabled": false is an error for it
            own = families.OPENROUTER.get(model) or []
            low = next((v for v in EFFORT_ORDER[1:] if v in own), "")
            body["reasoning"] = {"enabled": False} if not own or "none" in own else {"effort": low} if low else {"enabled": True}
        elif e := level:  # reasoning effort: OpenRouter's reasoning object, else OpenAI's field
            if "openrouter" in self.base_url:
                body["reasoning"] = {"enabled": True} if e == "on" else {"effort": e}
            elif e not in ("off", "on"):
                body["reasoning_effort"] = e
        elif "think" in opts:  # model profile: OpenRouter's reasoning switch, else the OpenAI reasoning_effort field
            if "openrouter" in self.base_url:
                body["reasoning"] = {"enabled": opts["think"]}
            elif opts["think"]:
                body["reasoning_effort"] = "medium"
        if opts.get("tools"):
            body["tools"] = [{"type": "function", "function": t} for t in opts["tools"]]
        if opts.get("tools") and "api.groq.com" in self.base_url and re.search(r"qwen", model, re.I):
            # Groq: with tools a reasoning model's format must be parsed or hidden ("raw" is a 400). Only its Qwen
            # reasoning models take the field (gpt-oss uses include_reasoning, other models reject it).
            body["reasoning_format"] = "hidden" if off else "parsed"
        if (sw := _thinking_switch(self.base_url, model, opts)) is not None:
            body.update(sw)
            if not {"low", "high"} & set(families.host_levels(self.base_url, model) or ()):
                body.pop("reasoning_effort", None)  # Kimi K2.x / GLM take their own switch, not this field (Kimi docs)
        if off and self.local and LMS_THINK_OFF.get((self.base_url, model)):
            body["reasoning_effort"] = "none"  # LM Studio: its switch; it does not read chat_template_kwargs (measured)
        # vLLM / SGLang / NIM servers read chat_template_kwargs; a self-hosted one is marked so in its provider settings
        template_server = self.is_evren or "integrate.api.nvidia.com" in self.base_url or bool(self.cfg.get("template_kwargs"))
        if fam["think_line"] and (off or (opts.get("tools") and fam["tools_think_off"])):
            # Llama-Nemotron: the switch is a line of the system prompt, and tool calls work only with it off (NIM).
            line = fam["think_line"].format(on_off="off")
            if body["messages"] and body["messages"][0].get("role") == "system":
                body["messages"][0] = {**body["messages"][0],
                                       "content": f"{line}\n\n{body['messages'][0].get('content') or ''}"}
            else:
                body["messages"].insert(0, {"role": "system", "content": line})
        elif off and (template_server or self.own_template):
            # vLLM / NIM ignore reasoning_effort; the template's own switch really turns reasoning off (checked on
            # EVREN: 0 reasoning tokens). Which switch: the model's profile (families), read from its template. A
            # model that cannot stop reasoning gets its lowest level instead. Nothing known: both usual keys - a key
            # the template does not use is ignored.
            body["chat_template_kwargs"] = (dict(fam["no_reasoning"]) if fam["no_reasoning"] or fam["always_thinks"]
                                            else {"enable_thinking": False, "thinking": False})
            body.pop("reasoning_effort", None)
        elif template_server and level and level != "off":
            # A level (or "on" for a model that reasons only when asked, Gemma 4 / Laguna XS) in the template's words
            kwargs = {**fam["on"], **(families.effort_switch(fam, level) if level != "on" else {})}
            if kwargs or fam["think_effort"]:
                body.setdefault("chat_template_kwargs", {}).update(kwargs)
                body.pop("reasoning_effort", None)
        elif self.own_template and (want := opts.get("effort") or ("on" if opts.get("think") else "")):
            # llama-server and Colibri: only what the user chose is sent (Colibri does not reason unless told)
            body["chat_template_kwargs"] = {**({fam["think_key"]: True} if fam["think_key"] else {}), **fam["on"],
                                            **(families.effort_switch(fam, want) if want != "on" else {})}
            body.pop("reasoning_effort", None)
        if off and self.is_evren and not fam["always_thinks"]:
            # F28: EVREN's documented switch, the same for all its chat models (EVREN API docs): top-level thinking,
            # sent together with the template key (both measured / documented to work; unknown fields are ignored).
            body["thinking"] = False
            body.pop("reasoning_effort", None)
        # S1 (2026-12-11): a router alias (EVREN auto: the provider picks the model per request) gets no model-specific
        # template kwargs - the family is only the LAST answerer's guess. OpenCode/Cline send none to EVREN auto and
        # were measured faster on the same models at the same hour.
        routed_alias = f"{self.name}:{model}" in ROUTED or (self.is_evren and model == "auto")
        if not off and template_server and fam["preserve"] and opts.get("tools") and not routed_alias:
            # F14/F17/F18: earlier reasoning stays in the prompt (Qwen3.6 / Qwen4 preserve_thinking - without it Qwen3.6
            # loops on tool calls with empty arguments; GLM clear_thinking=false). Template kwargs a template does not
            # use are ignored.
            body.setdefault("chat_template_kwargs", {}).update(fam["preserve"])
        if body.get("chat_template_kwargs") == {}:
            body.pop("chat_template_kwargs")
        if not off and fam["family"] == "glm" and ("api.z.ai" in self.base_url or "bigmodel.cn" in self.base_url) \
                and opts.get("tools"):
            body["thinking"] = {**(body.get("thinking") if isinstance(body.get("thinking"), dict) else
                                   {"type": "enabled"}), "clear_thinking": False}  # Z.ai preserved thinking
        if not off and template_server and fam["min_max_tokens"] and body.get("max_tokens") and body["max_tokens"] < fam["min_max_tokens"]:
            # F23: the limit is shared with the reasoning (DeepSeek / Qwen on EVREN): under 2048 nothing is answered.
            body["max_tokens"] = fam["min_max_tokens"]
        if not off and self.is_evren and opts.get("tools"):  # thinking on too: past the cap nothing is written; vLLM ignores unknown fields
            # A provider that ends every request after a fixed time (EVREN ~194 s, measured): reasoning that takes
            # most of it leaves no time to write (every turn of a game "broke off after thinking"). The reasoning is
            # given a budget that fits the cap at this model's speed (NIM / vLLM thinking_token_budget).
            from . import router as _router
            if cap := _router.request_cap(f"{self.name}:{model}"):
                tps = float(opts.get("tps") or 15)
                body["thinking_token_budget"] = int(max(1024, min(8192, cap * 0.45 * tps)))
        if opts.get("json") and not opts.get("tools") and (self.is_evren or any(h in self.base_url for h in JSON_MODE_HOSTS)):
            # One JSON object (a workflow draft): the server's JSON mode instead of free text. EVREN's wf_table draft
            # broke on "Expecting ',' delimiter" (retest 2026-12-08, I6). Only servers known to take the field.
            body["response_format"] = {"type": "json_object"}
        if streaming:
            body["stream_options"] = {"include_usage": True}
        url = f"{self.base_url}/chat/completions"
        hint_body, hint_headers = cache_hints(self.base_url, opts)
        body.update(hint_body)
        refused_key = f"{self.name}:{model}"
        if REFUSED.get(refused_key):
            body = _without(body, REFUSED[refused_key])
        req_headers = {**self.headers(), **hint_headers}
        try:
            async with pooled(timeout=TIMEOUT) as c:
                if not streaming:
                    r = await c.post(url, json=body, headers=req_headers)
                    for _ in range(3):
                        if (less := await _refusal(r, body, refused_key)) is None:
                            break
                        body = less
                        r = await c.post(url, json=body, headers=req_headers)
                    await _raise_for(r, self.name)
                    routed_seen = False
                    for evt in self._route_headers(model, getattr(r, "headers", None) or {}):
                        routed_seen = routed_seen or evt["type"] == "routed"
                        yield evt
                    d = r.json()
                    if not routed_seen and (ans := self._answered_by(model, d)):
                        yield ans
                    for ch in d.get("choices", []):
                        msg = ch.get("message") or {}
                        if t := msg.get("reasoning_content") or msg.get("reasoning"):
                            yield {"type": "thinking", "text": t if isinstance(t, str) else split_content(t)[0] or split_content(t)[1]}
                        th, t = split_content(msg.get("content"))
                        if th:
                            yield {"type": "thinking", "text": th}
                        if t:
                            yield {"type": "text", "text": t}
                        for call in msg.get("tool_calls") or []:
                            fn = call.get("function", {})
                            yield {"type": "tool_call", "id": call.get("id") or uuid.uuid4().hex[:12],
                                   "name": fn.get("name", ""), "arguments": _args(fn.get("arguments")),
                                   **({"extra": call["extra_content"]} if call.get("extra_content") else {})}
                    if u := d.get("usage"):
                        yield {"type": "usage", "input": u.get("prompt_tokens"), "output": u.get("completion_tokens"),
                               "reasoning": (u.get("completion_tokens_details") or {}).get("reasoning_tokens"),
                               "cached": _cached_of(u)}
                else:
                    calls: dict[int, dict] = {}
                    last_usage = None
                    last_timings = None
                    finish = None
                    ended = False  # the provider's own "[DONE]" arrived
                    produced = 0  # characters of reasoning received
                    answered = False  # any answer text or tool call arrived
                    sent_at, first_at, said = time.monotonic(), 0.0, []
                    async with _stream_post(c, url, body, req_headers, refused_key) as r:
                        await _raise_for(r, self.name)
                        routed_seen = False
                        for evt in self._route_headers(model, getattr(r, "headers", None) or {}):
                            routed_seen = routed_seen or evt["type"] == "routed"
                            yield evt
                        async for d in _sse(r):
                            if d.get("_ping"):
                                yield {"type": "ping"}
                                continue
                            if not routed_seen and (ans := self._answered_by(model, d)):
                                routed_seen = True
                                yield ans
                            if d.get("_done"):
                                ended = True
                                continue
                            for ch in d.get("choices") or []:
                                dl = ch.get("delta") or {}
                                produced += len(str(dl.get("reasoning_content") or dl.get("reasoning") or ""))
                                if dl.get("content") or dl.get("tool_calls"):
                                    answered = True
                                if not first_at and (produced or answered):
                                    first_at = time.monotonic()
                            if d.get("error"):
                                raise self._tool_stream_failed(model, opts, stream_error(d["error"]))
                            for ch in d.get("choices") or []:
                                finish = ch.get("finish_reason") or finish
                                if ch.get("error"):
                                    raise self._tool_stream_failed(model, opts, stream_error(ch["error"]))
                                delta = ch.get("delta") or {}
                                if t := delta.get("reasoning_content") or delta.get("reasoning"):
                                    yield {"type": "thinking", "text": t if isinstance(t, str) else split_content(t)[0] or split_content(t)[1]}
                                th, t = split_content(delta.get("content"))
                                if th:
                                    yield {"type": "thinking", "text": th}
                                if t:
                                    said.append(t)
                                    yield {"type": "text", "text": t}
                                for tc in delta.get("tool_calls") or []:  # arguments arrive in fragments
                                    if "index" in tc:
                                        idx = tc["index"]
                                    else:
                                        # No index (SambaNova, Gemini): a fragment without its own id/name belongs
                                        # to the call before it; one with a new id or a name starts the next call.
                                        last = max(calls) if calls else None
                                        tid, tname = tc.get("id"), (tc.get("function") or {}).get("name")
                                        fresh = (last is None or bool(tid and tid != calls[last]["id"])
                                                 or bool(tname and not tid))
                                        idx = len(calls) if fresh else last
                                    new = idx not in calls
                                    slot = calls.setdefault(idx, {"id": None, "name": "", "args": "", "extra": None})
                                    slot["id"] = tc.get("id") or slot["id"]
                                    slot["extra"] = tc.get("extra_content") or slot["extra"]
                                    fn = tc.get("function") or {}
                                    # Some OpenAI-compatible servers repeat the whole name on every fragment
                                    # (the spec sends it once): joined, my_location became my_locationmy_location...
                                    if (n := fn.get("name") or "") and n != slot["name"]:
                                        slot["name"] += n
                                    slot["args"] += fn.get("arguments") or ""
                                    yield {"type": "tool_call_start" if new else "tool_call_progress",
                                           "name": slot["name"], "chars": len(slot["args"]), "index": idx,
                                           "delta": fn.get("arguments") or "", "id": slot["id"], "extra": slot["extra"]}
                            if u := d.get("usage"):
                                # Some providers (Cloudflare) put a per-chunk usage on every chunk (prompt 0,
                                # 1-2 output tokens): only the last one is the real total, sent once at the end.
                                last_usage = u
                            if tm := d.get("timings"):
                                # llama.cpp's llama-server: prompt tokens read now (prompt_n) and reused from its KV
                                # cache (cache_n), with their times - the same numbers Ollama gives for its trace
                                last_timings = tm
                    if not finish and not ended and produced and not answered and not last_usage:
                        # (only a stream that stopped inside the reasoning: some servers end a finished answer without
                        # finish_reason or [DONE], and that answer is whole)
                        # F6 (benchmark 2026-12-10): NVIDIA closed a stream after 23 s of reasoning with no
                        # finish_reason, no usage and no [DONE]; it looked like an ordinary end and the cause was
                        # never recorded. Said as what it is: the provider dropped the stream mid-answer.
                        raise ProviderError("network", f"{self.name}: the stream was closed by the provider mid-answer "
                                                       f"(no finish_reason, no [DONE]) after {produced} characters")
                    if last_timings and not last_usage:
                        last_usage = {"prompt_tokens": int(last_timings.get("prompt_n") or 0)
                                      + int(last_timings.get("cache_n") or 0),
                                      "completion_tokens": last_timings.get("predicted_n")}
                    if last_usage:
                        u = last_usage
                        tm = last_timings or {}
                        cached = _cached_of(u) or int(tm.get("cache_n") or 0)
                        if self.local and not cached and not tm and "prompt_tokens_details" not in u and u.get("prompt_tokens"):
                            # LM Studio and Colibri reuse the prompt they hold but never say how much: counted like
                            # Ollama's (every turn was shown as "0 cached", 2026-12-22)
                            cached = _ollama_cached(f"{self.name}:{model}", int(u["prompt_tokens"]),
                                                    max(0.0, first_at - sent_at), _prompt_text(body), 0,
                                                    "" if produced else "".join(said))
                        yield {"type": "usage", "input": u.get("prompt_tokens"), "output": u.get("completion_tokens"),
                               "reasoning": (u.get("completion_tokens_details") or {}).get("reasoning_tokens"),
                               "cached": cached,
                               **({"prompt_eval_duration": tm["prompt_ms"]} if tm.get("prompt_ms") else {}),
                               **({"eval_duration": tm["predicted_ms"]} if tm.get("predicted_ms") else {})}
                    for slot in calls.values():
                        args = _args(slot["args"])
                        if "_raw" in args and slot["args"].strip():
                            # The arguments stop mid-JSON: the output limit cut the call (finish_reason "length") or
                            # the stream ended early. Running it would write a broken file: report it instead.
                            yield {"type": "truncated", "name": slot["name"], "chars": len(slot["args"]),
                                   "reason": finish or "cut", **({"broken": args["_why"]} if args.get("_why") and finish != "length" else {})}
                            continue
                        yield {"type": "tool_call", "id": slot["id"] or uuid.uuid4().hex[:12], "name": slot["name"],
                               "arguments": args, **({"extra": slot["extra"]} if slot["extra"] else {})}
                    if finish == "length" and not calls:
                        yield {"type": "truncated", "name": None, "chars": 0, "reason": "length"}
        except httpx.ConnectError as e:
            raise _connect_error(self.name, e)
        yield {"type": "done"}


# Models whose tool calls fail while streaming (NIM release notes: the tool parser errors intermittently with
# stream=true; their workaround is stream=false for tool requests). Filled at run time, per provider:model.
NO_TOOL_STREAM: set[str] = set()
TOOL_PARSER_ERROR = re.compile(r"pars(e|er|ing)|harmony|tool[_ ]?call|function[_ ]?call|invalid json", re.I)


def _thinking_switch(base_url: str, model: str, opts: dict) -> dict | None:
    """The request field that turns reasoning on/off where a provider has its own (None: no own switch or no
    choice made). Kimi K2.5/K2.6 and Z.ai GLM: thinking={"type": ...}. kimi-k2-thinking cannot turn it off, Kimi
    K3 uses reasoning_effort, GLM-5.3 rejects "disabled" - nothing is sent for those."""
    off = opts.get("no_think") or opts.get("think") is False or opts.get("effort") == "off"
    on = opts.get("think") is True or opts.get("effort") not in (None, "", "off")  # xhigh / max too
    if not (off or on):
        return None
    m = model.lower()
    if "moonshot" in base_url or "kimi.com" in base_url:
        if re.search(r"k2[.-]?[56]", m) and "k2-thinking" not in m:
            return {"thinking": {"type": "disabled" if off else "enabled"}}
        return None
    if "api.z.ai" in base_url or "bigmodel.cn" in base_url:
        if off and re.search(r"glm-(5\.[3-9]|[6-9])", m):
            return None
        return {"thinking": {"type": "disabled" if off else "enabled"}}
    if "dashscope" in base_url or "aliyuncs.com" in base_url:
        # Alibaba Model Studio: hybrid Qwen models switch per request with enable_thinking (top level in the JSON
        # body = the SDK's extra_body); thinking-only models (qwq, *-thinking) always reason - nothing is sent
        if re.search(r"qwq|thinking", m):
            return None
        return {"enable_thinking": not off}
    return None


# F4-11 (2026-12-13): prompt-cache routing hints, only for the hosts that document them (an unknown body field is a
# 400 on strict servers, so gateways, EVREN and automatic-cache hosts get nothing). The key names the prompt's fixed
# start (chat-wide system text + tool definitions): requests with the same start go to the same cache machine, also
# from another chat. Hosts with automatic prefix caching (NVIDIA, DeepSeek, Gemini, Z.ai, MiniMax, Groq, Cerebras,
# Qwen implicit) need only that unchanged start, which the orchestrator keeps.
CACHE_KEY_HOSTS = ("api.openai.com", "api.mistral.ai", "api.moonshot.ai", "api.moonshot.cn", "openrouter.ai",
                   "api.together.xyz")


def cache_hints(base_url: str, opts: dict) -> tuple[dict, dict]:
    """(body fields, headers) that help the provider's prompt cache hit for this request."""
    host = re.sub(r"^https?://([^/:]+).*$", r"\1", base_url or "").lower()
    body, headers = {}, {}
    if (k := opts.get("cache_key")) and any(host == h or host.endswith("." + h) for h in CACHE_KEY_HOSTS):
        body["prompt_cache_key"] = k
    if (cid := opts.get("conv_id")) and (host == "api.x.ai" or host.endswith(".x.ai")):
        headers["x-grok-conv-id"] = cid  # xAI: same conversation -> same server, where its cache lives
    return body, headers


def _openai_reasoning(base_url: str, model: str) -> bool:
    """OpenAI's own reasoning models (o-series, gpt-5 but -chat): max_completion_tokens instead of max_tokens (400),
    no temperature / top_p (400 'Unsupported parameter')."""
    m = model.lower().split("/")[-1]
    own = "api.openai.com" in base_url or "openai.azure.com" in base_url
    return own and bool(re.match(r"(o\d|gpt-5)", m)) and "chat" not in m


def _fixed_sampling(base_url: str, model: str) -> bool:
    """Moonshot's Kimi K2.5+ fix temperature and top_p: any value sent is an error (Kimi docs: 'cannot be
    modified', do not pass it)."""
    return ("moonshot" in base_url or "kimi.com" in base_url) and bool(
        re.search(r"k2[.-]?[5-9]|k[3-9]\b|k[3-9][.-]", model.lower()))


def split_content(c) -> tuple[str, str]:
    """(thinking, text) of a message / delta content: a plain string, or Mistral's list of chunks
    ({"type": "thinking", "thinking": [{"type": "text", "text": ...}]}, {"type": "text", "text": ...}) that Magistral
    and reasoning_effort="high" return - a list used to be passed on as the answer text and broke the stream."""
    if isinstance(c, str) or c is None:
        return "", c or ""
    if isinstance(c, dict):
        c = [c]
    think, text = [], []
    for ch in c if isinstance(c, list) else []:
        if not isinstance(ch, dict):
            text.append(str(ch))
            continue
        kind = ch.get("type")
        if kind == "thinking":
            inner = ch.get("thinking")
            if isinstance(inner, list):
                think += [x.get("text", "") for x in inner if isinstance(x, dict)]
            elif isinstance(inner, str):
                think.append(inner)
        elif kind in ("text", None) and isinstance(ch.get("text"), str):
            text.append(ch["text"])
    return "".join(think), "".join(text)


def _no_penalty(base_url: str, model: str) -> bool:
    """Servers that reject frequency_penalty (400): xAI reasoning models (every grok-4* but -non-reasoning, xAI docs),
    SambaNova, OpenAI reasoning models (o-series, gpt-5)."""
    m = model.lower()
    if "api.x.ai" in base_url:
        return "grok-4" in m and "non-reasoning" not in m or "grok-3-mini" in m
    if "sambanova" in base_url:
        return True
    return "api.openai.com" in base_url and bool(re.match(r"(o\d|gpt-5)", m))


def _mistral_id(cid: str) -> str:
    """Mistral accepts only tool-call ids of exactly 9 letters/digits (HTTP 422 otherwise): ids made by the app or by
    another provider before a model switch are mapped, the same way in the call and in its result."""
    if re.fullmatch(r"[A-Za-z0-9]{9}", cid or ""):
        return cid
    return hashlib.sha1((cid or "").encode()).hexdigest()[:9]


def _mistral_ids(msgs: list[dict]) -> list[dict]:
    out = []
    for m in msgs:
        if m.get("role") == "tool":
            m = {**m, "tool_call_id": _mistral_id(m.get("tool_call_id", ""))}
        elif m.get("tool_calls"):
            m = {**m, "tool_calls": [{**c, "id": _mistral_id(c.get("id", ""))} for c in m["tool_calls"]]}
        out.append(m)
    return out


# ---------------------------------------------------------------- Anthropic
def claude_gen(model: str) -> str:
    """Which thinking / sampling rules a Claude model follows:
    legacy (before 4.6: budget_tokens, temperature), 4.6 (adaptive, temperature still allowed), new (4.7+: adaptive,
    no sampling params), between_tools (Sonnet 5.5: off = between_tools), always_on (Opus 5.5+, Sonnet 5.6+, Fable, Mythos: thinking
    cannot be turned off)."""
    m = (model or "").lower().split("/")[-1]
    if re.search(r"fable|mythos|opus-5-[5-9]|sonnet-5-[6-9]|(opus|sonnet)-[6-9]", m):  # 5.6: "disabled" is an error (finding 519)
        return "always_on"
    if "sonnet-5-5" in m:
        return "between_tools"
    if re.search(r"claude-[23]\b|claude-[23]-|claude-instant", m):
        return "legacy"
    v = re.search(r"(?:opus|sonnet|haiku)-(\d+)(?:-(\d{1,2})(?!\d))?", m)
    if not v:
        return "new"
    major, minor = int(v.group(1)), int(v.group(2) or 0)
    if major < 4 or (major == 4 and minor < 6):
        return "legacy"
    if major == 4 and minor == 6:
        return "4.6"
    return "new"


_THINK_REMINDERS: list[str] | None = None


def claude_safe(text: str) -> str:
    """The app's notes about the model's own thinking ("the user sees your thinking too: think in Turkish", the
    per-turn "(Think and reply in Turkish.)") are for models whose raw reasoning is shown. Claude's thinking is its
    own (summarized by the API); instructions about it made the API decline whole tasks (stop_reason refusal,
    reasoning_extraction, live 2026-12-04). Claude gets the same rules about the reply only."""
    global _THINK_REMINDERS
    if not text or not isinstance(text, str):
        return text
    if _THINK_REMINDERS is None:
        from ..config import LANG_DIR
        found = set()
        for f in LANG_DIR.glob("*.json"):
            try:
                v = json.loads(f.read_text(encoding="utf-8")).get("ai_think_reply")
            except (OSError, ValueError):
                continue
            if isinstance(v, str) and v.strip():
                found.add(v.strip())
        _THINK_REMINDERS = sorted(found, key=len, reverse=True)
    for r in _THINK_REMINDERS:
        text = text.replace(r, "")
    text = re.sub(r"The user sees your thinking too: think and reason in [^,]+, and write plans", "Write plans", text)
    text = re.sub(r"\bThink, write notes, to-do items and the reply ONLY in", "Write notes, to-do items and the reply ONLY in", text)
    text = re.sub(r"\(Think and reply in ([^.)]+)\.\)", r"(Reply in \1.)", text)
    return re.sub(r"Think, write notes and write the report in", "Write notes and the report in", text)


CLAUDE_MAX_OUT: dict[str, int] = {}  # model id -> output limit read from the provider's model list


def claude_max_out(model: str) -> int:
    """The reply limit of a Claude request: the model's own limit when known, else by family. A fixed 8192 cut
    long files and answers of models that can write 32K-64K tokens (each cut costs a continuation turn)."""
    if model in CLAUDE_MAX_OUT:
        return CLAUDE_MAX_OUT[model]
    if re.search(r"claude-3-(5|haiku|opus|sonnet)|claude-3-\d{8}|claude-instant|claude-2", model):
        return 8192
    if re.search(r"claude-3-7", model):
        return 64000
    return 32000  # Claude 4 and later: at least 32K output on every model


class AnthropicProvider(Provider):
    native_tools = True

    @property
    def root(self) -> str:
        return re.sub(r"/v1$", "", self.base_url)

    def headers(self) -> dict:
        return {"x-api-key": self.key(), "anthropic-version": "2023-06-01"}

    async def list_models(self) -> list[dict]:
        try:
            async with pooled(timeout=10) as c:
                r = await c.get(f"{self.root}/v1/models?limit=100", headers=self.headers())
                await _raise_for(r, self.name)
                data = r.json().get("data", [])
                for m in data:  # the model's own output limit when the list gives it (used by stream)
                    if isinstance(m.get("max_tokens"), int) and m["max_tokens"] > 0:
                        CLAUDE_MAX_OUT[m["id"]] = m["max_tokens"]
                return [{"id": m["id"], "context": _ctx_from(m), "tools": True, "vision": True,
                         "max_output": CLAUDE_MAX_OUT.get(m["id"]),
                         "thinking": bool(re.search(r"claude-(3-7|sonnet-4|opus-4|haiku-4|[4-9])", m["id"])) or None}
                        for m in data]
        except httpx.HTTPError as e:
            raise _connect_error(self.name, e)

    @staticmethod
    def _messages(messages: list[dict]) -> list[dict]:
        out: list[dict] = []
        for m in messages:
            if m["role"] == "system":
                continue
            if m["role"] == "tool":
                block = {"type": "tool_result", "tool_use_id": m["tool_call_id"], "content": m["content"]}
                if m.get("ok") is False:
                    block["is_error"] = True
                if out and out[-1]["role"] == "user" and isinstance(out[-1]["content"], list) \
                        and out[-1]["content"] and out[-1]["content"][0].get("type") == "tool_result":
                    out[-1]["content"].append(block)  # consecutive results share one user turn
                else:
                    out.append({"role": "user", "content": [block]})
                continue
            content: Any = m.get("content") or ""
            if m["role"] == "user" and isinstance(content, str):
                content = claude_safe(content) or "(continue)"
            if m.get("images"):
                content = [{"type": "image", "source": {"type": "base64", "media_type": "image/png", "data": b}}
                           for b in m["images"]] + [{"type": "text", "text": content}]
            if m.get("tool_calls"):
                # Extended thinking with tools: the turn's thinking blocks (with their signatures) go back first.
                content = list(m.get("thinking_blocks") or []) + (
                    [{"type": "text", "text": m["content"]}] if m.get("content") else []) + [
                    {"type": "tool_use", "id": c["id"], "name": c["name"], "input": c["arguments"]} for c in m["tool_calls"]]
            out.append({"role": m["role"], "content": content})
        return out

    async def stream(self, model, messages, opts):
        system = claude_safe("\n\n".join(m["content"] for m in messages if m["role"] == "system"))
        body: dict = {"model": model, "max_tokens": opts.get("max_tokens") or claude_max_out(model),
                      "messages": self._messages(messages),
                      "stream": True}
        gen = claude_gen(model)
        effort = opts.get("effort")
        want = (bool(effort) or bool(opts.get("think"))) and effort != "off" and opts.get("think") is not False
        level = effort if effort in ("low", "medium", "high", "xhigh", "max") else None
        if gen == "legacy":
            # Claude before 4.6: a fixed thinking budget (min 1024, below max_tokens)
            if want:
                budget = {"low": 2048, "medium": 8192, "high": 24576, "xhigh": 32000, "max": 32000}.get(
                    level or "", max(1024, min(16_000, body["max_tokens"] // 2)))
                body["max_tokens"] = max(body["max_tokens"], budget + 4096)
                body["thinking"] = {"type": "enabled", "budget_tokens": budget}
            elif "temperature" in opts:
                body["temperature"] = opts["temperature"]
        else:
            # 4.6+: adaptive thinking and output_config.effort (budget_tokens is a 400 from 4.7 on; temperature is
            # a 400 from 4.7 on). Opus 5.5 / Fable / Mythos cannot turn thinking off (lowest effort instead);
            # Sonnet 5.5 turns it off with between_tools.
            if want:
                body["thinking"] = {"type": "adaptive", "display": "summarized"}
            elif gen == "always_on":
                level = "low"
            elif gen == "between_tools":
                body["thinking"] = {"type": "between_tools"}
                level = level if level in ("low", "medium", "high") else None
            else:
                body["thinking"] = {"type": "disabled"}
                if level in ("xhigh", "max"):  # disabled thinking is accepted only at effort high or below
                    level = "high"
                if gen == "4.6" and "temperature" in opts:
                    body["temperature"] = opts["temperature"]
            if level and not (gen == "4.6" and level == "xhigh"):
                body["output_config"] = {"effort": level}
        if system:
            # Prompt caching: tools + system prompt stay the same for a whole task (the orchestrator keeps
            # them stable), so every later turn reads them from cache: faster first token, lower cost.
            body["system"] = [{"type": "text", "text": system, "cache_control": {"type": "ephemeral"}}]
        if "api.anthropic.com" in self.root:
            # F4-11: automatic caching - a breakpoint on the last block, so each turn of a task (and the next task of
            # the chat) reads the earlier conversation from cache too, not only the system prompt (Anthropic docs:
            # top-level cache_control; up to 4 breakpoints, the system one plus this one)
            body["cache_control"] = {"type": "ephemeral"}
        if opts.get("tools"):
            # eager_input_streaming: a tool's arguments (a whole file) stream as they are written instead of arriving
            # in one burst at the end - live progress, and no long silence the watchdog takes for a stall
            body["tools"] = [{"name": t["name"], "description": t["description"], "input_schema": t["parameters"],
                              "eager_input_streaming": True} for t in opts["tools"]]
        blocks: dict[int, dict] = {}
        thinking: dict[int, dict] = {}  # index -> thinking / redacted_thinking block being received
        try:
            async with pooled(timeout=TIMEOUT) as c, \
                    c.stream("POST", f"{self.root}/v1/messages", json=body, headers=self.headers()) as r:
                await _raise_for(r, self.name)
                async for d in _sse(r):
                    if d.get("_ping"):
                        yield {"type": "ping"}
                        continue
                    t = d.get("type")
                    if t == "content_block_start" and d["content_block"].get("type") in ("thinking", "redacted_thinking"):
                        cb = d["content_block"]
                        thinking[d["index"]] = ({"type": "thinking", "thinking": cb.get("thinking", ""), "signature": cb.get("signature", "")}
                                                if cb["type"] == "thinking" else {"type": "redacted_thinking", "data": cb.get("data", "")})
                    elif t == "content_block_start" and d["content_block"].get("type") == "tool_use":
                        cb = d["content_block"]
                        blocks[d["index"]] = {"id": cb["id"], "name": cb["name"], "json": ""}
                        # index + delta like the OpenAI path: the argument loop check, the mid-call stall cut and the
                        # salvage of a cut write read them (they never ran on Claude before)
                        yield {"type": "tool_call_start", "name": cb["name"], "chars": 0, "index": d["index"], "delta": ""}
                    elif t == "content_block_delta":
                        delta = d["delta"]
                        if delta.get("type") == "text_delta":
                            yield {"type": "text", "text": delta["text"]}
                        elif delta.get("type") == "thinking_delta":
                            if d.get("index") in thinking:
                                thinking[d["index"]]["thinking"] += delta["thinking"]
                            yield {"type": "thinking", "text": delta["thinking"]}
                        elif delta.get("type") == "signature_delta" and d.get("index") in thinking:
                            thinking[d["index"]]["signature"] += delta.get("signature", "")
                        elif delta.get("type") == "input_json_delta" and d["index"] in blocks:
                            b = blocks[d["index"]]
                            b["json"] += delta.get("partial_json", "")
                            yield {"type": "tool_call_progress", "name": b["name"], "chars": len(b["json"]),
                                   "index": d["index"], "delta": delta.get("partial_json", "")}
                    elif t == "content_block_stop" and d.get("index") in blocks:
                        b = blocks.pop(d["index"])
                        yield {"type": "tool_call", "id": b["id"], "name": b["name"], "arguments": _args(b["json"])}
                    elif t == "message_start" and (u := d.get("message", {}).get("usage")):
                        # cached prompt parts are counted separately; the context still holds them
                        yield {"type": "usage", "input": (u.get("input_tokens") or 0) + (u.get("cache_read_input_tokens") or 0)
                               + (u.get("cache_creation_input_tokens") or 0), "cached": u.get("cache_read_input_tokens") or 0}
                    elif t == "message_delta":
                        stop = (d.get("delta") or {}).get("stop_reason")
                        if u := d.get("usage"):
                            yield {"type": "usage", "output": u.get("output_tokens")}
                        if stop in ("max_tokens", "model_context_window_exceeded"):
                            # cut by the output limit / the window: kept and continued, never taken as finished
                            for b in blocks.values():  # a tool call cut mid-way: its partial arguments are salvaged
                                yield {"type": "truncated", "name": b["name"], "chars": len(b["json"]), "reason": "length"}
                            if not blocks:
                                yield {"type": "truncated", "name": None, "chars": 0, "reason": "length"}
                        elif stop == "refusal":
                            det = (d.get("delta") or {}).get("stop_details") or {}
                            raise ProviderError("refused", "The model declined this request"
                                                + (f" ({det.get('category')})" if det.get("category") else "")
                                                + (f": {det.get('explanation')}" if det.get("explanation") else ""))
                    elif t == "error":
                        raise stream_error(d.get("error"))
        except httpx.ConnectError as e:
            raise _connect_error(self.name, e)
        if thinking:  # kept by the caller for the next tool turn
            yield {"type": "thinking_blocks", "blocks": [thinking[i] for i in sorted(thinking)]}
        yield {"type": "done"}


# ---------------------------------------------------------------- Gemini (native API, tag-protocol tools)
GEMINI_REFUSALS = {"SAFETY", "RECITATION", "BLOCKLIST", "PROHIBITED_CONTENT", "SPII", "IMAGE_SAFETY"}


class GeminiProvider(Provider):
    """Native Gemini API (protocol 'gemini'). Gemini's OpenAI-compatible endpoint uses 'openai' (native tools)."""

    async def list_models(self) -> list[dict]:
        async with pooled(timeout=10) as c:
            r = await c.get(f"{self.base_url}/models", headers={"x-goog-api-key": self.key()})
            await _raise_for(r, self.name)
        return [{"id": m["name"].removeprefix("models/"), "context": m.get("inputTokenLimit"), "tools": False,
                 "vision": True, "thinking": m.get("thinking")}
                for m in r.json().get("models", []) if "generateContent" in (m.get("supportedGenerationMethods") or ["generateContent"])]

    async def stream(self, model, messages, opts):
        system = "\n\n".join(m["content"] for m in messages if m["role"] == "system")
        contents = []
        for m in messages:
            if m["role"] == "system":
                continue
            text = m.get("content") or ""
            if m["role"] == "tool":
                text = f"Tool result ({m.get('name')}):\n{text}"
            parts = [{"text": text}] + [{"inline_data": {"mime_type": "image/png", "data": b}} for b in m.get("images", [])]
            contents.append({"role": "model" if m["role"] == "assistant" else "user", "parts": parts})
        body: dict = {"contents": contents}
        gen = {k: v for k, v in (("temperature", opts.get("temperature")), ("maxOutputTokens", opts.get("max_tokens")))
               if v is not None}
        from . import families
        e = "off" if opts.get("no_think") or opts.get("think") is False else opts.get("effort")
        levels = families.host_levels("generativelanguage.googleapis.com", model) or []
        if e and e != "on" and (e := families.nearest(e, levels)):
            # Gemini 3 and later name a level, 2.5 takes a budget (2.5 Pro cannot go below 128)
            gen["thinkingConfig"] = {"thinkingBudget": {"off": 0, "low": 1024, "medium": 8192, "high": 24576}[e]} \
                if "gemini-2.5" in model else {"thinkingLevel": e}
        if gen:
            body["generationConfig"] = gen
        if system:
            body["systemInstruction"] = {"parts": [{"text": system}]}
        url = f"{self.base_url}/models/{model}:streamGenerateContent?alt=sse"
        try:
            async with pooled(timeout=TIMEOUT) as c, \
                    c.stream("POST", url, json=body, headers={"x-goog-api-key": self.key()}) as r:
                await _raise_for(r, self.name)
                usage, finish, said = None, "", False
                async for d in _sse(r):
                    if d.get("_ping"):
                        yield {"type": "ping"}
                        continue
                    if block := (d.get("promptFeedback") or {}).get("blockReason"):
                        raise ProviderError("refused", f"The model declined this request ({block})")
                    for cand in d.get("candidates", []):
                        for p in cand.get("content", {}).get("parts", []):
                            if t := p.get("text"):
                                said = True
                                yield {"type": "text", "text": t}
                        finish = cand.get("finishReason") or finish
                    usage = d.get("usageMetadata") or usage  # every chunk carries the running total; the last wins
                # How the answer ended: a cut at the output limit is continued, never taken as a finished answer (the
                # same as finish_reason "length" / stop_reason "max_tokens" on the other providers).
                if finish == "MAX_TOKENS":
                    yield {"type": "truncated", "name": None, "chars": 0, "reason": "length"}
                elif finish in GEMINI_REFUSALS and not said:
                    raise ProviderError("refused", f"The model declined this request ({finish})")
                if usage:  # the real prompt size: context meter and compression follow it
                    yield {"type": "usage", "input": usage.get("promptTokenCount"),
                           "output": (usage.get("candidatesTokenCount") or 0) + (usage.get("thoughtsTokenCount") or 0),
                           "reasoning": usage.get("thoughtsTokenCount"), "cached": usage.get("cachedContentTokenCount") or 0}
        except httpx.ConnectError as e:
            raise _connect_error(self.name, e)
        yield {"type": "done"}


# ---------------------------------------------------------------- Cloudflare Workers AI
class CloudflareProvider(OpenAICompatProvider):
    """Cloudflare Workers AI: OpenAI-compatible chat under the account's URL; the model list comes from the AI
    model search (there is no /models listing). Needs the Account ID (provider setting) and an API token."""
    API = "https://api.cloudflare.com/client/v4/accounts"

    def _acc(self) -> str:
        """One account id for chat and image generation: the provider's own, else the one typed in the image card."""
        from ..config import load_settings
        return (str(self.cfg.get("account_id") or "").strip()
                or str((load_settings().get("media") or {}).get("cloudflare_account") or "").strip())

    @property
    def account(self) -> str:
        acc = self._acc()
        if not re.fullmatch(r"[0-9a-f]{32}", acc):
            raise ProviderError("missing_account", f"{self.name}: Account ID is not set (Settings > Providers)")
        return acc

    @property
    def base_url(self) -> str:  # never raises (error paths read it too); requests check the account first
        return f"{self.API}/{self._acc()}/ai/v1"

    async def stream(self, model, messages, opts):
        self.account  # a clear "Account ID is not set" instead of a routing error from Cloudflare
        async for evt in super().stream(model, messages, opts):
            yield evt

    async def list_models(self) -> list[dict]:
        out: list[dict] = []
        try:
            async with pooled(timeout=20) as c:
                for page in range(1, 6):
                    r = await c.get(f"{self.API}/{self.account}/ai/models/search", headers=self.headers(),
                                    params={"task": "Text Generation", "per_page": 100, "page": page})
                    await _raise_for(r, self.name)
                    found = r.json().get("result") or []
                    for m in found:
                        p = {x.get("property_id"): str(x.get("value")).lower() for x in m.get("properties") or []}
                        if not m.get("name") or p.get("lora") == "true" and m["name"].endswith("-lora"):
                            continue  # LoRA adapters are not chat models on their own
                        if NOT_CHAT.search(m["name"]) or (m.get("description") or "").lower().startswith("deprecated"):
                            continue  # classifiers (llama-guard) and models Cloudflare marks deprecated
                        guess = infer_caps(m["name"])
                        out.append({"id": m["name"], "context": int(p["context_window"]) if p.get("context_window", "").isdigit() else None,
                                    "tools": p.get("function_calling") == "true" or None,
                                    "vision": p.get("vision") == "true" or guess["vision"],
                                    "thinking": p.get("reasoning") == "true" or guess["thinking"]})
                    if len(found) < 100:
                        break
        except httpx.HTTPError as e:
            raise _connect_error(self.name, e)
        return out


# ---------------------------------------------------------------- llama.cpp llama-server (KV plan layer 3)
class LlamaCppProvider(OpenAICompatProvider):
    """llama-server started by the app on the GGUF files of the shared pool (localpool.py); each chat's KV cache is saved to disk and read
    back (llm/llamacpp.py). The requests are ordinary OpenAI-compatible ones once the server holds the chat."""
    own_template = True

    @property
    def base_url(self) -> str:
        from . import llamacpp
        return f"{llamacpp.base_url()}/v1"

    async def list_models(self) -> list[dict]:
        from . import llamacpp
        if not llamacpp.server_exe():
            raise ProviderError("not_installed", "llama-server is not installed (install.bat or Settings > Providers)")
        from . import localpool
        found = await asyncio.to_thread(llamacpp.models)
        return [{"id": name, "size": v["size"], **(await asyncio.to_thread(localpool.learn, self.name, v["entry"])
                                                  if v.get("entry") else {"context": None, **infer_caps(name)})}
                for name, v in sorted(found.items())]

    async def model_info(self, model):
        from . import localpool
        e = await asyncio.to_thread(localpool.find, model)
        return await asyncio.to_thread(localpool.learn, self.name, e) if e else {"context": None}

    async def stream(self, model, messages, opts):
        from . import llamacpp
        ctx = int(opts.get("num_ctx") or llamacpp.config()["ctx"])
        await llamacpp.prepare(model, ctx)  # what happened to the KV (kept / restored / new): llamacpp.LAST
        opts = {k: v for k, v in opts.items() if k != "num_ctx"}
        async for evt in super().stream(model, messages, opts):
            yield evt


class ColibriProvider(OpenAICompatProvider):
    """`coli serve` started by the app with the model a request names (llm/colibri.py): every model of the shared pool its
    engine knows. A server the user started on that port is used as it is."""
    own_template = True

    async def _foreign(self) -> bool:
        from . import colibri
        if colibri.running():
            return False
        try:
            async with pooled(timeout=httpx.Timeout(4, connect=0.8)) as c:
                return (await c.get(f"{self.base_url}/models", headers=self.headers())).status_code < 400
        except httpx.HTTPError:
            return False

    async def list_models(self) -> list[dict]:
        from . import colibri, localpool
        if await self._foreign():
            return await super().list_models()
        if not colibri.launcher():
            raise ProviderError("not_installed", "Colibri is not installed (Settings > Modules)")
        rows = await asyncio.to_thread(colibri.models)
        return [{"id": e["id"], "size": e["size"], **(await asyncio.to_thread(localpool.learn, self.name, e) if e["arch"]
                                                     else {"context": None, **infer_caps(e["id"])})} for e in rows]

    async def model_info(self, model):
        from . import colibri, localpool
        own = int(colibri.config()["ctx"] or 0)
        e = await asyncio.to_thread(localpool.find, model)
        info = await asyncio.to_thread(localpool.learn, self.name, e) if e else {"context": None}
        return {**info, **({"default_ctx": own, "context": own} if own else {})}

    async def stream(self, model, messages, opts):
        from . import colibri
        await colibri.ensure(model, int(opts.get("num_ctx") or 0))
        opts = {k: v for k, v in opts.items() if k != "num_ctx"}
        async for evt in super().stream(model, messages, opts):
            yield evt


ADAPTERS: dict[str, type[Provider]] = {
    "ollama": OllamaProvider,
    "llamacpp": LlamaCppProvider,
    "openai": OpenAICompatProvider,
    "cloudflare": CloudflareProvider,
    "anthropic": AnthropicProvider,
    "gemini": GeminiProvider,
}
VISION_HINT = ("vl", "vision", "llava", "gpt-4o", "gpt-5", "claude", "gemini", "pixtral", "gemma-4", "qwen3.8")

# Models that are not chat models (an OpenAI-compatible /models lists them too): never offered in the model picker
NOT_CHAT = re.compile(r"embed|rerank|nvclip|(^|/)clip|parakeet|whisper|canary|(^|[/-])tts|text-to-speech|bge-|e5-|"
                      r"retriever|nv-embed|arctic-embed|-ocr|paddleocr|cosmos-|imagen|veo-|flux|stable-diffusion|sdxl|"
                      r"-image-generation|dall-e|gpt-image|aqa$|nemoretriever|gliner|ai-detector|deplot|kosmos|"
                      # classifiers and agent products: not chat models a task can run on
                      r"guard|safety|detector|calibration|reward|-decider|-decision-|riva-translate|starcoder2|deep-research|antigravity|"
                      # speech / music models some listings mix in (Gemini transcribe, Lyria, Groq Orpheus / PlayAI)
                      r"transcribe|lyria|orpheus|playai|-audio\b|gpt-audio|realtime", re.I)
_VISION_RE = re.compile(r"(\bvl\b|-vl|vl-|vision|llava|pixtral|multimodal|omni|gpt-4o|gpt-4\.1|gpt-5|(^|/)o[34]\b|"
                        r"gemini|gemma-?3n?|gemma-?4|llama-4|qwen2\.5-vl|qwen3-vl|qwen3\.[5-9]|kimi-k2\.5|glm-4\.[5-9]v|"
                        r"phi-4-multimodal|phi-3\.5-vision|mistral-medium|mistral-small-3|nemotron.*vl|claude)", re.I)
_THINK_RE = re.compile(r"(r1\b|-r1|reason|thinking|qwq|qwen3|gpt-oss|(^|/)o[134]\b|gpt-5|deepseek-v3\.[1-9]|"
                       r"deepseek-v4|magistral|nemotron|gemini-(2\.5|[3-9])|kimi-k2-thinking|glm-4\.[5-9]|glm-5|"
                       r"step-[3-9]|grok-[34]|minimax-m\d|seed-oss|hermes-4|phi-4-reasoning|kimi-k[3-9])", re.I)
_TOOLS_RE = re.compile(r"(llama-3\.[1-3]|llama-4|qwen|mistral|mixtral|nemotron|deepseek|gpt|gemini|glm|kimi|minimax|"
                       r"granite|command|hermes|devstral|codestral|phi-4|grok|seed-oss|step-|jamba|ling-|ernie)", re.I)


def _chat_by_meta(m: dict) -> bool:
    """What a provider's /models entry itself says about the model (documented fields, checked per provider):
    Together "type" (chat / language vs image, embedding, rerank, audio, moderation, transcribe), Mistral
    "capabilities.completion_chat", Fireworks "kind", DeepInfra / some gateways "task" or "model_type", Groq "active".
    Unknown fields leave the decision to the name filters."""
    t = str(m.get("type") or m.get("model_type") or m.get("task") or "").lower()
    if t and t not in ("chat", "language", "llm", "text-generation", "text_generation", "model", "code", "vlm", "multimodal"):
        if re.search(r"image|embed|rerank|audio|speech|tts|transcri|moderation|video|classif|detect|ocr", t):
            return False
    caps = m.get("capabilities")
    if isinstance(caps, dict) and caps.get("completion_chat") is False:
        return False
    if m.get("active") is False:  # Groq: a model taken out of service
        return False
    kind = str(m.get("kind") or "").upper()
    if kind and re.search(r"EMBED|IMAGE|AUDIO|RERANK", kind):
        return False
    return True


# Old completion-only and non-chat families some OpenAI-compatible listings still return
NOT_CHAT_EXTRA = re.compile(r"^(babbage|davinci|ada|curie)(-|$)|text-moderation|omni-moderation|-moderation|sora|"
                            r"dall-e|gpt-image|tts-|whisper|codex-mini|computer-use|-search-preview$|-transcribe", re.I)


def infer_caps(model_id: str) -> dict:
    """Vision / thinking / tool calling from the model's name, for listings that report none. Only True values are
    inferred from a match; no match leaves the capability unknown (None) instead of claiming it is missing."""
    n = model_id.lower()
    return {"vision": True if _VISION_RE.search(n) else None, "thinking": True if _THINK_RE.search(n) else None,
            "tools": True if _TOOLS_RE.search(n) else None}


# Models a provider retired (an answer "no longer available to new users"): hidden from the lists, and requests for
# them go to the replacement the provider named (see router.stream_chat). Kept in data/retired_models.json.
_RETIRED_FILE = DATA_DIR / "retired_models.json"


def _retired_all() -> dict:
    try:
        return json.loads(_RETIRED_FILE.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def retired(cfg: dict, model: str) -> str | None:
    """The replacement of a retired model of this provider ('' if none was named), else None."""
    key = (cfg.get("base_url") or cfg.get("kind") or "") + "|" + model.removeprefix("models/")
    return _retired_all().get(key)


def mark_retired(cfg: dict, model: str, replacement: str) -> None:
    data = _retired_all()
    data[(cfg.get("base_url") or cfg.get("kind") or "") + "|" + model.removeprefix("models/")] = replacement
    try:
        _RETIRED_FILE.write_text(json.dumps(data, indent=1), encoding="utf-8")
    except OSError:
        pass


# Gemini chat models follow one naming: gemini-<version>-<pro|flash|flash-lite>[-preview[-date]|-latest|-001], the
# -latest aliases, and Gemma. Code-named entries the listing also returns (gemini-4-hydrogen, -argon, -neon: early
# access / experiments) answered after minutes or not at all ("provider slow - model still working" for 4 minutes),
# so they are not offered as chat models.
GEMINI_CHAT = re.compile(r"^(gemini-\d+(\.\d+)?-(pro|flash|flash-lite|flash-8b)(-preview(-[\w-]+)?|-latest|-exp(-[\w-]+)?|-\d{3}"
                         r"|-thinking(-[\w-]+)?)?|gemini-(pro|flash|flash-lite)-latest|gemma-[\w.-]+)$")


async def _gemini_native_models(cfg: dict, headers: dict) -> list[dict]:
    """Gemini models from the native API: only text-generating chat models, with window, thinking, vision, tools."""
    key = (headers.get("Authorization") or "").removeprefix("Bearer ").strip()
    if not key:
        return []
    out, token = [], ""
    try:
        async with pooled(timeout=15) as c:
            for _ in range(5):
                r = await c.get("https://generativelanguage.googleapis.com/v1beta/models",
                                params={"pageSize": 1000, **({"pageToken": token} if token else {})},
                                headers={"x-goog-api-key": key})
                if r.status_code != 200:
                    return []
                d = r.json()
                for m in d.get("models") or []:
                    mid = m["name"].removeprefix("models/")
                    if "generateContent" not in (m.get("supportedGenerationMethods") or []) or NOT_CHAT.search(mid) \
                            or re.search(r"-image|tts|native-audio|live|computer-use|robotics|learnlm", mid) \
                            or not GEMINI_CHAT.match(mid):
                        continue
                    gemma = mid.startswith("gemma")
                    out.append({"id": mid, "context": m.get("inputTokenLimit"), "name": m.get("displayName"),
                                "thinking": bool(m.get("thinking")) or bool(re.search(r"gemini-(2\.5|[3-9])", mid)),
                                "vision": not gemma or bool(re.search(r"gemma-?3(?!-1b)|gemma-?3n|gemma-?4", mid)),
                                "tools": not gemma, "max_output": m.get("outputTokenLimit")})
                token = d.get("nextPageToken") or ""
                if not token:
                    break
    except httpx.HTTPError:
        return []
    # newest first: version, then pro > flash > lite
    def rank(m):
        v = re.findall(r"(\d+(?:\.\d+)?)", m["id"])
        return (m["id"].startswith("gemini"), float(v[0]) if v else 0.0, "pro" in m["id"], "lite" not in m["id"],
                "preview" not in m["id"])
    return sorted(out, key=rank, reverse=True)
