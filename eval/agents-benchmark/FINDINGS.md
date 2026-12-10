# Findings — benchmark run 2 (2026-12-10) + model-family research

**English** · [Türkçe](FINDINGS.tr.md)

Each item: `[ ] N. Problem: solution method`. Fixed items are ticked (`[x]`), struck and carry a
**Done** line (2026-12-10, tests in `tests/test_findings_20261210.py`); every item is now fixed (open items of
the first pass finished in the second). Live reruns after the fixes: run 3 (section E, its findings 31-35 fixed) and run 4
after them: AI IQ 300 97.1 vs Cline 87.9 (550B) and 99.8 vs 91.4 (120B), 11 of 12 tasks won with each model
([runs/INDEX.md](runs/INDEX.md)).

Run 2 summary (AI IQ 300 vs Cline, 12 tasks, first attempts):

| | AI IQ 300 | Cline |
|---|---|---|
| Nemotron 3 Ultra 550B — score / fully done / tokens / time | 96.2 / 12 of 12 / 1.71M / 16.6 min | 87.6 / 11 of 12 / 7.34M / 40.0 min |
| Nemotron 3.5 Super 120B — score / fully done / tokens / time | 88.8 / 9 of 12 / 6.26M / 28.3 min | 93.4 / 12 of 12 / 4.44M / 23.1 min |

All AI IQ 300 losses on 120B trace back to the same few app faults (A1–A4); the 5M-token REST API task alone is
80% of AI IQ 300's 120B token total.

---

## A. The 5M-token REST API task (120B `l3_rest_api`) — every cause

The run: status `budget`, 769 s, 96 requests, 99 steps, 5,023,401 prompt tokens (3,928,416 of them served from
NVIDIA's prompt cache) and 57,827 output tokens. The context grew from 10K to 96K tokens, about 1K per step, so 99
steps cost 5M. Cline did the same task in a normal number of steps. The step count is the disease and the context
size multiplies it. Evidence: the final workspace zip (`results/_workspaces/.../l3_rest_api__r1.zip`), a diagnostic
rerun with request capture (`bench_proxy.py` `AGB_CAPTURE`): 4 more runs, all finished `ok` — 9 requests / 87K
tokens, 7 / 63K, 22 / 373K (16 of 41 steps failed: item 4), 12 / 126K. The 5M blow-up did not repeat, but the same
mechanisms (items 2, 4, 6, 7) appeared in the reruns at smaller scale.

- [x] ~~1. **Native-format leak into file content (root cause of this run).**~~ Nemotron 3.5 Super's own tool format is
  Qwen3-Coder XML (`<function=…><parameter=…>…</parameter></function>`; NIM and vLLM serve it with the `qwen3_coder`
  tool parser). AI IQ 300 makes NVIDIA use the text protocol (`<tool name=… path=…>body</tool>`), and the model mixed
  the two: it ended a `write_file` body with `</parameter>\n<parameter>\ncwd\nC:\…\appdata\chat\…\n</parameter>`. The
  parser lifts `<parameter=name>` and `<parameter name="x">` blocks but not this bare `<parameter>` + name-on-the-first-line
  form, so the tags and the app's chat folder path were written into `tests/test_server.py`. Every later step
  (SyntaxError → edit → run → fix script `fix_test.py` that also carried the same tail) was spent on that garbage; the
  delivered test file still ends with it. The `run` failures across `python` / `bash` / `cmd` follow the same pattern.
  **Solution:** (a) for families whose native protocol works on the provider, use native tool calls (item 9) — the
  leak cannot happen when arguments are JSON fields; (b) in the text parser, strip and lift every parameter form at
  the end of a body: `</parameter>` alone, `<parameter>\nNAME\nVALUE\n</parameter>`, `<parameter=NAME>…`, and
  `<parameter name="NAME">…`; a lifted name that is not an argument of the tool (`cwd` here) is dropped, never written;
  (c) a write whose content ends in tool markup (`</parameter>`, `</function>`, `</tool_call>`, `<|…|>`) is refused
  with the cleaned text offered, the same as the existing placeholder guard; (d) a regression test with this exact
  tail for `write_file`, `edit_file` and `run`.
  **Done (2026-12-10):** `stream_parser.strip_param_tail` lifts/strips every parameter form at the end of a body (`</parameter>` alone, bare `<parameter>`+name line, `<parameter=NAME>`, `name="…"`), used by `_lift_args` and by `write_file` itself (the result says the markup was not written); native calls for the XML-dialect families (item 9). Tests F1.

- [x] ~~2. **The "missing `=======`" guess turns a half block into a deletion and corrupts the file.**~~
  `file_tools.missing_divider_pair` (Y10) takes the longest leading run of lines found in the file as the old text and
  the rest as the new text. When the model sent only the SEARCH half, every line is in the file, so the guess replaces
  N−1 lines with the last line (`+1 -5 lines` in the capture: the `def`/`conn = …` lines were deleted, `).commit()`
  doubled). The same guess deleted `def find_user(con, name):` in 120B `l4_security_fix` (item 5) and broke
  `tests/test_api.py` in rerun 1 (`def _client():` removed). **Solution:** (a) when all lines of the block are found
  contiguously in the file, it is a SEARCH-only half — never apply it; refuse with "your block has only the old text;
  send old= and new=" ; (b) apply the guess only when the new part is not in the file and the result keeps every
  definition the old text had (`_defs(old) ⊆ _defs(new)` unless the request is a removal); (c) item 3 as the
  last safety net.
  **Done (2026-12-10):** `missing_divider_pair` refuses a SEARCH-only half (all lines found in the file) and a guess that drops a definition; the refusal explains the half block. Tests F2.

- [x] ~~3. **An edit that breaks the syntax is saved anyway.**~~ The result says "SYNTAX ERROR … fix it now", but the
  broken file is on disk, and the next run/test fails for a reason the model did not intend. **Solution:** for files
  with a checker (Python `compile`, JSON, JS via the existing jscheck), if the file parsed before and does not after,
  do not save; return "Not saved: this edit breaks line N (<error>)" plus the lines around it. The whole call is
  atomic (all blocks of one call are checked together), so a correct multi-block edit is never refused.
  **Done (2026-12-10):** `breaks_syntax`: a Python/JSON file that parsed before and would not after is not saved; the result gives the line, the error and ±3 lines. A file already broken can still be fixed in steps. Tests F3.

- [x] ~~4. **One SEARCH/REPLACE block split over two `edit_file` calls.**~~ Captured raw stream (rerun 2): the model wrote
  `<tool name="edit_file" path=X>\n<<<<<<< SEARCH\nold\n</tool>\n<tool name="edit_file" path=X>\n=======\nnew\n</tool>`.
  It happened in every edit of that run (steps 8/9, 12/13, 17/18, 19/20, 28/29, 32/33, 36/37): the first half
  corrupted the file (item 2), the second half failed with "no SEARCH line", and the run doubled its steps.
  **Solution:** in the tool-call batch, join consecutive `edit_file` calls on the same path where call A has a SEARCH
  marker without a divider and call B starts with a divider without a SEARCH marker, into one block (A body + B body).
  Native tool calls (item 9) remove the markers entirely (`old` / `new` are separate JSON fields).
  **Done (2026-12-10):** `join_split_edits` joins consecutive `edit_file` calls on the same path (SEARCH without divider + divider without SEARCH) before the batch runs. Tests F4.

- [x] ~~5. **The file content of every failed edit stays in the history forever.**~~ `_current_file_note` appends the
  whole current file to each failed edit (4.3K characters for a 3K file in rerun 1), and every `read_file` of the
  same file adds another full copy. With 20+ failures/reads of two files, most of the 96K context was old copies of
  `server.py` and `test_server.py`. **Solution:** when a newer read/write/edit result of the same path exists, older
  file bodies in tool results are replaced by a one-line stub ("[superseded by the read at step N]") before each
  request; the current file note is attached only when the file changed since the last copy the model saw, and only
  the ±30 lines around the failed SEARCH text, not the whole file, for files above ~120 lines.
  **Done (2026-12-10):** `history.shrink_old_steps` drops the old "Current content of X" snapshot of failed edits (text and native paths, once, marked) and shortens reads that are no longer kept. Test F5.

- [x] ~~6. **Identical re-requests after a broken stream.**~~ Four request pairs in the 5M run have the same prompt size
  (requests 0/1, 29/30, 44/45, 52/53). The capture shows why: a stream that carried only `reasoning_content` (10.5K
  characters, the model drafting the whole server and test file inside its reasoning) ended after 23 s with no
  `finish_reason` and no `[DONE]`. The app treated it as a provider break, re-sent the same request plus a 9.5K-character
  "[App note: your reasoning before the break]" message, and the model then wrote everything again. **Solution:**
  (a) log the exact end cause in the trace (provider EOF without `[DONE]`, app guard name, stall timer) so a break is
  never ambiguous; (b) on NVIDIA, send the thinking switch / budget the family profile gives on tool turns (item 9,
  item 17), so a turn cannot spend its whole stream drafting files in the reasoning channel; (c) carry the reasoning
  only once per task and cap it (e.g. 3K characters, the last plan part), never re-send the full draft.
  **Done (2026-12-10):** (a) a stream that stops inside the reasoning with no finish_reason / [DONE] / usage is now a `network` error naming the cause; (b) family thinking control on every host (items 14-17b); (c) the carried reasoning is shortened to its start once acted on. Tests F6.

- [x] ~~7. **Unquoted attributes are a "Malformed tool call".**~~ `<tool name=todo>` and `<tool name=run shell=python>`
  (rerun 1) failed twice and cost a turn. **Solution:** the tag parser accepts unquoted attribute values
  (`name=todo`, `path=api/x.py`, ending at whitespace or `>`); a test for each tool head form.
  **Done (2026-12-10):** `ATTR` accepts unquoted values (`name=todo`, `path=api/x.py`). Test F7.

- [x] ~~8. **No ceiling on a failure cascade.**~~ 99 steps, 44 failed. The stuck guard fired ("4 tool calls in a row
  failed") but only added a note to the result; the run went on until the token budget ended it.
  **Solution:** once the same file has failed N edits (e.g. 4) the app (not the model) stops accepting edits to it and
  asks for one `write_file` of the whole file (only allowed then); and a hard per-task step ceiling scaled from the
  task size, after which the run ends with an honest partial report instead of a budget stop.
  **Done (2026-12-10):** `tooling.edit_fail_note`: from the 4th failed edit of one file (and every 2nd after it) the result tells the model to read it once and send ONE whole `write_file`. Deliberately a direction, not a block and not a hard step ceiling (the no-debug-circuit-breaker rule of 2026-11-18). Test F8.

## B. Other run-2 findings

- [x] ~~9. **Native tools are never used on NVIDIA (and every provider outside `_STREAMS_ARGS`).**~~ `router.native_tools`
  requires `streams_tool_args(provider)`, which is learned only from a native `tool_call_progress`, which only happens
  when native tools are already on — so NVIDIA, OpenRouter, Groq, Together, Fireworks, Cerebras… can never turn it
  on, and the captured requests to NVIDIA carried no `tools`. Measured now on NVIDIA: native calls work on both
  Nemotron models (`finish_reason: tool_calls`, 3.3K and 2.5K characters of arguments) but the arguments arrive in
  **one delta at the end** (no argument streaming). **Solution:** split the two questions: "native tool calls work"
  (from the family profile + a one-time probe per provider:model, cached) and "arguments stream" (learned as now,
  only for the live progress view and the stall timer). Native is on when the first is true; when arguments do not
  stream, the stall timer of a tool turn uses the family's measured speed instead of silence.
  **Done (2026-12-10):** `families.prefers_native` (Nemotron 3/3.5, Qwen3.5+, Qwen4, Qwen3-Coder): `router.native_tools` turns native calls on also where arguments arrive whole; a learned "sends calls at the end" no longer switches them off, only a real failure (`disable_native_tools(failed=True)`). The existing silent-call handling (no cut while a whole call is written; provider request cap) applies. Test F9.

- [x] ~~10. **False "all tests pass" in 120B `l4_security_fix`.**~~ The delivered `webapp/users.py` does not parse (item 2
  removed the `def find_user` line), yet the answer says "all four tests pass (exit code 0)". The final `run` was
  `ok`, but the trace stores only `{"shell": "python"}` of the command, so what ran cannot be seen. **Solution:**
  (a) the benchmark keeps the command and the first/last lines of every `run` output in the step record; (b) the
  app's done-check reruns `compile` on every Python file changed in the task before accepting "tests pass" and
  reports a file that does not parse as a blocking problem (a certain, actionable check — allowed under the
  no-over-checking rule).
  **Done (2026-12-10):** (a) traces keep `out_head` / `out_tail` of every run/start output and the benchmark step record keeps command, output head/tail and error; (b) a final answer over a changed Python file that does not compile is sent back once with file and line (`file_tools.broken_files`). Tests F10, F13.

- [x] ~~11. **"Unused imports" soft line is ignored by the model.**~~ F401 stayed in 550B `l1_json_csv`, `l2_log_parser`,
  `l6_long_project` and 120B `l6_long_project`; the soft note was shown (see rerun 2 output) and never acted on.
  **Solution:** remove it from the model's text entirely and fix it without a model turn: at task end run
  `ruff check --select F401 --fix` (a safe fix) on the `.py` files the task created or changed, skipping
  `__init__.py` and files the user did not let the agent change; report "removed N unused imports" in the summary.
  **Done (2026-12-10):** The soft line is gone from the model's text; at task end `registry.drop_unused_imports` runs ruff's safe F401 fix on the task's changed `.py` files (never `__init__.py`) and a step note says how many were removed (TR/EN key `ai_note_unused_imports`).

- [x] ~~12. **120B `l3_migrate_storage` — model error, no app fault.**~~ `Storage.__init__(self, path="books.json")` was
  kept while the storage became SQLite, so `Storage()` opens SQLite on `books.json`; the hidden test
  `test_default_storage_is_sqlite_file` fails. The given tests pass explicit paths, so they could not catch it.
  **Solution:** none in the app (a generic "check defaults" note would be over-checking). Keep as a model-quality
  data point.
  **Done (2026-12-10):** No app change needed (model error); kept as a data point.

- [x] ~~13. **Benchmark: what a `run` step did is not recorded.**~~ Steps keep `args` without the command body, so the
  false claim in item 10 and the `run` failures in item 1 could only be explained from workspace zips and captures.
  **Solution:** `benchmark_runner.py` stores, per step, the body head (300 chars), the result head/tail (300 chars
  each) and the error text; captures (`AGB_CAPTURE`) stay opt-in for full diagnosis.
  **Done (2026-12-10):** `benchmark_runner.py` keeps command, `out_head`, `out_tail` and error per step (AI IQ 300 from the trace, Cline from its tool output). Test F13.

## C. Model-family compatibility (research 2026-12-10) — what is wrong or missing in `families.py`

`families.py` holds one flat profile per name pattern, and several behaviours are keyed on the **provider host**
instead of the **family** (reasoning pass-back only for `api.deepseek.com`; `chat_template_kwargs` only for EVREN /
NVIDIA; thinking switches per host in `_thinking_switch`). The same family runs on many providers, so this misses
most of them.

- [x] ~~14. **Reasoning pass-back is family-wide, not DeepSeek-API-only.**~~ With tools in thinking mode these families
  require the previous assistant turn's reasoning to be sent back, or they return HTTP 400 / lose context:
  DeepSeek V3.2/V4 (`reasoning_content`, every later request once tools are present), Kimi K2.6 / K3
  (`reasoning_content`; `thinking: {type, keep: "all"}`), MiniMax M2/M3 (`reasoning_content`, or `<think>` kept in
  content for M2), Xiaomi MiMo V2/V2.6 (`reasoning_content` with `tool_calls`), GLM-4.5+ preserved thinking
  (`clear_thinking: false` + unmodified reasoning; default on from GLM-5.4 on Z.ai), Qwen3.6 / Qwen4
  (`preserve_thinking`; without it Qwen3.6 loops on tool calls with empty arguments), gpt-oss (analysis /
  `reasoning` kept while the last turn was a tool call), Anthropic (thinking blocks with `signature` in the same
  assistant turn as `tool_use`), Gemini 3 (`thought_signature`, 400 when missing in the current turn; on the OpenAI
  layer it travels in `extra_content`). **Solution:** a profile field `reasoning_back: none | field | content_think |
  signature | preserve_flag` plus the field name; `providers.stream` applies it for every host serving that family
  (native-tool turns), not by URL.
  **Done (2026-12-10):** Profile field `reasoning_back` (field / content_think / signature); `providers.stream` sends the reasoning back by family on native tool turns for every host (`reasoning_content`, `reasoning` for gpt-oss, `<think>` in content for MiniMax M2); `preserve` flags (Qwen3.6/Qwen4 `preserve_thinking`, GLM `clear_thinking=false`). Test F14.

- [x] ~~15. **Nemotron is one entry but three behaviours.**~~ Nemotron 3 / 3.5 Super and Ultra: native tools with the
  `qwen3_coder` XML format, reasoning parser `nemotron_v3`, switch `chat_template_kwargs.enable_thinking`, reasoning
  budget control (NIM / Together "token budget"); 3.5 Super VL is vision. Nemotron 3.5 Bolt (E2B): `gemma4` tool and
  reasoning parsers. Llama-Nemotron (Nano/Super/Ultra v1.x): switch is the system line `detailed thinking on/off`,
  and tools only with thinking off. **Solution:** split into `nemotron-3` (`text_format` = Qwen3-Coder XML so the parser
  expects it, budget key), `nemotron-bolt` (Gemma 4 format) and `llama-nemotron` (system-line switch, tools ⇒ thinking
  off).
  **Done (2026-12-10):** Split into `nemotron` (Qwen3-Coder XML dialect, native_pref, budget key), `nemotron-bolt` (Gemma 4) and `llama-nemotron` (system line `detailed thinking off`, forced off on tool turns).

- [x] ~~16. **Gemma profile is wrong for Gemma 4.**~~ The entry says "Gemma has no function-calling tokens: text protocol
  only". True for Gemma 3; Gemma 4 has native tool tokens (`<|tool>`, `<|tool_call>`, `<|tool_response>`, vLLM/SGLang
  parser `gemma4`), thinking with `enable_thinking` (off by default; `<|think|>` at the start of the first system
  turn), thoughts kept across tool calls inside one turn, and an empty thinking token on 12B/26B-A4B/31B to stop
  "ghost" thought channels. Some runtimes (llama-cpp-python) return the raw tokens in `content`. **Solution:** split
  `gemma3` (as now) and `gemma4` (native on providers that parse it; the text parser also recognises raw
  `<|tool_call>…<tool_call|>` in content; think key `enable_thinking`).
  **Done (2026-12-10):** `gemma4` (native, enable_thinking, `<|tool_call>` dialect read by the parser) and `gemma` (2/3, text protocol).

- [x] ~~17. **Qwen entries miss Qwen3.5/3.6/3.8 and Qwen4.**~~ `qwen3` catches every `qwen3.x` with the Qwen3 (2025)
  profile: Hermes `<tool_call>{json}` format and `enable_thinking`. Qwen3.6 needs `preserve_thinking` for multi-turn
  tools; Qwen3-Coder(-Next) and newer Qwen use the XML `<function=…><parameter=…>` format (`qwen3_coder` parser). Qwen4
  (full profile in 17b) has **no entry at all** (none of the patterns matches `qwen4`): it thinks by default with
  `reasoning_effort` = `off | low | high | xhigh` in the chat template (default `high`, `preserve_thinking` on; the
  official template is reported to reject `medium`, `enable_thinking` together with an effort, and JSON-string
  arguments; vLLM's client path expects `none` for off), while Alibaba Model Studio switches `qwen4-*` with top-level
  `enable_thinking`. **Solution:** entries `qwen4` (effort values, preserve on, provider rule for DashScope),
  `qwen3.5+` (XML format, preserve flag), `qwen3` (2025 hybrid), `qwen3-coder`, `qwen2`; per-entry `think_values`
  replacing the single `think_key`.
  **Done (2026-12-10):** Entries `qwen4`, `qwen3.5` (3.5–3.9: XML, preserve), `qwen-coder`, `qwen3`, `qwen2`, with non-thinking sampling sets used when reasoning is off.

- [x] ~~17b. **Qwen4 (new family, released 2026-11/12) — full profile.**~~ Facts from the model card, the HF launch blog,
  vLLM / SGLang docs and Model Studio:
  - Models: open-weight `Qwen4-35B-A3B` (MoE, ~3B active; BF16 + FP8) is the only official open release so far;
    `qwen4-max` on Alibaba Model Studio (stable 2026-11-16); `qwen4-35b-a3b` also hosted there. "Qwen4-9B-Preview"
    on HF is a community checkpoint, not official.
  - Context 1,048,576 tokens native; recommended final-answer limit 131,072 tokens where reasoning and answer limits
    are separate.
  - Tool format: Qwen3-Coder XML (`<tool_call><function=NAME><parameter=KEY>value</parameter></function></tool_call>`);
    servers: vLLM `--tool-call-parser qwen4 --reasoning-parser qwen4`, SGLang `qwen4` (or `auto`). A call opens only on
    the `<tool_call>` control token, so text that merely looks like a call stays content. **Arguments do not stream**
    on vLLM/SGLang (name + arguments arrive in one chunk at the end; open SGLang issue), llama.cpp streams them.
  - Thinking: on by default, `reasoning_effort` = `off | low | high | xhigh` through the chat template (default
    `high`); `preserve_thinking` on by default (past reasoning kept — must not be stripped on replay). Reported: the
    official template rejects `medium`, `enable_thinking` together with an effort, and tool arguments sent as a JSON
    string (they must be objects in history); vLLM's client path uses `none` for off; one server falsely refuses
    `preserve_thinking` / `reasoning_effort` (template-capability check bug). Model Studio uses top-level
    `enable_thinking` for `qwen4-*` instead.
  - Sampling: thinking 1.0 / top_p 0.95 / top_k 20 / presence 0.0; non-thinking 0.7 / 0.8 / 20 / presence 1.5.
  - Low-bit (1-bit) quants are weaker at tool calls (Unsloth); output limits that cut a call mid-arguments break it.

  **Problem in AI IQ 300:** no pattern matches `qwen4`, so it gets no profile: wrong sampling (none), the thinking-off
  path sends `chat_template_kwargs: {enable_thinking: false, thinking: false}` (the fallback for unknown models — the
  Qwen4 template may reject it), the history may replay tool arguments as JSON strings, reasoning is not preserved,
  and the XML format is not expected by the text parser. **Solution:** a `qwen4` entry: native on, `text_format`
  Qwen3-Coder XML, `think` = `reasoning_effort` values `off/low/high/xhigh` via template kwargs (`none` for vLLM
  client, `enable_thinking` on DashScope), `reasoning_back: preserve_flag` (`preserve_thinking: true` + reasoning kept),
  tool arguments always objects in history, sampling pairs above, `max_output` 131072, args-stream = no (item 9 stall
  rule). Add a live probe (EVREN / OpenRouter / local Ollama, whichever serves it) before the profile is marked
  verified.
  **Done (2026-12-10):** Full `qwen4` profile: native_pref, XML dialect, `reasoning_effort` off/low/high/xhigh through template kwargs (aliases medium→high), preserve_thinking, max_output 131072 (tool arguments stay objects in our history; on the wire they are a JSON string, which vLLM / SGLang parse back before the template), both sampling sets; effort levels offered in the UI on template servers. Live probe not run yet (no Qwen4 on the test providers). Test F17b.

- [x] ~~18. **GLM entry misses preserved/interleaved thinking and effort.**~~ GLM-4.5+ reasons before every tool call
  (interleaved); preserved thinking needs `clear_thinking: false` + the reasoning sent back (default on for GLM-5.4+
  on Z.ai and on the Coding Plan); GLM-5.x on vLLM uses `glm47` tool parser; EVREN's `glm-5.3` takes
  `reasoning_effort` with aliases (`medium→high`, `minimal→low`) and has no vision. **Solution:** add
  `reasoning_back: preserve_flag`, effort values per host, and the vision flag from the provider's model info.
  **Done (2026-12-10):** GLM: `reasoning_back`, preserved thinking (`clear_thinking: false` on Z.ai tool turns, template kwarg elsewhere); EVREN effort values come from its model info (item 27).

- [x] ~~19. **Xiaomi MiMo has no entry.**~~ MiMo-V2-Flash / V2.6-Pro / V2.6-Flash: native tools, thinking on by default via
  `thinking.type`, `reasoning_content` must go back with tool calls (400 otherwise), sampling fixed in thinking mode
  (reported), 1M context. **Solution:** add `mimo` profile.
  **Done (2026-12-10):** `mimo` profile (native, reasoning back as field).

- [x] ~~20. **GPT entries are outdated.**~~ The pattern `gpt-[45]` misses GPT-6 ids. GPT-5.x effort values are model
  dependent (`none | minimal | low | medium | high | xhigh | max`; GPT-5.5: `none…xhigh`, default `medium`); one
  report says Chat Completions rejects function tools for GPT-5.5 when an effort is set (Responses API works);
  GPT-6 variants reportedly always reason and reject `none` (not officially confirmed). Code maps
  `["minimal","low","medium","high"]` from the name only. **Solution:** effort values from the profile per model
  generation; GPT-5.4+ tool turns through the Responses API (already used for Codex-style endpoints) when Chat
  Completions refuses; `gpt-6` pattern added with `always_thinks`.
  **Done (2026-12-10):** `gpt-6` entry (always reasons), effort values per generation (GPT-5.2+ / GPT-6: low…xhigh), and a Responses API path: when OpenAI's Chat Completions refuses a request with tools (400 naming function tools + reasoning, or /v1/responses), the same request goes through `/v1/responses` (instructions, input items, function_call / function_call_output, streamed text, reasoning summary and call arguments, usage, cut calls) and the model stays there for the session. It engages only on that error. Test 20 (mock stream; not yet seen live).

- [x] ~~21. **Anthropic profile is empty.**~~ Needed: adaptive thinking (Opus 4.6+/Sonnet 4.6+/5.x: `thinking:
  {type: "adaptive"}`, effort via `output_config.effort`; interleaved thinking automatic under adaptive), legacy
  `budget_tokens` for 4.5-generation models, thinking blocks with `signature` kept unchanged in tool loops, thinking
  off by default on several models until set. **Solution:** `claude` profile with `thinking_style: adaptive | budget`
  by generation, `reasoning_back: signature`, effort values.
  **Done (2026-12-10):** The Anthropic provider already sends adaptive thinking / effort (4.6+) and budget_tokens (older) and returns signed thinking blocks; the `claude` profile now records it (`reasoning_back: signature`).

- [x] ~~22. **Gemini profile is a note only.**~~ Gemini 3: `thought_signature` required on function-call turns (also at
  minimal thinking; only the first of parallel calls carries it), OpenAI layer maps `reasoning_effort` →
  `thinking_level` (`none`→`minimal` on Flash), `reasoning_effort` and `thinking_level/budget` cannot be combined;
  `thinking_budget` deprecated on newer models. **Solution:** profile fields for the effort mapping and
  `reasoning_back: signature (extra_content)`; verify that the OpenAI-compatible path keeps `extra_content`.
  **Done (2026-12-10):** Verified: the OpenAI-compatible path returns `extra_content` (thought_signature) with each call; profile `reasoning_back: signature`. Test 22.

- [x] ~~23. **Kimi / MiniMax / DeepSeek entries need version splits.**~~ Kimi K2.6 (`thinking.type`, `keep`), K3
  (`reasoning_effort`, reasoning always passed back), kimi-k2.7-code (always keeps reasoning). MiniMax M3
  (`reasoning_content`) vs M2 (`<think>` in content). DeepSeek V4 (`deepseek-v4-pro`, `-flash`; EVREN `deepseek-v4.1-flash`
  with thinking budget, max_tokens shared with reasoning: ≥ 2048, recommended 4096; a literal `<think>` / `</think>`
  in the prompt ends its reasoning — escape it). **Solution:** separate entries per generation with the fields above.
  **Done (2026-12-10):** Version entries: `kimi-k3` (effort), `kimi`, `kimi-thinking`, `minimax-m3` (field), `minimax` (M2, content_think), `deepseek-v3` (V3.1+/V4: field, `<think>` escaped in prompts, max_tokens ≥ 2048 on template servers). Test F23.

- [x] ~~24. **Other families to add or check.**~~ Devstral 2 / Devstral Small 2 (`mistral` tool parser, needs a recent
  vLLM; llama.cpp/Ollama tool calls reported inaccurate), Magistral (thinking chunks), Llama 4 (JSON/pythonic calls),
  gpt-oss (harmony: a tool call landing in the `analysis` channel is dropped by some providers — the text parser should
  also read harmony `to=functions.NAME` in content), Grok, Command A, Granite, Hunyuan, Seed-OSS, ERNIE, InternLM,
  Phi-4 (reasoning variants). **Solution:** one entry each with `native`, `text_format`, `think` control and
  `reasoning_back`, sourced from the model card, re-checked when a new generation appears.
  **Done (2026-12-10):** Entries for magistral, mistral/devstral, llama, gpt-oss (harmony dialect, effort), grok, command, granite, seed-oss, hunyuan, ernie, internlm, phi; harmony `to=functions.NAME` in content is parsed (test 25a).

- [x] ~~25. **One family profile per call, everywhere a model is called.**~~ Today the profile is read in four places
  (sampling, native_tools, the NVIDIA/EVREN thinking switch, frontier). Team agents, multi-model switches,
  `ask_model`, the title/summary helpers and quota fallbacks each choose their own model, and `evren:auto` answers
  with a model the app never sees. **Solution:** a single `families.resolve(provider, model, routed=None)` that
  returns the full profile (tool protocol + text format hint for the parser, thinking control with values, reasoning
  pass-back rule, sampling, output/context limits, vision, quirks), called in `providers.stream` for **every**
  request from the model actually used; the profile goes on the request record so the parser, the history builder
  (pass-back) and the guards use the same one. A test matrix runs each family profile through a mock provider
  (single, team, multi-model, switch mid-task).
  **Done (2026-12-10):** `families.resolve(model, routed)` gives the full profile; `providers.stream` resolves it for every request (main, team, ask_model, helpers, fallback - all go through `router.stream_chat`), sampling through `profile_opts`.

## C2. Family ↔ AI IQ 300 synchronisation (every subsystem must use the same profile)

Today `families.py` is read in only six places (`router.sampling`, `router.native_tools`, the NVIDIA/EVREN thinking
switch, `orchestrator` frontier check and English-thinking note). `text_format` and most notes are never used by any
code: the tool prompt, the universal stream parser, skills, agents, commands, system tools and MCP all behave the same
for every model. The profile must drive all of them, for every call.

- [x] ~~25a. **Universal parser does not know which format to expect.**~~ `StreamSplitter(TOOL_NAMES)` (streaming.py,
  team.py) tries every known syntax on every model; a model's native syntax mixed into our text protocol is only
  caught when a rule happens to exist (item 1 shows one that did not). **Solution:** the parser takes the family's
  `text_format` as its primary dialect (Qwen3-Coder/Qwen4/Nemotron XML, Hermes `<tool_call>{json}`, GLM `<arg_key>`,
  Kimi `<|tool_call_begin|>`, MiniMax `<invoke>`, DeepSeek DSML, harmony, Mistral `[TOOL_CALLS]`, Gemma 4
  `<|tool_call>`, Llama `<|python_tag|>`) and lifts its full grammar (all parameter forms, closing tags, nested JSON)
  into our call; the other dialects stay as a fallback. Every dialect gets a fixture test with a real captured stream,
  including mixed forms (our `<tool>` head + native `<parameter>` tail).
  **Done (2026-12-10):** The parser reads every family dialect (fixture test per dialect) and the mixed form of item 1; a separate "primary dialect" order was not needed (no dialect conflicts with another).

- [x] ~~25b. **Native and text paths are not equal.**~~ Native calls follow JSON schemas from the registry; the text path
  follows the system prompt examples. Differences found: `edit_file` blocks vs `old`/`new` fields (items 2–4),
  JSON-body tools (`mcp`, `google`, `todo`, `team`, `browser_batch`) whose arguments must be objects, tools whose body
  is free text (`run`, `write_file`). **Solution:** one tool contract per tool (registry), rendered two ways from the
  same source: JSON schema for native families, and examples in the family's own dialect for text families; the same
  normaliser (`tooling` argument repair) runs on both paths; a test asserts every registry tool round-trips through
  both paths for every family profile.
  **Done (2026-12-10):** One contract (`ToolSpec`: usage, params, main) rendered both ways, checked for all 62 tools: every usage line is a valid call of its own tool with only known arguments, and native arguments written as a tag (`history._tag_call`, used when a task changes protocol) read back to exactly what `split_args` gives the native path. Two real mismatches fixed: a native `true` became "True" (the tag's "true"), and a value holding `"` broke the tag (now `&quot;`). Tests 25b.

- [x] ~~25c. **The system prompt and tool instructions are the same for every family.**~~ A weak or XML-native model gets
  the same `<tool name=…>` instructions as Claude; English-thinking and frontier flags are the only family-specific
  parts. **Solution:** the prompt builder (prompting.py / prompts.py) picks per family: the call dialect shown in
  examples (or none when native), parallel-call advice only for families that support parallel calls, thinking
  instructions matched to the family's switch (no "think step by step" for always-thinking models), and the
  compact tool set for small windows (lean dynamic tools rule).
  **Done (2026-12-10):** Native turns: the edit rule speaks of `old` / `new` fields instead of SEARCH/REPLACE markers. Text-protocol turns of a family with its own call format (Qwen3-Coder XML, Hermes, GLM, Kimi, MiniMax, DSML, harmony, Gemma 4, Mistral, Llama): one line naming that format and saying never to mix it in or put it in a file - the item 1 leak. Main agent and team members. Test 25c.

- [x] ~~25d. **Skills (`use_skill`, `/skill`) are family-blind.**~~ Skill bodies contain example calls in our text syntax
  and code blocks; a native model may copy the text syntax into a native call body, an XML-native model mixes them.
  **Solution:** skill instructions are loaded through the same renderer as 25b (call examples converted to the active
  dialect / to "call the tool X with fields …" for native), and `SKILL_BASE` tools are offered with the family's
  schema format.
  **Done (2026-12-10):** Skills name tools and arguments (`run` with shell="exec", `google` method + url), never one protocol's syntax: checked for every skill (no `<tool ` tags, no SEARCH markers). Tools a skill opens are offered through the same `tool_schemas` / `tools_prompt` as any tool. Test 25d.

- [x] ~~25e. **Agents and team members use the profile only for native on/off.**~~ team.py calls
  `router.native_tools` but builds its own splitter with `member_tools()`, its own message history and no reasoning
  pass-back, sampling or thinking switch from the member's family; `ask_model`, the title/summary helpers and the
  quota-switch fallback model behave the same. **Solution:** every model call (main, team member, `ask_model`, helper,
  fallback after a switch, `evren:auto` routed model) goes through one `call_model(profile, …)` that applies sampling,
  thinking control, reasoning pass-back, tool protocol and limits from `families.resolve` (item 25); a switch
  mid-task converts the history to the new family's rules (strip reasoning the new family must not receive, keep what
  it requires, convert tool-call records).
  **Done (2026-12-10):** Every call (main, team member, ask_model, helpers, fallback) goes through `stream_chat` → `providers.stream`, which applies the family's sampling, thinking control, reasoning pass-back and limits. Team members now keep their reasoning with their native calls (DeepSeek / Kimi / MiMo / GLM members needed it) and get the family line of 25c. On a mid-task switch the history is converted (`_for_model`: native calls → tags that read back exactly; another model's signatures and thinking blocks dropped; reasoning sent only to families that need it). Tests 25h.

- [x] ~~25f. **Commands (`/skill`, `@agent`, slash commands) and system tools.**~~ `run`, `wsl`, browser, file tools and
  system info are described once; families differ in how they quote paths and multiline bodies (JSON-string escaping
  in native args, XML values verbatim, Hermes JSON with `\n`). Errors seen: double-escaped `\n` bodies, Windows paths
  with backslashes broken in JSON. **Solution:** the argument normaliser decodes per dialect (escaped once, never
  twice), and command expansion (`/skill`, `@agent`) produces the same internal request whatever the family.
  **Done (2026-12-10):** One decoding rule on both paths: a raw Windows path inside native JSON (`"C:\Users\a"`, invalid escapes) is read as literal backslashes instead of turning the call into a "cut" one; a whole `write_file` body sent as one line with literal `\n` is decoded once (as the text path did), never for data files (.json, .csv, .txt, .min.*); `edit_file` keeps its own rule. Tests 25f.

- [x] ~~25g. **MCP tools reach the model through one generic `mcp` tool.**~~ Native families get a schema with
  `server` / `tool` / `arguments` (arguments as a nested object, often sent as a JSON string), text families get a
  JSON body; servers' own tool schemas are not passed to native models, so the model guesses argument names
  (`mcp_route` exists because models call `github/search_repositories` directly). **Solution:** for native families,
  expose each enabled MCP server tool as its own native function (`server__tool`, schema from the server, within the
  lean-tools budget), routed back to `mcp`; for text families, show the server's schema in the family dialect; nested
  `arguments` accepted as object or JSON string on both paths. (MCP stays dynamic: enabled servers always go to the
  model, per the MCP rule.)
  **Done (2026-12-10):** On native turns the tools of the MCP server(s) the request names or picks are offered as their own functions (`server__tool`, the server's own schema and description, at most 24, the picked tool first), routed back to `mcp` by `tooling.mcp_route`; every other enabled server stays reachable with the `mcp` tool and listed in the prompt (MCP stays dynamic). Nested `arguments` as object or JSON string on both paths. Test 25g.

- [x] ~~25h. **No sync test.**~~ **Solution:** a test matrix (mock provider) of family × mode (single, team, multi-model,
  switch mid-task) × path (native, text) × feature (tool call, edit, MCP call, skill load, reasoning pass-back,
  thinking off) using captured real streams; any new family entry must pass it before it is used.
  **Done (2026-12-10):** Matrix with a mock provider: 16 family entries × native / text path × reasoning pass-back, thinking off and tool definitions; a mid-task switch (native history read back on the text path, signatures dropped); per-dialect fixtures; contract round trip (25b); MCP native functions (25g). A new family entry is added to `SAMPLE_MODELS` in the same test file. Live captured streams: only those of the benchmark (items 1, 4).

## D. EVREN (from the EVREN API docs, evren.html)

- [x] ~~26. **`evren:auto` family is unknown.**~~ The routed model is returned in the `X-Evren-Routed-Model` header; the app
  ignores it, so auto turns get the generic profile. **Solution:** read the header and resolve the family from it
  (item 25); show it in the trace and the speed table.
  **Done (2026-12-10):** `X-Evren-Routed-Model` is read (`providers.ROUTED`); the next request resolves the routed model's family; the routed model is kept on the turn record (trace). Test F26.

- [x] ~~27. **Capabilities are guessed from names.**~~ `GET /v1/models/{id}` gives `context_length`,
  `default_max_output_tokens` and `capabilities` (`tools`, `thinking`, `reasoning_effort` + values + aliases,
  `vision`, `max_images_per_request`, `response_format`, `seed`, `top_k`, `stop`). Tools sent to a model without
  `capabilities.tools` return 400. **Solution:** read and cache the model info per model, use it before the family
  table.
  **Done (2026-12-10):** `/models/{id}` is read once per model on every cloud OpenAI-compatible server (EVREN, OpenRouter, vLLM, gateways; an empty answer is kept too, so no second request) and used before name guesses: context, answer limit, tools, thinking, effort values, vision, image cap. Test 27.

- [x] ~~28. **Thinking switch on EVREN.**~~ The documented switch is top-level `thinking: false` (all chat models); the app
  sends `chat_template_kwargs` keyed by family. **Solution:** use the documented field on EVREN; keep the template key
  only for other vLLM/NIM hosts.
  **Done (2026-12-10):** EVREN thinking off sends top-level `thinking: false` together with the template key. Test F28.

- [x] ~~29. **Quota and error codes not distinguished.**~~ 429 has `concurrency | fair_share | rate | token_rate | daily`,
  503 has `model_capacity_exhausted | auto_pool_exhausted | execution_unknown`, 403 `terms_not_accepted`. Daily quota
  (25M tokens/day, cached tokens count 3%) must stop and say so; `fair_share` / `concurrency` wait; capacity errors
  switch model. **Solution:** map each code to wait / switch / stop with a user-facing message.
  **Done (2026-12-10):** `EVREN_CODES`: daily → quota (stop), concurrency / fair_share / rate / token_rate → rate_limit (wait), model_capacity_exhausted / auto_pool_exhausted → overloaded (switch), execution_unknown → server, terms_not_accepted → terms. Test F29.

- [x] ~~30. **Images and keep-alive.**~~ Up to 8 images, data URLs only; dropped images are listed in
  `X-Evren-Images-Dropped`. `: keep-alive` comes every 10 s; read timeout must be ≥ 120 s. **Solution:** cap images at
  the model's `max_images_per_request` and tell the user about dropped ones; check the stall timer counts keep-alive
  comments only as "alive", not as progress.
  **Done (2026-12-10):** Images over the model's cap (EVREN default 8, or `max_images_per_request`) are dropped oldest first and said; `X-Evren-Images-Dropped` is shown as a step note (TR/EN key). Keep-alive pings already never reset the silence clock (router `_heartbeat`). Test F30.

---

## E. Benchmark run 3 (2026-12-10, after the fixes above)

Same 12 tasks, both Nemotron models, 48 runs. AI IQ 300 won 10–2 (550B) and 9–3 (120B); mean score 96.6 vs 87.7
and 94.3 vs 93.8; tokens 2.73 M vs 6.36 M and 2.01 M vs 3.55 M. Two AI IQ 300 runs not fully successful, and 34
failed tool calls (18 + 16), read from `results/` and the workspace zips:

- [x] ~~31. **A correct task ended as "not finished" (120B, l1_json_csv: 8/8 checks, score 38.9).**~~ The answer's
  usage line `` `python export.py source.json target.csv` `` was taken for a promise of `target.csv`; the app put
  "this file was not created" over a right answer and ended the task as `budget` (the 2026-12-09 fix only covered
  `<target.csv>` in brackets). Solution: a command shown in `code` names arguments, not files the answer made.
  **Done (2026-12-10):** `checks.missing_deliverables` drops inline-code spans that start with a command
  (`CMD_START`) before looking for claimed files; a file the answer says it wrote is still checked. Test 31.
- [x] ~~32. **The file tree put root files under the last folder (550B, l6_large_repo).**~~ Folders came first and
  each folder's files after its subfolders, so the root's `ISSUE.md`, `QUESTIONS.md`, `pytest.ini` were the last
  lines, indented under `📁 tests`; the model read `tests/ISSUE.md`, `tests/QUESTIONS.md`, `tests/pytest.ini` (three
  failed calls in both models' runs, seven in all) while the limit cut `tests/test_erp.py` out of the list.
  Solution: files before subfolders, entries chosen shallow-first.
  **Done (2026-12-10):** `workspace.summarize_tree` (prompt and PROJECT_STATE.md): the root's files first, each
  folder's files before its subfolders, the limit filled level by level so a deep package cannot push the root's
  files and other top-level folders out. `tree()` itself (UI, other callers) unchanged. Test 32.
- [x] ~~33. **A read in the wrong folder cost a failed call and a round trip.**~~ `read_file tests/ISSUE.md` answered
  "not found … it exists at ISSUE.md" and the model read again. Solution: when exactly one file of that name exists,
  read it and say so. Also `delete_file` of a missing file answered "not a file" (120B, l2_cli_tool).
  **Done (2026-12-10):** `read_file` reads the only same-name file, the output headed "[x does not exist; this is y
  … use that path]"; two or more candidates stay a failure with the list. `delete_file`: a missing file is "nothing
  to delete" (ok) unless a file of that name exists elsewhere (then a failure naming it); a folder gets its own
  message. Test 33.
- [x] ~~34. **Bash habits failed in PowerShell 5.1 (5 failed commands).**~~ `cd x 2>/dev/null` → "C:\dev\null not
  found" (twice, 550B l6_long_project); `python -c "…"` over several lines with `\"` inside (bash quoting) → parse
  error (l4_security_fix, l6_large_repo); a line with `&&` whose quoted code went on over the next lines was cut
  into a broken chain. Solution: translate these in the PowerShell script the run tool writes.
  **Done (2026-12-10):** `shell_tools.ps_script`: `>/dev/null`, `2>/dev/null`, `&>/dev/null` become `$null` /
  `*>$null`; a `python -c "…"` that has `\"` or spans lines becomes `$__pyN | python -X utf8 -` with the code
  (bash escapes undone) in a literal here-string; `&&` / `||` are split on logical lines (a quoted string over
  several lines stays whole). Simple `python -c "print(1)"` stays as written. Checked with real Windows PowerShell
  5.1 (exit codes, UTF-8, `$env:` before the call). Tests 34.
- [x] ~~35. **The model's own check wrote test data into the delivered database (550B, l3_migrate_storage).**~~ After
  migrating 4 books into `library.db` it ran `Storage('library.db').add('New Book', …)` to see the next id; the
  file kept 5 rows and the check "library.db holds the 4 seed books" failed (Cline failed the same check). Solution:
  one work rule.
  **Done (2026-12-10):** `WORK_RULES`: try code that writes data on a temporary file or copy, never on the data
  you deliver. Test 35. Not an app-side check (no over-checking): the rule is the whole change.

Not an app fault, recorded for the comparison: in the same 550B run `Storage` returned `borrowed` as `0/1` while
its answer said "`borrowed` bool" (hidden test `test_borrow_and_delete` checks `is True`). The task's own tests
passed; only a model that reads the contract would catch it. Other failed calls were intended (a CLI's error paths
tested on purpose: "coupon expired", "todo #5 does not exist") or real test failures that the model then fixed.

## Sources (research 2026-12-10)

- NVIDIA Nemotron 3.5 Super VL model card and NIM guide — [HF](https://huggingface.co/nvidia/NVIDIA-Nemotron-3.5-Super-VL-120B-A12B-BF16), [NIM](https://docs.nvidia.com/nim/large-language-models/2.0.13/get-started/advanced/get-started-nemotron-3.5-super-vl); Nemotron 3 Ultra — [HF](https://huggingface.co/nvidia/NVIDIA-Nemotron-3-Ultra-550B-A55B-BF16), [vLLM blog](https://vllm.ai/blog/2026-06-04-nemotron-3-ultra-vllm); NIM function calling — [docs](https://docs.nvidia.com/nim/large-language-models/latest/function-calling.html); Nemotron 3.5 Bolt — [HF](https://huggingface.co/nvidia/NVIDIA-Nemotron-3.5-Bolt-E2B-BF16)
- Qwen3.6 — [HF card](https://huggingface.co/Qwen/Qwen3.6-27B), [SGLang](https://lmsysorg.mintlify.app/cookbook/autoregressive/Qwen/Qwen3.6), [empty-args loop issue](https://github.com/earendil-works/pi/issues/3325); Qwen4 — [HF card](https://huggingface.co/Qwen/Qwen4-35B-A3B-FP8), [HF blog](https://huggingface.co/blog/qwen4), [vLLM qwen4 parser](https://docs.vllm.ai/en/latest/api/vllm/parser/qwen4/), [vLLM tool calling](https://docs.vllm.ai/en/latest/features/tool_calling/), [vLLM recipe](https://recipes.vllm.ai/Qwen/Qwen4-35B-A3B), [SGLang cookbook](https://docs.sglang.io/cookbook/autoregressive/Qwen/Qwen4-35B-A3B), [SGLang streaming issue](https://github.com/sgl-project/sglang/issues/55434), [Unsloth](https://unsloth.ai/docs/models/qwen4), [template-check issue](https://github.com/Headmaster218/MoE4All/issues/259), [Wikipedia](https://en.wikipedia.org/wiki/Qwen), [Model Studio](https://www.alibabacloud.com/help/en/model-studio/deep-thinking), [Tokios notes](https://docs.tokios.com/models/qwen4); qwen3_coder parser — [vLLM](https://docs.vllm.ai/en/v0.23.0/api/vllm/tool_parsers/qwen3coder_tool_parser/)
- GLM-5 — [vLLM recipe](https://docs.vllm.ai/projects/recipes/en/stable/GLM/GLM5.html), [Z.ai thinking mode](https://docs.bigmodel.cn/cn/guide/capabilities/thinking-mode), [paper](https://arxiv.org/html/2602.15763v2)
- Gemma 4 — [function calling](https://gemma.ai/get-started/capabilities/function-calling/), [thinking](https://gemma.ai/get-started/capabilities/thinking/), [vLLM recipe](https://docs.vllm.ai/projects/recipes/en/stable/Google/Gemma4.html), [raw-token issue](https://github.com/abetlen/llama-cpp-python/issues/2227)
- DeepSeek thinking mode — [docs](https://api-docs.deepseek.com/guides/thinking_mode/); MiMo — [docs](https://mimo.mi.com/docs/en-US/quick-start/usage-guide/text-generation/deep-thinking), [GitHub](https://github.com/xiaomimimo/MiMo-V2-Flash); Kimi — [thinking](https://platform.kimi.com/docs/guide/use-kimi-k2-thinking-model); MiniMax M3 — [tool use](https://platform.minimax.io/docs/guides/text-m3-function-call)
- OpenAI — [reasoning guide](https://developers.openai.com/api/docs/guides/reasoning), [GPT-5.5](https://developers.openai.com/api/docs/models/gpt-5.5), [harmony](https://developers.openai.com/cookbook/articles/openai-harmony), [gpt-oss raw CoT](https://developers.openai.com/cookbook/articles/gpt-oss/handle-raw-cot)
- Anthropic — [adaptive thinking](https://platform.claude.com/docs/en/build-with-claude/adaptive-thinking), [thinking](https://platform.claude.com/docs/en/build-with-claude/thinking)
- Gemini 3 — [developer guide](https://ai.google.dev/gemini-api/docs/gemini-3), [thought signatures](https://ai.google.dev/gemini-api/docs/generate-content/thought-signatures), [OpenAI compatibility](https://ai.google.dev/gemini-api/docs/openai)
- Devstral 2 — [HF](https://huggingface.co/mistralai/Devstral-2-123B-Instruct-2512)

Items marked "reported" come from a single third-party source and are checked against the provider before a fix
relies on them.
