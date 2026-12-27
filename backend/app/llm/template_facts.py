"""What a model's own chat template says about it.

A family table written by hand is right until the next model comes out. The chat template every open model ships with
is the exact description: the form its tool calls are written in, the switch that turns reasoning off, the effort
levels it takes, whether earlier reasoning stays in the prompt. The template is RENDERED here with small probe chats in
jinja2's sandbox and the results are compared, so nothing is guessed from words in it.

Sources: a local model - its own file (Ollama /api/show; the name never leaves this computer). An open cloud model - the
publisher's public repository on Hugging Face (chat_template + generation_config.json), read once and kept in
data/model_facts.json. Only the public model name is sent. Without a network the table in families.py stands alone."""
from __future__ import annotations

import json
import re
import threading
import time

LEVELS = ("none", "off", "no_think", "minimal", "low", "medium", "high", "xhigh", "max")
OFF_LEVELS = ("off", "none", "no_think")
_R, _V, _S = "Zq7reason", "Zq7value", "Zq7system"
_TOOL = {"type": "function", "function": {"name": "zq_tool", "description": "Probe.", "parameters": {
    "type": "object", "properties": {"zq_arg": {"type": "string", "description": "Text."}}, "required": ["zq_arg"]}}}
# the text of one rendered call -> the form's name (stream_parser reads all of them)
_FORMS = (("]<]minimax[>[", "minimax"), ("<minimax:tool_call>", "minimax"), ("｜DSML｜", "dsml"),
          ("<｜tool▁call", "dsml"), ("<|tool_call_begin|>", "kimi"), ("<arg_key>", "glm"),
          ("<|tool_call>call:", "gemma4"), ("<|content_invoke_tool_json|>", "inkling"), ("[TOOL_CALLS]", "mistral"),
          ("to=functions.", "harmony"), ("<function=", "qwen_xml"), ("<|python_tag|>", "llama"))


def form_of(template: str) -> str:
    """The call form a template of any kind (jinja or Ollama's own) writes, read from its marks. The one list for everybody:
    a second one with three forms left gpt-oss "unknown" and it was given ours (2026-12-24)."""
    t = template or ""
    if form := next((d for mark, d in _FORMS if mark in t), ""):
        return form
    if "<|channel|>" in t and "<|message|>" in t:
        return "harmony"
    return "hermes" if "<tool_call>" in t and re.search(r"\barguments\b", t) else ""


SAMPLING_KEYS = ("temperature", "top_p", "top_k", "min_p", "presence_penalty")


def _env():
    from jinja2.ext import loopcontrols
    from jinja2.sandbox import ImmutableSandboxedEnvironment

    def fail(msg="") -> None:
        raise ValueError(str(msg))
    env = ImmutableSandboxedEnvironment(trim_blocks=True, lstrip_blocks=True, extensions=[loopcontrols])
    env.filters["tojson"] = lambda x, ensure_ascii=False, indent=None, separators=None, sort_keys=False: json.dumps(
        x, ensure_ascii=ensure_ascii, indent=indent, separators=separators, sort_keys=sort_keys)
    env.globals.update(raise_exception=fail, strftime_now=lambda f: time.strftime(f, (2026, 1, 1, 0, 0, 0, 3, 1, 0)))
    return env


def _call(args) -> list[dict]:
    return [{"id": "call00001", "type": "function", "function": {"name": "zq_tool", "arguments": args}}]


def read(template: str) -> dict:
    """The facts of one template (only what it shows; {} when it is not a jinja template or cannot be rendered)."""
    if not template or ("{%" not in template and "{{" not in template):
        return {}
    try:
        # {% generation %} marks the answer for training (transformers' own tag): nothing to render
        tpl = _env().from_string(re.sub(r"\{%-?\s*(?:end)?generation\s*-?%\}", "", template))
    except Exception:  # noqa: BLE001 - a Go template (Ollama's own format) or a jinja dialect we do not have
        return {}

    def show(messages, **kw) -> str | None:
        try:
            return tpl.render(messages=messages, tools=[_TOOL], add_generation_prompt=kw.pop("_gen", True),
                              bos_token="", eos_token="", pad_token="", unk_token="", **kw)
        except Exception:  # noqa: BLE001 - "raise_exception" is an answer too: this input is not accepted
            return None
    sys_, ask = {"role": "system", "content": _S}, {"role": "user", "content": "Hello."}
    base_msgs = [sys_, ask]
    base = show(base_msgs)
    out: dict = {}
    if base is None:
        base_msgs = [ask]
        base = show(base_msgs)
        if base is None:
            return {}
        out["no_system"] = True

    # --- effort levels -------------------------------------------------------------------------------------------
    odd = show(base_msgs, reasoning_effort="zqlevel")
    if odd is not None and "zqlevel" in odd:  # the word is copied into the prompt: any level is "accepted"
        levels, default = ["low", "medium", "high"], ""
        if show(base_msgs, reasoning_effort="low") != base:
            out["effort"] = {"values": levels, "free": True}
    else:
        named = [lv for lv in LEVELS if re.search(rf"['\"]{lv}['\"]", template)]
        seen = {lv: show(base_msgs, reasoning_effort=lv) for lv in named}
        # a level the template does not know falls back to its default: it renders like the made-up word
        seen = {lv: r for lv, r in seen.items() if r is not None and (odd is None or r != odd or r == base)}
        if len(set(seen.values()) | {base}) > 1:
            default = next((lv for lv in ("medium", "high", "max", "xhigh", "low") if seen.get(lv) == base), "")
            groups: dict[str, str] = {}
            for lv in sorted(seen, key=lambda x: x == "minimal"):  # two words for one level: "low" names it
                if seen[lv] not in groups and (seen[lv] != base or lv == default):
                    groups[seen[lv]] = lv
            values = [lv for lv in LEVELS if lv in groups.values()]
            if values and values != ["none"]:
                out["effort"] = {"values": values, "default": default}
                if not default and "high" not in values:  # its default has no name (Granite): "high" = nothing sent
                    out["effort"] = {"values": [*values, "high"], "default": "high",
                                     "set": {**{lv: {"reasoning_effort": lv} for lv in values}, "high": {}}}

    # --- the off switch ------------------------------------------------------------------------------------------
    offs = [{"enable_thinking": False}, {"thinking": False}, {"thinking_mode": "disabled"}, {"thinking_mode": "chat"},
            {"reasoning": False}]
    on = {"enable_thinking": True, "thinking": True, "thinking_mode": "enabled", "reasoning": True}
    for kw in offs:
        r = show(base_msgs, **kw)
        if r is None or r == base:
            key = next(iter(kw))
            # off by default (Gemma 4): the switch shows only when it is turned on
            on_r = show(base_msgs, **{key: on[key]}) if r == base else None
            if on_r is not None and on_r != base and key in ("enable_thinking", "thinking"):
                out.update(off=kw, on={key: on[key]}, thinks_by_default=False)
                break
            continue
        out["off"] = kw
        break
    eff = out.get("effort") or {}
    if "off" not in out and not eff.get("free"):
        if lv := next((x for x in OFF_LEVELS if x in eff.get("values", [])), None):
            out["off"] = {"reasoning_effort": lv}
    if eff:
        eff["values"] = [v for v in eff["values"] if v not in OFF_LEVELS]
        if not eff["values"]:
            out.pop("effort")
    # Nemotron / Granite: a level is its own flag
    if "effort" not in out:
        for lv in ("medium", "low"):
            if show(base_msgs, **{f"{lv}_effort": True}) not in (None, base):
                out["effort"] = {"values": [lv, "high"], "default": "high",
                                 "set": {lv: {f"{lv}_effort": True}, "high": {}}}
                break

    # --- reasoning in the history --------------------------------------------------------------------------------
    def turn(field: str, args) -> dict:
        return {"role": "assistant", "content": "", field: _R, "tool_calls": _call(args)}
    result = {"role": "tool", "content": "done", "tool_call_id": "call00001", "name": "zq_tool"}
    args: object = {"zq_arg": _V}
    loop = None
    for field in ("reasoning_content", "reasoning"):
        loop = show([*base_msgs, turn(field, args), result])
        if loop and _R in loop:
            out["reasoning_back"] = field
            break
    if loop is None:
        return out
    if out.get("reasoning_back"):
        past = [*base_msgs, turn(out["reasoning_back"], args), result, {"role": "assistant", "content": "Done."},
                {"role": "user", "content": "Next."}]
        r = show(past)
        if r is not None and _R not in r:
            for kw in ({"preserve_thinking": True}, {"clear_thinking": False}, {"truncate_history_thinking": False}):
                if _R in (show(past, **kw) or ""):
                    out["preserve"] = kw
                    break
        elif r is not None:
            for kw in ({"preserve_thinking": False}, {"clear_thinking": True}, {"truncate_history_thinking": True}):
                if _R not in (show(past, **kw) or _R):
                    out["drop"] = kw  # kept by default; this is what drops it
                    break

    # --- the call form ------------------------------------------------------------------------------------------
    at = loop.find(_V)
    if at >= 0:
        name = loop.rfind("zq_tool", 0, at)
        around = loop[max(0, name - 60):at + 60]
        form = next((d for mark, d in _FORMS if mark in around), "")
        if not form and "<tool_call>" in around and re.search(r'"(arguments|parameters)"', around):
            form = "hermes"
        out["dialect"] = form
        if not form:
            out["call_text"] = around.strip()
    return out


# ------------------------------------------------- the store ---------------------------------------------------------
_FACTS: dict[str, dict] | None = None
_LOCK = threading.Lock()
VERSION = 1  # of the reader above: records of an older one are read again
RE_READ_S, RETRY_S = 45 * 86400, 86400  # a model card changes rarely; a repository not found is looked for again


def _file():
    from ..config import DATA_DIR
    return DATA_DIR / "model_facts.json"


def _store() -> dict[str, dict]:
    global _FACTS
    if _FACTS is None:
        try:
            _FACTS = {k: v for k, v in json.loads(_file().read_text("utf-8")).items() if v.get("v") == VERSION}
        except (OSError, ValueError, TypeError, AttributeError):
            _FACTS = {}
    return _FACTS


def learn_local(model_id: str, template: str, info: dict) -> None:
    """A local model: its own file (template, recommended sampling)."""
    import hashlib
    key, sha = "local:" + bare(model_id), hashlib.sha1((template or "").encode("utf-8", "replace")).hexdigest()[:12]
    if (_store().get(key) or {}).get("source") == sha:
        return
    facts = read(template)
    if s := {k: info[f"general.sampling.{n}"] for k, n in (("temperature", "temp"), ("top_p", "top_p"), ("top_k", "top_k"),
                                                          ("min_p", "min_p"))
             if isinstance(info.get(f"general.sampling.{n}"), (int, float))}:
        facts["sampling"] = s
    put(key, facts, sha)


def bare(model_id: str) -> str:
    """'ollama:hf.co/x/qwen4:latest' -> 'qwen4:latest'"""
    m = (model_id or "").lower()
    head, _, rest = m.partition(":")
    if rest:
        from ..config import load_settings
        if head in load_settings()["providers"] or head in ("codex-cli", "claude-code", "antigravity-cli"):
            m = rest  # a provider's prefix; "mistral:7b" is a model with a tag
    return m.rsplit("/", 1)[-1]


def put(key: str, facts: dict, source: str) -> None:
    with _LOCK:
        known = _store()
        known[key] = {"v": VERSION, "at": int(time.time()), "source": source, "facts": facts}
        try:
            from ..config import atomic_write
            atomic_write(_file(), json.dumps(known, indent=1, ensure_ascii=False))
        except OSError:
            pass
    from . import families
    families.facts_changed()


def of(model: str) -> dict:
    """What is known of this model from its own files: the local file first, else the publisher's."""
    known = _store()
    rec = known.get("local:" + bare(model)) or known.get(plain(model)) or {}
    return rec.get("facts") or {}


# --------------------------------------- open cloud models: the publisher's repository --------------------------------
# Only the makers' own accounts: a re-upload may carry a changed template.
PUBLISHERS = {"qwen", "zai-org", "google", "nvidia", "poolside", "liquidai", "stepfun-ai", "meta-models", "meta-llama",
              "moonshotai", "deepseek-ai", "minimaxai", "xiaomimimo", "mistralai", "openai", "thinkingmachines",
              "ibm-granite", "tencent", "nousresearch", "coherelabs", "inclusionai", "microsoft", "baidu", "xai-org",
              "bytedance-seed", "reflection", "primeintellect", "internlm", "lgai-exaone", "allenai", "amazon-fmr",
              "radixark", "servicenow-ai", "upstage", "arcee-ai", "ai21labs"}
_PRECISION = re.compile(r"[-_](bf16|fp8|fp16|nvfp4|int4|int8|fp4|gguf|awq|gptq)$", re.I)
_VARIANT = re.compile(r"[-_](it|instruct|hf|chat|\d{4})$", re.I)
_BUSY: set[str] = set()


def plain(name: str) -> str:
    """'nvidia/NVIDIA-Nemotron-3.5-Super-VL-120B-A12B-BF16' -> 'nemotron-3.5-super-vl-120b-a12b'"""
    n = bare(name).split(":", 1)[0]
    n = re.sub(r"^(nvidia|meta|mistral|deepseek-ai)[-_](?=(nemotron|llama|mistral|deepseek))", "", n)
    return _strip(_PRECISION, n)


def _strip(rx: re.Pattern, n: str) -> str:
    while (m := rx.sub("", n)) != n:
        n = m
    return n


async def look_up(model: str) -> dict | None:
    """Read the publisher's template and sampling of an open model. None: the network failed (try again later)."""
    import httpx
    want, facts, repo = plain(model), {}, ""
    base = "https://huggingface.co"
    try:
        async with httpx.AsyncClient(timeout=15, follow_redirects=True) as c:
            r = await c.get(f"{base}/api/models", params={"search": want, "sort": "downloads", "direction": "-1", "limit": "60"})
            if r.status_code != 200:
                return None
            ids = [m["id"] for m in r.json() if m["id"].split("/")[0].lower() in PUBLISHERS]
            # the same name first; then the same model under another ending (a provider's "gemma-4-31b" = "...-31B-it")
            loose = _strip(_VARIANT, want)
            hits = [i for i in ids if plain(i) == want] or [
                i for i in ids if _strip(_VARIANT, plain(i)) == loose and (plain(i) != loose or want != loose)]
            for repo in sorted(hits, key=len)[:3]:
                t = await c.get(f"{base}/{repo}/raw/main/chat_template.jinja")
                text = t.text if t.status_code == 200 else ""
                if not text:
                    t = await c.get(f"{base}/{repo}/raw/main/tokenizer_config.json")
                    tpl = (t.json() if t.status_code == 200 else {}).get("chat_template")
                    text = tpl if isinstance(tpl, str) else ""
                if not text:
                    continue
                import asyncio
                facts = await asyncio.wait_for(asyncio.to_thread(read, text), 20)
                g = await c.get(f"{base}/{repo}/raw/main/generation_config.json")
                if g.status_code == 200:
                    cfg = g.json()
                    if (cfg.get("temperature") or 0) >= 0.05 and (s := {
                            k: cfg[k] for k in SAMPLING_KEYS if isinstance(cfg.get(k), (int, float)) and cfg[k] != -1}):
                        facts["sampling"] = s
                if facts:
                    break
    except Exception:  # noqa: BLE001 - offline, a limit, an odd file: the table in families.py stands
        return None
    return {"facts": facts, "source": repo if facts else ""}


def want(model: str) -> None:
    """Look an open cloud model up once, in the background; the running request is never held up by it."""
    import asyncio
    key = plain(model)
    rec = _store().get(key)
    if key in _BUSY or not key or key == "auto" \
            or (rec and time.time() - rec["at"] < (RE_READ_S if rec["facts"] else RETRY_S)):
        return
    from . import families
    if families.family(model)[0] in families.CLOSED:
        return  # Claude, GPT, Gemini, Grok have no public template
    _BUSY.add(key)

    async def job() -> None:
        try:
            got = await look_up(model)
            if got is not None:
                put(key, got["facts"], got["source"])
        finally:
            _BUSY.discard(key)
    try:
        t = asyncio.get_running_loop().create_task(job())
        _TASKS.add(t)
        t.add_done_callback(_TASKS.discard)
    except RuntimeError:
        _BUSY.discard(key)


_TASKS: set = set()
