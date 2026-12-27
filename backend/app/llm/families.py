"""Model families: how a model behaves, whichever provider serves it.

A provider decides the transport (URL, auth, streaming, its own request fields - providers.py). The model decides
how it reasons and calls tools: the same DeepSeek or Qwen behaves the same on EVREN, NVIDIA, OpenRouter, Ollama or
any provider that adds it later. Requests are built from both: provider rules + this family profile. Every model call
(main agent, team member, ask_model, helpers, a fallback after a switch, the model an `auto` router chose) resolves
its profile with resolve() and applies all of it (FINDINGS 2026-12-10, items 14-25).

Two sources, merged by family(): what the model's own chat template and generation settings say (template_facts.py: call
form, off switch, effort levels, kept reasoning, sampling - read from the model, so a new model needs no new line here)
and this table, which holds what a template cannot say: measured behaviour and server limits. The template wins for
what it states.

Fields of a profile (all optional):
  native     - function calling of this family through the provider's API:
               True = reliable, False = not supported / unreliable (the AI IQ 300 text protocol is used),
               None = no opinion (the provider rule decides).
  native_local - its provider's function calling also for a model on this computer.
  think_fixed - thinking cannot be switched off and its level opens the prompt: one level for a whole chat.
  dialect    - the family's own text call format (stream_parser reads every one; this one is expected first and named
               in the prompt): tag | qwen_xml | hermes | glm | kimi | minimax | dsml | harmony | mistral | gemma4 |
               llama | pythonic.
  args_stream - its servers stream a native call's arguments piece by piece (False: the whole call at the end).
  think_key  - the chat-template switch that turns reasoning off on template servers (vLLM, SGLang, NIM):
               "enable_thinking" (Qwen3, GLM, Nemotron, Gemma 4), "thinking" (DeepSeek V3.1+), None = no switch.
  off        - the template switches that turn reasoning off, when it is more than think_key alone.
  think_effort - reasoning takes a level: {"values", "default", "key"} and, where a level is a flag of its own
               (Nemotron medium_effort), "set": {level: template switches}. See effort_switch().
  run_effort - the level used when the user chose none (only where real runs showed the same results for less).
  part_think - False: a team member that writes its part from a complete task does it without reasoning; it reasons again when a change failed.
  think_line - the switch is a line in the system prompt ("detailed thinking off": Llama-Nemotron).
  tools_think_off - tool calls work only with reasoning off (Llama-Nemotron v1.x).
  always_thinks - reasons on every request and cannot be turned off (R1, QwQ, *-thinking, gpt-oss, GPT-6).
  reasoning_back - what of the reasoning must go back with an assistant turn that called tools:
               "field" (reasoning_content / reasoning: 400 or lost context otherwise), "content_think" (<think> kept
               in the content), "signature" (signed thinking blocks / thought signatures), None = nothing.
  preserve   - template / request flag that keeps earlier reasoning in the prompt (Qwen3.6 / Qwen4
               preserve_thinking, GLM clear_thinking=false); the tool loop breaks without it.
  max_output - largest useful answer length (tokens).
  sampling   - recommended sampling from the model card (thinking mode), used only when the user set none;
  sampling_off - the same with reasoning off.
  no_system  - the chat template has no system role (the system prompt goes into the first user message).
  think_en   - reasons in English whatever the reply language.
  notes      - why (sources: model cards / vendor docs, re-checked 2026-12-22 against each publisher's template and
               generation_config.json).
Order matters: the first pattern that matches wins (specific before general)."""
from __future__ import annotations

import re

_QWEN_XML = "<tool_call><function=NAME><parameter=KEY>value</parameter></function></tool_call> (Qwen3-Coder XML)"

FAMILIES: list[tuple[str, str, dict]] = [
    # --- DeepSeek ---------------------------------------------------------------------------------------------
    ("deepseek-r1", r"deepseek[-_.]?r1|r1-distill|-r1t\d", {
        "native": False, "always_thinks": True, "text_format": "<think> + JSON", "dialect": "hermes",
        "sampling": {"temperature": 0.6, "top_p": 0.95},
        "notes": "R1 has no function calling (DeepSeek docs); reasoning always on, temperature 0.5-0.7."}),
    ("deepseek-v3", r"deepseek[-_.]?v?4[._]1", {
        "native": True, "think_key": "thinking", "off": {"thinking": False, "enable_thinking": False},
        "think_effort": {"key": "reasoning_effort", "values": ["low", "medium", "high", "max"], "default": "high"},
        "part_think": False,  # 2026-12-25 (finding 774): the same file 31 s without, 152 s at "low" with 15,500 characters of thought
        "text_format": "DSML", "dialect": "dsml", "think_en": True, "reasoning_back": "field",
        "escape_think_tags": True, "min_max_tokens": 2048,
        "notes": "V4.1: the template reads enable_thinking / thinking_mode (V3.1-V4: thinking) and an effort "
                 "low/medium/high/max; with tools the reasoning of every turn stays in the prompt."}),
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
        "native": True, "dialect": "qwen_xml", "text_format": _QWEN_XML, "args_stream": False,
        "off": {"reasoning_effort": "off"},
        "think_effort": {"key": "reasoning_effort", "values": ["low", "high", "xhigh"], "default": "high"},
        "reasoning_back": "field", "preserve": {"preserve_thinking": True},
        "max_output": 131072, "think_en": True,
        "sampling": {"temperature": 1.0, "top_p": 0.95, "top_k": 20, "presence_penalty": 0.0},
        "sampling_off": {"temperature": 0.7, "top_p": 0.8, "top_k": 20, "presence_penalty": 1.5},
        "notes": "Qwen4 (2026-11/12; Qwen4-35B-A3B open, qwen4-max hosted). Thinks by default; reasoning_effort "
                 "off/low/high/xhigh in the chat template (default high; 'medium' and enable_thinking together with "
                 "an effort are reported to be rejected), preserve_thinking on by default. Tool format Qwen3-Coder "
                 "XML (vLLM/SGLang parser 'qwen4'); arguments arrive in one chunk on vLLM/SGLang. Context 1M, "
                 "answer limit 131072. Model Studio switches qwen4-* with top-level enable_thinking instead."}),
    ("qwen-coder", r"qwen[\d.]*-?coder-?next", {
        "native": True, "dialect": "qwen_xml", "text_format": _QWEN_XML,
        "sampling": {"temperature": 1.0, "top_p": 0.95, "top_k": 40}, "notes": "Qwen3-Coder-Next."}),
    ("qwen-coder", r"qwen[\d.]*-?coder", {
        "native": True, "dialect": "qwen_xml", "text_format": _QWEN_XML,
        "sampling": {"temperature": 0.7, "top_p": 0.8}, "notes": "Qwen3-Coder: non-thinking, XML tool format."}),
    ("qwen3.5", r"qwen3\.[89]", {
        "native": True, "think_key": "enable_thinking", "dialect": "qwen_xml",
        "think_effort": {"key": "reasoning_effort", "values": ["low", "medium", "xhigh"], "default": "xhigh"},
        "text_format": _QWEN_XML, "reasoning_back": "field", "preserve": {"preserve_thinking": True},
        "sampling": {"temperature": 1.0, "top_p": 0.95, "top_k": 20},
        "sampling_off": {"temperature": 0.7, "top_p": 0.8, "top_k": 20}, "think_en": True,
        "notes": "Qwen3.8: enable_thinking and an effort low/medium/xhigh (any other word is an error)."}),
    ("qwen3.5", r"qwen3\.[5-7]", {
        "native": True, "think_key": "enable_thinking", "dialect": "qwen_xml",
        "text_format": _QWEN_XML, "reasoning_back": "field", "preserve": {"preserve_thinking": True},
        "sampling": {"temperature": 1.0, "top_p": 0.95, "top_k": 20},
        "sampling_off": {"temperature": 0.7, "top_p": 0.8, "top_k": 20}, "think_en": True,
        "notes": "Qwen3.5 / 3.6: hybrid (enable_thinking), Qwen3-Coder XML calls (qwen3_coder parser). Qwen3.6 "
                 "drops earlier reasoning unless preserve_thinking=true and then loops on tool calls with empty "
                 "arguments (reported by several agent harnesses)."}),
    ("qwen3", r"qwen3|qwen-(plus|max|turbo|flash)", {
        "native": True, "think_key": "enable_thinking", "text_format": "<tool_call>{json} (Hermes)", "dialect": "hermes",
        "sampling": {"temperature": 0.6, "top_p": 0.95}, "sampling_off": {"temperature": 0.7, "top_p": 0.8},
        "think_en": True,
        "notes": "Hybrid: enable_thinking (template servers, DashScope); thinking 0.6/0.95, non-thinking 0.7/0.8."}),
    ("qwen2", r"qwen2", {"native": True, "text_format": "<tool_call>{json} (Hermes)", "dialect": "hermes"}),
    # --- GLM (Z.ai) ---------------------------------------------------------------------------------------------
    ("glm", r"glm-?5\.[3-9]", {
        "native": True, "always_thinks": True, "dialect": "glm",
        "think_effort": {"key": "reasoning_effort", "values": ["low", "high", "max"], "default": "max"},
        "run_effort": "high",  # 2026-12-24 (finding 515): one small file 54 s, at its own default (max) 332 s with 14,000 characters of thought
        "text_format": "<tool_call>NAME<arg_key>k</arg_key><arg_value>v</arg_value></tool_call>",
        "reasoning_back": "field", "preserve": {"clear_thinking": False},
        "sampling": {"temperature": 1.0, "top_p": 0.95},
        "notes": "GLM-5.3: no off switch in the template (Z.ai: forced thinking), an effort low/high/max instead."}),
    ("glm", r"glm-?5\.2", {
        "native": True, "think_key": "enable_thinking", "dialect": "glm",
        "think_effort": {"key": "reasoning_effort", "values": ["high", "max"], "default": "max"},
        "text_format": "<tool_call>NAME<arg_key>k</arg_key><arg_value>v</arg_value></tool_call>",
        "think_en": True, "reasoning_back": "field", "preserve": {"clear_thinking": False},
        "sampling": {"temperature": 1.0, "top_p": 0.95}, "notes": "GLM-5.2: effort high / max."}),
    ("glm", r"glm-?[45]", {
        "native": True, "think_key": "enable_thinking", "dialect": "glm",
        "text_format": "<tool_call>NAME<arg_key>k</arg_key><arg_value>v</arg_value></tool_call>",
        "think_en": True, "reasoning_back": "field", "preserve": {"clear_thinking": False},
        "sampling": {"temperature": 1.0, "top_p": 0.95},
        "notes": "GLM-4.5+ reasons before every tool call (interleaved). Preserved thinking: clear_thinking=false and "
                 "the reasoning sent back unchanged (default on from GLM-5.4 and on the Coding Plan). vLLM: glm47 "
                 "tool parser for GLM-5.x. Z.ai switch thinking={type} (provider rule)."}),
    # --- Kimi (Moonshot) ----------------------------------------------------------------------------------------
    ("kimi-thinking", r"kimi-k2-thinking", {"native": True, "always_thinks": True, "dialect": "kimi",
                                            "reasoning_back": "field",
                                            "text_format": "<|tool_call_begin|>functions.NAME:0 ..."}),
    ("kimi-k3", r"kimi-?k3", {
        "native": True, "dialect": "kimi", "reasoning_back": "field",
        "always_thinks": True,
        "think_effort": {"key": "reasoning_effort", "values": ["low", "high", "max"], "default": "max"},
        "text_format": "<|tool_call_begin|>functions.NAME:0<|tool_call_argument_begin|>{json}",
        "notes": "K3 / K3.1: reasoning_effort low/high/max (no medium), temperature fixed at 1.0; its reasoning goes back on multi-turn and tool calls (Kimi docs)."}),
    ("kimi", r"kimi-?k2[._-]?[5-9]", {
        "native": True, "dialect": "kimi", "reasoning_back": "field", "think_key": "thinking",
        "preserve": {"preserve_thinking": True},
        "text_format": "<|tool_call_begin|>functions.NAME:0<|tool_call_argument_begin|>{json}",
        "sampling": {"temperature": 1.0, "top_p": 0.95}, "sampling_off": {"temperature": 0.6, "top_p": 0.95},
        "notes": "K2.5-K2.7: hybrid (thinking true/false), needs reasoning_content back in tool loops (400 "
                 "otherwise); Moonshot fixes temperature/top_p (provider rule)."}),
    ("kimi", r"kimi|moonshot", {
        "native": True, "dialect": "kimi", "reasoning_back": "field",
        "text_format": "<|tool_call_begin|>functions.NAME:0<|tool_call_argument_begin|>{json}",
        "sampling": {"temperature": 0.6},
        "notes": "K2: temperature 0.6 recommended."}),
    # --- MiniMax ------------------------------------------------------------------------------------------------
    ("minimax-m3", r"minimax-?m3\.[1-9]", {
        "native": True, "always_thinks": True, "dialect": "minimax", "reasoning_back": "field",
        "think_effort": {"key": "reasoning_effort", "values": ["low", "medium", "high", "xhigh", "max"], "default": ""},
        "text_format": "]<]minimax[>[<tool_call><invoke name=..><PARAM>", "sampling": {"temperature": 1.0, "top_p": 0.95},
        "notes": "M3.1: thinks when it sees the need (adaptive, no switch); effort low..max (model card)."}),
    ("minimax-m3", r"minimax-?m3", {
        "native": True, "dialect": "minimax", "reasoning_back": "field", "off": {"thinking_mode": "disabled"},
        "think_en": True, "text_format": "]<]minimax[>[<tool_call><invoke name=..><PARAM>", "sampling": {"temperature": 1.0, "top_p": 0.95},
        "notes": "M3: interleaved thinking in reasoning_content, kept in the history (MiniMax docs)."}),
    ("minimax", r"minimax", {
        "native": True, "always_thinks": True, "dialect": "minimax", "reasoning_back": "content_think",
        "text_format": "<minimax:tool_call><invoke name=..>", "sampling": {"temperature": 1.0, "top_p": 0.95},
        "notes": "M2 keeps <think> in content (interleaved thinking): it must stay in the history."}),
    # --- Xiaomi MiMo --------------------------------------------------------------------------------------------
    ("mimo", r"mimo", {
        "native": True, "dialect": "qwen_xml", "text_format": _QWEN_XML,
        "think_key": "enable_thinking", "reasoning_back": "field", "think_en": True,
        "sampling": {"temperature": 1.0, "top_p": 0.95},
        "notes": "MiMo V2 / V2.6: thinking on by default (thinking.type), reasoning_content must go back with "
                 "tool_calls (400 otherwise, Xiaomi docs); sampling is fixed in thinking mode."}),
    # --- OpenAI open weights / GPT ------------------------------------------------------------------------------
    ("gpt-oss", r"gpt-oss", {
        "native": True, "always_thinks": True, "dialect": "harmony", "reasoning_back": "field",
        # On this computer too: it writes its own call form whatever the prompt asks for, and without the tools' schemas
        # it guessed the argument names (write_file name=... refused). Its level stands at the very start of the prompt:
        # another one in the middle of a chat had the whole prompt read again (38 s instead of 1.4 s, 2026-12-24).
        "native_local": True, "think_fixed": True,
        "text_format": "harmony <|channel|>commentary to=functions.NAME",
        "think_effort": {"key": "reasoning_effort", "values": ["low", "medium", "high"], "default": "medium"},
        "notes": "Reasoning levels low/medium/high, cannot be turned off. The analysis (reasoning) stays in the "
                 "history while the last turn was a tool call (OpenAI harmony guide)."}),
    ("gpt-6", r"(^|/)gpt-6", {
        "native": True, "always_thinks": True,
        "think_effort": {"key": "reasoning_effort", "values": ["low", "medium", "high", "xhigh"], "default": "medium"},
        "notes": "GPT-6 variants always reason and reject 'none' (reported; not confirmed in OpenAI docs)."}),
    ("gpt", r"(^|/)(gpt-[45]|o[134]\b|o[134]-|chatgpt)", {
        "native": True,
        "notes": "GPT-5.x effort values depend on the model (none/minimal/low/medium/high/xhigh/max); router."
                 "effort_spec lists them per generation."}),
    # --- Google ---------------------------------------------------------------------------------------------------
    ("gemma4", r"gemma-?4", {
        "native": True, "think_key": "enable_thinking", "dialect": "gemma4", "reasoning_back": "field",
        "preserve": {"preserve_thinking": True},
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
    ("mistral", r"mistral-?large-?[4-9]", {
        "native": True, "text_format": "[TOOL_CALLS]", "dialect": "mistral", "always_thinks": True,
        "think_effort": {"key": "reasoning_effort", "values": ["low", "medium", "high"], "default": "high"},
        "reasoning_back": "field", "sampling": {"temperature": 1.0, "top_p": 0.95},
        "notes": "Mistral Large 4: reasons with an effort low/medium/high, no off."}),
    ("mistral", r"mistral|mixtral|devstral|codestral|ministral|pixtral", {
        "native": True, "text_format": "[TOOL_CALLS][{json}]", "dialect": "mistral",
        "notes": "Tool ids must be 9 alphanumerics on Mistral's API (provider rule). Mistral 7B v0.1/0.2: no tools. "
                 "Devstral 2: mistral tool parser on a recent vLLM; llama.cpp/Ollama calls reported inaccurate."}),
    # --- NVIDIA ---------------------------------------------------------------------------------------------------
    ("nemotron-bolt", r"nemotron[\w.-]*bolt", {
        "native": True, "think_key": "enable_thinking", "dialect": "gemma4", "think_en": True, "reasoning_back": "field",
        "sampling": {"temperature": 1.0, "top_p": 0.95, "top_k": 64},
        "notes": "Nemotron 3.5 Bolt: Gemma 4 tool and reasoning parsers (model card)."}),
    ("nemotron", r"nemotron-(3\.5-(super|ultra)|3-ultra)", {
        "native": True, "think_key": "enable_thinking", "think_en": True, "dialect": "qwen_xml",
        "text_format": _QWEN_XML, "args_stream": False, "think_budget_key": "thinking_token_budget",
        "think_effort": {"values": ["medium", "high"], "default": "high",
                         "set": {"medium": {"medium_effort": True}, "high": {}}},
        "run_effort": "medium",  # 2026-12-24 (finding 515): the same file, same quality: 12-14 s instead of 26-30 s (high)
        "sampling": {"temperature": 1.0, "top_p": 0.95},
        "notes": "As below; three levels (model card): off, medium (medium_effort: far fewer reasoning tokens), high."}),
    ("nemotron", r"nemotron", {
        "native": True, "think_key": "enable_thinking", "think_en": True, "dialect": "qwen_xml",
        "text_format": _QWEN_XML, "args_stream": False, "think_budget_key": "thinking_token_budget",
        "sampling": {"temperature": 1.0, "top_p": 0.95},
        "notes": "Nemotron 3 / 3.5 (Super, Ultra, Nano): Qwen3-Coder XML tool format (qwen3_coder parser, reasoning "
                 "parser nemotron_v3), enable_thinking switch, reasoning budget. On NVIDIA's API a native call's "
                 "arguments arrive in one piece at the end (measured 2026-12-10)."}),
    ("inkling", r"inkling", {
        "native": True, "dialect": "inkling", "reasoning_back": "field",
        "off": {"reasoning_effort": "none"},
        "think_effort": {"key": "reasoning_effort", "values": ["minimal", "low", "medium", "high", "max"], "default": "high"},
        "text_format": '<|content_invoke_tool_json|>{"name", "args"}<|end_message|>',
        "notes": "Thinking Machines Inkling: its own message tokens bleed into a text protocol and the arguments come "
                 "incomplete; native calls work on NVIDIA's API (measured 2026-12-20)."}),
    # --- read from the publishers' own templates 2026-12-22 -------------------------------------------------------
    ("laguna", r"laguna", {
        "native": True, "think_key": "enable_thinking", "dialect": "glm", "reasoning_back": "field",
        "on": {"enable_thinking": True}, "text_format": "<tool_call>NAME<arg_key>k</arg_key><arg_value>v</arg_value></tool_call>",
        "sampling": {"temperature": 1.0, "top_p": 1.0, "top_k": 20},
        "notes": "Poolside Laguna: GLM's call form; XS 2.1 reasons only when enable_thinking is sent."}),
    ("step", r"(^|[/-])step-?[3-9]", {
        "native": True, "always_thinks": True, "dialect": "qwen_xml", "text_format": _QWEN_XML,
        "reasoning_back": "field",
        "think_effort": {"key": "reasoning_effort", "values": ["low", "medium", "high"], "default": "high"},
        "notes": "StepFun Step 3.5 - 5: Qwen3-Coder XML calls, effort written into the system message."}),
    ("lfm", r"\blfm-?3", {
        "native": True, "think_key": "enable_thinking", "dialect": "qwen_xml",
        "text_format": _QWEN_XML, "reasoning_back": "field", "sampling": {"temperature": 0.1, "top_k": 50},
        "notes": "Liquid LFM3: Qwen3-Coder XML calls; not made for long coding chains (model card)."}),
    ("lfm", r"\blfm-?2", {
        "native": True, "dialect": "own", "text_format": "<|tool_call_start|>[name(arg='value')]<|tool_call_end|>",
        "sampling": {"temperature": 0.1, "top_k": 50}}),
    ("muse", r"\bmuse-", {
        "native": True, "always_thinks": True, "dialect": "own", "reasoning_back": "field",
        "text_format": '<atem:function_calls><atem:invoke name="NAME"><atem:parameter name="k">',
        "think_effort": {"key": "reasoning_effort", "values": ["low", "medium", "high", "xhigh"], "default": "xhigh"},
        "sampling": {"temperature": 1.0, "top_p": 0.95}, "notes": "Meta Muse Glimmer / Spark: reasons at xhigh by default."}),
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
    ("granite", r"granite-?4\.[2-9]", {
        "native": True, "think_key": "enable_thinking", "dialect": "qwen_xml", "text_format": _QWEN_XML,
        "reasoning_back": "field", "think_effort": {"values": ["low", "high"], "default": "high",
                                                    "set": {"low": {"low_effort": True}, "high": {}}},
        "sampling": {"temperature": 1.0, "top_p": 0.95}}),
    ("granite", r"granite", {"native": True}),
    ("seed-oss", r"seed-oss", {"native": True, "think_key": "enable_thinking"}),
    ("hunyuan", r"(^|/)hy4", {
        "native": True, "dialect": "own", "reasoning_back": "field",
        "text_format": "<tool_call:opensource>NAME<arg_key:opensource>k</arg_key:opensource>",
        "off": {"reasoning_effort": "no_think"}, "sampling": {"temperature": 0.9},
        "notes": "Tencent Hy4: reasoning_effort no_think / high."}),
    ("hunyuan", r"hunyuan", {"native": True, "think_key": "enable_thinking", "dialect": "hermes",
                             "notes": "Hunyuan-A13B and later: hybrid reasoning switched with enable_thinking."}),
    ("ernie", r"ernie", {"native": True, "notes": "ERNIE 4.5+: OpenAI-style function calling on its own API."}),
    ("internlm", r"internlm|intern-?s1", {"native": True, "dialect": "hermes"}),
]

_COMPILED = [(name, re.compile(pat, re.I), prof) for name, pat, prof in FAMILIES]


CLOSED = {"claude", "gpt", "gpt-6", "gemini", "grok"}  # no public template: the table and the provider's docs only
_MERGED: dict[str, tuple[str, dict]] = {}


def facts_changed() -> None:
    _MERGED.clear()


def family(model: str) -> tuple[str, dict]:
    """(family name, profile) of a model id ('' and {} when nothing is known). The provider prefix and a vendor path
    ('ollama:qwen3:8b', 'deepseek-ai/DeepSeek-V3.2', 'openrouter:moonshotai/kimi-k2') are ignored: the vendor of a
    model is not its family ('mistralai/NemoChonk' is no Mistral). A local model whose name says nothing is known by
    what its own file says it was made from (learn_model). What the model's own template states is laid over it."""
    key = model or ""
    if (got := _MERGED.get(key)) is None:
        from . import template_facts
        m = template_facts.bare(key)
        hit = _match(m)
        if not hit and (base := _learned().get("#family " + m)):
            hit = _match(base)
        if not hit and (form := _learned().get("#form " + m)):  # neither its name nor its origin says anything: its template does
            hit = _match("gpt-oss") if form == "harmony" else ("", {"dialect": form})
        name, prof = hit or ("", {})
        facts = template_facts.of(key) if name not in CLOSED else {}
        got = _MERGED[key] = (name, _with_facts(prof, facts))
    return got


def _with_facts(prof: dict, facts: dict) -> dict:
    """The table's profile with what the model's own template says (see template_facts.read)."""
    if not facts:
        return prof
    p = dict(prof)
    if "off" in facts:
        # a server may run a version of the template with the older key: the table's own switches stay beside it
        p["off"] = {**(prof.get("off") or ({prof["think_key"]: False} if prof.get("think_key") else {})), **facts["off"]}
        p["always_thinks"] = False
        if (k := next(iter(facts["off"]))) != "reasoning_effort" and not p.get("think_key"):
            p["think_key"] = k
    elif facts.get("effort"):  # levels but no switch: it always reasons
        p.pop("off", None)
        p.pop("think_key", None)
        p["always_thinks"] = True
    if e := facts.get("effort"):
        old = prof.get("think_effort") or {}
        p["think_effort"] = {"key": "reasoning_effort", **({"set": e["set"]} if e.get("set") else {}),
                             "values": old["values"] if e.get("free") and old.get("values") else list(e["values"]),
                             "default": e.get("default") or old.get("default") or ""}
    if facts.get("thinks_by_default") is False:
        p["on"] = facts.get("on")
    if facts.get("reasoning_back"):
        p.setdefault("reasoning_back", "field")
    if facts.get("preserve") or facts.get("drop"):
        # kept while the task runs, whichever way the template spells it
        p["preserve"] = facts.get("preserve") or {k: not v for k, v in facts["drop"].items()}
    if facts.get("dialect"):
        p["dialect"] = facts["dialect"]
    elif facts.get("call_text") and not prof.get("dialect"):
        p["dialect"], p["text_format"] = "own", facts["call_text"][:160]
    if facts.get("sampling"):
        p["sampling"] = {**(prof.get("sampling") or {}), **facts["sampling"]}
    if facts.get("no_system"):
        p["no_system"] = True
    return p


def _match(name: str) -> tuple[str, dict] | None:
    return next(((fam, prof) for fam, rx, prof in _COMPILED if rx.search(name)), None)


_RANK = {lv: i for i, lv in enumerate(("minimal", "low", "medium", "high", "xhigh", "max", "ultra"))}


def effort_levels(model: str) -> list[str]:
    """The levels a template server takes for this model, "off" first when its reasoning can be switched off."""
    prof = family(model)[1]
    vals = list((prof.get("think_effort") or {}).get("values") or [])
    if not vals:
        return []
    return (["off"] if off_switch(prof) else []) + vals


def nearest(level: str, levels: list[str]) -> str:
    """The level of this model that comes closest to the one asked for ("" = it has none). A level chosen for one model reaches
    another one too (a switch of the model, a stand-in in a team): it was dropped without a word before (finding 516)."""
    if level in levels:
        return level
    vals = [v for v in levels if v in _RANK]
    if level == "off":
        return min(vals, key=_RANK.get) if vals else ""
    if level not in _RANK:
        return ""
    return min(vals, key=lambda v: (abs(_RANK[v] - _RANK[level]), -_RANK[v])) if vals else "on" if "on" in levels else ""


OPENROUTER: dict[str, list[str]] = {}  # model -> the levels its listing names (filled by list_models)


def host_levels(url: str, model: str) -> list[str] | None:
    """The thinking levels of a provider that documents its own field for them ("off" = it can be switched off, "on" = only a
    switch); None = this address has none. From the providers' own API pages, 2026-12-24 (findings 516, 519, 520)."""
    u, m = (url or "").lower(), (model or "").lower().split("/")[-1]
    if "api.openai.com" in u:
        if re.match(r"gpt-6", m):
            always = re.search(r"astra|terra-pro|6\.\d+-sol", m) or not re.search(r"luna|terra|sol", m)
            return ([] if always else ["off"]) + ["low", "medium", "high", "xhigh", "max"]
        if g := re.match(r"gpt-5\.(\d+)", m):
            n = int(g.group(1))
            off = [] if re.search(r"pro|codex|chat", m) else ["off"]
            return off + ["low", "medium", "high"] + (["xhigh"] if n >= 2 else []) + (["max"] if n >= 6 else [])
        if re.match(r"o[134]|gpt-5", m) and "chat" not in m:
            return (["minimal"] if "gpt-5" in m else []) + ["low", "medium", "high"]
        return None
    if "generativelanguage.googleapis.com" in u:
        if re.search(r"gemini-2\.5", m):
            return ([] if "pro" in m else ["off"]) + ["low", "medium", "high"]
        if re.search(r"gemini-([3-9]|\d\d)", m):  # Gemini 3 and later cannot be switched off
            return (["minimal"] if re.search(r"gemini-3(\.[1-6])?-flash", m) else []) + ["low", "medium", "high"]
        return None
    if "api.z.ai" in u or "bigmodel.cn" in u:
        g = re.search(r"glm-(\d+)(?:\.(\d+))?", m)
        if g and (int(g.group(1)), int(g.group(2) or 0)) >= (5, 3):
            return ["low", "high", "max"]
        return ["off", "on"] if g and (int(g.group(1)), int(g.group(2) or 0)) >= (4, 5) else None
    if "moonshot" in u or "kimi.com" in u or "kimi.ai" in u:
        if re.search(r"k[3-9]", m):
            return ["low", "high", "max"]
        return ["off", "on"] if re.search(r"k2[.-]?[56]", m) else None
    if "api.deepseek.com" in u:
        return ["off", "low", "high", "max"]
    if "api.mistral.ai" in u:
        if re.search(r"mistral-large-[4-9]", m):
            return ["low", "medium", "high"]
        return ["off", "high"] if re.search(r"mistral-(small-(2603|latest|[4-9])|medium-(3-5|latest|[4-9]))", m) else None
    if "api.x.ai" in u:
        g = re.search(r"grok-(\d+)(?:\.(\d+))?", m)
        v = (int(g.group(1)), int(g.group(2) or 0)) if g else (0, 0)
        if "grok-4.20" in m or v < (4, 3):
            return None
        return ["off", "low", "medium"] if v == (4, 3) else ["low", "medium", "high"] + (["xhigh"] if v >= (4, 6) else [])
    if "api.groq.com" in u:
        if "gpt-oss" in m:
            return ["low", "medium", "high"]
        if "qwen3.8" in m:
            return ["off", "low", "medium", "high"]
        return ["off", "on"] if "qwen3" in m else None
    if "api.cerebras.ai" in u:
        return ["low", "medium", "high"] if "gpt-oss" in m else ["off", "on"] if re.search(r"glm|qwen", m) else None
    return None


def host_effort(url: str, model: str, want: str) -> dict | None:
    """The request fields for a level ("off", "on" or a level) at such a provider; None = this address has no field of its own."""
    levels = host_levels(url, model)
    if levels is None:
        return None
    u, word = url.lower(), nearest(want, levels) if want != "on" else "on"
    if "api.deepseek.com" in u:
        return {"thinking": {"type": "disabled"}} if word == "off" else {
            "thinking": {"type": "enabled"}, **({"reasoning_effort": word} if word != "on" else {})}
    if word == "off":
        return {"reasoning_effort": "none"}
    if word != "on":
        return {"reasoning_effort": word}
    if "off" not in levels:
        return {}  # it always thinks
    return {"reasoning_effort": nearest("medium", levels) if len(levels) > 2 else "default" if "groq" in u else "medium"} if (
        "groq" in u or "cerebras" in u or len(levels) > 2 or "mistral" in u) else {}


def off_switch(prof: dict) -> dict:
    """The template switches that turn reasoning off ({} = this model has none)."""
    if prof.get("always_thinks"):
        return {}
    return dict(prof.get("off") or ({prof["think_key"]: False} if prof.get("think_key") else {}))


def effort_switch(prof: dict, level: str) -> dict:
    """The template switches of an effort level. A level this model does not have becomes its nearest one: a word the
    template does not know is an error in some templates (Qwen4 "medium") and means "max" in others (GLM-5.3)."""
    ctl = prof.get("think_effort") or {}
    vals = [v for v in ctl.get("values") or [] if v in _RANK]
    if not vals:
        return {}
    want = _RANK.get(level, 0)
    near = min(vals, key=lambda v: (abs(_RANK[v] - want), -_RANK[v]))
    if ctl.get("set"):
        return dict(ctl["set"].get(near) or {})
    return {ctl.get("key") or "reasoning_effort": near}


def no_reasoning(prof: dict) -> dict:
    """What "without reasoning" sends: the off switch, or the lowest level of a model that cannot stop reasoning (a
    title or a summary ran at GLM-5.3's highest level before)."""
    return off_switch(prof) or effort_switch(prof, "minimal")


def resolve(model: str, routed: str | None = None) -> dict:
    """The full profile of the model really answering: `routed` (the model an `auto` router chose, from its response
    header) wins over the requested id. Always the same keys, so every caller reads it the same way."""
    name, prof = family(routed or model)
    if not prof and routed:
        name, prof = family(model)
    return {"family": name, "native": prof.get("native"),
            "dialect": prof.get("dialect") or "", "args_stream": prof.get("args_stream"),
            "think_key": prof.get("think_key"), "think_effort": prof.get("think_effort"),
            "off": off_switch(prof), "on": dict(prof.get("on") or {}), "run_effort": prof.get("run_effort"), "part_think": prof.get("part_think", True),
            "no_reasoning": no_reasoning(prof),
            "think_line": prof.get("think_line"), "tools_think_off": bool(prof.get("tools_think_off")),
            "always_thinks": bool(prof.get("always_thinks")), "reasoning_back": prof.get("reasoning_back"),
            "preserve": dict(prof.get("preserve") or {}),
            "max_output": prof.get("max_output"), "sampling": dict(prof.get("sampling") or {}),
            "sampling_off": dict(prof.get("sampling_off") or {}), "no_system": bool(prof.get("no_system")),
            "think_en": bool(prof.get("think_en") or prof.get("always_thinks")),
            "escape_think_tags": bool(prof.get("escape_think_tags")), "min_max_tokens": prof.get("min_max_tokens"),
            "think_budget_key": prof.get("think_budget_key"), "text_format": prof.get("text_format") or ""}


# The call form a local model was trained on, read from its own chat template (Ollama /api/show). A local model's name
# says nothing sure: "cyber-coder-uncensored" matched no family above, and its template writes Qwen3-Coder XML.
_LEARNED: dict[str, str] | None = None


def _template_file():
    from ..config import DATA_DIR
    from pathlib import Path
    return Path(DATA_DIR) / "local_dialects.json"


def _learned() -> dict[str, str]:
    global _LEARNED
    if _LEARNED is None:
        import json
        try:
            _LEARNED = dict(json.loads(_template_file().read_text("utf-8")))
        except (OSError, ValueError, TypeError):
            _LEARNED = {}
    return _LEARNED


def _base_name(details: dict, info: dict) -> str:
    """What a model file says it was made from, as a name the table above can read: the base model, else its own base
    name, else the architecture ('qwen35moe' -> 'qwen3.5')."""
    arch = str(info.get("general.architecture") or details.get("family") or "").lower()
    arch = re.sub(r"^qwen3(\d)", r"qwen3.\1", arch)
    names = [str(info.get(f"general.base_model.{i}.name") or "") for i in range(int(info.get("general.base_model.count") or 0))]
    for n in (*names, str(info.get("general.basename") or ""), arch):
        n = re.sub(r"\s+", "-", n.strip().lower())
        if n and _match(n):
            return n
    return ""


def learn_model(model_id: str, template: str, details: dict | None = None, info: dict | None = None) -> None:
    """Remember what a local model's own file says: the call form in its template ("" = a form this table does not
    know) and the model it was made from."""
    from . import template_facts
    template_facts.learn_local(model_id, template, info or {})
    known, new = _learned(), {}
    if template:
        new[model_id] = new["#form " + template_facts.bare(model_id)] = template_facts.form_of(template)
    if base := _base_name(details or {}, info or {}):
        new["#family " + model_id.split(":", 1)[-1].lower().rsplit("/", 1)[-1]] = base
    if all(known.get(k) == v for k, v in new.items()):
        return
    known.update(new)
    facts_changed()
    import json
    try:
        _template_file().write_text(json.dumps(known, indent=1), "utf-8")
    except OSError:
        pass


def own_form(model_id: str) -> str:
    """The call form of a local model: from its template, else (template not seen yet) from its family's record."""
    return _learned().get(model_id) or resolve_id(model_id)["dialect"]


def learn_own_calls(model_id: str) -> None:
    """A model on this computer was told our call form and answered with its own function calls: it gets its tools that way
    from now on, whatever its name or its file say."""
    from . import template_facts
    known, key = _learned(), "#calls " + template_facts.bare(model_id)
    if known.get(key) == "own":
        return
    known[key] = "own"
    import json
    try:
        _template_file().write_text(json.dumps(known, indent=1), "utf-8")
    except OSError:
        pass


def resolve_id(model_id: str) -> dict:
    """X6 (FINDINGS2 §A): the one way prompting, team and providers find a family - the model that last answered
    this id (a router's header, or the response's `model` field), else the requested id itself."""
    from .providers import ROUTED
    return resolve(model_id, routed=ROUTED.get(model_id))


def native_ok(model: str) -> bool | None:
    """True / False when the family says whether its function calling works, None when it has no opinion."""
    return family(model)[1].get("native")


# Call forms made of a model's own control marks: they are no text to it, it writes them whatever the prompt asks for, and
# a server without the tools' schemas swallows or garbles them. Such a family gets its function calling everywhere.
CONTROL_FORMS = {"harmony", "glm", "kimi", "minimax", "dsml", "gemma4", "mistral", "inkling"}


def think_key(model: str) -> str | None:
    """The chat-template key that switches this family's reasoning off (template servers), or None."""
    return family(model)[1].get("think_key")


def reasoning_back(model: str) -> str | None:
    """What of the reasoning must go back with a tool-calling assistant turn (see the module notes)."""
    return family(model)[1].get("reasoning_back")


def dialect(model: str) -> str:
    return family(model)[1].get("dialect") or ""



def frontier(model: str) -> bool:
    """Claude, GPT, Gemini, Grok: they judge for themselves when a request needs tools. A keyword guess that took the
    work tools away ("this looks like a question") made them answer "I cannot change files; approve and I will"."""
    return family(model)[0] in CLOSED


def native_local(model: str) -> bool:
    from . import template_facts
    return bool(family(model)[1].get("native_local")) or _learned().get("#calls " + template_facts.bare(model or "")) == "own"


def think_fixed(model: str) -> bool:
    return bool(family(model)[1].get("think_fixed"))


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
