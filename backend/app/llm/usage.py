"""Model usage, quotas and availability for the multi-model system.

- Every model call is recorded (requests, input/output tokens) in rolling 5-hour and 7-day windows; the window
  resets when its oldest call ages out, so the UI can show "resets at ...".
- Users can set limits per provider (requests/tokens per 5 h and per week): Ollama Cloud, Claude/ChatGPT-style plans
  and free tiers count usage in exactly these windows.
- Quota, rate-limit and auth errors put a model (or its whole provider) on a cooldown until it is usable again,
  taken from the provider's reset headers when present.
- Rate-limit headers (OpenAI/OpenRouter/Groq x-ratelimit-*, Anthropic anthropic-ratelimit-*, retry-after) are kept
  per host to show remaining requests/tokens.
Persisted in data/usage.json so restarts keep the picture."""
from __future__ import annotations

import json
import re
import threading
import time
from datetime import datetime, timedelta, timezone
from urllib.parse import urlsplit

from ..config import DATA_DIR

FILE = DATA_DIR / "usage.json"
WINDOWS = {"5h": 5 * 3600, "week": 7 * 86400}
KEEP = WINDOWS["week"]
_lock = threading.Lock()
_state: dict | None = None
_saved_at = 0.0


def _load() -> dict:
    global _state
    if _state is None:
        try:
            _state = json.loads(FILE.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            _state = {}
        _state.setdefault("calls", {})      # model_id -> [[ts, input, output], ...]
        _state.setdefault("cooldowns", {})  # model_id or "provider:*" -> {until, code, message}
        _state.setdefault("headers", {})    # host -> parsed rate-limit info
    return _state


def _save(force: bool = False) -> None:
    global _saved_at
    if not force and time.time() - _saved_at < 2:
        return
    _saved_at = time.time()
    try:
        FILE.parent.mkdir(parents=True, exist_ok=True)
        FILE.write_text(json.dumps(_state, ensure_ascii=False), encoding="utf-8")
    except OSError:
        pass


def provider_of(model_id: str) -> str:
    return model_id.partition(":")[0]


def record(model_id: str, inp: int = 0, out: int = 0) -> None:
    now = time.time()
    with _lock:
        s = _load()
        calls = [c for c in s["calls"].get(model_id, []) if now - c[0] < KEEP]
        calls.append([round(now, 1), int(inp or 0), int(out or 0)])
        s["calls"][model_id] = calls[-5000:]
        cd = s["cooldowns"]
        # A successful call ends a model's own cooldown, and a provider-wide one.
        for key in (model_id, f"{provider_of(model_id)}:*"):
            cd.pop(key, None)
        _save()


def _next_utc_midnight(now: float) -> float:
    d = datetime.fromtimestamp(now, timezone.utc)
    return (d.replace(hour=0, minute=0, second=0, microsecond=0) + timedelta(days=1)).timestamp()


def fail(model_id: str, code: str, message: str = "", reset_at: float | None = None) -> None:
    """Remember why a model cannot be used right now and until when."""
    now = time.time()
    if code in ("quota", "payment"):
        if reset_at:
            until = reset_at
        elif re.search(r"per.?day|daily|günlük", message, re.I):
            until = _next_utc_midnight(now)
        else:
            until = now + 3600
        # No balance at all: every model of that provider is out. A daily/free-tier limit ("... add credits to
        # unlock more") is per model, so other models of the same provider may still answer.
        out_of_money = code == "payment" or re.search(r"insufficient|balance|no credits|out of credits|bakiye|"
                                                      r"add usage credits|subscribe", message, re.I)
        key = f"{provider_of(model_id)}:*" if out_of_money else model_id
    elif code == "rate_limit":
        until, key = reset_at or now + 60, model_id
    elif code == "plan_required":  # this model needs a paid plan: other models of the provider still work
        until, key = now + 86400, model_id
    elif code == "auth":
        until, key = now + 86400, f"{provider_of(model_id)}:*"
    elif code == "model_down":  # broken on the provider's side: asked again after ten minutes
        until, key = now + 600, model_id
    elif code == "model_closed":  # not open to this account: no task starts on it for a week
        until, key = now + 7 * 86400, model_id
    elif code in ("overloaded", "unavailable"):
        until, key = reset_at or now + 90, model_id  # a busy model rests 90 s: the next tasks start on the fallback
    else:
        return
    with _lock:
        _load()["cooldowns"][key] = {"until": round(until, 1), "code": code, "message": message[:300], "told": bool(reset_at)}  # told: the service named the time, it is no pause of ours
        _save(force=True)


def clear(model_id: str | None = None) -> None:
    with _lock:
        s = _load()
        if model_id:
            s["cooldowns"].pop(model_id, None)
            s["cooldowns"].pop(f"{provider_of(model_id)}:*", None)
        else:
            s["cooldowns"].clear()
        _save(force=True)


def cooling() -> dict:
    """Every model ("provider:*": all of its models) that is not asked now: {key: {until, code}}."""
    now = time.time()
    return {k: {"until": c["until"], "code": c["code"], "told": c.get("told", False)} for k, c in _load()["cooldowns"].items() if c["until"] > now}


def cooldown(model_id: str) -> dict | None:
    now = time.time()
    s = _load()
    for key in (model_id, f"{provider_of(model_id)}:*"):
        c = s["cooldowns"].get(key)
        if c and c["until"] > now:
            return {**c, "scope": "provider" if key.endswith(":*") else "model"}
    return None


def window(prefix: str, name: str) -> dict:
    """Usage of a model ('prov:model') or a whole provider ('prov:') in a window, with its reset time."""
    now, span = time.time(), WINDOWS[name]
    s = _load()
    calls = [c for mid, cs in s["calls"].items() if mid == prefix or (prefix.endswith(":") and mid.startswith(prefix))
             for c in cs if now - c[0] < span]
    if not calls:
        return {"requests": 0, "tokens": 0, "reset_at": None}
    return {"requests": len(calls), "tokens": sum(c[1] + c[2] for c in calls),
            "reset_at": round(min(c[0] for c in calls) + span, 1)}


def over_limit(model_id: str, limits: dict) -> str | None:
    """'5h' / 'week' when the provider's own configured limit is used up."""
    lim = limits.get(provider_of(model_id)) or {}
    for name in WINDOWS:
        w = window(provider_of(model_id) + ":", name)
        if lim.get(f"requests_{name}") and w["requests"] >= lim[f"requests_{name}"]:
            return name
        if lim.get(f"tokens_{name}") and w["tokens"] >= lim[f"tokens_{name}"]:
            return name
    return None


def headroom(model_id: str, limits: dict) -> float:
    """0..1, how much of the tightest configured or reported limit is left (1 = unknown/unused)."""
    lim = limits.get(provider_of(model_id)) or {}
    left = [1.0]
    for name in WINDOWS:
        w = window(provider_of(model_id) + ":", name)
        for kind in ("requests", "tokens"):
            if lim.get(f"{kind}_{name}"):
                left.append(max(0.0, 1 - w[kind] / lim[f"{kind}_{name}"]))
    return min(left)


# --- provider rate-limit headers -------------------------------------------------------------------------

def _duration(v: str) -> float | None:
    """'1s', '6m0s', '1h2m3.5s', '20ms', '30' (seconds) or an RFC 3339 time -> seconds from now."""
    v = (v or "").strip()
    if not v:
        return None
    if re.fullmatch(r"\d+(\.\d+)?", v):
        return float(v)
    if m := re.fullmatch(r"(?:(\d+)h)?(?:(\d+)m(?!s))?(?:([\d.]+)s)?(?:(\d+)ms)?", v):
        h, mi, s, ms = m.groups()
        if any(m.groups()):
            return int(h or 0) * 3600 + int(mi or 0) * 60 + float(s or 0) + int(ms or 0) / 1000
    try:
        return datetime.fromisoformat(v.replace("Z", "+00:00")).timestamp() - time.time()
    except ValueError:
        pass
    try:  # Retry-After as an HTTP date: "Wed, 21 Oct 2026 07:28:00 GMT"
        from email.utils import parsedate_to_datetime
        return parsedate_to_datetime(v).timestamp() - time.time()
    except (TypeError, ValueError, IndexError):
        return None


def told_wait(headers) -> float | None:
    """When a 429 / 503 response itself says to try again (epoch seconds), from its own headers: Retry-After
    (seconds or a date), retry-after-ms, the reset of a request / token budget that is used up (x-ratelimit-reset-*,
    anthropic-ratelimit-*-reset), the IETF RateLimit-Reset. None when it says nothing."""
    h = {k.lower(): v for k, v in (headers or {}).items()}
    now = time.time()
    if (ms := _num(h.get("retry-after-ms"))) is not None:
        return now + ms / 1000
    if (ra := _duration(h.get("retry-after", ""))) is not None:
        return now + max(0.0, ra)
    waits = []
    for kind in ("requests", "tokens"):
        left = h.get(f"x-ratelimit-remaining-{kind}") or h.get(f"anthropic-ratelimit-{kind}-remaining")
        reset = h.get(f"x-ratelimit-reset-{kind}") or h.get(f"anthropic-ratelimit-{kind}-reset")
        if reset and (left is None or _num(left) == 0) and (secs := _duration(reset)) is not None:
            waits.append(secs)
    for name in ("ratelimit-reset", "x-ratelimit-reset"):
        if (v := _num(h.get(name))) is not None:
            waits.append(v - now if v > 1e9 else float(v))  # an epoch time or seconds from now
    waits = [w for w in waits if 0 <= w < 24 * 3600]
    return now + max(waits) if waits else None


def observe(url: str, headers) -> None:
    """Called for every provider response (httpx event hook)."""
    h = {k.lower(): v for k, v in headers.items() if "ratelimit" in k.lower() or k.lower() == "retry-after"}
    if not h:
        return
    now = time.time()
    info: dict = {"at": round(now, 1)}
    for kind in ("requests", "tokens"):
        limit = h.get(f"x-ratelimit-limit-{kind}") or h.get(f"anthropic-ratelimit-{kind}-limit")
        remaining = h.get(f"x-ratelimit-remaining-{kind}") or h.get(f"anthropic-ratelimit-{kind}-remaining")
        reset = h.get(f"x-ratelimit-reset-{kind}") or h.get(f"anthropic-ratelimit-{kind}-reset")
        if limit or remaining:
            secs = _duration(reset) if reset else None
            info[kind] = {"limit": _num(limit), "remaining": _num(remaining),
                          "reset_at": round(now + secs, 1) if secs is not None else None}
    if (ra := _duration(h.get("retry-after", ""))) is not None:
        info["retry_at"] = round(now + ra, 1)
    host = urlsplit(url).netloc
    with _lock:
        _load()["headers"][host] = info
        _save()


def _num(v) -> int | None:
    try:
        return int(float(v))
    except (TypeError, ValueError):
        return None


def reported(url: str) -> dict:
    """The rate limits a provider's last response reported for this host (requests / tokens: limit, remaining,
    reset_at), or {} when it reports none."""
    return _load()["headers"].get(urlsplit(url).netloc) or {}


def reset_hint(url: str) -> float | None:
    """When the last response from this host said the limit resets (for cooldowns after a 429)."""
    info = _load()["headers"].get(urlsplit(url).netloc) or {}
    times = [x.get("reset_at") for x in (info.get("requests"), info.get("tokens")) if x and x.get("remaining") == 0]
    now = time.time()  # an earlier response's reset time that has already passed says nothing about this error
    times = [t for t in times + [info.get("retry_at")] if t and t > now]
    return max(times) if times else None


# --- what the providers' own account endpoints report --------------------------------------------------------
# OpenRouter GET /api/v1/key (credit limit, usage, free tier, rate limit), DeepSeek GET /user/balance, EVREN
# GET /v1/quota (credits, level). Fetched for the quota screen, cached for a minute.
_ACCOUNT: dict[str, tuple[float, dict]] = {}


async def account(pid: str, cfg: dict) -> dict | None:
    from ..config import get_secret
    from .providers import pooled
    key = get_secret(f"{pid}_api_key")
    url = (cfg.get("base_url") or "").rstrip("/")
    if not key or cfg.get("local"):
        return None
    hit = _ACCOUNT.get(pid)
    if hit and time.time() - hit[0] < 60:
        return hit[1]
    auth = {"Authorization": f"Bearer {key}"}
    out: dict | None = None
    try:
        async with pooled(timeout=8) as c:
            if "openrouter.ai" in url:
                d = (await c.get(f"{url}/key", headers=auth)).json().get("data") or {}
                out = {"credits_limit": d.get("limit"), "credits_used": d.get("usage"), "credits_left": d.get("limit_remaining"),
                       "free_tier": d.get("is_free_tier"), "rate": d.get("rate_limit")}
            elif "deepseek.com" in url:
                d = (await c.get(re.sub(r"/v1$", "", url) + "/user/balance", headers=auth)).json()
                infos = d.get("balance_infos") or []
                out = {"available": d.get("is_available"),
                       "balance": ", ".join(f"{b.get('total_balance')} {b.get('currency')}" for b in infos) or None}
            elif "ssyz.org.tr" in url or "evren" in pid:
                d = (await c.get(re.sub(r"/v1$", "", url) + "/v1/quota", headers=auth)).json()
                out = {k: d.get(k) for k in ("remaining_cr", "level", "daily_limit", "used_today", "reset_at") if d.get(k) is not None} or d
    except Exception:  # noqa: BLE001 - the screen simply shows nothing extra
        out = None
    _ACCOUNT[pid] = (time.time(), out or {})
    return out


_SENT: dict[str, list[float]] = {}
# Pace caps (FINDINGS2 N1, 2026-12-11). Two levels: the provider's key (`pid`, its configured rpm is the shared
# ceiling every model of that key stays under together) and each model on it (`pid|model`, 550B and 120B on one NVIDIA
# key clearly had different limits). A cap is lowered only when 429s come while we send near it (AIMD: halved, at most
# once per 10 s burst) and grows back by a tenth of the ceiling per minute without a 429. The old rule set the cap to
# 0.75 x what AI IQ itself had sent in the last minute (2-3 requests) for 10 minutes: one 429 on 550B paced every
# later request to one a minute (69 gaps of 50-60 s, 4,247 s outside the model). A 429 that comes while we send far
# below the cap is someone else's load or the provider's own: the retry (Retry-After, else a short backoff) handles it.
_CAPS: dict[str, dict] = {}
_MODEL_429: dict[str, dict[str, float]] = {}  # pid -> model -> last 429 (several models at once = the shared limit)


def _cap(key: str, rpm: int, now: float) -> int:
    st = _CAPS.get(key)
    if not st:
        return rpm
    grown = st["cap"] + max(1, rpm // 10) * int((now - st["last_429"]) // 60)
    if grown >= rpm:
        _CAPS.pop(key, None)
        return rpm
    return max(1, int(grown))


def _cut(key: str, rpm: int, now: float) -> None:
    sent = sum(1 for t in _SENT.get(key, []) if now - t < 60)
    cur = _cap(key, rpm, now)
    st = _CAPS.setdefault(key, {"cap": cur, "last_429": now, "last_cut": 0.0})
    if sent >= cur * 0.5 and now - st["last_cut"] >= 10:
        st["cap"], st["last_cut"] = max(1, cur // 2), now
    else:
        st["cap"] = cur  # not near the cap, or the same burst: keep the pace, the retry backs off
    st["last_429"] = now


def note_rate_limit(pid: str, rpm: int, model: str = "") -> None:
    now = time.time()
    if model:
        _cut(f"{pid}|{model}", rpm, now)
        seen = _MODEL_429.setdefault(pid, {})
        seen[model] = now
        if sum(1 for t in seen.values() if now - t < 60) < 2:
            return  # one model's own limit; the shared ceiling stays
    _cut(pid, rpm, now)


def effective_rpm(pid: str, rpm: int, model: str = "") -> int:
    now = time.time()
    return min(_cap(pid, rpm, now), _cap(f"{pid}|{model}", rpm, now)) if model else _cap(pid, rpm, now)


async def pace(pid: str, rpm: int, cancel=None, model: str = "") -> None:
    """Wait until another request fits the per-minute caps: the key's shared ceiling (calls of every model in the
    last 60 s) and, with a model, that model's own cap."""
    import asyncio
    while True:
        now = time.time()
        sent = [t for t in _SENT.get(pid, []) if now - t < 60]
        mkey = f"{pid}|{model}" if model else ""
        msent = [t for t in _SENT.get(mkey, []) if now - t < 60] if mkey else []
        if len(sent) < _cap(pid, rpm, now) and (not mkey or len(msent) < _cap(mkey, rpm, now)):
            sent.append(now)
            _SENT[pid] = sent
            if mkey:
                msent.append(now)
                _SENT[mkey] = msent
            return
        full = sent if len(sent) >= _cap(pid, rpm, now) else msent
        wait = 60 - (now - full[0]) + 0.05
        if cancel is not None:
            try:
                await asyncio.wait_for(cancel.wait(), wait)
                return
            except asyncio.TimeoutError:
                continue
        await asyncio.sleep(wait)


def mark_sent(pid: str, model: str = "") -> None:
    """A request to a provider without a known per-minute cap: kept for window_free_at after a 429."""
    now = time.time()
    for k in [pid] + ([f"{pid}|{model}"] if model else []):
        _SENT[k] = [t for t in _SENT.get(k, []) if now - t < 60] + [now]


def window_free_at(pid: str, model: str = "", rpm: int = 0) -> float | None:
    """A 429 that says nothing about when (NVIDIA NIM sends no Retry-After): the limit is per minute, so another
    request fits when the oldest one we sent in the last 60 s leaves the window - one wait the size of the limit
    instead of short retries that each got a 429 again. Final check 2026-12-12, 550B h_java_roman: 42 of 76 requests
    were 429s, 226 s of 490 s in 2-10 s retries, many of them answered 429 again. None when we sent little in the
    last minute (the provider is full of other people's requests; three of ours waited out a whole minute for nothing,
    2026-12-26): the caller tries again briefly, then goes on with the next model."""
    now = time.time()
    keys = [pid] + ([f"{pid}|{model}"] if model else [])
    sent = max(([t for t in _SENT.get(k, []) if now - t < 60] for k in keys), key=len)  # a request stands under both keys
    if len(sent) < max(1, (rpm or 40) // 4):
        return None
    return max(now + 2, min(sent) + 60.5)


def retry_delay(body: str) -> float | None:
    """Google (Gemini) puts the wait into the error body: "retryDelay": "34s"."""
    m = re.search(r'"retryDelay"\s*:\s*"([\d.]+)s"', body or "")
    return time.time() + float(m.group(1)) if m else None


def snapshot(providers: dict, limits: dict, show: set[str] | None = None) -> dict:
    """Everything the quota screen shows, grouped by provider."""
    s = _load()
    out = {}
    models_by_provider: dict[str, list[str]] = {}
    for mid in s["calls"]:
        models_by_provider.setdefault(provider_of(mid), []).append(mid)
    for pid, cfg in providers.items():
        host = urlsplit(cfg.get("base_url") or "").netloc
        cds = {k: v for k, v in s["cooldowns"].items() if (k == f"{pid}:*" or k.startswith(pid + ":"))
               and v["until"] > time.time()}
        if not (models_by_provider.get(pid) or cds or limits.get(pid) or pid in (show or set())):
            continue
        out[pid] = {
            "name": cfg.get("name", pid), "local": bool(cfg.get("local")),
            "windows": {n: window(pid + ":", n) for n in WINDOWS},
            "limits": limits.get(pid) or {},
            "models": {mid: {n: window(mid, n) for n in WINDOWS} for mid in models_by_provider.get(pid, [])},
            "cooldowns": cds,
            "headers": s["headers"].get(host),
        }
    return out
