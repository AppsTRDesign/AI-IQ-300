"""Model families: how a model behaves, whichever provider serves it.

A provider decides the transport (URL, auth, streaming, its own request fields - providers.py). The model decides
how it reasons and calls tools: the same DeepSeek or Qwen behaves the same on EVREN, NVIDIA, OpenRouter, Ollama or
any provider that adds it later. Requests are built from both: provider rules + this family profile. Every model call
(main agent, team member, ask_model, helpers, a fallback after a switch, the model an `auto` router chose) resolves
its profile with resolve() and applies all of it (FINDINGS 2026-12-10, items 14-25).

Fields of a profile (all optional):
  native     - function calling of this family through the provider's API:
               True = reliable, False = not supported / unreliable (the AI IQ 300 text protocol is used),
               None = no opinion (the provider rule decides).
  native_pref - native calls even where the provider sends a call's arguments only when complete: the family's own
               call dialect (Qwen3-Coder XML) bleeds into the text protocol ('</parameter><parameter>cwd ...' written
               into a file, benchmark 2026-12-10), which cannot happen with JSON arguments.
  dialect    - the family's own text call format (stream_parser reads every one; this one is expected first and named
               in the prompt): tag | qwen_xml | hermes | glm | kimi | minimax | dsml | harmony | mistral | gemma4 |
               llama | pythonic.
  args_stream - its servers stream a native call's arguments piece by piece (False: the whole call at the end).
  think_key  - the chat-template switch that turns reasoning off on template servers (vLLM, SGLang, NIM):
               "enable_thinking" (Qwen3, GLM, Nemotron, Gemma 4), "thinking" (DeepSeek V3.1+), None = no switch.
  think_effort - reasoning is set with an effort level instead of on/off: {"key", "off", "values", "default"}.
  think_line - the switch is a line in the system prompt ("detailed thinking off": Llama-Nemotron).
  tools_think_off - tool calls work only with reasoning off (Llama-Nemotron v1.x).
  always_thinks - reasons on every request and cannot be turned off (R1, QwQ, *-thinking, gpt-oss, GPT-6).
  reasoning_back - what of the reasoning must go back with an assistant turn that called tools:
               "field" (reasoning_content / reasoning: 400 or lost context otherwise), "content_think" (<think> kept
               in the content), "signature" (signed thinking blocks / thought signatures), None = nothing.
  preserve   - template / request flag that keeps earlier reasoning in the prompt (Qwen3.6 / Qwen4
               preserve_thinking, GLM clear_thinking=false); the tool loop breaks without it.
  args_objects - tool-call arguments in the history must be JSON objects, never JSON strings (Qwen4 template).
  max_output - largest useful answer length (tokens).
  sampling   - recommended sampling from the model card (thinking mode), used only when the user set none;
  sampling_off - the same with reasoning off.
  no_system  - the chat template has no system role (the system prompt goes into the first user message).
  think_en   - reasons in English whatever the reply language.
  notes      - why (sources: model cards / vendor docs, re-checked 2026-12-10).
Order matters: the first pattern that matches wins (specific before general)."""
from __future__ import annotations

import re

_QWEN_XML = "<tool_call><function=NAME><parameter=KEY>value</parameter></function></tool_call> (Qwen3-Coder XML)"

FAMILIES: list[tuple[str, str, dict]] = [
    # --- DeepSeek ---------------------------------------------------------------------------------------------
    ("deepseek-r1", r"deepseek[-_.]?r1|r1-distill", {
        "native": False, "always_thinks": True, "text_format": "<think> + JSON", "dialect": "hermes",
        "sampling": {"temperature": 0.6, "top_p": 0.95},
        "notes": "R1 has no function calling (DeepSeek docs); reasoning always on, temperature 0.5-0.7."}),
    ("deepseek-v3", r"deepseek[-_.]?(v3|v4|chat|reasoner|coder-v2)", {
        "native": True, "think_key": "thinking", "text_format": "DSML / <｜tool▁calls▁begin｜>", "dialect": "dsml",
        "think_en": True, "reasoning_back": "field", "escape_think_tags": True, "min_max_tokens": 2048,
        "notes": "V3.1+/V4 hybrid: chat_template_kwargs.thinking on vLLM/NIM. With tools in thinking mode the "
                 "reasoning_content of every earlier assistant turn goes back (400 otherwise, DeepSeek docs). A literal "
                 "<think>/</think> in the prompt ends its reasoning (EVREN docs). max_tokens is shared with the "
                 "reasoning: 2048 at least, 4096 recommended."}),
    # --- Qwen ---------------------------------------------------------------------------------------------------
    ("qwq", r"\bqwq", {"native": True, "always_thinks": True, "dialect": "hermes",
                       "sampling": {"temperature": 0.6, "top_p": 0.95}, "notes": "QwQ always reasons."}),
    ("qwen-thinking", r"qwen3[\w.-]*-thinking", {
        "native": True, "always_thinks": True, "text_format": "<tool_call>{json} (Hermes)", "dialect": "hermes",
        "sampling": {"temperature": 0.6, "top_p": 0.95}, "notes": "Thinking-only Qwen3 variants."}),
    ("qwen4", r"qwen-?4", {
        "native": True, "native_pref": True, "dialect": "qwen_xml", "text_format": _QWEN_XML, "args_stream": False,
        "think_effort": {"key": "reasoning_effort", "off": "off", "values": ["off", "low", "high", "xhigh"],
                         "default": "high", "aliases": {"medium": "high", "minimal": "low", "none": "off"}},
        "reasoning_back": "field", "preserve": {"preserve_thinking": True}, "args_objects": True,
        "max_output": 131072, "think_en": True,
        "sampling": {"temperature": 1.0, "top_p": 0.95, "top_k": 20, "presence_penalty": 0.0},
        "sampling_off": {"temperature": 0.7, "top_p": 0.8, "top_k": 20, "presence_penalty": 1.5},
        "notes": "Qwen4 (2026-11/12; Qwen4-35B-A3B open, qwen4-max hosted). Thinks by default; reasoning_effort "
                 "off/low/high/xhigh in the chat template (default high; 'medium' and enable_thinking together with "
                 "an effort are reported to be rejected), preserve_thinking on by default. Tool format Qwen3-Coder "
                 "XML (vLLM/SGLang parser 'qwen4'); arguments arrive in one chunk on vLLM/SGLang. Context 1M, "
                 "answer limit 131072. Model Studio switches qwen4-* with top-level enable_thinking instead."}),
    ("qwen-coder", r"qwen[\d.]*-?coder", {
        "native": True, "native_pref": True, "dialect": "qwen_xml", "text_format": _QWEN_XML,
        "sampling": {"temperature": 0.7, "top_p": 0.8}, "notes": "Qwen3-Coder: non-thinking, XML tool format."}),
    ("qwen3.5", r"qwen3\.[5-9]", {
        "native": True, "native_pref": True, "think_key": "enable_thinking", "dialect": "qwen_xml",
        "text_format": _QWEN_XML, "reasoning_back": "field", "preserve": {"preserve_thinking": True},
        "sampling": {"temperature": 0.6, "top_p": 0.95, "top_k": 20},
        "sampling_off": {"temperature": 0.7, "top_p": 0.8, "top_k": 20}, "think_en": True,
        "notes": "Qwen3.5 / 3.6 / 3.8: hybrid (enable_thinking), Qwen3-Coder XML calls (qwen3_coder parser). Qwen3.6 "
                 "drops earlier reasoning unless preserve_thinking=true and then loops on tool calls with empty "
                 "arguments (reported by several agent harnesses)."}),
    ("qwen3", r"qwen3|qwen-(plus|max|turbo|flash)", {
        "native": True, "think_key": "enable_thinking", "text_format": "<tool_call>{json} (Hermes)", "dialect": "hermes",
        "sampling": {"temperature": 0.6, "top_p": 0.95}, "sampling_off": {"temperature": 0.7, "top_p": 0.8},
        "think_en": True,
        "notes": "Hybrid: enable_thinking (template servers, DashScope); thinking 0.6/0.95, non-thinking 0.7/0.8."}),
    ("qwen2", r"qwen2", {"native": True, "text_format": "<tool_call>{json} (Hermes)", "dialect": "hermes"}),
    # --- GLM (Z.ai) ---------------------------------------------------------------------------------------------
    ("glm", r"glm-?[45]", {
        "native": True, "think_key": "enable_thinking", "dialect": "glm",
        "text_format": "<tool_call>NAME<arg_key>k</arg_key><arg_value>v</arg_value></tool_call>",
        "think_en": True, "reasoning_back": "field", "preserve": {"clear_thinking": False},
        "notes": "GLM-4.5+ reasons before every tool call (interleaved). Preserved thinking: clear_thinking=false and "
                 "the reasoning sent back unchanged (default on from GLM-5.4 and on the Coding Plan). vLLM: glm47 "
                 "tool parser for GLM-5.x. Z.ai switch thinking={type} (provider rule)."}),
    # --- Kimi (Moonshot) ----------------------------------------------------------------------------------------
    ("kimi-thinking", r"kimi-k2-thinking", {"native": True, "always_thinks": True, "dialect": "kimi",
                                            "reasoning_back": "field",
                                            "text_format": "<|tool_call_begin|>functions.NAME:0 ..."}),
    ("kimi-k3", r"kimi-?k3", {
        "native": True, "dialect": "kimi", "reasoning_back": "field",
        "think_effort": {"key": "reasoning_effort", "off": None, "values": ["low", "medium", "high"],
                         "default": "high"},
        "text_format": "<|tool_call_begin|>functions.NAME:0<|tool_call_argument_begin|>{json}",
        "notes": "K3: reasoning_effort; its reasoning goes back on multi-turn and tool calls (Kimi docs)."}),
    ("kimi", r"kimi|moonshot", {
        "native": True, "dialect": "kimi", "reasoning_back": "field",
        "text_format": "<|tool_call_begin|>functions.NAME:0<|tool_call_argument_begin|>{json}",
        "sampling": {"temperature": 0.6},
        "notes": "K2: temperature 0.6 recommended; K2.5+ on Moonshot fix temperature/top_p (provider rule). K2.6 "
                 "thinks by default and needs reasoning_content back in tool loops (400 otherwise)."}),
    # --- MiniMax ------------------------------------------------------------------------------------------------
    ("minimax-m3", r"minimax-?m3", {
        "native": True, "always_thinks": True, "dialect": "minimax", "reasoning_back": "field",
        "text_format": "<minimax:tool_call><invoke name=..>", "sampling": {"temperature": 1.0, "top_p": 0.95},
        "notes": "M3: interleaved thinking in reasoning_content, kept in the history (MiniMax docs)."}),
    ("minimax", r"minimax", {
        "native": True, "always_thinks": True, "dialect": "minimax", "reasoning_back": "content_think",
        "text_format": "<minimax:tool_call><invoke name=..>", "sampling": {"temperature": 1.0, "top_p": 0.95},
        "notes": "M2 keeps <think> in content (interleaved thinking): it must stay in the history."}),
    # --- Xiaomi MiMo --------------------------------------------------------------------------------------------
    ("mimo", r"mimo", {
        "native": True, "dialect": "hermes", "reasoning_back": "field", "think_en": True,
        "notes": "MiMo V2 / V2.6: thinking on by default (thinking.type), reasoning_content must go back with "
                 "tool_calls (400 otherwise, Xiaomi docs); sampling is fixed in thinking mode."}),
    # --- OpenAI open weights / GPT ------------------------------------------------------------------------------
    ("gpt-oss", r"gpt-oss", {
        "native": True, "always_thinks": True, "dialect": "harmony", "reasoning_back": "field",
        "text_format": "harmony <|channel|>commentary to=functions.NAME",
        "think_effort": {"key": "reasoning_effort", "off": None, "values": ["low", "medium", "high"],
                         "default": "medium"},
        "notes": "Reasoning levels low/medium/high, cannot be turned off. The analysis (reasoning) stays in the "
                 "history while the last turn was a tool call (OpenAI harmony guide)."}),
    ("gpt-6", r"(^|/)gpt-6", {
        "native": True, "always_thinks": True,
        "think_effort": {"key": "reasoning_effort", "off": None, "values": ["low", "medium", "high", "xhigh"],
                         "default": "medium"},
        "notes": "GPT-6 variants always reason and reject 'none' (reported; not confirmed in OpenAI docs)."}),
    ("gpt", r"(^|/)(gpt-[45]|o[134]\b|o[134]-|chatgpt)", {
        "native": True,
        "notes": "GPT-5.x effort values depend on the model (none/minimal/low/medium/high/xhigh/max); router."
                 "effort_spec lists them per generation."}),
    # --- Google ---------------------------------------------------------------------------------------------------
    ("gemma4", r"gemma-?4", {
        "native": True, "think_key": "enable_thinking", "dialect": "gemma4", "reasoning_back": None,
        "text_format": "<|tool_call>call:NAME{args}<tool_call|>",
        "sampling": {"temperature": 1.0, "top_p": 0.95, "top_k": 64},
        "notes": "Gemma 4 has native tool tokens (<|tool>, <|tool_call>, <|tool_response>; vLLM/SGLang parser "
                 "gemma4); thinking with enable_thinking, off by default. Some runtimes return the raw call tokens "
                 "in the content (the parser reads them)."}),
    ("gemma", r"gemma", {
        "native": False, "no_system": False, "text_format": "```tool_code fn(a=1)``` / JSON", "dialect": "pythonic",
        "sampling": {"temperature": 1.0, "top_p": 0.95},
        "notes": "Gemma 2/3 have no function-calling tokens: tools are prompt-based (Google's Gemma docs); the text "
                 "protocol is the reliable path. Sampling 1.0 / 0.95 / top_k 64."}),
    ("gemini", r"gemini", {"native": True, "reasoning_back": "signature",
                           "notes": "Gemini 3: thought_signature (extra_content on the OpenAI layer) goes back with "
                                    "every function-call turn (400 when missing in the current turn); reasoning_effort "
                                    "maps to thinking_level and cannot be combined with it."}),
    # --- Meta / NVIDIA Llama-based ------------------------------------------------------------------------------
    ("llama-nemotron", r"llama[\w.-]*nemotron|nemotron[\w.-]*llama|nemotron-(nano|super|ultra)-[\w.]*v1", {
        "native": True, "think_line": "detailed thinking {on_off}", "tools_think_off": True, "dialect": "llama",
        "think_en": True,
        "notes": "Llama-Nemotron v1.x: reasoning switched by the system line 'detailed thinking on/off'; tool calls "
                 "only with it off (NIM docs)."}),
    ("llama-small", r"llama-?3\.[123][\w.-]*?[-:](1b|3b|8b)|llama3\.[123]:(1b|3b|8b)|llama-?3\.2", {
        "native": False, "text_format": '<|python_tag|>{"name", "parameters"}', "dialect": "llama",
        "notes": "Small Llama 3.x call tools unreliably (Meta: 8B and below not recommended for tool chains)."}),
    ("llama", r"llama", {"native": True, "dialect": "llama",
                         "text_format": '{"name": .., "parameters": ..} / <|python_tag|> / pythonic (Llama 4)'}),
    # --- Mistral ------------------------------------------------------------------------------------------------
    ("magistral", r"magistral", {"native": True, "always_thinks": True, "dialect": "mistral",
                                 "notes": "Reasoning as thinking chunks in content (provider parses them)."}),
    ("mistral", r"mistral|mixtral|devstral|codestral|ministral|pixtral", {
        "native": True, "text_format": "[TOOL_CALLS][{json}]", "dialect": "mistral",
        "notes": "Tool ids must be 9 alphanumerics on Mistral's API (provider rule). Mistral 7B v0.1/0.2: no tools. "
                 "Devstral 2: mistral tool parser on a recent vLLM; llama.cpp/Ollama calls reported inaccurate."}),
    # --- NVIDIA ---------------------------------------------------------------------------------------------------
    ("nemotron-bolt", r"nemotron[\w.-]*bolt", {
        "native": True, "think_key": "enable_thinking", "dialect": "gemma4", "think_en": True,
        "notes": "Nemotron 3.5 Bolt: Gemma 4 tool and reasoning parsers (model card)."}),
    ("nemotron", r"nemotron", {
        "native": True, "native_pref": True, "think_key": "enable_thinking", "think_en": True, "dialect": "qwen_xml",
        "text_format": _QWEN_XML, "args_stream": False, "think_budget_key": "thinking_token_budget",
        "notes": "Nemotron 3 / 3.5 (Super, Ultra, Nano): Qwen3-Coder XML tool format (qwen3_coder parser, reasoning "
                 "parser nemotron_v3), enable_thinking switch, reasoning budget. On NVIDIA's API a native call's "
                 "arguments arrive in one piece at the end (measured 2026-12-10)."}),
    ("inkling", r"inkling", {
        "native": True, "native_pref": True, "dialect": "inkling",
        "text_format": '<|content_invoke_tool_json|>{"name", "args"}<|end_message|>',
        "notes": "Thinking Machines Inkling: its own message tokens bleed into a text protocol and the arguments come "
                 "incomplete; native calls work on NVIDIA's API (measured 2026-12-20)."}),
    # --- others -------------------------------------------------------------------------------------------------
    ("phi", r"\bphi-?[234]", {"native": False, "notes": "Phi models call tools unreliably; text protocol."}),
    ("grok", r"grok", {"native": True}),
    ("claude", r"claude", {
        "native": True, "reasoning_back": "signature",
        "notes": "Adaptive thinking on Opus/Sonnet 4.6+ and 5.x (thinking={type: adaptive}, effort in output_config, "
                 "interleaved thinking automatic); budget_tokens on 4.5 models. Thinking blocks go back unchanged "
                 "with their signature in tool loops (provider)."}),
    ("command", r"command-?(r|a)", {"native": True}),
    ("hermes", r"hermes", {"native": True, "text_format": "<tool_call>{json}", "dialect": "hermes"}),
    ("granite", r"granite", {"native": True}),
    ("seed-oss", r"seed-oss", {"native": True, "think_key": "enable_thinking"}),
    ("hunyuan", r"hunyuan", {"native": True, "think_key": "enable_thinking", "dialect": "hermes",
                             "notes": "Hunyuan-A13B and later: hybrid reasoning switched with enable_thinking."}),
    ("ernie", r"ernie", {"native": True, "notes": "ERNIE 4.5+: OpenAI-style function calling on its own API."}),
    ("internlm", r"internlm|intern-?s1", {"native": True, "dialect": "hermes"}),
]

_COMPILED = [(name, re.compile(pat, re.I), prof) for name, pat, prof in FAMILIES]


def family(model: str) -> tuple[str, dict]:
    """(family name, profile) of a model id ('' and {} when unknown). The provider prefix and a vendor path
    ('ollama:qwen3:8b', 'deepseek-ai/DeepSeek-V3.2', 'openrouter:moonshotai/kimi-k2') are ignored."""
    m = (model or "").lower()
    m = m.split(":", 1)[1] if re.match(r"^[a-z_]+:", m) and "/" not in m.split(":", 1)[0] else m
    for name, rx, prof in _COMPILED:
        if rx.search(m):
            return name, prof
    return "", {}


def resolve(model: str, routed: str | None = None) -> dict:
    """The full profile of the model really answering: `routed` (the model an `auto` router chose, from its response
    header) wins over the requested id. Always the same keys, so every caller reads it the same way."""
    name, prof = family(routed or model)
    if not name and routed:
        name, prof = family(model)
    return {"family": name, "native": prof.get("native"), "native_pref": bool(prof.get("native_pref")),
            "dialect": prof.get("dialect") or "", "args_stream": prof.get("args_stream"),
            "think_key": prof.get("think_key"), "think_effort": prof.get("think_effort"),
            "think_line": prof.get("think_line"), "tools_think_off": bool(prof.get("tools_think_off")),
            "always_thinks": bool(prof.get("always_thinks")), "reasoning_back": prof.get("reasoning_back"),
            "preserve": dict(prof.get("preserve") or {}), "args_objects": bool(prof.get("args_objects")),
            "max_output": prof.get("max_output"), "sampling": dict(prof.get("sampling") or {}),
            "sampling_off": dict(prof.get("sampling_off") or {}), "no_system": bool(prof.get("no_system")),
            "think_en": bool(prof.get("think_en") or prof.get("always_thinks")),
            "escape_think_tags": bool(prof.get("escape_think_tags")), "min_max_tokens": prof.get("min_max_tokens"),
            "think_budget_key": prof.get("think_budget_key"), "text_format": prof.get("text_format") or ""}


def resolve_id(model_id: str) -> dict:
    """X6 (FINDINGS2 §A): the one way prompting, team and providers find a family - the model that last answered
    this id (a router's header, or the response's `model` field), else the requested id itself."""
    from .providers import ROUTED
    return resolve(model_id, routed=ROUTED.get(model_id))


def native_ok(model: str) -> bool | None:
    """True / False when the family says whether its function calling works, None when it has no opinion."""
    return family(model)[1].get("native")


def prefers_native(model: str) -> bool:
    """Native calls even on a provider that sends a call's arguments only at the end (see native_pref)."""
    return bool(family(model)[1].get("native_pref"))


def think_key(model: str) -> str | None:
    """The chat-template key that switches this family's reasoning off (template servers), or None."""
    return family(model)[1].get("think_key")


def think_effort(model: str) -> dict | None:
    """The effort control of a family that sets reasoning by level ({"key", "off", "values", "default", "aliases"})."""
    return family(model)[1].get("think_effort")


def reasoning_back(model: str) -> str | None:
    """What of the reasoning must go back with a tool-calling assistant turn (see the module notes)."""
    return family(model)[1].get("reasoning_back")


def dialect(model: str) -> str:
    return family(model)[1].get("dialect") or ""


FRONTIER = {"claude", "gpt", "gpt-6", "gemini", "grok"}


def frontier(model: str) -> bool:
    """Claude, GPT, Gemini, Grok: they judge for themselves when a request needs tools. A keyword guess that took the
    work tools away ("this looks like a question") made them answer "I cannot change files; approve and I will"."""
    return family(model)[0] in FRONTIER


def always_thinks(model: str) -> bool:
    return bool(family(model)[1].get("always_thinks"))


def sampling(model: str, thinking: bool = True) -> dict:
    """Recommended sampling of the model card (only used when the user set none); the non-thinking set when reasoning
    is off and the family has one."""
    prof = family(model)[1]
    return dict((not thinking and prof.get("sampling_off")) or prof.get("sampling") or {})


def thinks_in_english(model: str) -> bool:
    """The family reasons in English even when told otherwise (P1-13, 2026-12-09: nemotron's thinking went English
    after the first tool result while the chat was Turkish)."""
    prof = family(model)[1]
    return bool(prof.get("think_en") or prof.get("always_thinks"))
