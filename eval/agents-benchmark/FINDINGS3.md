# Findings 3: round 3 on NVIDIA (2026-12-12), engine audit

[Türkçe](FINDINGS3.tr.md)

Run: `runs/2026-12-12_0043_r3-nvidia` (suite `r3`, 20 tasks, 5 agents one after another, Nemotron 3.5 Super 120B and
Nemotron 3 Ultra 550B, 200 runs). Sources: `results/*/*/en/*.json` (checks, steps, proxy requests), `traces/ai-iq-300`
(AI IQ turns and steps), the workspace zips, the engine source. No application code was changed for this audit. Keys
are not written here.

Classes: **Engine**, **Model**, **Provider**, **Environment**, **Benchmark**, **Measurement**. Status: **VERIFIED**
(proven from raw data or source), **INVESTIGATE** (cause not proven).

Struck items (~~like this~~) were applied in code on 2026-12-12 without a live test; their criteria in §15 are still
to be measured. Open: F05b and F11 (need a request capture), G2 (no change needed).

## 1. Audit summary

- AI IQ 300 leads on both models (mean score, tokens, time, requests). The lead on 550B is inflated: AI IQ had its own
  key, the four rivals shared two keys and hit 1,888 rate limits. Cline lost 11 of 20 550B runs to 429 errors alone. The
  120B comparison has no 429 at all and is clean.
- Three engine findings are proven: a run that hits the step limit ends without any answer (F01); an intended error
  test counts as a failed command, sends the model into debug mode, uses up the one "soft" note and so blocks the ruff
  hold (G1, cause of the r_cron failure); on the cloud the history is shortened every turn even at 4% of the window,
  which breaks the prompt cache (F05).
- Most failed checks are model errors on the tasks' own rules (tie order, plain character comparison, PyPI first
  upload year) and environment traps of this machine (Turkish locale in Java, PHP without mbstring). No engine change
  is proposed for them.
- One benchmark wording problem: the English h_md_report prompt says "the first one on ties", the Turkish one "first
  seen". 550B: AI IQ and three rivals failed it.
- Where the request's items are: F01 and F04 → F01; F02 → §6; F03 → the table in §7; F05 → F05, F05b, §9; F06 → §5
  and G1; F07–F10 → §5; F11 → F11; F12–F13 → §6; F14–F15 → F14, F06a; F16 → G1; F17–F19 → §7; F20 → §11.

## 2. Totals recomputed from raw data

All 200 runs are present (20 per agent and model). The starting table of the request is correct; recomputed:

| Both models | AI IQ 300 | Cline | OpenCode | Roo Code | Continue |
|---|---:|---:|---:|---:|---:|
| Mean score | 92.25 | 73.60 | 74.95 | 82.55 | 81.60 |
| Fully successful | 34/40 | 27/40 | 23/40 | 34/40 | 28/40 |
| All checks (quality too) | 33/40 | 26/40 | 20/40 | 26/40 | 21/40 |
| Total tokens | 8,080,850 | 20,774,331 | 9,627,874 | 14,591,474 | 12,555,181 |
| Total time | 62.5 min | 102.9 min | 86.8 min | 104.5 min | 97.7 min |
| Requests | 529 | 851 | 887 | 1,034 | 1,819 |

Token economy split (proxy records):

| Model · agent | Input | Cached | Fresh | Rate limits (429) | First request (median) | Input per request (median) |
|---|---:|---:|---:|---:|---:|---:|
| 120B AI IQ | 2,308,045 | 68% | 729,741 | 0 | 9.2K | 13.1K |
| 120B Cline | 15,174,406 | 91% | 1,364,246 | 0 | 6.8K | 26.7K |
| 120B OpenCode | 3,402,393 | 79% | 714,073 | 0 | 0.6K* | 11.5K |
| 120B Roo Code | 6,710,563 | 83% | 1,130,131 | 0 | 9.5K | 15.7K |
| 120B Continue | 2,179,466 | 65% | 752,922 | 0 | 2.7K | 5.5K |
| 550B AI IQ | 5,506,913 | 77% | 1,280,737 | 22 | 9.2K | 14.3K |
| 550B Cline | 5,129,269 | 80% | 1,008,309 | 115 | 6.8K | 13.5K |
| 550B OpenCode | 5,907,542 | 81% | 1,128,982 | 249 | 0.6K* | 11.5K |
| 550B Roo Code | 7,536,545 | 84% | 1,188,513 | 356 | 9.6K | 16.1K |
| 550B Continue | 10,116,709 | 87% | 1,304,869 | 1,168 | 2.7K | 8.9K |

\* OpenCode's first request is a short title request; its first work request is larger.

## 3. Numeric and method inconsistencies

- [x] ~~**M3-1 — The 550B ranking mixes agent quality with key load.**~~ Solution: next round every agent gets its own key
  (or all share one); the report shows 429s per key.
  - **Done (not tested live yet):** `build_report.py` `env_line()`: the Environment line shows the rate limits per API key; the runner's `AGB_KEY_<AGENT>` already gives each agent its own key.
- [x] ~~**M3-2 — One unmeasured step hides a whole column.**~~ OpenCode 120B shows "—" failed calls because 1 step in 1 run
  had no status; the other 19 runs had 61 measured failures. Solution: show "≥61 (1 run not measured)" instead of "—".
  - **Done (not tested live yet):** `build_report.py` `partial()`: "≥N (k not measured)" instead of "—" when only some runs are unmeasured.
- [x] ~~**M3-3 — "Failed commands" counts intended error tests.**~~ All agents test error cases (exit 1 / 2 is the spec);
  they count as failures. Solution: in the report call the column "non-zero exits" and keep the class split of §7.
  - **Done (not tested live yet):** `build_report.py`: the column is "Commands with a non-zero exit"; its definition says error-case tests are included.
- [x] ~~**M3-4 — The Environment line shows one date (08:30, the end).**~~ Solution: show start and end.
  - **Done (not tested live yet):** `build_report.py` `env_line()`: the date shows the first and the last run (start – end).

## 4. Verified engine findings

- [x] ~~**F01 — A run that reaches the step limit ends with no answer (Critical, Engine + Model, VERIFIED).**~~
  - Evidence: 550B h_long_booking, 21/21 checks, score 38.9 (halved: not finished), 1,641,456 tokens, 61 requests,
    7.2 min. The four product modules were written in steps 4–7 and never changed again. From request 9 on, 52 of 61
    requests and 1,523,461 of 1,620,929 input tokens (94%) went to the model's own test file (16 edits), ruff on that
    test file (4 failures, import order fixed by hand 4 times before `--fix`) and manual CLI demos. The run ended at 60
    steps; the answer is the app's "step limit" text, the model wrote none.
  - Cause: `max_iterations` is a hard stop (orchestrator.py:1214–1218, 2829–2834). The task-budget path closes the tools
    and asks for a final answer (orchestrator.py:1222–1232); the step-limit path does not.
  - Solution: two steps before `max_iterations`, use the task-budget path: tools closed, "answer with what is done and
    what is left". The limit itself is not raised.
  - Criterion: no run ends "budget" without a model answer; 550B h_long_booking ends finished with 21/21; no other task
    loses a check.
  - **Done (not tested live yet):** `orchestrator.py` (turn loop): two steps before `max_iterations` the tools close and the model is asked for the final answer (`closed_by: step_limit`, note `ai_note_step_limit` in `languages/en.json`, `tr.json`); an unfinished result still ends "budget".

- [x] ~~**G1 — An intended error test counts as a failure and blocks the ruff hold (High, Engine, VERIFIED).**~~
  - Evidence: 550B r_cron. The last command was `python cronexpr.py "invalid" …`, exit 2 with a message, which is what
    the task asks for. The engine took it as an unresolved failure: debug round #5, the "last command failed" note was
    sent (`unresolved_asked`, orchestrator.py:2354–2359) and the answer got "⚠️ The last command still fails"
    (`open_warning: unresolved`). That note used the one soft-note budget (`nudge_ok`, orchestrator.py:815–821), so the
    R2b hold for B904 (orchestrator.py:2435–2454, `nudge_ok("soft")`) could not fire. Three B904 lines were delivered
    and "ruff clean" failed, although the per-write tidy-up line had named them 4 times.
  - Same pattern: 550B h_java_roman 7 intended error tests, r_units 3, h_js_wordfreq 1, r_cron 1 (12 of 57 failed calls).
  - Solution:
    - A non-zero exit whose output is a short controlled message (no traceback, exit 1 or 2) and whose answer reports
      that exit as expected is not "unresolved": no debug round, no warning.
    - The R2b hold becomes an "essential" note (certain and actionable, like a file that does not compile), so another
      note cannot block it.
  - Criterion: 550B r_cron passes "ruff clean"; no answer whose last command is a reported error test carries the
    "still fails" warning; no extra request on tasks without such tests.
  - **Done (not tested live yet):** `orchestrator.py` `controlled_exit()`: exit 1/2, a short message, no crash, not a checker or test runner, from a program that ran clean since its last write = the error case working: no debug round, no "still fails" hold or warning. The R2b hold uses `nudge_ok("essential")`.

- [x] ~~**F05 — On the cloud the history is shortened every turn, which breaks the prompt cache (High, Engine,
  VERIFIED).**~~
  - Evidence: `if (not t_info["local"] or pre_est > budget * …) and shrink_old_steps(…)` (orchestrator.py:1502): on a
    cloud model the shortening runs every turn, whatever the fill. The Nemotron window is 1M tokens (router.py:24);
    550B h_long_booking, the longest task, peaked at 41K (4%).
  - AI IQ is the only agent whose prompt gets shorter between turns: 27 times on 120B, 34 on 550B (all rivals 0–1). Its
    fresh input beyond what each turn added is 100,342 (120B) and 225,373 (550B) tokens; the rivals 12–50K.
  - NVIDIA caches in 4,384-token blocks (h_long_booking: cached 8,768, 13,152, 17,536 …), so each shortening drops every
    block after the change.
  - Solution: on the cloud, shorten only under context pressure (the same rule as local: `pre_est` above a share of the
    budget), not every turn. Within a turn nothing else changes.
  - Criterion (120B and 550B, same 20 tasks): fresh input lower; total input not more than 10% higher; no lost check;
    time not longer.
  - **Done (not tested live yet):** `orchestrator.py`: on the cloud old steps are shortened only above half of what
    one request may carry (`min(budget, window / request cap)`); locally unchanged.

- [x] ~~**F05b — Whole-prompt cache misses mid-task (Medium, Engine, INVESTIGATE).**~~
  - Evidence: 11 (120B) and 16 (550B) AI IQ requests after the first had 0 cached tokens. h_long_booking 550B turns 16,
    20, 24, 31: cached 0; three of them come right after a shortening. The rivals also get such requests without any
    shortening (Cline 9 / 12, Continue 9 / 13, Roo Code 4 / 0), so part of it is the provider's cache.
  - Solution: capture two consecutive requests around such a turn (`AGB_CAPTURE`) and see whether the first 4,384
    tokens differ; if they do, move what changes to the end of the prompt.
  - Criterion: no 0-cached request after the first in a task, except after a model switch.
  - **Closed - the provider's cache, not the prompt (measured on both checks, 760 requests):** 59 of 760 successful
    requests after a task's first had 0 cached (120B 17, 550B 42), with the same system prompt signature on both sides
    of the miss. Where a cached request is followed by a miss, the request after the miss reads the OLD prefix from the cache
    again in 23 of 29 cases (the prefix was intact), 5 are a second miss in a row and 1 came after a shortening batch.
    Misses do not follow pauses (median gap 0.6 s; none over 28 s). Nothing in the request to move; the shortening
    batches are the only engine part (see L4).

- [x] ~~**F11 — The first request is 9–13K tokens, Continue's 2.7K (Medium, Engine, INVESTIGATE; was X7).**~~
  - Evidence: AI IQ first request 8.9–12.9K, depending on the task (r_rate_limiter 12.9K, h_js_wordfreq 11.7K, r_units
    9.0K). Continue 2.6–2.7K on every task. On small tasks Continue used a third to a half of AI IQ's tokens with the
    same checks: r_ini_json 23K vs 51K, r_rate_limiter 28K vs 111K, h_js_wordfreq 11K vs 146K (120B). X7's 120B/550B
    gap (9.1K vs 5.3K) is gone: both are 9.2K now.
  - Solution: from one capture, list what the first request carries (tools, skills, memory, environment) and why it
    grows per task; remove nothing a measured task needs. No new module: `need_tools`, `lean`, `use_skill` exist.
  - Criterion: smaller first request on L1–L2 tasks, no extra round trip, no lost check.
  - **Done (measured offline, not in a live run yet):** the first request of a cloud coding task, built by the app's
    own `_system_prompt` (temp data folder): system prompt 5,331 tokens + native tool definitions 2,796 = ~8.1K (the
    runs show 8.1K, so nothing hidden). Largest parts: work rules 1,631, skill list 982, capability map 926, identity
    529, this computer 437. The skill descriptions are now cut at 100 characters, not 160 (`prompting.py`): 982 → ~720
    tokens. The first 4,684 tokens are the same for every task (the first difference is the working folder), so a
    provider that caches across tasks reads them from its cache (550B did on 6 of 20 first requests in check 2). The
    rest stays on purpose: Continue's 2.7K has no skills, no capability map and no OS line, which AI IQ tasks use.

- [x] ~~**G2 — The engine's own shortening mark was copied into a file (Low, Engine, VERIFIED).**~~
  - Evidence: 120B h_php_register: `write_file` was refused because its text held "[older step shortened: file body
    (1720 characters) is on disk …]"; one call lost. The guard (registry.py:350) worked.
  - Solution: none needed now; F05 makes the mark rarer. Watch it in the next run.
  - **Closed (watched in 80 runs):** in both live checks no write held the mark and no write was refused for it.

- [x] ~~**G3 — Ruff failures with safe fixes are fixed by hand (Low, Engine, VERIFIED).**~~
  - Evidence: 550B h_long_booking: import order (I001) edited by hand 4 times, then `ruff check --fix` solved it in one
    call.
  - Solution: when a `ruff check` result lists `[*]` fixable lines, the result adds one line: "`ruff check --fix` fixes
    the lines marked [*]".
  - Criterion: no repeated hand edit of a `[*]` line in the next run.
  - **Done (not tested live yet):** `orchestrator.py` `note_result()`: the second `ruff` result with `[*]` findings (without `--fix`) adds one note to run it with `--fix`.

## 5. Model errors (no engine change)

- [x] ~~**F06a — h_md_report tie (120B and 550B).**~~ The code walks the readings grouped or sorted by city, so on a tie
  (Izmir and Antalya, 36.8) the first city wins, not the first reading. 550B: the "other files" check fails on the same
  rule (Zeta 3.0 before Alfa 3.0). Both answers say "first one on ties". Solution: none (see F14 for the wording).
  **Closed:** with F14's wording both models passed 7/7 in both live checks.
- [x] ~~**F08 — h_js_wordfreq 550B.**~~ The code's own comment says "plain character comparison" and the code uses
  `localeCompare`; `ıstanbul` sorts before `istanbul`. Continue and OpenCode made the same error. Solution: none.
  **Closed (model):** the new locale note (§18, F02) also fires when a failing test prints `ı` / `İ`.
- [x] ~~**F09 — h_php_register 120B.**~~ This PHP has no mbstring; the code falls back to `strlen` (bytes), so a 50-letter
  multibyte name is rejected. The model's own tests had no multibyte name. Cline passed. Class: Model + Environment.
  **Environment fixed (§18):** this PHP now loads mbstring and 13 more bundled extensions, for every agent.
- [x] ~~**F07 — r_web_pdf_report 550B, Django 2005 instead of 2010.**~~ **Closed (model, repeated in check 2).** The prompt defines the year: "the year its first
  version was uploaded to PyPI". The model read the PyPI project pages (FastAPI history only) and wrote the historical
  2005. 120B read the PyPI JSON and wrote 2010. The validator uses the earliest upload in PyPI's JSON: correct.
- [x] ~~**F10 — 550B makes more, smaller turns.**~~ Same family profile (`nemotron`, families.py:188) for both models. 550B:
  0.88 tool calls per answer and a median 85 output tokens per request; 120B: 1.17 and 284. Output speed 70 vs 143
  tokens/s (provider). Solution: none; same profile is right. **Closed (model / provider).**

## 6. Provider and environment

- [x] ~~**F02 — h_java_roman 550B: 23 failed commands.**~~ 16 are one bug: `toUpperCase()` without a locale on this Turkish
  Windows turns `i` into `İ` (code 304); the model found it from the char codes and used `Locale.ROOT`. 7 are intended
  error tests (IIII, VV, IC, 0, 4000, -5, no argument). Every agent paid on 550B: AI IQ 802K tokens, Cline 861K, Continue
  610K, OpenCode 1.04M, Roo Code 2.19M; Continue and OpenCode failed a check. Class: Environment + Model.
  - Solution (general, engine): the environment block names the system locale and code page (tr-TR, 1254/65001) next to
    the OS, so locale-sensitive code (Java, .NET, `toUpper`) is written with an explicit locale. INVESTIGATE first
    whether the model reads it.
  - **Done (not tested live yet):** `hostinfo.py` `locale_line()`: the environment line names the locale and code page, and that case conversion and sorting without an explicit locale follow it. Whether the model uses it is still open (§13).
- [x] ~~**F12 — N1 works.**~~ **Verified.** AI IQ 550B: 22 rate limits, median wait after a 429 3.6 s (max 10.8 s), no 50–60 s gaps (round
  2: 69). The three gaps over 20 s (44, 35, 28 s) follow answered requests (provider latency). Part of the gain is the
  own key (F13).
- [ ] **F13 — Key conditions.** AI IQ used its own key (user decision for this run); Cline, OpenCode, Roo Code and
  Continue alternated two shared keys. Cline: all 11 failed 550B runs ended on "Too Many Requests". Continue retried
  1,030 of 1,168 429s within 2 s. Whether the keys share an account quota is unknown. 120B: no 429 for anyone.
  **Open only on your side:** the shared quota shows only in your NVIDIA account; the report already lists the limits
  per key (M3-4). Nothing in the code depends on it.

## 7. Benchmark and measurement

- [x] ~~**F14 — h_md_report English wording.**~~ "the first one on ties" (EN) vs "eşitlikte ilk görülen" (TR, first seen).
  Solution: in the next round "the first one in the file on ties"; this round's scores stay.
  - **Done (not tested live yet):** `bench_tasks.py` h_md_report: EN "on ties, the reading that comes first in the file", TR "eşitlikte dosyada ilk gelen ölçüm". This round's scores stay.
- [x] ~~**F18 — Categories.**~~ **Verified.** Recomputed from the checks: correct ("Did not finish, work complete" includes the step limit).
  Ties in task wins counted (550B: 2). See M3-2 and M3-3.
- [x] ~~**F17 — Rival tool failure rates.**~~ Failed calls / all calls: 120B AI IQ 21/204 (10%), Cline 135/455 (30%),
  Continue 52/211 (25%), OpenCode 61/284 (21%, column hidden, M3-2); 550B AI IQ 57/292 (20%), Cline 85/289 (29%),
  OpenCode 69/382 (18%), Continue 79/384 (21%). Roo Code reports no exit code (166 and 197 steps unknown): not measured.
  Every count includes intended error tests (M3-3).
  **Done (X3, §18):** Roo Code's exit codes are now read from the results it sends to the model, so its column is
  measured in the next round.
- [x] ~~**F19 — Task independence.**~~ **Kept as a round-4 rule (tasks from you or another source).** The 12 `r_` tasks were written on 2026-12-12 and the 8 `h_` tasks (H7) on
  2026-12-11/12; none ran with any agent before this run (only the reference solutions in `selftest.py`). The only
  engine change after H7 was written is M1 (a general sqlite3 bool note, no task rule). Limit: they were written by the
  same assistant that worked on the engine, so they are new to the engine but not to its author. Solution: in round 4 a share of the tasks comes from the user or
  another source.
- Failed tool calls of AI IQ by class (script over `steps`):

| Class | 120B | 550B |
|---|---:|---:|
| Real test failures | 9 | 15 |
| Locale bug chain (Java) | 0 | 16 |
| Intended error tests | 0 | 12 |
| Ruff findings | 2 | 5 |
| Program crashed (bug) | 3 | 1 |
| Shell quoting | 1 | 1 |
| Tool refusals (binary write, unread file, broken edit, same text, shortening mark, folder, ambiguous edit) | 3 | 4 |
| Other (environment probes, a demo chain, a redirect) | 3 | 3 |
| **Total** | **21** | **57** |

  Round 2 had 6 and 8 on 17 other tasks. Without the Java chain and the error tests 550B has 29.

## 8. Successful but wasteful runs

- 550B h_long_booking: 94% of input after the work was done (F01).
- 550B h_java_roman: 802K for a 7/7 task, 120B 54K (F02).
- 550B r_cron: 484K, 41 requests, 6 failures; 120B 265K.
- 550B r_office_docs: 438K, 29 requests (120B 92K, 8 requests).

## 9. Token and cache economy

- Fresh input: 120B AI IQ 730K (OpenCode 714K, Continue 753K); 550B AI IQ 1.28M, the highest with Continue (Cline
  1.01M). AI IQ's total lead comes from fewer requests, not from cheaper ones.
- Cached share: 68% / 77% (round 2: 60–62%), still the lowest. Causes: F05 (shortening every turn) and F05b.
- Reasoning tokens: not reported by NVIDIA in the usage; not measured.

## 10. Real advantages of the rivals

- **Cline 120B:** 19/20 fully successful (AI IQ 18), at 6.3× AI IQ's tokens; a 91% cache share because it never
  rewrites its history.
- **Roo Code 550B:** 18/20 fully successful (AI IQ 16), with 356 rate limits; never shortens its history (0 cache-zero
  requests on 550B).
- **Continue:** a 2.7K first request; the smallest token use on most L1–L3 tasks; on 550B its 2-second retries made
  1,168 rate limits and 77 min.
- **OpenCode:** faster than AI IQ on some tasks (120B r_rate_limiter 46 s vs 81 s, r_units 49 s vs 60 s), and the
  lowest fresh input on 120B (714K), but 6 and 11 unsuccessful runs.

## 11. Regression table of earlier findings

| Item | Status | Evidence in this run |
|---|---|---|
| E1 test evidence | PARTIALLY VERIFIED | The status block fired twice (120B r_cron, 550B r_race_fix); notes inside the history are not in the trace |
| E2 unread input | CLOSED (§18) | No case seen; the unused `_unread_files` was removed |
| R3 write over an unread file | VERIFIED LIVE | 550B h_js_wordfreq: `sample.txt` refused |
| E3a batch loop guard | UNVERIFIED | No identical batch on the same code; Java repeats had edits between them |
| E3b shell quoting | FIXED (§18) | 2 quoting failures (PHP `-r` with `\$`, a PowerShell here-string) |
| E4d / R2 / R2b ruff | REGRESSION (blocked) | 550B r_cron delivered 3 B904: the R2b hold was blocked by the note budget (G1) |
| N1 rate limit | VERIFIED LIVE | §6 F12 |
| R1 retries not counted as steps | NOT APPLICABLE | The step-limit run had no retries |
| X2 prompt cache | PARTIALLY FIXED | 60–62% → 68/77%, still lowest; cause F05 |
| X3 adapters | FIXED (§18) | Roo Code "—"; OpenCode column hidden by one step (M3-2) |
| X4 success classes | VERIFIED | Report shows every class |
| X5 traces | PARTIALLY FIXED | 40 traces kept; app notes sent inside the history are not recorded |
| X7 first prompt | CLOSED (§4 F11) | 9.2K on both models (§4 F11) |
| Reasoning-loop cut | VERIFIED LIVE | 120B: 4 cuts, every task passed |
| Binary write guard, broken-edit guard | VERIFIED LIVE | 550B r_web_pdf_report, r_cron |

## 12. Mechanisms not wired into the active path

- [x] ~~**G4 — App notes are not in the trace (Measurement).**~~ The trace keeps runs, turns and steps, but not the notes
  the engine appends to the model's history (loop note, unresolved note, R2b hold). Whether E1, E3a or R2b fired can
  only be inferred. Solution: each note sent to the model is also a trace step (kind `note`, the first 300 characters).
  - **Done (not tested live yet):** `orchestrator.py` (`note_log`) and `trace.py`: every `[App note]` the model reads is written to the trace as a step of kind `app_note` (turn, first 300 characters).
- ~~Already listed in FINDINGS2 and still not called anywhere: `_unread_files` (E2). Not re-checked in this run.~~
  **Done:** removed (`checks.py` and its re-exports); its job is done by the read-before-write guard (R3, verified live).

## 13. Open investigations

| ID | Question | Needs |
|---|---|---|
| ~~F05b~~ | ~~What changes in the first 4,384 tokens mid-task~~ | Answered: nothing; the provider (§4) |
| ~~F11~~ | ~~Why the first request is 8.9–12.9K and grows per task~~ | Answered: parts measured, skills cut (§4) |
| ~~F02~~ | ~~Does a locale line in the environment block change locale-sensitive code~~ | Partly; a failure note added (§18) |
| F13 | Do the keys share an account quota | Provider account data (only you can see it) |

## 14. Fix plan (in order)

1. ~~**G4** traces record app notes (measurement first, so the rest can be verified).~~
2. ~~**F01** step limit ends through the task-budget path.~~
3. ~~**G1** intended error tests are not failures; R2b becomes essential.~~
4. ~~**F05** cloud shortening only under pressure.~~
5. ~~**G3** ruff `--fix` hint.~~
6. ~~**F05b, F11** after one capture.~~
7. ~~**M3-1…M3-4** benchmark report and key setup for round 4.~~

## 15. Live success criteria

| Fix | Run | Pass when |
|---|---|---|
| G4 | any r3 task | Every app note appears as a trace step |
| F01 | 550B h_long_booking | Ends finished, 21/21; no "budget" run without an answer |
| G1 | 550B r_cron, r_units, h_java_roman | "ruff clean" passes on r_cron; no "still fails" warning after a reported error test |
| F05 | 120B + 550B, 20 tasks | Fresh input lower, total input ≤ +10%, no lost check, time not longer |
| G3 | 550B h_long_booking | No repeated hand edit of a fixable ruff line |
| F05b | 120B + 550B | No 0-cached request after the first, except after a model switch |
| F11 | L1–L2 tasks | Smaller first request, no extra round trip, no lost check |

## 16. Live check of the fixes (2026-12-12, AI IQ only)

Run: `runs/2026-12-12_1457_f3-check-aiiq` (suite `r3`, 20 tasks, 120B then 550B, AI IQ alone, one key, one try per
task). Compared with AI IQ in `runs/2026-12-12_0043_r3-nvidia`. One try per task: a single task can swing either way by
chance, so only clear signals are read as results.

| | 120B before | 120B after | 550B before | 550B after |
|---|---:|---:|---:|---:|
| Tasks with every check passing | 18/20 | 18/20 | 16/20 | 15/20 |
| Input tokens | 2,308,045 | 4,005,099 | 5,506,913 | 4,862,959 |
| Cached share | 68% | 77% | 77% | 77% |
| Fresh input | 729,741 | 913,531 | 1,280,737 | 1,114,639 |
| Requests (answered) | 174 | 219 | 332 | 262 |
| Median prompt per request | 13.1K | 14.4K | 14.3K | 14.1K |
| Rate limits (429) | 0 | 0 | 22 | 298 |
| Wall time | 23.3 min | 34.8 min | 39.2 min | 68.6 min |
| Failed tool calls / all | 21/204 | 23/238 | 57/292 | 35/264 |

| Fix | Live result | Status |
|---|---|---|
| G4 | 18 app notes in 8 traces (12 "reasoning before the break", 2 ruff holds, 2 "not on disk", 1 unresolved). One text-protocol tool-result message was also logged as a note (L2) | VERIFIED LIVE (small leak) |
| F01 | 550B h_long_booking ended on its own: 21/21, 786K input (before: step limit, no answer, 1.62M). The new step-limit path was never reached in 40 runs | CRITERION MET, PATH NOT EXERCISED |
| G1 | 550B r_cron: the ruff hold fired, "ruff clean" passes, no "still fails" warning, the exit-2 error test was not a debug round. Debug rounds: 550B r_units 3 → 0, h_java_roman 23 → 5 | VERIFIED LIVE |
| F05 | Real shrinks inside a task: about one per model (r_cron 550B at 50K, the rule's threshold). 550B: input −12%, fresh −13%. 120B: input +74%, fresh +25%, mostly from more requests (h_php_register 16 → 37, r_cron 16 → 26, h_ts_money 6 → 16) | MIXED, NOT CONFIRMED |
| G3 | No ruff result with `[*]` findings in either run | NOT EXERCISED |
| F02 | 550B h_java_roman still wrote `toUpperCase()` without a locale; found it in 20 steps (before: 23 failed calls) and used `Locale.ROOT` | PARTIAL |
| F14 | h_md_report 7/7 on both models (before 6/7 on both) | VERIFIED LIVE |
| M3-1, M3-3, M3-4 | This run's report shows "Date: 2026-12-12 14:58 – 16:44", the rate limits per key and the column "Commands with a non-zero exit" (EN and TR) | VERIFIED |
| M3-2 | Every AI IQ run was measured, so "≥N (k not measured)" never showed | NOT EXERCISED |

New findings from this run:

- [x] ~~**L1 — r_cron "own tests written" accepts only `test_*.py` (Benchmark).**~~ 120B wrote `cronexpr_test.py`, which
  pytest collects by default (`*_test.py`); the check failed. 550B put its tests inside `cronexpr.py` (Model).
  Solution: the validator's `_own_tests` also accepts `*_test.py`, for every agent; needs your approval (it changes a
  check).
  - **Done (approved by you):** `validators/round3.py` `_own_tests()` and `validators/hidden.py` (h_long_booking)
    accept `test_*.py` and `*_test.py`, for every agent. Tests inside the program file still do not count.
- [x] ~~**L2 — G4 logs a tool-result message as an app note (Engine, Low).**~~ With the text tool protocol the tool results
  come back as a user message that may hold an `[App note` line; 550B h_long_booking logged one. Solution: skip user
  messages that start with "Tool results:".
  - **Done:** `orchestrator.py` (note log): user messages that start with "Tool results:" are skipped.
- [x] ~~**L3 — 550B rate limits on this key (Provider).**~~ 298 429s with AI IQ alone (before: 22 on its own key); 550B time
  is not comparable. Solution: none in the engine; compare time only on 120B or on the same key.
  - **Closed (provider, no code change possible):** N1 already waits 3–11 s after a 429 (F12); the report now shows
    the limits per key (M3-4), so time is compared only where the keys match.
- [x] ~~**L4 — F05 cost on 120B is open (Engine + Model, INVESTIGATE).**~~ The prompts no longer shrink, so each request is
  larger (median +1.2K); with more requests 120B spent 74% more input. Solution: run the 5 costliest 120B tasks 3 times
  each with and without the F05 rule before keeping it.
  - **Done (not tested live yet):** the cause is the threshold, not the rule. At 50% of a request's room (~48K with the
    96K cap) a long task carried 30–45K prompts for its whole length: 120B r_cron 16 → 26 requests and 265K → 726K /
    712K input in both checks (the trace shows the prompt growing 8K → 46K, cached in 4,384-token steps). The cloud
    now shortens at 30% (~29K), still in batches of 8 messages, so the prompt drops back once and caches again
    (`orchestrator.py`, `pressed`). Criterion unchanged: 120B input back to the r3 level (±10%), no lost check.
- Model errors this run (no engine change): 120B h_long_booking reused a cancelled booking id; 550B h_js_wordfreq
  `localeCompare` again and a CLI default of 3 lines instead of 10; 550B r_static_site missed bold / italic / code;
  550B h_java_roman left two test `.java` files (one source file asked). (550B r_office_docs was first listed here as
  "an empty report.docx"; that was wrong - see L5, an engine finding.)

## 17. Second live check (2026-12-12, AI IQ only, after L1 and L2)

Run: `runs/2026-12-12_1707_f3-check2-aiiq`, same setup as §16 with a new key. Three AI IQ runs side by side (r3-nvidia
had no fixes; check 1 and check 2 have all of them):

| | 120B r3 | 120B check 1 | 120B check 2 | 550B r3 | 550B check 1 | 550B check 2 |
|---|---:|---:|---:|---:|---:|---:|
| Tasks with every check passing | 18/20 | 18/20 | 20/20 | 16/20 | 15/20 | 15/20 |
| Input tokens | 2.31M | 4.01M | 3.09M | 5.51M | 4.86M | 3.29M |
| Fresh input | 730K | 914K | 754K | 1.28M | 1.11M | 0.98M |
| Cached share | 68% | 77% | 76% | 77% | 77% | 70% |
| Median prompt per request | 13.1K | 14.4K | 13.4K | 14.3K | 14.1K | 11.5K |
| Debug rounds (both models) | 71 | 46 | 49 | | | |
| Rate limits (429) | 0 | 0 | 0 | 22 | 298 | 169 |
| Wall time | 23.3 min | 34.8 min | 36.2 min | 39.2 min | 68.6 min | 58.8 min |

- **L1:** 120B r_cron 31/31 (the "own tests written" check passes with `test_cronexpr.py`). VERIFIED LIVE.
- **L2:** no "Tool results" message among the 16 app notes of the traces. VERIFIED LIVE.
- **G1:** no "unresolved" warning in 80 runs (before: 1); debug rounds 71 → 46 / 49. Holds.
- **F05:** on 120B input is up in both checks (+74%, +34%), fresh input about level (+25%, +3%); the cost sits in
  long tasks: 120B r_cron 265K → 726K and 712K, 16 → 26 requests both times, prompts growing to 40K instead of being
  cut near 20K. On 550B input is down both times (−12%, −40%). One try per task swings a task's tokens by 3× or more
  (120B h_java_roman 42K and 346K with the same code), so the totals cannot decide F05 yet; L4 stays open.
- **F01 / G3:** the step-limit path and the ruff `--fix` note did not fire in 80 runs. NOT EXERCISED.
- Model errors this run (no engine change): 550B r_rate_limiter wrote no test file; 550B h_java_roman accepted `MMMM`
  and left `TestRoman.java`; 550B r_web_pdf_report Django 2005 again (F07) and the header "First Release" instead of
  "First release"; 550B r_cron one hidden case.

- [x] ~~**L5 — make_doc puts a report's title and first paragraph in a cover table (Engine, Medium, VERIFIED).**~~
  - Evidence: 550B r_office_docs failed the same 3 checks in both checks ("Heading 1 Expense Report", "grand total in a
    paragraph"). The model's source `.doc-sources/report.docx.md` is right (`# Expense Report`, the total in the first
    paragraph). Rendered again with `docs_gen.generate("docx", …)` it gives the shipped file byte for byte in size: the
    `report` layout writes the first `# ` as a one-cell dark table with the "Title" style and pulls the paragraph after
    it into that cell (docs_gen.py:1024–1064). The body then has no Heading 1 and no paragraph with the total. 120B
    passed because it wrote the .docx with its own python-docx script.
  - Solution: keep the cover look, but write the title as a body paragraph with the "Heading 1" style (shaded, the same
    colours) and the lead paragraph as a normal body paragraph after it; Word's navigation pane and any reader then see
    a real heading. No change for templates with their own layout (`plain_cover`).
  - Criterion: 550B r_office_docs passes the 3 checks when the model uses make_doc; other make_doc tasks lose no check.
  - **Done (verified offline):** `docs_gen.py` report cover: shaded body paragraphs (the title a real "Heading 1", then
    the lead paragraph and the date) instead of a one-cell table. The 550B source rendered again and checked with the
    benchmark's own validator: shipped file 5/8, new file 9/9 (Heading 1 "Expense Report", the total in a paragraph);
    the app's own document check passes both, the new one with the data table as its only table.

## 18. Closing round (2026-12-12, after the second check)

Everything left open in §4–§17 was fixed or closed. "Offline" means the change was run on its own (the app's code, a
temp data folder, real PowerShell / PHP / the benchmark validator), not in a live benchmark run yet.

| ID | Change | Check | State |
|---|---|---|---|
| L5 | Report cover as body paragraphs with a real Heading 1 (`docs_gen.py`) | Validator 5/8 → 9/9 on the 550B source | DONE, offline |
| L4 / F05 | Cloud shortening at 30% of a request's room, not 50% (`orchestrator.py`) | Cause read from the traces | DONE, not live |
| F05b | No change: the misses are the provider's (§4) | 760 requests, 23 of 29 re-hit the old prefix | CLOSED |
| F11 | Skill descriptions 160 → 100 characters (`prompting.py`); parts of the first request measured | 982 → ~720 tokens | DONE, offline |
| E2 | Unused `_unread_files` removed (`checks.py` + re-exports) | ruff F, import of the engine | DONE |
| F02 | A failing output with `İ` / `ı` on a Turkish locale gets one note: case conversion follows the locale, use `Locale.ROOT` / invariant culture (`orchestrator.py`, once per task) | Locale read: tr-TR, 1254 | DONE, not live |
| E3b | `php -r "…"` and `node -e "…"` with `$`, escaped quotes or several lines go through a literal here-string on PowerShell, like `python -c` (`shell_tools.py`) | Real PowerShell: `php -r` 42, `node -e` sum 6, `python -c` 10 | DONE, offline |
| X3 | The proxy reads Roo Code's "Exit code: N" from the results it sends to the model; the adapter puts them on its commands in order, all or none (`bench_proxy.py`, `more_agents.py`, `rescore.py`) | Exit 1 → failed, 0 → ok; a retried request is not counted twice; AI IQ's own result format is not read as Roo's | DONE, offline |
| F09 / PHP | The Windows PHP's bundled extensions switched on without touching its php.ini: an extra .ini read through `PHP_INI_SCAN_DIR`, each extension tried alone first (`php_setup.py`, used by `toolchain.py` at every start and by `installer.py` after the PHP install, which keeps the variable for the user) | This PC: 14 extensions added (curl, openssl, zip, intl, gd, sodium, fileinfo, exif, mysqli, pdo_pgsql, sockets, bz2, gettext, xsl), `php -m` 47 modules, `mb_strtoupper` ok | DONE, installed |
| G2 | No change | 0 in 80 runs | CLOSED |
| L3, F13 | Provider: limits are shown per key (M3-4) | Account data is yours | CLOSED for the code |

Still to see in the next live run (the code is in place, these paths did not fire in 80 runs): F01 step limit, G3
ruff `--fix` note, M3-2 "not measured" display, and the live effect of L4 / F05, F02 and F11 on tokens. The next run
should be the r3 suite on 120B and 550B with AI IQ only; the L4 criterion is 120B input back to the r3 level (±10%).

## 19. Final live check (2026-12-12, AI IQ only, the 10 problem tasks)

Runs: `runs/2026-12-12_1916_f3-final-120b` (key 2) and `runs/2026-12-12_1917_f3-final-550b` (key 3), started together.
Tasks: r_cron, h_long_booking, h_java_roman, h_js_wordfreq, h_php_register, r_office_docs, r_web_pdf_report,
r_rate_limiter, r_static_site, r_race_fix. Same 10 tasks from the earlier AI IQ runs side by side:

| 10 tasks | r3 (no fixes) | check 1 | check 2 | **final** |
|---|---:|---:|---:|---:|
| 120B every check passing | 9/10 | 8/10 | 10/10 | **10/10** |
| 120B input | 1.63M | 3.30M | 2.44M | **1.65M** |
| 120B fresh input | 499K | 678K | 527K | **402K** |
| 550B every check passing | 7/10 | 5/10 | 5/10 | **6/10** |
| 550B input | 4.59M | 4.02M | 2.49M | **2.89M** |
| 550B successful requests | 243 | 181 | 139 | **175** |

- **L4 / F05 - CLOSED (verified live):** 120B input is back at the r3 level (+1%, criterion ±10%) with 10/10 tasks
  passing; fresh input 19% below r3. r_cron 711K → 245K, h_php_register 1.17M → 186K, h_java_roman 345K → 30K.
- **L5 - CLOSED (verified live):** 550B r_office_docs 9/9 with make_doc (5/8 in both checks).
- **F09 / PHP - CLOSED (verified live):** h_php_register 13/13 on both models (120B was 12/13 in r3).
- **F02 - CLOSED:** 550B h_java_roman 7/7 (5/7 and 6/7 in the checks), 503K input vs 801K in r3; the locale note did
  not need to fire (the model used an explicit locale).
- **F11 - CLOSED:** first request median 9.5K (120B) and 8.8K (550B); the parts are measured (§4), the rest stays.
- **550B time:** key 3 answered 429 for a large share of 550B's requests while 120B on key 2 had none (h_java_roman: 42
  of 76 requests, 226 s of 490 s waiting; h_long_booking 37 of 80). Run alone, this did not happen (r3: 22 in 20
  tasks). The keys are either limited per model or share one quota (F13); 550B time in this run is not comparable.
- **New engine finding, fixed - L6: "word" read as Microsoft Word.** h_js_wordfreq ("word frequency") made the app
  tell both models "did not find *.docx - make it now"; 120B then made an unasked `wordfreq-report.docx`. The same word
  test opened the document tool group (more tokens) for "keyword", "password" and file names like `report.py`.
  Fix (`checks.py` `WORD_DOC`): Word counts only when named as a file or format (docx / doc, MS Word, "Word
  document / file / format", "as / in / into Word", "Word olarak / dosyası / belgesi", "Word'e"); `report` / `rapor`
  as part of a file name no longer opens the group. Checked on every benchmark prompt (EN and TR): only
  r_web_pdf_report (pdf) and r_office_docs (docx, xlsx) ask for documents.
- **Verifier fixes before this run (from your report of loops):** an UNVERIFIED check (the app's own checker could
  not look: no Pillow / ffprobe, a file too large) no longer counts as "not done"; edit_file blocks applied in order
  are judged together (a later block rewriting an earlier one's text was a FAILED edit). The document check was
  already measured-only (`_soften`); no document check note looped in the 100 AI IQ runs of round 3.
- **550B failures left (model, no engine change):** r_cron self-tests as asserts inside `cronexpr.py` instead of a
  test file, and one hidden case; h_long_booking one hidden case (waitlist promotion); r_web_pdf_report Django 2005 and
  "First Release" (as before); r_static_site no bold / italic / inline code. 120B passes all 10 under the same engine.
- **N2 - 429 waits follow the server, fixed after this run (not yet run live).** NVIDIA's 429 says nothing about
  when (no Retry-After), so the app retried after 2, 4, 8, 10 s and many retries got a 429 again. Now: the error's own
  headers decide first (Retry-After in seconds or as a date, retry-after-ms, x-ratelimit-reset-* of a used-up budget,
  RateLimit-Reset); without them the app waits once until the per-minute window has room (the oldest request of the
  last 60 s leaves it), shows that as a countdown and the same request continues where it stopped. A server-given
  time is no longer stretched by the backoff, and our own estimate never switches the model.
- **Not reached in any run (code in place):** F01 step limit (no run came near it), G3 ruff `--fix` note (no
  fixable ruff finding), M3-2 (every AI IQ run measured), X3 (Roo Code not run in these checks).

## 20. After v1.3.0: a false "last command failed" and a cut git clone (2026-12-12, user's steps export)

Task: research AI IQ 300 on the web and GitHub, write a PDF report with a competitor analysis (120B). The model tried
`git clone --depth 1` for more context; it was killed at 60 s, so the model went on with what web_search / fetch_url
had given, and make_doc wrote a verified 6-page PDF. The app then sent "the last command FAILED ... its output file
does not exist or is broken, fix it" and put "the last command still fails" over the correct answer.

- [x] ~~**U1 - A failed fetch the result does not need kept the task "failed" (Engine, VERIFIED).**~~ A failed command
  was cleared only by a later successful command, and the note claimed a broken output file without looking. Fix:
  a failed command that only fetches material to read (git clone / fetch / pull, gh repo clone / api, curl, wget,
  Invoke-WebRequest, pip download, npm view, svn / hg) in a task that did not ask for the fetch itself
  (`guards.side_fetch`) is cleared when the work is then delivered another way (write_file / edit_file, or a make_doc
  that passed its check). The note no longer claims a broken output file: it asks to fix the command only if the
  result depends on it, or to say in one line why it is not needed.
- [x] ~~**U2 - The model's own short timeout cut a command that was still working (Engine, VERIFIED).**~~ The model
  passed timeout=60; a shallow clone of the repository (41 MB, ~100 s here) was killed. git prints no progress into a
  pipe, and on Windows the drive's free space does not drop while git writes its pack. Fix
  (`process_manager._supervise`, `tree_bytes`): a model-chosen limit is soft; a command still writing into its
  folder or printing gets 15 s more at a time, up to the app's command limit (300 s). A silent idle command still
  ends at the model's limit. Measured: the same clone with timeout 60 now ends with exit 0 after 108 s; an idle
  sleeper with timeout 8 ends at 8 s.
