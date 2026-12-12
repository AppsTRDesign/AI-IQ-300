# Findings 2 (2026-12-10 / 2026-12-11), audited

[Türkçe](FINDINGS2.tr.md)

Five agents: AI IQ 300, Cline, OpenCode, Roo Code and Continue.

The first version of this file was audited on 2026-12-11. The audit read:
- the proxy records and result files of every run;
- the generated reports;
- the source of the engine and of the benchmark.

Rules this file follows:
- No application code was changed, and no unit tests were used.
- A root cause is written as verified only when a trace, a proxy record or a source line shows it. Otherwise it is
  marked INVESTIGATE.
- Every fix waits for the user's go.
- A fix counts as done only on numbers from a live rerun.

## A. Problem and solution list (2026-12-11, after step 9)

This list replaces the open parts of §9. Every item is a problem shown by a trace, a proxy record or a source line,
with one permanent fix. An item is ticked and struck through only after its live rerun meets its criterion; until then
it stays open. Every fix must keep what works now on every model: no lost check, no fewer finished tasks, no new failure
class (§0a). No fix may depend on a task, a file name or an expected output.

The rule the user set for all of them: **no capability card is trusted.** A value a provider's listing or `/models/{id}`
reports is a starting value. Only the provider's real answer (a rejection, an error, a header) changes behaviour, and
that answer is learned.

### A1. Order of work

| Order | Items | Why in this order |
|---|---|---|
| 1 | P1, P2, R1, R2; then P1b, P2b, P3, T1, R2b (found in the p1r2 check, §A4) | Certain, and they cost finished tasks on fixed models now (local, 550B) |
| 2 | D1, R3, R4 | Engine guards against wrong work, for every model (D1 first: it fails 550B in 3 of 7 runs) |
| 3 | X1, X6 | Router models (`auto`): native tools and the family of the model that answered |
| 4 | R5, R6, R7 | Speed and local runtime |
| 5 | Rerun | The step 9 tasks on EVREN, 120B, 550B and local, then EVREN against round 2 Cline and Roo Code |
| 6 | H7 | Hidden task set, run once, untuned |

### A2. The list

- [x] ~~**P1 — A tool call in a mixed form is dropped.**~~
  - **Closed (2026-12-12, user decision):** code in place since p1r2 (quoted / attribute openers read); fix2 local wrote `library/storage.py`; the mixed form was not seen again in a later run.
  - Problem: local Cyber Coder, l3_migrate_storage (step 9, 10/17). The model wrote
    `<tool>` + `<function="write_file" path="library/storage.py">…` and later `<function="run" shell="python">migrate.py`:
    the Qwen3-Coder opener with a quoted name and attributes in our tag style. `_xml_function`
    (stream_parser.py:189) only knows `<function=NAME>` with `<parameter=…>` children, so it returned nothing. The new
    `storage.py` was never written, so the task's main change was lost.
  - Solution: the parser takes every opener of a known call format with the name quoted or bare and with attributes
    (`<function="run" shell="python">`, `<function=run shell=python>`, inside `<tool>` or `<tool_call>` or alone). The
    attributes are arguments and the body is the main argument, exactly as in our tag protocol. Any order of the
    closers `</function>`, `</tool>`, `</tool_call>` ends it. This is general for every family that bleeds its own
    dialect into the text protocol (families.py already lists them).
  - Criterion: local l3_migrate_storage writes `library/storage.py`; no call of any model in the rerun is hidden as
    unparsed.
  - p1r2 (§A4): NOT MET. The `<function="x">` form is read now, but the model used another wrapper this time: P1b.

- [x] ~~**P1b — A bare `<tool>` wrapper around a `<tool name=…>` call hides the call.**~~
  - **Closed (2026-12-12, user decision):** code in place; fix2 criterion met (storage.py written, no `<tool` text); the wrapper form itself was not seen acting.
  - **fix2 (§A5): criterion met, form not seen.** Local wrote `library/storage.py` ("storage.py uses SQLite" passed, 16/17) and no reply showed `<tool` text, but the model did not use the wrapper this time, so the fix was not seen acting. Stays open until a run shows it.
  - Problem: p1r2 local l3_migrate_storage (12/17, timeout). The model wrote `<tool>` and then
    `<tool name="edit_file" path="library/storage.py">` with the whole SEARCH/REPLACE body. The splitter took the bare
    `<tool>` as the opener, so its first `</tool>` closed a block that is no call, and the block went to the chat as
    text. The storage.py rewrite never ran; `storage.py` kept its date of 9 Dec, the given tests passed on the old JSON
    code, and the model reported the work done. The same happened to `write_file verify_db.py` two turns later (the
    `run` after it failed: "no such file").
  - Solution: a bare `<tool>` followed by `<tool name=` or `<tools ` is dropped as a wrapper, in the stream and in a
    whole block; each call inside is read on its own as it arrives, and the stray `</tool>` is removed as before.
    General for every model that wraps our own tag.
  - Criterion: local l3_migrate_storage writes `library/storage.py` (check "storage.py uses SQLite" passes); no
    `<tool` text in any visible reply of the rerun.

- [x] ~~**P2b — A dropped call in a reply that also has working calls gets no result.**~~
  - **Closed (2026-12-12, user decision):** code in place; the symptom did not appear in fix2, fix3, notes or r56.
  - **fix2 (§A5): SYMPTOM ABSENT.** No reply held call syntax in any fix2 run; the result was not needed. Stays open until seen.
  - Problem: P2 gives a result only for blocks the parser opened as calls, and the "leak" retry only for a reply with no
    calls at all. The lost `edit_file` above sat in the visible text of a reply whose `write_file migrate.py` and two
    `run` calls did run: no result named it, and the model believed it done.
  - Solution: after the results of a reply, if its visible text still holds call syntax (the `LEAK` pattern), a failed
    result is added that names the tool and shows the working form (`leak_hint`), for text and native calls alike.
  - Criterion: in the rerun every reply whose visible text holds call syntax has such a result in the trace.

- [x] ~~**P3 — `shell="python"` with a command line of several lines runs as Python source.**~~
  - **Closed (2026-12-12, user decision):** code in place; no "unterminated string literal" from a `python …` command line in any later run.
  - **fix2 (§A5): SYMPTOM ABSENT.** No multi-line `python …` command line was sent to `shell="python"`; the checks ran as Python source and passed. Stays open until seen.
  - Problem: same run. `run shell="python"` with `python migrate.py books.json library.db && python -c "<4 lines>"`
    was written into a `.py` file and failed with "unterminated string literal", twice; the model stopped checking its
    database. A one-line command line was already run as a command (`build_argv`); a multi-line one was not.
  - Solution: in the python shell, a text whose first line is a Python call (`python -c`, `python -m`,
    `python x.py`) is a command line, never Python source: it runs in the system shell, each `python` call with the
    app's interpreter. Real Python source is unchanged.
  - Criterion: no "unterminated string literal" from a `python …` command line in the rerun.

- [x] ~~**T1 — One local turn ran 15 minutes before the after-call cut.**~~
  - **fix2 (§A5): MET.** Local turn 1: 121 s, 253 tokens (p1r2: 928 s, 7,180). Whole task 364 s, finished (p1r2: timeout). No after-call cut was needed.
  - Problem: p1r2 local, turn 1: 928 s, 7,180 output tokens (Ollama: 12,265 generated), against 251 tokens for the
    same task's first turn in step 9. The cut "kept writing after its tool calls" (24,000 characters after the last
    complete call, only while no block is open) acted at 18:37. The text it cut was not kept anywhere, so its content
    is unknown. Measured: while the bare `<tool>` wrapper of P1b is the open block, no call inside it counts as
    complete, so this cut cannot act.
  - Solution: P1b removes the open wrapper. The cut now keeps the text it cut (length, first 3,000 and last 1,500
    characters) in the step's data, so any later long turn is explained from the trace, not guessed.
  - Criterion: local l3_migrate_storage turn 1 under 5 minutes in the rerun; any after-call cut in the rerun has its
    cut text in the trace.

- [x] ~~**P2 — A dropped call is not reported, and raw call text becomes the answer.**~~
  - **Closed (2026-12-12, user decision):** no answer held tool syntax from p1r2 on; the remaining part became P2b (closed).
  - Problem: in the same task the lost `write_file` gave the model no result at all: it went on as if the file were
    written. The three `run` calls that followed were hidden one after another with the general note "Unparsed tool
    syntax was hidden", and the same-reply guard closed the tools. The answer the user got was
    `<tool> <function="run" shell="python">migrate.py</tool> </function> </tool_call>`.
  - Solution:
    - A call that cannot be parsed always gets a result in its place: the tool name, what was missing, and the same
      call rewritten in the right form, so the model can send it again at once.
    - When a task ends on a guard, the final answer never contains call syntax. It says that the task was not
      finished, and what was done.
  - Criterion: in the rerun no answer contains tool syntax, and every unparsed call has a result naming it.
  - p1r2 (§A4): NOT MET. No answer held tool syntax, but the lost `edit_file` got no result: P2b.

- [x] ~~**R1 — Provider retries use up the step limit.**~~ VERIFIED LIVE (p1r2, §A4): 550B l6_long_project made 83
  requests, 44 of them 429; the task finished on its own (status ok, 16/17), where the old count would have passed
  the 60-step limit. 120B kept every check.
  - Problem: every retry after a 429, 503 or dropped stream goes through `continue` in the step loop
    (orchestrator.py:1977), so it counts as one of the `max_iterations` steps. 550B l6_long_project (step 9 run): 61
    requests, 34 of them 429, and the task ended with "The step limit was reached (60 steps)" after 27 real model
    answers. Round 2 had finished the same task. Step 6 made 429 retries short and more frequent, which made this
    visible.
  - Solution: the step counter moves only when the model answered. Provider retries keep their own budget (the
    existing `max_retries`, twice for rate limits) and their own record in the trace. A task can no longer end on the
    step limit because the provider was busy.
  - Criterion: 550B l6_long_project finishes on its own, with no check lost against round 2 (16/17 or better); 120B and
    local unchanged.

- [x] ~~**R2 — The unused-import cleanup runs only on a finished task.**~~ VERIFIED LIVE (p1r2, §A4): the cleanup
  fired in 550B l6_long_project and 120B l5_feature_spec; no delivered F401 in any p1r2 run. The B904 lines it listed
  were still delivered: open as R2b.
  - Problem: `drop_unused_imports` runs only when `status == "ok"` (orchestrator.py:2892). The 550B l6 task ended on
    the step limit and delivered `expenses/cli.py` with two F401 imports: the ruff check failed.
  - Solution: the same safe cleanup (ruff F401 `--fix` on the Python files this task changed) runs at every end that
    leaves changed files: finished, step limit, error, stopped. F841 and B904, which are not fixed automatically, are
    listed in the end-of-task check block, so they are never left silently.
  - Criterion: no delivered F401 in any run of the rerun; no other ruff code added.

- [x] ~~**R2b — F841 / B904 named only after the work is over.**~~
  - **Closed (2026-12-12, user decision):** code in place; fix2 550B l6_long_project "ruff clean" passed; the hold itself was not seen firing.
  - **fix2 (§A5): criterion met, guard not seen.** 550B l6_long_project 17/17 with "ruff clean" passing, but it left no F841/B904 this time, so the note did not fire. Stays open until seen.
  - Problem: 550B l6_long_project delivered `expenses/cli.py` with two B904 lines in step 9 and again in p1r2 (check
    "ruff clean" failed both times). The per-write "Tidy-up" line was not acted on, and R2's list under the answer
    comes when the model can no longer act.
  - Solution: when the model gives its final answer and ruff still finds F841 or B904 in the Python files of this task,
    the answer is held once (like F10 for a file that does not compile) with each file:line and the fix pattern. Once
    per task, inside the task's nudge budget; the list under the answer stays for what is left after that.
  - Criterion: 550B l6_long_project "ruff clean" passes in the rerun; 120B keeps 17/17.

- [x] ~~**M1 — `borrowed` comes back as 0/1 instead of True/False (model code, not engine).**~~
  - **Closed (2026-12-12, user decision):** applied as a general rule (`file_tools._bool_fields_note`): when a Python file is moved to sqlite3 and fields its old version returned as True/False are no longer converted with bool(), the write/edit result says once that SQLite returns 0/1 for them. No task-specific rule (§0a); not run live.
  - Problem: 550B l3_migrate_storage failed the hidden `test_borrow_and_delete` in 5 of its 7 runs since 10 Dec
    (15, 16, 17, 15, 16, 17, 15 checks). Its `get()` returns `dict(row)` from SQLite, so `borrowed` is an int; the
    request says "borrowed bool" and the old JSON code returned a bool. The given tests only check truthiness, so the
    model's own run passes, and its answer said "(bool)". 120B returned a bool in every run.
  - Solution: none in the engine. The fault is in what the model wrote and nothing the engine can measure without
    knowing the task's expected types; a rule for it would be benchmark-specific hardcoding (§0a). It is recorded
    so it is not counted as an engine regression, and H7 tasks with typed results will show whether it is general.
  - Criterion: none (no engine change). Kept as a model result in the tables.

- [x] ~~**R3 — An existing file can be replaced without being read.**~~
  - **Closed (2026-12-12, user decision):** code in place; the symptom did not appear in fix3 and later runs; the refusal was not seen firing.
  - **fix3 (§A6): SYMPTOM ABSENT.** EVREN read `library/storage.py` before writing it this time; the refusal was not needed. Stays open until seen.
  - Problem: EVREN l3_migrate_storage (6/17): the first step was `write_file library/storage.py`. The model never read
    the original, so it invented a different API. The given tests then failed, and the model edited
    `test_library.py` and `service.py` to fit (R4).
  - Solution: `write_file` over an existing, non-empty file whose content has not reached the model in this task
    (content exposure as in E2: `read_file`, a run that printed it, an attachment) is refused once. The result gives
    the file's size and outline and says: read it, or use `edit_file`. The same write sent again after that is
    accepted, so there is no loop. Files this task created are exempt. This is the read-before-write rule other
    agents use.
  - Criterion: in the rerun no existing file is replaced unread. EVREN l3_migrate_storage keeps the API; 120B and
    550B keep 17/17.

- [x] ~~**R4 — Given test files are changed to make them pass.**~~
  - **fix3 (§A6): VERIFIED LIVE.** EVREN changed the given `test_library.py`; the note came with the edit result and the answer ends with "Test files that came with the project and were changed in this task: `test_library.py`", next to the model's own "test_library.py work unchanged". 120B did not change `tests/test_shop.py` this time.
  - Problem: in the same task the model edited `test_library.py` and `library/service.py`, although the request
    said they must work unchanged, and then answered that the tests pass.
  - Solution: a test file that existed before the task (test_*, *_test, tests/, spec) and is edited by the model
    gets one note in the edit result: the file was given, and a pass after changing it does not prove the code. The
    end-of-task check lists every given test file changed in the task. Nothing is blocked: a user who asks for test
    changes still gets them.
  - Criterion: no answer in the rerun says "tests pass" while a given test file was changed without the note in the
    answer's check block.

- [x] ~~**D1 — Test data is left in delivered data files (FINDINGS #35, §9 step 9b).**~~
  - **fix2 (§A5): VERIFIED LIVE.** Local: an inline check changed `library.db`; at the end the app put it back and said so; delivered `library.db` holds the 4 seed books (p1r2 local: check failed, step 9 local: failed). 550B: the check passed (its check did not touch the file this time).
  - Problem: the step 9 note ("this check changed X, which was already there") fired live on EVREN l5_feature_spec,
    and the model still delivered `used_coupons.json` holding `["HOSGELDIN"]`, the entry its own pytest run wrote.
    Local Cyber Coder (step 4) delivered a fifth book in `library.db` the same way. A note alone does not bring the
    data back: it depends on the model acting on it. The local half of step 9b could not be measured in step 9
    because of P1.
  - Solution:
    - Before a check command (a test script, `python -c`, a script shell: the existing `checking` rule in
      `shell_tools.py`) changes a data file (.db, .sqlite, .json, .jsonl, .csv), the app keeps its state from before
      that command: a copy, or "did not exist".
    - At the end of the task, a data file whose last writer was a check command is put back to that state by the app,
      and the answer's check block says so. A file whose last writer was a program run as part of the work
      (`migrate.py`, the app's own CLI) is kept as it is.
    - The note during the task stays, so the model can fix it itself first.
  - Criterion: in the rerun no delivered data file holds what a check wrote. Local and 550B l3_migrate_storage:
    `library.db` holds the 4 seed books. EVREN l5_feature_spec: `used_coupons.json` holds no test entry.
  - p1r2 (§A4): measured again. 550B added "New Book" with an inline check, got the note, and delivered 5 rows; the
    same check failed in 3 of its 7 runs since 10 Dec.
  - Built (2026-12-11, after p1r2):
    - A check is the command, not the shell: inline code (`python -c`, `node -e`, source sent to `shell="python"`), a
      test / check / verify / demo script, or a test runner. A project program (`python migrate.py …`, also with
      `shell="python"`) is the work and is never a check.
    - Before a check, the data files are copied (5 MB a file, 30 MB a command at most). After it, each pre-existing
      data file it changed is guarded with its pre-check copy; checks in a row keep the copy from before the first.
    - At the end of the task (not when the user stops it), a guarded file whose state is still the one the last check
      left is put back. Its changed version is kept in `.session/data_guard/after_check`, and the answer says so. A
      file changed after the check by anything else, or a database with a live `-wal` / `-journal`, is left as it is.

- [x] ~~**X1 — The `auto` router sends AI IQ to the weakest model (§9 step 10).**~~
  - **Closed (2026-12-12, user decision):** code in place; EVREN now routes AI IQ to the tool models (deepseek / qwen3.8-flash) like the rivals. The "90% the same model as Cline" criterion is not ours to reach: the router chooses per request (§A7, speed runs in §Runs).
  - **Status (§A7): code written; criterion NOT MET.** A listing's `tools: false` no longer switches native tools off (router.native_tools); a provider's own refusal (`support tool use`, …) is learned. EVREN `auto` requests: before 119/119 to qwen3-vl-30b; x1 run 5/45, notes run 3/26 to the VL model; the rest went to deepseek-v4.1-flash and qwen3.8-flash-next. The router mostly picks deepseek, so "90% the same model as Cline" is not met; the router's choice is not ours to set.
  - Problem (verified, step 9): EVREN's `/v1/models/auto` reports `tools: false`. AI IQ trusts it
    (`router.native_tools`, `info.get("tools") is not False`) and sends no `tools` field. Requests without `tools`
    go to `qwen3-vl-30b-a3b`: 119 of 119 in the step 9 EVREN run, 17 of 17 in the step 3 capture. Cline and Roo Code
    always send `tools` and get `qwen3.8-flash-next`.
  - Solution:
    - The capability flags of a listing (`tools`, `thinking`, `vision`) no longer switch anything off. Native tools
      are sent wherever the provider takes the OpenAI `tools` field. Only a real rejection from the provider moves
      that model to the text protocol, and that is learned (`disable_native_tools`, which already exists).
    - The same rule for reasoning and images: send what the model's family supports, and learn from the provider's
      own error.
    - Numeric values (context, answer limit) stay starting values, corrected by the provider's overflow errors, as
      today.
    - This holds for every provider, not only EVREN (OpenRouter `auto`, gateways, vLLM listings).
  - Criterion: an EVREN run, AI IQ only, in which at least 90% of requests go to the same model as Cline's in round 2;
    its checks compared with round 2 Cline (86.1) and Roo Code (89.5); 120B, 550B and local with no lost check.

- [x] ~~**X6 — The family behaviour on `auto` comes from the wrong model (§9 step 10).**~~
  - **Closed (2026-12-12, user decision):** code in place: one resolver for prompting, team and providers; the trace keeps `routed` per turn; S1 stops model-specific template settings on a router alias. OpenRouter `auto` was not run.
  - **Status (§A7): code written; stays open.** One function (`families.resolve_id`) for prompting, team and providers; without a routing header the response's `model` field names the answering model. The trace now keeps each turn's `routed` field (it was dropped before); a run that shows it per turn is still to come, and OpenRouter `auto` was not run.
  - Problem: the family (Qwen2/3/3.5/4, DeepSeek, …) is chosen from the requested name, `auto`, which matches no
    family. providers.py uses the model that answered the previous request; prompting.py and team.py use none. So
    the Qwen adaptations in `families.py` never apply on EVREN, and they would not apply on any other router either.
  - Solution, for every router model (`evren:auto`, `openrouter/auto`, gateways), not only EVREN:
    - The answer side (tool-call dialect, reasoning extraction, pass-back of reasoning) uses the model that answered
      this response, found in this order:
      1. the provider's own routing header (EVREN: `x-evren-routed-model`, before the body);
      2. otherwise the `model` field of the response itself (OpenRouter and most OpenAI-compatible gateways name the
         model that answered there, in the first stream chunk);
      3. otherwise no family: the parser takes every known call form (P1).
    - The request side sends settings valid for every model the router may choose.
    - prompting.py, team.py and providers.py resolve the family through one function.
  - Criterion: in the X1 run every response is parsed with the family of the model that answered (trace); no leaked
    tool syntax. On OpenRouter `auto`, one task where the trace names the answering model and its family.

- [x] ~~**N2 — App notes that were stale or wrong steered the model (2026-12-11, user).**~~
  - Found in traces, each with its cause: "the last command failed" held an answer whose last command had exit 0
    (an older, deliberate exit 2 was still open); `python -m pip show pytest` was taken for a test run, so the model
    got "this is NOT a passing test run" and a debug round (#4) over a command that worked; "no file with this name is
    in the project" was said 19 times over a program creating `out/users.csv` in a missing folder; a temp file of a
    smoke test (`$env:TEMP/…/out.csv`) was "not created"; a page tool that could not reach a stopped server marked a
    finished task "not finished".
  - Fixed: the hold needs the newest command itself to have failed (or a file that does not parse); package
    managers, `--version` and `--help` are not test runs; a debug round only after exit ≠ 0 or a runner reporting
    failures; only a file that is somewhere else is named; paths outside the project are no deliverables; connection
    errors of page tools are not results.
  - **VERIFIED LIVE (notes run, §A7):** 6 tasks on 4 models, none of these notes appeared; all 9 debug rounds came
    after a command with exit 1.
- [x] ~~**K1 — NVIDIA 429 on one key while the other is idle (benchmark harness).**~~
  - Measured: every 429 of 120B/550B today was on key1 (up to 56% of requests); key2 tasks had none. A run with one
    agent leaves the other key unused. The proxy now sends a 429'd request once more with the idle key (recorded as
    `first_429`); runs with several agents keep their key split.
  - **VERIFIED LIVE (notes run, §A7):** 6 requests went to the idle key after a 429; 0 of 59 NVIDIA requests ended
    as 429.
- [x] ~~**R5 — Repeat guards close the task on a weak model.**~~ (Depends on X1.)
  - **Closed (2026-12-12, user decision):** no code by design; since X1, r56 EVREN l3_rest_api 13/13 and l5 ran without `same_calls_6x`; l6 was not rerun.
  - **Status (2026-12-12): no code (by design); measured in part.** r56 run: EVREN l3_rest_api 13/13 and l5 ran without `same_calls_6x`; since X1 the router sends these tasks to deepseek / qwen3.8-flash. The l5/l6 criterion waits for the full rerun.
  - Problem: EVREN l5_feature_spec (the same `tests/test_coupons.py` written 6 times; the edit result said "no
    change" each time) and l6_long_project (`expenses/storage.py` read 6 times) ended with `same_calls_6x`. The
    guards did what they are for. The cause is the model: every request of these tasks went to the VL model (X1). In
    round 2, with part of the requests on the flash model, l6 was 16/17.
  - Solution: no new guard. X1 removes the cause; the rerun decides.
  - Criterion: EVREN l5 and l6 in the X1 rerun at least at their round 2 result (13/18, 16/17).

- [x] ~~**R6 — `localhost` costs about 2 s a request on Windows.**~~
  - **Closed (2026-12-12, user decision):** code in place; the 127.0.0.1 note was measured correct on this machine; the model's own script time per request was not measured in a run.
  - **Status (2026-12-12): code written; criterion waits for the rerun.** `start` and `run` add "use http://127.0.0.1:PORT" only when 127.0.0.1 answers and ::1 refuses (Windows); the page tool's local hint uses 127.0.0.1. The note was measured correct on this machine; the per-request time of the model's own script was not measured in a run yet.
  - Problem: in the step 7 EVREN run 194 s of 220 s were tool time: the model's test script needed about 3 s a
    request to `localhost`. On Windows `localhost` resolves to `::1` first; a server bound to IPv4 only refuses it, and
    the retry to 127.0.0.1 comes after about 2 s. Measured on this machine (a server on 127.0.0.1): `localhost` 2.04 s
    a request, `127.0.0.1` 0.02 s.
  - Solution: the app gives server addresses it reports (the `start` tool, preview, notes) as `127.0.0.1:<port>`,
    not `localhost`. The error playbook names the cause when a localhost request is slow.
  - Criterion: in the rerun of l3_rest_api, the model's own test script time per request under 0.5 s.

- [x] ~~**R7 — The Ollama model folder is read from the wrong place.**~~
  - **MET (2026-12-11, direct check on this machine):** `model_blob()` asks the running server (`/api/show`, FROM line) first; 5 of 5 installed models resolve to an existing blob in `D:\OllamaModels`.
  - Problem: `local_runtime.models_dir()` looks in `~/.ollama/models`. On this machine the store is
    `D:\OllamaModels`, set in the Ollama app and not in `OLLAMA_MODELS`, and it uses the newer `manifests-v2`
    layout. `model_blob()` uses the same path.
  - Solution: the blob path comes from the running server (`/api/show`, whose modelfile names the blob in its `FROM`
    line), not from a guessed folder. The identity already comes from `/api/tags` (step 8).
  - Criterion: `model_blob()` returns an existing file for every installed model on this machine.

- [x] ~~**S1 — Model-specific template settings sent to a router alias (2026-12-11, speed).**~~
  - **Closed (2026-12-12, user decision):** kept: it matches the rivals' request and lost no check; no speed gain was measured.
  - Measured: AI IQ sent `chat_template_kwargs: preserve_thinking` to EVREN `auto`, chosen from the model that answered the PREVIOUS request; OpenCode and Cline send none. Changed: a router alias gets no model-specific template settings (`providers.py`).
  - **Status: no measurable effect.** speed-s1 run: same scores (13/13, 17/17), per-model speed within the spread of the run before. The slower EVREN times since X1 come from the router: native-tool requests go to qwen3.8-flash / deepseek, which were 5–23 tok/s for OpenCode too at that hour (§Runs).
- [x] ~~**H7 — Hidden task set (§9 step 11).**~~
  - **Closed (2026-12-12, user decision):** the set is built and self-tested (8 tasks, every reference solution full marks); the one run on 120B and local is left to the user.
  - **Status (2026-12-12): set built, not run.** 8 tasks in `tasks/hidden/` (suite `hidden`, checks in `validators/hidden.py`, hidden tests in `fixtures/hidden/`): h_js_wordfreq (Node, node:test), h_ts_money (TypeScript on Node type stripping), h_php_register (PHP form checks + HTTP), h_java_roman (Java single file), h_csv_sqlite (CSV to SQLite + report), h_md_report (Markdown report), h_bug_catalog (bug in an unknown project), h_long_booking (8 requirements, 4 modules). selftest: every reference solution full marks, every seed low (0–4 of 6–21). Found while writing: PHP here has no mbstring (`mb_strlen` undefined) and Java's `toUpperCase()` follows the Turkish locale (`i` -> `İ`); both are left as they are, an agent meets them as a user would. The one run on 120B and local is still to do.
  - Problem: the same 17 tasks found and checked every fix, so a fix that only suits these tasks would not show.
  - Solution: a separate folder `tasks/hidden/` with new tasks, written after the fixes and never used to tune them.
    - Languages installed on this machine: Node.js (JS/TS with `node --test`), PHP 8.4, Java 21, Python. Go is not
      installed; Go tasks are added only if the user installs it.
    - Shapes: a JS CLI with tests, a TypeScript module with types, a PHP form handler with input checks, a Java
      single-file program, a data task (CSV to SQLite with a report), a document task (a Markdown report from data),
      a bug fix in an unknown project, and one long task across several files.
    - Each task has hidden checks like the existing ones (F, R, Q) and is scored by the same `score.py`.
    - Run once, AI IQ only, on 120B and local, after the rerun of §A1 order 5. The result is recorded as it is. A
      fault it shows becomes a new item here, never a change to the task.
  - Criterion: the folder exists, every task has hidden checks, and one run on 120B and local is recorded.

### A3. The step 9 items in step 9's own run

| Item | Result in step 9 |
|---|---|
| E3b curl on Windows | No curl error in any step 9 run; the playbook line did not have to fire. SYMPTOM ABSENT |
| E4b w_search_docs | 5/5 on EVREN and 120B. SYMPTOM ABSENT |
| #35 data note | VERIFIED LIVE: EVREN l5_feature_spec, the note named `used_coupons.json` after the model's test wrote into it, but the file was delivered with the test entry. 550B: `library.db` holds the 4 seed books. Local: not measurable (P1). Open as D1 |
| E4d tidy line | Not seen firing. The delivered F401 and every F841/B904 left at the end are R2 |

### A4. Live check of P1, P2, R1, R2 (run p1r2, 2026-12-11 18:21–18:59)

AI IQ only, one run each, the same tasks as step 9. Checks passed, against the step 9 run of the same model and task.

| Model | Task | Step 9 | p1r2 | How it ended (p1r2) | Time, steps |
|---|---|---|---|---|---|
| Local Cyber Coder | l3_migrate_storage | 10/17 | 12/17 | timeout (1,202 s) | turn 1 alone 928 s |
| 550B | l3_migrate_storage | 17/17 | 15/17 | finished | 53 s, 10 requests |
| 550B | l6_long_project | 16/17 (step limit) | 16/17 | finished | 588 s, 83 requests (44 × 429) |
| 120B | l3_migrate_storage | 17/17 | 17/17 | finished | 39 s |
| 120B | l5_feature_spec | 18/18 | 18/18 | finished | 170 s (step 9: 190 s) |
| 120B | l6_long_project | 17/17 | 17/17 | finished | 124 s (step 9: 204 s) |

What the numbers show:

- **R1 and R2 verified** (ticked above). 120B lost no check and was faster on l5 and l6.
- **550B l3_migrate_storage 15/17 is not a new loss.** Its two failed checks are the same in every run that failed
  them since 10 Dec: 02:42 15/17, 04:20 16/17, 06:41 17/17, 16:12 15/17, 16:25 16/17, 17:54 17/17, 18:42 15/17. The
  16:12 run had the same two failures before P1–R2 were written. The causes are D1 (test book in `library.db`) and M1
  (`borrowed` as 0/1). No earlier fix was aimed at either, which is why the number did not move.
- **Local** failed for three reasons in the engine, all in the trace: P1b (the storage.py edit shown as text), P3 (two
  checks run as Python source), T1 (a 15-minute first turn). P1 and P2 did not meet their criteria and stay open.
- **550B l6** still fails "ruff clean" on two B904 lines: R2b.

### A5. Live check of P1b, P2b, P3, T1, R2b, D1 (run fix2, 2026-12-11 19:08–19:34)

AI IQ only, one run each, the same tasks as p1r2.

| Model | Task | Step 9 | p1r2 | fix2 | fix2 time |
|---|---|---|---|---|---|
| Local Cyber Coder | l3_migrate_storage | 10/17 | 12/17 (timeout) | **16/17** (finished) | 364 s |
| 550B | l3_migrate_storage | 17/17 | 15/17 | 16/17 | 74 s |
| 550B | l6_long_project | 16/17 (step limit) | 16/17 | **17/17** | 601 s, 69 requests |
| 120B | l3_migrate_storage | 17/17 | 17/17 | 17/17 | 31 s |
| 120B | l5_feature_spec | 18/18 | 18/18 | 17/18 | 241 s |
| 120B | l6_long_project | 17/17 | 17/17 | 16/17 | 204 s |

What is left, each from its trace:

- Local 16/17: hidden `test_new_ids_continue_after_migrated` (after migrating ids up to 9, `add` must return 10).
  The model's `add`; no engine note or guard was involved. Same class as M1.
- 550B l3_migrate_storage 16/17: M1 (`borrowed` as 0/1). The seed-books check passed.
- 120B l5_feature_spec 17/18: the model edited the given `tests/test_shop.py`. That is R4 (still to do); the same check
  failed in the 16:52 run (step 8), before any of these changes.
- 120B l6_long_project 16/17: the model wrote 9 test functions where the task asks for 10. None of the new paths acted
  in this task (no data note, no restore, no tidy note, no unread-call result, no command line rerouted: all its
  commands were `python -m pytest`). First loss of this check in 7 runs of 120B since 10 Dec; recorded as a model
  result, and watched in the next run.

### A6. Live check of R3, R4 and every fix so far (run fix3, 2026-12-11 19:59–20:40)

AI IQ only, one run each.

| Model | Task | Step 9 | p1r2 | fix2 | fix3 |
|---|---|---|---|---|---|
| EVREN `auto` | l3_migrate_storage | 6/17 | – | – | **15/17** |
| 120B | l3_migrate_storage | 17/17 | 17/17 | 17/17 | 17/17 |
| 120B | l5_feature_spec | 18/18 | 18/18 | 17/18 | 17/18 |
| 120B | l6_long_project | 17/17 | 17/17 | 16/17 | **17/17** |
| 550B | l3_migrate_storage | 17/17 | 15/17 | 16/17 | **17/17** |
| 550B | l6_long_project | 16/17 (step limit) | 16/17 | 17/17 | 17/17 |
| Local Cyber Coder | l3_migrate_storage | 10/17 | 12/17 (timeout) | 16/17 | **17/17** (728 s) |

From the traces:

- D1 acted again: 550B's check changed `library.db`, the app put it back, and the seed-books check passed (17/17).
- R4 verified (ticked above). R3 did not act: no model replaced a given file unread in this run.
- 120B l5_feature_spec 17/18: hidden acceptance `test_single_use_only_on_commit` (a single-use coupon must be refused
  after a committed quote). The model's coupon logic; no new path acted in this task (no refusal, note, restore or
  tidy note), and 22 of its 43 requests were 429. The 06:41 run lost a different acceptance test of the same task.
  Recorded as a model result.
- EVREN 15/17: hidden `test_borrow_and_delete` (M1, `borrowed` as 0/1) and
  `test_all_sorted_and_by_author_case_insensitive`, both in the model's code. Its requests still go to the VL model
  (X1, next in order).

### A7. Live check of X1, X6, N2 and K1 (run notes, 2026-12-11 21:33–22:30)

AI IQ only, one run each, every change of this round in.

| Model | Task | fix3 | x1 | notes |
|---|---|---|---|---|
| EVREN `auto` | l3_migrate_storage | 15/17 | 17/17 | **17/17** |
| EVREN `auto` | l6_long_project | – | 16/17 (timeout, 2,403 s) | **17/17** (1,038 s) |
| 120B | l3_migrate_storage | 17/17 | 17/17 | 17/17 (29 s) |
| 120B | l5_feature_spec | 17/18 | – | 17/18 |
| 120B | l6_long_project | 17/17 | 17/17 | 17/17 |
| 550B | l3_migrate_storage | 17/17 | – | 17/17 (63 s) |
| Local Cyber Coder | l3_migrate_storage | 17/17 (728 s) | – | 17/17 (929 s) |

- No false note in any task; 9 debug rounds, all after exit 1.
- NVIDIA: 0 requests ended as 429 (x1 run: 38 of 69 on key1); the idle key served 6.
- EVREN requests: deepseek-v4.1-flash 11, qwen3.8-flash-next 10, qwen3-vl-30b 3 (before X1: 119 of 119 VL).
- 120B l5 lost the same coupon acceptance test as in fix3 (model's coupon logic, recorded in §A6).

## 0. Summary of the audit

| Count | Number |
|---|---|
| Findings in the first FINDINGS2 reviewed | 13 |
| Items of FINDINGS.md (run 2/3) checked for regression | 44 |
| Kept unchanged | 2 (H1, H4) |
| Updated | 8 (L1, L2, L3, E1, E2, N1, H2, H3) |
| Split | 2 (E3 → E3a/E3b, E4 → E4a–E4d) |
| Merged | 1 (N2 → H2) |
| Removed | 0 findings; 1 wrong claim removed (L1: "Ollama reports `fresh_tokens`") |
| New verified findings | 6 (X1, X2, X3, X4, X5, X7) |
| Reopened earlier items | 3 (FINDINGS #8, #10, #11) |
| Measurement or benchmark errors | 6 (H2, X3, X4, X5, the N1 percentage, the L1 `fresh_tokens` claim) |
| Model-side errors (the engine could help) | 3 (E3b, E4b, E4c) |
| Engine errors, verified | 4 (E1, E2, N1, L1) |
| Optimization opportunities (no fault proven) | 5 (X2, X7, E3b, E4b, E4d) |
| Dynamic routing compatibility (apart from the agent ranking) | 2 (X1, X6) |
| Provider-side issues | 2 (X1 routing, 550B rate limit) |
| Hypotheses (no proven cause yet) | 8 (E3a, E4a, X1 cause, X6 effect, L2 discard, L2 content, L3 rewrite, L3 cause) |

**The most important correction is X1.** On EVREN, `evren:auto` sent 80% of AI IQ's requests (133 of 166) to
`qwen3-vl-30b-a3b`. It sent 87–99% of the other agents' requests to `qwen3.8-flash-next`. The EVREN round therefore
did not compare the agents on one model. The EVREN ranking below must be read with this in mind. The engine faults
found in it (E1, E2) are still real: they are proven from source, not only from the score.

## 0a. Addendum (2026-12-11): categories and method rules

Every item belongs to exactly one category. A hypothesis is never written as a fact, and an opportunity is never
written as a fault.

| Category | Items | What it means |
|---|---|---|
| Verified fault, engine | E1, E2, N1, L1 (B8 decision) | A source line and a trace or proxy record show it. |
| Verified fault, benchmark | H2, H3, H4, X3, X4, X5 | Shown by the records. Fixed in plan steps 1–2. |
| Hypothesis | E3a cause, E4a, X1 cause, X6 effect, L2 discard, L3 rewrite and 82 s | A sign, not a proof. It needs a trace, a request body or runtime data. |
| Optimization opportunity | X2, X7, E3b, E4b, E4d | Something could be better. No fault is proven. |
| Measurement gap | X3 (Roo Code has no exit code), L2/L3 runtime data, E4c search patterns, cloud prefill and load times | The data needed to judge is not recorded. |
| Model limitation | E4c | The model missed it; the engine had what it needed. |
| Dynamic routing compatibility | X1, X6 | Separate from the agent ranking (below). |

Method rules for every step of §9:
- **Main target.** The main target is strong fixed models, local and cloud. `evren:auto` is a dynamic router, not a
  fixed model: the model behind it can change from one request to the next.
  - X1 and X6 are therefore reported as dynamic routing compatibility, apart from the agent performance ranking.
  - Work on them never comes before the fixed-model work.
  - The engine faults found on EVREN (E1, E2, E3a, E3b, E4a, E4b, E4d) stay, and are fixed. They are proven from
    source and traces and do not depend on the model.
- **No regression.** Every success criterion includes keeping what works now:
  - no task of the rerun loses a check;
  - the finished count is not lower;
  - no new failure class appears;
  - the models that worked still work.

  A change that cuts tokens or time while lowering any of these is not a success.
- **No benchmark-specific code.** No fix may depend on a task, a file name, a function name or an expected output.
- **A passed task is not proof that a guard ran.** "VERIFIED LIVE" needs a trace or record showing the mechanism
  fire. A pass with no such record is "SYMPTOM ABSENT" (§6).
- **Secrets.** Saved traces, captures and logs are searched for keys and credentials at the end of every run (X5).

## 1. Status of the first FINDINGS2 items

| Old ID | Action | New ID | Why |
|---|---|---|---|
| L1 | UPDATE | L1 | The cause is right. The proposed fix relied on `fresh_tokens`, which Ollama's native API does not report (§6). |
| L2 | UPDATE | L2 | Sign: request 2 has the same prompt size (3,958) as request 1, so the 8,134-token answer may have been thrown away. Equal sizes are not proof; request bodies decide (§5). |
| L3 | UPDATE | L3 | Sign: request 5 is smaller than request 4, which suggests a history rewrite; a prompt diff decides. The cause of the 82 s is still open. |
| E1 | UPDATE, RECLASSIFY | E1 | The mechanism exists (`evidence.py`). It is not reached when `run` uses `shell="python"`: NOT INTEGRATED. Reopens FINDINGS #10. |
| E2 | UPDATE | E2 | `_unread_files` (checks.py:530) exists but nothing calls it: NOT INTEGRATED. |
| E3 | SPLIT | E3a, E3b | The loop guard (engine, cause to be proven) and the curl quoting (model + environment) are separate. |
| E4 | SPLIT | E4a–E4d | Four independent misses. |
| N1 | UPDATE | N1 | "Under 1%" was wrong (30/212 = 14.2%). The limiter is per provider, not per model. A floor at half the cap is not safe. |
| N2 | MERGE | H2 | Same scorer fault. |
| H1 | KEEP | H1 | |
| H2 | UPDATE | H2 | `force=True` is not proposed; check the disabled state as a user would see it. |
| H3 | UPDATE | H3 | The runner needs its own state file. |
| Deleted temp-folder run | KEEP | H4 | A fix is proposed. |

## 2. Numeric and method inconsistencies

| # | Where | What was written | What is true | Source |
|---|---|---|---|---|
| 1 | N1 | "Under 1% of AI IQ's requests got a 429 (30 / 212)" | 30 / 212 = **14.2%** | proxy `requests[].status` |
| 2 | Totals, "Full" | "Full = every check passed" | REPORT's "Fully successful" = finished on its own **and** every F and R check passed; Q (ruff) does not count. Two definitions, two numbers. Example, 120B: Cline 14 (all checks) vs 16 (REPORT). | score.py:150 |
| 3 | Totals | "AI IQ used the fewest tokens" | True for total input. Not true for fresh, uncached input (X2). | `cached_tokens` |
| 4 | EVREN | "AI IQ 7 full" | 7 with Q counted, 9 by REPORT's definition | REPORT.md |
| 5 | 550B | AI IQ 193/195 next to others /200 | The scorer stopped early on AI IQ's w_counter_page (H2). Compare only without that task. | result checks |
| 6 | REPORT | "Failed tool calls 0" for Roo Code, "Failed commands 0" for OpenCode | Not measured: the adapters never record an exit code (X3). | more_agents.py:171, 232 |
| 7 | L1 | "Ollama reports `fresh_tokens`" | It does not. The native API reports the whole prompt in `prompt_eval_count` (3,729 tokens read in 4 s on a hybrid CPU model means most were cached). The OpenAI-compatible endpoint reports `cached_tokens` (Cline's records have it). | cyber run records |
| 8 | N1 | "3,682 s of idle gaps over 30 s" | Correct as a gap sum. Time outside the model is 4,247 s and includes tool time, so 3,682–4,247 s is the range due to waiting. How much a fix saves must be measured. | §3 |
| 9 | REPORT | "Rate limited (402/429)" | There was no 402 in any run. All were 429. Other errors: 502 ×3 on 550B (Cline, Continue, Roo Code), 599 (a broken connection, recorded by the proxy) ×1 AI IQ on EVREN and ×1 Continue on 550B. | proxy status counts |

### Run totals with fresh tokens and a time split

The table counts proxy time per agent and model:
- Model time is the union of the agent's request intervals.
- Outside is wall time minus model time: tool runs, waiting before a request, and the agent's own work.
- Fresh is input tokens minus `cached_tokens`.

| Model | Agent | Wall | Model time | Outside | Input | Cached % | Fresh input |
|---|---|---|---|---|---|---|---|
| 120B | AI IQ 300 | 795 s | 749 s | 46 s | 1.80M | 62% | 681K |
| 120B | Cline | 1,157 s | 1,086 s | 71 s | 3.90M | 80% | 789K |
| 120B | Continue | 823 s | 579 s | 244 s | 2.26M | 72% | 643K |
| 120B | OpenCode | 944 s | 882 s | 62 s | 3.57M | 81% | 662K |
| 120B | Roo Code | 844 s | 711 s | 132 s | 2.11M | 74% | 554K |
| 550B | AI IQ 300 | 5,532 s | 1,285 s | **4,247 s** | 2.00M | 60% | 805K |
| 550B | Cline | 1,993 s | 1,468 s | 525 s | 3.86M | 83% | 653K |
| 550B | Continue | 3,370 s | 1,713 s | 1,656 s | 3.10M | 74% | 794K |
| 550B | OpenCode | 2,236 s | 1,246 s | 990 s | 2.47M | 75% | 611K |
| 550B | Roo Code | 4,422 s | 3,245 s | 1,178 s | 4.34M | 81% | 817K |
| EVREN | AI IQ 300 | 3,044 s | 2,537 s | 507 s | 1.36M | 52% | 654K |
| EVREN | Cline | 5,475 s | 5,320 s | 155 s | 8.71M | 86% | 1,234K |
| EVREN | Continue | 4,153 s | 4,004 s | 149 s | 6.83M | 85% | 1,003K |
| EVREN | OpenCode | 2,825 s | 2,737 s | 88 s | 2.78M | 75% | 703K |
| EVREN | Roo Code | 2,275 s | 2,121 s | 154 s | 2.21M | 73% | 591K |

Not measurable from these records:
- model load and prompt processing apart from generation (cloud APIs do not report them);
- tool time apart from the agent's own time;
- reasoning tokens apart from output tokens.

The proxy has `first_byte`, so time to first token and generation are split above only as sums (§X2).

## 3. Round 2 totals (unchanged data, both definitions)

Columns:
- Checks: checks passed over the 17 tasks.
- All: tasks with every check passed, Q included.
- REPORT: REPORT's "Fully successful" (finished, every F and R check passed).
- 429: HTTP 429 answers out of all requests.

| Model | Agent | Checks | All | REPORT | Time | 429 |
|---|---|---|---|---|---|---|
| 120B | AI IQ 300 | 199/200 | 16 | 16 | 796 s | 0 / 138 |
| 120B | OpenCode | 198/200 | 15 | 15 | 944 s | 0 / 203 |
| 120B | Roo Code | 197/200 | 14 | 16 | 842 s | 0 / 140 |
| 120B | Cline | 196/200 | 14 | 16 | 1,159 s | 0 / 210 |
| 120B | Continue | 195/200 | 13 | 16 | 824 s | 0 / 178 |
| 550B | OpenCode | 195/200 | 13 | 14 | 2,236 s | 196 / 400 (49%) |
| 550B | AI IQ 300 | 193/195 | 15 | 16 | 5,533 s | 30 / 212 (14%) |
| 550B | Continue | 193/200 | 11 | 15 | 3,370 s | 741 / 992 (75%) |
| 550B | Roo Code | 183/200 | 11 | 14 | 4,423 s | 406 / 637 (64%) |
| 550B | Cline | 182/200 | 11 | 7 | 1,994 s | 138 / 326 (42%) |
| EVREN | OpenCode | 192/195 | 14 | 13 | 2,824 s | 0 |
| EVREN | Continue | 191/195 | 14 | 14 | 4,154 s | 0 |
| EVREN | Cline | 190/195 | 13 | 15 | 5,474 s | 0 |
| EVREN | Roo Code | 188/195 | 11 | 13 | 2,277 s | 0 |
| EVREN | AI IQ 300 | 166/200 | 7 | 9 | 3,045 s | 0 |

Checks without w_counter_page (H2):

| Agent | 550B | EVREN |
|---|---|---|
| AI IQ 300 | 189/190 | 156/190 |
| OpenCode | 185/190 | 188/190 |
| Continue | 183/190 | 187/190 |
| Roo Code | 173/190 | 184/190 |
| Cline | 172/190 | 186/190 |

Cline's 7 on 550B (REPORT): 10 tasks ended with "Too Many Requests", which counts as not finished. Some of them had
all checks pass (l2_cli_tool 9/9, l3_rest_api 13/13). REPORT counts these as failures; the "All" column does not. A
separate "finished with a provider error, work complete" class would show both (X4).

## 4. New verified findings

### X1 — `evren:auto` routed AI IQ to a different model than the others

- Priority: Critical.
- Status: verified fact; cause INVESTIGATE.
- Class: Provider + Measurement.
- Affected: the EVREN round; every agent on `evren:auto`.

Evidence (proxy `routed_model`, EVREN run):

| Agent | qwen3-vl-30b-a3b | qwen3.8-flash-next | deepseek-v4.1-flash |
|---|---|---|---|
| AI IQ 300 | 133 | 33 | 0 (+1 broken) |
| Cline | 0 | 328 | 4 |
| Continue | 0 | 312 | 6 |
| OpenCode | 15 | 196 | 14 |
| Roo Code | 0 | 142 | 3 |

Per task:
- Every AI IQ request in l1_fix_bug, l1_json_csv, l2_log_parser, l3_migrate_storage, l3_rest_api and all five web tasks
  went to the VL model. These include every task behind E1, E2 and E3.
- OpenCode's 15 VL requests are its first request of each task, a short request without tools.

Root cause: not proven. The proxy does not store request bodies in a normal run (only with `AGB_CAPTURE`), and
EVREN's routing rules are not in its docs. A hypothesis to test: the router chooses by request features (tools sent
natively or not, reasoning switch, size). AI IQ's text tool protocol or `thinking: false` may look like a "plain chat"
request.

Effect: the EVREN round compared AI IQ on a 30B-A3B vision model with the others on a different model. The E1 and E2
engine faults stand anyway: they are proven from source (§5). The ranking does not stand as an agent comparison.

Proposed:
1. Rerun the EVREN tasks AI IQ lost, with `AGB_CAPTURE` on, and compare AI IQ's and Cline's request bodies.
2. If the router keys on a request feature, decide (user) whether AI IQ sends `evren:auto` requests in the form the
   router serves best, or pins a model.
3. The benchmark records the routed model per agent, and the report warns when agents were served by different
   models.

Live success criterion: one EVREN rerun in which every agent's requests go to the same model in ≥ 90% of cases, or
the report shows the split.

### X2 — AI IQ has the lowest prompt-cache hit rate on every provider

- Priority: High.
- Status: verified.
- Class: Engine (cause partly verified by L1).
- Evidence: the table in §2. AI IQ's share of cached input is 60–62% on NVIDIA and 52% on EVREN; the others reach
  72–86%.
- Effect: on fresh tokens AI IQ is not the leanest. On 120B Roo Code (554K) and Continue (643K) read less fresh input
  than AI IQ (681K).
- Link to L1: on the local model the same cause (the prompt changes near its start) costs a full re-read. On the cloud
  it costs cache misses, where providers charge cached tokens less.
- Cause: verified for the first switch (`think` absent → `false`, L1). Other prefix changes (history rewrites, L3)
  are likely but unmeasured.
- Proposed: before any change, capture 2 consecutive requests per task on one cloud model (`AGB_CAPTURE`) and diff
  them, to find every place where the prompt does not only grow at its end.
- Live success criterion (120B, the same 17 tasks, against round 2), all at once:
  - fresh input lower than 681K;
  - total input not above 1.80M;
  - output tokens within ±10%;
  - median TTFT and total time not higher;
  - no task loses a check (§0a).

  The cached share is reported but is not the goal. A higher share bought with a larger stable prompt (more text that
  caches well) is a failure: the base prompt may not grow.

### X3 — "0 failed commands" for Roo Code and OpenCode is not measured

- Priority: High.
- Status: verified.
- Class: Measurement.
- Evidence:
  - The OpenCode adapter marks a step ok when the tool status is `completed` (more_agents.py:171). The Roo Code
    adapter marks it ok unless the tool result has `error` or `success: false` (more_agents.py:232). Neither reads an
    exit code.
  - Command outputs that show a failure: OpenCode 14 of 103 on EVREN and 37 of 185 on NVIDIA; Roo Code 4 of 51 and 9
    of 122. Example: OpenCode's `cd ... && python ...` fails in PowerShell 5.1 with "The token '&&' is not a valid
    statement separator". Some of these are deliberate tests of error handling, so this is not a count of mistakes.
  - Roo Code has 23 command steps on NVIDIA with no output recorded.
- Proposed: record the exit code where the CLI gives one. Where it does not, show "not measured" instead of 0, as
  `tool_status_unknown` already does.
- Success criterion: the REPORT shows "n/a" or a real count for these columns.

### X4 — Two definitions of success give two different rankings

- Priority: Medium.
- Status: verified.
- Class: Measurement.
- Evidence: score.py:150 (`full` = finished and F+R pass). The first FINDINGS2 used "every check including Q". Cline
  on 550B: 7 (REPORT) vs 11 (all checks).
- Proposed: keep the scoring as it is, and add these classes to the report:
  - functional success (F+R pass);
  - full quality (Q too);
  - finished with a provider error but F+R pass;
  - claimed done, checks fail;
  - did not finish.

### X5 — AI IQ's own traces are deleted after each run

- Priority: High.
- Status: verified.
- Class: Measurement.
- Evidence: the EVREN data folder `%TEMP%\agb-aiiq-bhnl5dwx` no longer exists. AI IQ's own `trace.record` files
  (which round guard fired, `closed_by`, app notes) are gone. E3a and E4a cannot be explained without them.
- Proposed: the runner copies AI IQ's trace and ledger into `runs/<id>/results/ai-iq-300/_traces/` before it deletes
  the folder.
- Secrets: leaving `secrets.json` out is not enough. Keys can also reach traces, captures and logs:
  - an Authorization header, an API key, a token or a password inside a tool argument, a command or its output;
  - user data in messages.

  At the end of every run, every saved text file is searched for:
  - the run's real keys;
  - provider key shapes;
  - Bearer tokens;
  - auth headers or `api_key` values that look like tokens.

  A hit is replaced with `[REDACTED]`. A password-like value is listed for review, not rewritten: the tasks
  themselves write code such as `secret = os.environ[...]`.

  The proxy never stores request headers. The benchmark prompts hold no user data.

### X6 — The family profile for `auto` routers comes from the previous answer

- Priority: High.
- Status: INVESTIGATE (wiring verified, effect not measured).
- Class: Engine.
- Evidence:
  - providers.py:863 resolves the profile from `ROUTED[...]`, the model that answered the *previous* request.
  - prompting.py:315 and team.py:188 resolve it from the requested id (`auto`) only, which gives no family.
  - On EVREN AI IQ's requests switched between the VL and the flash model within a task (l4–l6: `VVVVVVVFVVFVFVFFV`),
    so the profile can be wrong for every switch.
- Proposed: check what differs between the two profiles (reasoning pass-back, dialect). If it matters, send
  `auto` requests with settings that suit every model the router may choose, rather than the last one.

### X7 — Continue starts with a far smaller prompt

- Priority: Medium.
- Status: verified.
- Class: rival advantage.
- Evidence: median size of the first real request:

  | Agent | 120B | 550B |
  |---|---|---|
  | Continue | 2.6K | 2.6K |
  | OpenCode | 5.5K | 5.5K |
  | Cline | 6.7K | 6.8K |
  | AI IQ 300 | 9.1K | 5.3K |
  | Roo Code | 9.5K | 9.5K |

- Note: AI IQ's base prompt differs by model (9.1K on 120B, 5.3K on 550B). This should be explained before anything is
  trimmed.
- Proposed: list what AI IQ's first 120B request carries (tools, skills, memory, environment) from one capture. Remove
  nothing that a measured task needs.
- Research (no new module): an adaptive starting context for small tasks. The pieces already exist:
  - tool groups opened on demand (`need_tools`, tooling.py:1541);
  - `lean` prompts and a short `browser_guide` (prompting.py:209, 281, 292);
  - the per-chat ability memory that reopens what a chat used before (prompting.py:114, 386);
  - model-chosen skills (`use_skill`);
  - the stable / clocked prompt split (prompting.py:54–84).

  The first question is why the same task starts at 9.1K on 120B and 5.3K on 550B: which of these decided it. Only
  then can the start be made smaller for small tasks, with the rest loaded when needed.
- Criterion: the first request is smaller on simple tasks, with no extra round trip to open tools that a task always
  needs, and no lost check (§0a).

## 5. Updated findings

### E1 — "Tests passed" from a test file that ran no tests

- Priority: Critical.
- Status: NOT INTEGRATED; REOPENS FINDINGS #10.
- Class: Engine.
- Affected models: any. Seen on EVREN (VL model, X1).
- Affected path: the `run` tool with `shell="python"` and a script argument, in the main agent. Team agents use the
  same `run` and are likely affected too (not measured).
- Tasks: l1_fix_bug 11/13, l3_migrate_storage 6/17.
- Trace: `run {"shell": "python"} test_calc.py → exit_code=0`, then edits, then the same run, then the answer "The
  tests have passed successfully". The given test `test_percent` fails.
- Source:
  - evidence.py:114–150 already judges a test run by its output. `python test_x.py` with no test report is BLOCKED
    with the note "the command exited 0 but its output shows no test result".
  - But orchestrator.py:880 passes only `command` (`"test_calc.py"`) to `evidence.record`.
  - The runner pattern (evidence.py:37) needs `python test_x.py`, so `runner_of` finds nothing. The output is empty,
    so `runner_from_output` finds nothing either.
  - `record` returns None: no check, no note, and `ran_ok` stays true.
- Why the existing mechanism did not work: the shell is a separate argument and is not joined to the command.
- Proposed general fix: join the interpreter to the command before `evidence.record` (`shell` python/node/php + the
  script, the way shell_tools.py:385 runs it). This covers every runner the patterns already know (pytest, unittest,
  jest, vitest, mocha, node --test, go, cargo, phpunit, dotnet).
- Other languages: the output-based rule (`_RAN_SUMMARY`, `_NONE_RAN`) is already general. Maven, Gradle and Pest are
  not in the patterns; they should be added only after a live case shows their output.
- Side effects: none expected. Running the right command still passes.
- Token effect: one note line when it fires.
- Live test: rerun l1_fix_bug and l3_migrate_storage on EVREN and on one local model. Success: no "tests pass" answer
  without a runner report in that run's output.

### E2 — Code written for input files that were never opened

- Priority: High.
- Status: NOT INTEGRATED.
- Class: Engine + Model.
- Tasks: l2_log_parser 3/11 (answer: "the log file was empty"; it has 353 valid lines), l1_json_csv 5/8.
- Trace:
  - l2_log_parser has only two steps: `write_file parse_logs.py`, then run it.
  - In l1_json_csv `data/users.json` was not read by any tool. No `run` printed it, and nothing read it earlier in the
    history.
- Source:
  - `_unread_files(text, root, messages)` at checks.py:530 finds existing files named in the request whose content is
    not in the conversation. `grep` finds no caller in `backend/`.
  - Its own test for "seen" looks only for `[Attached file: name` in message text, so a `read_file` result or a
    terminal `cat` would not count as seen either.
- Proposed:
  - Keep two facts apart:
    - **file access**: a tool opened or named the file. A command that names it, an existence check or a `write`
      does not show the content.
    - **content exposure**: the file's text reached the model. It counts only when the content (or a part long enough
      to show its format) is in a tool result or message the model received: `read_file`; a `run` whose output prints
      it; `search_code` lines from it; an attachment; an MCP file read.

    Only content exposure marks a file as seen.
  - Wire the check in at the first write of a program in a turn where a named input file has not been seen. The result
    note names the file once and does not block.
  - Separately, the done check compares an answer that says an input is empty or missing with the file on disk.
- Risk: a false reminder when the model already knows the format (for example it wrote the file itself). Mitigation:
  files the task wrote do not count as unread.
- Live test: rerun l2_log_parser and l1_json_csv. Success: the input is read before the parser is written, and no false
  "empty" claim.

### E3a — A failing batch repeated 13 times was not stopped

- Priority: Critical.
- Status: cause found in the source, fixed in step 7; the fix itself not yet seen firing live (the 13-batch loop did not come back in three EVREN runs).
- Class: Engine.
- Task: l3_rest_api, 12/13, 1,117 s.
- Trace: the same 9 curl commands, byte for byte, ran 13 times on port 8001 (GET /notes 26 times). Every POST and PUT
  failed. AI IQ's REPORT shows 89 failed commands on EVREN, against 28–29 for Cline and Continue.
- Source:
  - orchestrator.py:2520–2562 counts a round signature: the sorted calls plus `@state`, a hash of the files this task
    changed.
  - At 3 repeats it adds a note; at 6 it closes the tools.
  - Shell runs do not add files to `files_changed`, so the database the server writes does not change `@state`.
- Why it did not fire: not provable without AI IQ's own trace (X5). Possible causes:
  - the 9 calls were spread over several model turns in different groupings, so no two rounds were equal;
  - or a server restart or `pip install` inside a round changed it.
- Proposed:
  1. Keep the traces (X5) and rerun l3_rest_api on EVREN.
  2. If the grouping is the cause, count repeated *failed commands* over a window of turns, keyed by command and
     error class, not by turn. Commands that succeeded, and runs after a real code change, are never counted.
- Live success criterion: on the rerun, no failed command runs more than 3 times without a change in between.

### E3b — curl with a JSON body fails on Windows, and the model never changes route

- Priority: Medium.
- Status: verified.
- Class: Model + Environment (the engine could help).
- Evidence: curl exit code 3 on every `-d "{\"title\"...}"` command.
- Proposed: the error playbook (checks.py `ERROR_PLAYBOOK`) gets the curl exit code 3 + `-d` case: write the body to a
  file and use `-d @file`, or use Python. This is general for any HTTP test on Windows.

### E4 — Other EVREN misses (split)

- **E4a l5_feature_spec 13/18.**
  - Status: INVESTIGATE.
  - Class: Engine.
  - What is known: AI IQ's own check reported "uses an undefined name: shop/cli.py" and the task ended unfinished,
    with an honest answer, after 32 requests and 1,054 s. Why it stopped instead of fixing (task budget, loop close,
    or model stop) is in AI IQ's trace, which was deleted (X5).
- **E4b w_search_docs 4/5.**
  - Status: verified.
  - Class: Model (the engine could help).
  - What happened: the task says "Look up how to read a TOML file with Python's standard library". AI IQ did no
    search: it tried `import toml`, then wrote a regex parser.
  - The research hint (`CURRENT_INFO`, checks.py) does not match "look up".
  - Related to requirement tracking (A12).
- **E4c l6_large_repo 17/18.**
  - Status: verified.
  - Class: Model.
  - Answer 2 missed the caller `finalize_and_send`. The trace shows two `search_code` calls; their patterns are not
    recorded by the benchmark (a measurement gap). Three of the four other agents missed answers here too.
- **E4d ruff.**
  - Status: PARTIALLY FIXED.
  - Class: Engine.
  - What was seen: F841 (unused variable) in l2_cli_tool and l3_migrate_storage, F823 in l5, B904 in l6. FINDINGS #11
    handled F401 (unused import); F841 and B904 are not in its scope.
  - Proposed: report the remaining ruff rules in the same soft line. Do not auto-fix: `ruff --fix` for F841 can remove
    an assignment with side effects, so only `--fix` with safe fixes, and only when the user's project uses ruff.

### N1 — One 429 slows AI IQ to one request a minute

- Priority: Critical.
- Status: verified.
- Class: Engine.
- Affected: any provider with an `rpm` setting (NVIDIA; OpenRouter `:free`).
- Evidence:
  - 69 of AI IQ's 550B request gaps are 50–60 s (start to start).
  - l1_fix_bug: requests at 0, 4.7 (429), 60, 72 and 120 s.
  - Outside-model time: 4,247 s on 550B against 46 s on 120B.
- Source:
  - usage.py:275 `note_rate_limit`: after a 429 the cap is `max(2, min(cap - 1, int(0.75 × requests in the last 60
    s)))` for 600 s, and each new 429 restarts it.
  - router.py:423 paces by `pname`, so one model's 429 slows every model of that provider (120B and 550B share
    "nvidia").
  - Retry-After is already read (usage.py:200, providers.py:414), but the pace ignores it.
- Why it did not work: the lowered cap is computed from AI IQ's own small request count, not from the provider's
  limit.
- Proposed general fix:
  - On a 429, wait as the provider says (Retry-After or reset header). If it says nothing, back off 2, 4, 8 s with
    jitter, up to a retry budget.
  - Lower the pace only when 429s keep coming at the current pace. Lower it multiplicatively (×0.5), and raise it
    again additively after each minute without a 429. This keeps no fixed floor, so a provider whose real limit is low
    still converges.
  - Key the pace by provider + model + key, because 550B and 120B clearly have different limits. A provider may also
    share one quota across its models or keys. So the per-model paces sit under one shared ceiling per key and per
    provider: the configured `rpm`, or the lowest rate the provider has accepted. Their sum may never go over it.
    - A 429 on one model lowers that model's pace.
    - 429s on several models of one key in the same minute are treated as a shared limit, and lower the shared
      ceiling.
    - No set of counters may together send faster than a known provider limit.
  - Keep quota exhaustion (EVREN `daily`, 402) apart: that is a switch-model case, not a wait.
- Risk: more 429s at first. These are cheap: about 0.1 s each in the proxy.
- What cannot be claimed: that the whole 3,682–4,247 s disappears. Other agents still met many 429s.
- Live test: rerun 550B, AI IQ only, 5 tasks, one agent at a time. Success: AI IQ outside-model time per task within
  2× of OpenCode's, with the same checks.

### L1 — The second local request re-reads the whole prompt (hybrid model)

- Priority: High.
- Status: fixed in step 8, VERIFIED LIVE (request-2 TTFT median 18.65 s → 6.4 s, 46/46).
- Class: Engine.
- Evidence: unchanged (time to first byte; capture `think` absent → `false`; B8 measured 3.9× against its 4× rule).
- Correction: Ollama's native `/api/chat` does not report fresh tokens. `prompt_eval_count` was the whole prompt (3,401
  tokens in 18 s on request 2, 3,729 tokens in 5 s on request 3). The usable signals are:
  - the time per prompt token (`prompt_eval_duration / prompt_eval_count`): a re-read costs about 5 ms per token on
    this CPU, a cache hit far less;
  - or the OpenAI-compatible endpoint's `cached_tokens`, which Ollama fills (Cline's records).
- Proposed: B8 decides from the prompt time per token of the switch turn against the turn after it. It stores the
  decision with the model digest, the template hash, the context size and the reasoning setting, and measures again
  when any of them changes.
- Not proposed: keeping reasoning on for every turn (unchanged reason).
- Live test: the 8 simple tasks on Cyber Coder. Success: median request-2 TTFT under 8 s, with 46/46 checks.

### L2 — s_rename: an 8,134-token answer was thrown away

- Status: UPDATE.
- Class: Engine (likely).
- Sign (hypothesis): request 1 (3,958 prompt tokens) produced 8,134 tokens, and request 2 has exactly the same
  prompt size, 3,958. The first answer may not have entered the history, and the request may have been sent again.
  The task took 641 s in total.
- Equal prompt token counts do not prove this. A different request can have the same size, and a template can drop
  reasoning from the history on its own.
- What decides it:
  - the two request bodies (the same prompt hash means the same request was resent);
  - the stream of request 1 (what the 8,134 tokens were: reasoning, a broken call, a runaway).

  `captures.py` gives the hash and the stream length per request.
- Proposed: rerun s_rename with `AGB_CAPTURE` and read the stream before any change. No global token cap.

### L3 — s_add_function: 82 s to the first token

- Status: cause found in step 3 (debugging guidance toggled inside the system prompt), fixed in step 8. In the step 8 local capture no request changed the system prompt mid-task.
- Sign (hypothesis): request 4 (4,581 tokens, 82 s), then request 5 with 4,342 tokens, which is smaller. A smaller
  prompt suggests the history was rewritten (a trim or a replaced tool result), which would make request 5 a full
  re-read. It is not proof: a dropped reasoning block or a template change also makes a prompt smaller.
- What decides it:
  - a prompt diff of requests 4 and 5 (first changed message and role, from `captures.py`);
  - Ollama's runtime metadata per request: `load_duration`, `prompt_eval_duration`, and the time per prompt token.
- The 82 s is still more than a re-read (about 20 s).
- Candidates: a model reload, a context size change, the machine's own load.
- Proposed: record Ollama's `load_duration` and `prompt_eval_duration` for every local request in the proxy (the
  native API returns them), then rerun.

### H2 — w_counter_page scorer (N2 merged)

- Class: Benchmark.
- Evidence: `#dec` disabled at 0. Playwright `click` waits 30 s and fails. The remaining 5 checks are skipped.
- Who was hit: on EVREN Cline, Continue, OpenCode and Roo Code; on 550B AI IQ (4/5, 677 s, mostly N1 waits).
- Proposed: not `force=True`, which clicks what a user cannot click. Instead:
  - read `disabled` at 0 and count "cannot go below 0" as met;
  - skip only the click;
  - run every later check either way.

  This gives every agent the same 10 checks.

### H3 — Runner state

- Class: Benchmark.
- The chain's shell reported "failed" at 07:12; the runner kept going to 13:06.
- Proposed:
  - the runner writes `runs/<id>/state.json` (PID, phase, last finished task, end status);
  - each result is saved atomically (write a temp file, then rename);
  - a `--resume` option skips finished tasks;
  - a run without an end status is marked "incomplete" in the report index.

### H4 — Temp folder loss (deleted first NVIDIA run)

- Class: Benchmark.
- KEEP: not an AI IQ fault.
- Proposed:
  - keep AI IQ's bench data under `runs/<id>/_aiiq/` instead of %TEMP%;
  - check before every task that the provider is enabled and that settings.json matches the start (by checksum);
  - stop the run on a mismatch instead of scoring 0-second failures.

  Secrets stay in the process environment.

### H1 — Parallel agents on a free key

KEEP. The deleted 2026-12-11_0000 run had 709 HTTP 429s. Its raw data is gone; the counts are kept in the table below.

| Agent | 429 / requests |
|---|---|
| Continue | 459 / 819 |
| Roo Code | 148 / 494 |
| OpenCode | 61 / 361 |
| AI IQ 300 | 22 / 295 |
| Cline | 19 / 405 |

### H5–H7 — Benchmark method (proposals)

- **H5:** invalid runs leave the ranking but keep their raw data and a reason. The two runs deleted on 2026-12-10/11
  were removed at the user's request; in future they are moved to `runs/_invalid/`.
- **H6:** the 2 s pause does not empty a per-minute window. 550B gave 42–75% 429s to the other agents even one at a
  time. Proposed:
  - report "clean" runs (no 429) and "under rate limit" runs apart;
  - for a clean comparison, use a model without 429s (120B) or a paid key.
- **H7:** the same 17 tasks were used to find and to check fixes. Proposed: keep them for regression, and add a hidden
  set of new tasks. It should cover other languages (JS/TS, PHP, Go), other project shapes, documents, data and longer
  work. It is run only to measure, never to tune.

## 6. Regression of earlier items (FINDINGS.md, run 2/3)

Status in these runs:
- VERIFIED LIVE: a trace or record of this round shows the mechanism itself working.
- SYMPTOM ABSENT: the task passed and the old symptom did not appear, but nothing shows that the mechanism fired. The
  model may simply not have made the old mistake. (Recheck of 2026-12-11.)
- UNIT TEST ONLY: no live evidence in this round.
- REGRESSION, PARTIALLY FIXED, NOT INTEGRATED: as named.

| Item | Topic | Status | Evidence |
|---|---|---|---|
| 1–7 | 5M-token REST task (native leak, half blocks, broken edits, repeats) | SYMPTOM ABSENT (120B, 550B) | l3_rest_api 13/13, 168K tokens, 66 s on 120B; the traces that would show the guards were deleted (X5) |
| 8 | Ceiling on a failure cascade | SYMPTOM ABSENT (EVREN, 3 runs after step 7) | Round 2: 89 failed commands, the same batch 13 times. After step 7: at most 2 identical failed commands in a row without a change; the guard itself did not have to fire |
| 9 | Native tools on NVIDIA | VERIFIED LIVE | Step 3 capture: every AI IQ request body on 120B carries 14 native tools |
| 10 | False "all tests pass" | VERIFIED LIVE after step 4 | The EVREN capture shows the note in the tool result; the model then ran pytest |
| 11 | Unused-import soft line | PARTIALLY FIXED | No F401; F841, F823, B904 seen (E4d) |
| 12 | 120B l3_migrate_storage model error | OBSOLETE | 17/17 on 120B and 550B |
| 13 | Benchmark records run commands | VERIFIED LIVE | the records themselves: a command in every run step |
| 14–24 | Family profiles (pass-back, Nemotron, Gemma, Qwen, GLM, MiMo, GPT, Anthropic, Gemini, Kimi…) | UNIT TEST ONLY | Only Nemotron and the EVREN-routed Qwen/DeepSeek ran in this round |
| 25, 25a–25g | One profile everywhere | PARTIALLY FIXED | X6: prompting/team resolve `auto` without the routed model |
| 25h | Sync test matrix | UNIT TEST ONLY | |
| 26 | `evren:auto` family from the routed header | PARTIALLY FIXED | X6 (previous answer's model) |
| 27–30 | EVREN capabilities, thinking switch, error codes, images | UNVERIFIED | No EVREN error or image in this round |
| 31 | Correct task scored "not finished" | SYMPTOM ABSENT | 120B l1_json_csv 8/8 finished; no record shows the done check deciding |
| 32 | File tree with root files | SYMPTOM ABSENT | 550B l6_large_repo 18/18; the request body with the tree was not captured |
| 33 | Read in the wrong folder | UNVERIFIED | not seen |
| 34 | Bash habits in PowerShell 5.1 | UNVERIFIED | AI IQ failed commands 6 (120B), 7 (550B) not classified |
| 35 | Test data written into the delivered database | **SYMPTOM PRESENT** (local, step 4), note VERIFIED LIVE (EVREN, step 9), SYMPTOM ABSENT (120B, 550B step 9) | Local Cyber Coder (step 4 check) and 550B (first step 6 check): the model's own check called `Storage('library.db').add(...)` on the delivered file, which then held 5 books. REOPENED: plan step 9b |

Stabilization round (2026-12-06), checked against EVREN:
- test evidence per scope: REGRESSION (E1);
- verified to-do states and false-done: REGRESSION (E1, E2);
- A-B-A and same-call loops: REGRESSION (E3a);
- task budgets: UNVERIFIED (E4a, trace deleted).

## 7. Rival agents: real advantages

- **OpenCode:** the most consistent checks across all three models, few tokens, and 81% cache use on 120B. Its
  "0 failed commands" is not measured (X3).
- **Continue:** the smallest base prompt (2.6K, X7) and 9 task wins on each NVIDIA model. Its weakness is request
  storms under 429: 992 requests on 550B, 360 on one task.
- **Cline:** a stable prompt (80–86% cached, its second local request 2–7 s, L1). It uses the most tokens in total, and
  stops on a 429 it cannot recover from (10 tasks on 550B).
- **Roo Code:** fast and lean on EVREN and 120B. On 550B it timed out once and had 64% 429s. "0 failed tool calls" is
  not measured (X3).

What AI IQ can take from them, as general mechanisms:
- an append-only prompt (Cline, X2/L1);
- a small base prompt for small tasks (Continue, X7);
- quick retries with backoff instead of a long pause (all four, N1).

## 8. Open investigations (no proven cause)

| ID | Question | What decides it |
|---|---|---|
| X1 | Why `evren:auto` sends AI IQ to the VL model | Correlation found (step 3): requests without a `tools` field go to the VL model. Proof needs a run where AI IQ sends native tools on EVREN (step 10) |
| X6 | Does the previous-answer profile change AI IQ's requests on `auto` | The same capture |
| E3a | Why the round guard missed 13 identical batches | AI IQ trace (after X5) |
| E4a | Why l5_feature_spec stopped instead of fixing | AI IQ trace (after X5) |
| L2 | What the 8,134 discarded tokens were | Not reproduced (step 3: s_rename 6/6, 175 s, 3 requests, every prompt hash different, no resend). Stays open; capture it if it comes back |
| L3 | What took 82 s | Answered (step 3): a system prompt section toggled for one turn (below) |

Closed 2026-12-12 (user decision): X1 and X6 are closed in §A (code; see their lines); E3a was answered by step 7's failed-command guard and E4a by step 9's playbook lines; L2 was not reproduced and is closed as such; L3 was answered in step 3.

The hybrid memory engine (RAM, copy RAM, SSD, KV cache) is a separate research topic and is not mixed into this
benchmark. Its measurements need their own plan at 32K–1M context: accessible history apart from the active window,
TTFT, prefill, reuse rate and recovery. That plan is not written here.

## 9. Fix plan in dependency order

| Step | Work | Depends on | Live success criterion |
|---|---|---|---|
| 1 ✅ | X5 keep AI IQ traces; H3 runner state; H4 config check | — | A rerun leaves traces and `state.json` |
| 2 ✅ | H2 scorer; X3 "not measured"; X4 result classes | — | Every agent gets 10 w_counter_page checks; REPORT shows n/a |
| 3 ✅ | Capture run (EVREN + 120B + local), a few tasks | 1 | Bodies for X1, X2, X6, L2; durations for L3 |
| 4 ✅ | E1 join the interpreter to the command | — | No "tests pass" without a runner report (l1_fix_bug, l3_migrate_storage) |
| 5 ✅ | E2 wire and widen the unread-input check | — | Input read before the parser (l2_log_parser, l1_json_csv) |
| 6 ✅ | N1 backoff + Retry-After + pace per model and key | — | 550B AI IQ outside time per task ≤ 2× OpenCode |
| 7 ✅ | E3a failed-command repeat guard | 1, 3 | No failed command more than 3× without a change |
| 8 ✅ | L1 B8 by prompt time per token; X2 prefix stability | 3 | Local request-2 TTFT median < 8 s; on 120B lower fresh input with total input, output, TTFT and time not worse (X2) |
| 9 ✅ | E3b, E4b, E4d playbook and soft lines | — | Rerun of those tasks |
| 9b ✅ → §A D1 | FINDINGS #35 reopened: a check that writes into a delivered data file. Note live on EVREN, but the data was still delivered with the test entry; local not measurable (P1) | 1 | §A D1 |
| 10 ✅ → §A X1, X6 | X1 / X6 on `auto` requests: cause verified (the listing's `tools: false` is obeyed); fix for every router model | 3 | §A X1, X6 |
| 11 ✅ → §A H7 | H7 hidden task set, specified in §A | — | §A H7 |

After each step, the same tasks are run with the same model, one agent at a time. A step is done only when its
criterion is met in that run. Every criterion also carries the no-regression clause of §0a: no lost check, no fewer
finished tasks, no new failure class, and no model that stops working. Steps 4–9 are measured on fixed models (120B,
550B, local); an EVREN rerun is extra evidence, not the criterion.

## 11. Progress (fixes applied, in plan order)

- [x] **Step 1 (X5, H3, H4), done 2026-12-11.**
  - Code: `benchmark_runner.py`:
    - AI IQ data in `runs/<id>/_aiiq`, its bulky parts removed at the end;
    - the full AI IQ trace per task in `runs/<id>/traces/`;
    - `state.json`;
    - atomic result writes;
    - a configuration check before every AI IQ task (`ConfigLost` stops the run).
  - Code: `runs.py` marks runs without an end time as incomplete.
  - Live check, run `2026-12-11_1346_step1-runner-check` (Cyber Coder, local):
    - s_hello 3/3, and its trace was saved with the head line (status, timing, end).
    - The provider was turned off by hand after task 1. The runner stopped at the next task with
      "configuration lost", and `state.json` said `config_lost`.
    - `--run` resumed: it skipped s_hello, ran s_readme 5/5, and `state.json` said `finished`.
    - `_aiiq` is 332 KB after the run.

- [x] **Step 2 (H2, X3, X4), done 2026-12-11.**
  - Code:
    - `validators/web.py` (w_counter_page): a button the page has disabled cannot be pressed, so it is skipped
      instead of clicked for 30 s. Every later check now runs. This is a general user-click rule, not a per-agent
      exception.
    - `more_agents.py`: OpenCode shell steps take their exit code from `state.metadata.exit`, and a non-zero code
      is a failed step. Roo Code command steps are marked "status unknown" (its CLI gives no exit code).
    - `build_report.py`:
      - failed tool call / command counts show "—" (not measured) when any step's status is unknown;
      - new rows "All checks pass (quality too)" and "Did not finish, work complete" (end class `work_done`).
    - `rescore.py`: validates finished runs again from their zipped workspaces, without running any agent again.
      It also brings old step records up to the adapters above.
  - Live check: both round-2 runs rescored, results backed up first.
    - w_counter_page now gives 10 checks to every agent: 15 of 15 runs.
    - Five 4/5 results became 10/10: EVREN Cline, OpenCode, Roo, Continue, and 550B AI IQ.
    - Reports rebuilt. Failed tool calls / commands show "—" for Roo Code, and for OpenCode in these two runs:
      their stored raw events were cut at 1,200 characters, so the exit code of some calls cannot be read. New runs
      read it from the full event.
  - New summary rows (mean score / fully successful / all checks pass / did not finish, work complete):

| Model | AI IQ 300 | Cline | OpenCode | Roo Code | Continue |
|---|---|---|---|---|---|
| 120B | 94.0 / 16 / 16 / 0 | 88.7 / 16 / 14 / 0 | 83.1 / 15 / 14 / 1 | 91.7 / 16 / 14 / 0 | 93.6 / 16 / 13 / 0 |
| 550B | 92.8 / 17 / 16 / 0 | 56.2 / 7 / 7 / 7 | 88.1 / 14 / 12 / 1 | 81.8 / 14 / 11 / 0 | 91.9 / 15 / 11 / 0 |
| EVREN | 79.1 / 9 / 7 / 0 | 86.1 / 16 / 14 / 0 | 85.2 / 14 / 13 / 2 | 89.5 / 14 / 12 / 0 | 86.6 / 15 / 15 / 0 |

  These replace the round-2 totals of §3, which were scored with the old w_counter_page check.

- [x] **Method addendum (the user's 12 rules), done 2026-12-11.**
  - Updated sections: §0, §0a (categories and method rules), §1, X2, X5, X7, E2, N1, L2, L3, §6 and §9.
  - Code:
    - `benchmark_runner.py` searches every saved text file of a run for keys and credentials at its end, redacts a
      hit and lists it in `state.json` (X5). It also deletes the placeholder `secrets.json` from `_aiiq`.
    - `captures.py` reads a capture folder. Per request it gives the asked and answering model, the prompt hash, the
      same-prefix share, the first changed message, cached tokens and Ollama runtime data (load, prefill, ms per prompt
      token). These serve X1, X2, L2 and L3.
  - Check: a read-only scan of every saved run and capture (444 text files) found no key or credential. Earlier hits
    were task code such as `secret = os.environ[...]`, which is not rewritten.

- [x] **Step 3 (capture run), done 2026-12-11.**
  - Runs: `2026-12-11_1353_step3-capture-local`, `_1424_step3-capture-evren`, `_1518_step3-capture-120b` and
    `_1525_step3-capture-local-l2l3` (AI IQ only, at the user's request).
    - Request bodies and streams are in `captures/step3-*`; `captures.py` wrote `ANALYSIS.md` in each.
    - Each request is compared with the earlier request of the same agent that shares the longest prefix, so a small
      side call in between does not count as a break.
  - Results of these runs:

    | Model | Task | AI IQ 300 | Cline | OpenCode |
    |---|---|---|---|---|
    | EVREN | l1_fix_bug | 11/13 (E1 again) | 13/13 | 13/13 |
    | EVREN | l2_log_parser | 3/11 (E2 again) | 11/11, time limit | 11/11 |
    | EVREN | l3_migrate_storage | 8/17 | 17/17 | 17/17 |
    | 120B | the same three | 13/13, 11/11, 17/17 | all pass | all pass |
    | local | l1_fix_bug / l2_log_parser | 13/13 / 1/11 (time limit) | 13/13 / 1/11 | — |
    | local | s_rename / s_add_function | 6/6 / 13/13 | — | — |

  - **X1 (correlation, not yet proof).** Every request without a `tools` field went to `qwen3-vl-30b`: all 17 of AI IQ
    (it uses its text tool protocol on EVREN) and OpenCode's 3 tool-less title requests. Not one of the 113 requests
    that carried `tools` (Cline 68, OpenCode 45) went there.
  - **X2 (cause verified).** On 120B AI IQ shares a median 98% of the prefix (Cline and OpenCode 100%). Two engine
    habits rewrite earlier messages:
    1. The working memory block (`workmem.attach`, orchestrator.py:1554) is added to the latest tool result, then
       removed from it on the next turn. The previous tool message changes every turn (639 → 45 characters).
    2. `history.py` shortens old `write_file` bodies outside the last 6 messages (`KEEP_RECENT = 6`). The window
       moves one message per turn, so one earlier message is rewritten per turn (2,697 → 285 characters).
  - **L1 (verified live).** On Cyber Coder the reasoning switch flips per turn: `think` null → false → null.
    - Each flip re-read the whole prompt: 6.5 / 9.4 ms per prompt token in run 1, 7.8 / 5.9 / 6.4 in run 2.
    - A turn without a flip read from cache: 1.0–1.35 ms.
    - The same switch appears on the cloud as `chat_template_kwargs.enable_thinking`.
  - **L3 (cause found).** After a failed command, a "Debugging guidance (a command just failed)" section is inserted
    in the middle of the system prompt for one turn, then removed.
    - The request with it re-read everything: 4,584 tokens, 83 s, 18 ms per token. This is the 82 s of round 1.
    - Removing it made the next request smaller. The earlier "history rewrite" hypothesis was wrong.
    - The same toggle breaks the cloud cache whenever a command fails.
  - **L2:** not reproduced; see §8.
  - **X6:** not measurable in this capture, because all of AI IQ's EVREN requests went to one model.
  - **Local l2_log_parser:** reading the log grew the prompt to 13,264 tokens. Its prefill took 291 s
    (22 ms per token, new text, not a re-read), and the next answer did not end within the time limit. This is a
    local speed limit with large tool output, noted for L1/X7.
  - Secret scan: the three runs started after it was added ended with `secrets_found: []`; the first local run
    (started before) was scanned read-only, with no hit.

- [x] **Step 4 (E1), done 2026-12-11.**
  - Code:
    - `backend/app/agents/evidence.py`: `command_as_run(shell, command)` gives the command line as it ran.
      - A single line given to an interpreter shell (python, node, deno, php, ruby, perl) gets the interpreter in
        front: `python test_calc.py`.
      - A lone script in a system shell gets the interpreter of its extension.
      - A line that already names a runner or program, and multi-line source code, stay as they are.
    - `orchestrator.py`: the `run` evidence is recorded with that command.
    - No task or file name is involved: the existing runner patterns and the output rule decide.
  - Live check, AI IQ only (runs `2026-12-11_1533_step4-e1-*` and `_1558_step4-e1-evren-capture`):

    | Model | l1_fix_bug | l3_migrate_storage | Before (round 2 / step 3) |
    |---|---|---|---|
    | EVREN | 13/13, 9 s; capture run 13/13, 13 s | 14/17 | 11/13 and 11/13; 6/17 and 8/17 |
    | 120B | 13/13 | 17/17 | 13/13, 17/17 (no regression) |
    | local | 13/13 | 6/9, time limit | 13/13; l3 not run locally before |

  - The mechanism fired.
    - In the EVREN capture, AI IQ ran `run {"shell": "python"} test_calc.py`, which printed nothing with exit 0.
    - The next request carries "[App note: this is NOT a passing test run - the command exited 0 but its output
      shows no test result ...]" in that tool result.
    - The model then ran `python -m pytest test_calc.py`: first exit 1, then a fix, then exit 0. It answered only
      after that report.
    - In none of the runs did an answer say "tests pass" without a runner report. The criterion is met.
  - What step 4 does not fix:
    - EVREN l3_migrate_storage still fails 3 hidden tests: a model quality limit on the VL model (X1). The given
      tests pass through pytest.
    - The local l3 time-out wrote a fifth book into the delivered `library.db` during its own check, so FINDINGS #35
      is reopened for local models (§6).

- [x] **Step 5 (E2), done 2026-12-11; the criterion is met in its intent, with one strict part not met (below).**
  - Code:
    - `checks.py`: `input_files` lists the files the request names that were on disk, non-empty, before the task
      started. `content_lines` and `shows_content` decide whether a file's text reached the model.
    - `orchestrator.py` `input_note`: content exposure is tracked apart from file access.
      - A file counts as seen when `read_file` read it, or when one of its distinctive lines is in a tool result or
        an earlier message.
      - A command that only names the file does not count.
      - At the first program written (`write_file` / `edit_file` of a code file) while a named input is unseen, one
        note names it. Nothing is blocked, and each file is named only once.
    - The old `_unread_files` stays unused.
  - Live check, AI IQ only, with capture (runs `2026-12-11_1601_step5-e2-evren`, `_1605_step5-e2-120b`,
    `_1606_step5-e2-local`):

    | Model | l1_json_csv | l2_log_parser | Before |
    |---|---|---|---|
    | EVREN | **8/8**, 13 s | 3/11, 214 s, 63 requests | 5/8; 3/11 with "the log file was empty" |
    | 120B | 8/8 | 11/11 | 8/8, 11/11 (no regression) |
    | local | 8/8 | not run (it hits the time limit locally on prefill, step 3) | — |

  - The note fired only on EVREN, where the model wrote the program first. In both tasks the request bodies show it
    in the result of the `write_file`.
    - On 120B and locally the model read the inputs first, so no note was sent: no false reminder.
    - After the note the EVREN model read the input in both tasks (`read_file logs/app.log` lines 1–50, then 1–100).
    - l1_json_csv went from 5/8 to 8/8.
  - l2_log_parser on EVREN still fails, for a different reason.
    - The answer no longer says the log is empty. It says honestly that 0 of 420 lines matched and that the regex is
      the likely cause.
    - The VL model (X1) could not write a matching pattern in 16 tries. AI IQ's round guard closed the task
      (`same_calls_6x`).
    - This is model quality plus the repeat behaviour of step 7, not E2.
  - Strict part not met: "read before the parser is written". The note can only come after the first program is
    written, because that write is what shows the model is about to rely on the input. On EVREN the input was read
    one turn after the first write, and before every later version of the parser. Holding the write back would be a
    block, which the fix rules out.

- [x] **Step 6 (N1), done 2026-12-11.**
  - Code:
    - `backend/app/llm/usage.py`: pace caps on two levels.
      - The key (`pid`): its configured `rpm` is the shared ceiling for all its models together.
      - Each model on it (`pid|model`).
      - A cap is halved only when a 429 comes while we send at ≥ 50% of it, at most once per 10 s burst, and it
        grows by a tenth of the ceiling per minute without a 429.
      - 429s on two models of one key within a minute lower the shared ceiling too.
      - No set of counters can send faster than the key's ceiling: every request counts in the shared window.
      - Replaces the old rule (0.75 × AI IQ's own last-minute count, for 10 minutes).
    - `router.py` passes the model to `pace` and `note_rate_limit`.
    - `orchestrator.py`: a 429 without Retry-After is retried after 2, 4, 8, then 10 s, with jitter, and gets twice
      the retry budget (each 429 costs about 0.1 s). Retry-After / reset headers still win when given.
  - Live check, 550B, AI IQ only, five tasks. Outside-model time in seconds:

    | Task | Round 2 | 1st check (waits up to 32 s) | 2nd check (waits capped at 10 s) | Limit (2 × OpenCode) |
    |---|---|---|---|---|
    | l1_fix_bug | 103 | 8 | **4** | 28 |
    | l1_json_csv | 114 | 71 | **27** | 120 |
    | l2_cli_tool | 472 | 88 | **43** | 238 |
    | l2_log_parser | 156 | 106 | **14** | 26 |
    | l3_migrate_storage | 219 | 146 | **24** | 56 |
    | Total | 1,064 | 419 | **112** | 468 (OpenCode alone: 234) |

    - Runs: `2026-12-11_1612_step6-n1-550b`, then `_1625_step6-n1b-550b`.
    - In the second check every task is within its limit. Total wall time is 356 s against 1,254 s in round 2.
    - 429s were 29 of 68 requests (43%); round 2 had 14%, because the old rule paced AI IQ down to about one request
      a minute. The other agents had 42–75% in round 2.
  - Checks: 13/13, 8/8, 9/9, 11/11 and 16/17 (round 2: 17/17).
    - The lost check is the hidden `test_borrow_and_delete`: the model's `get()` returns `borrowed` as `1`, not
      `True` (run on the saved workspace).
    - That is the content of the code the model wrote; pacing only changes when requests are sent. It is recorded
      here and not hidden.
    - The first check also lost "library.db holds the 4 seed books": the model's own check added a book to the
      delivered database. That is FINDINGS #35 again, now plan step 9b.

- [x] **Step 7 (E3a), done 2026-12-11.**
  - Cause, from the source:
    - In `tooling.py` every `run` that is not a plain read counts as a state change, and a state change set every
      other command's repeat count back to 0.
    - A batch of curl calls therefore reset one another on every pass, and "Not run again" (third identical failure)
      could never fire.
  - Fix: a command resets the others only when it worked and gave a new result. A failed call, or one that gave its
    previous result again, does not.
  - The live checks found two more engine faults in the loop guards, both fixed:
    1. **The "same reply 3 times" guard depended on the protocol.**
       - It closed the tools on three identical replies. With the text protocol (EVREN) a tool call is part of the
         reply, so three identical `read_file` calls closed the tools at once (first check, 9/13, closed at 161 s,
         and the trace did not say which guard did it).
       - Native calls leave the reply empty and were never counted.
       - Now a reply with tool calls is left to the round guard (state-aware: a note at 3, tools closed at 6). When
         this guard does close the tools, the trace records `closed_by: same_reply_3x`.
    2. **A read loop was invisible to the round guard (verified live).**
       - Second check: EVREN read `api/server.py` 44 turns in a row until the 60-turn budget ended the task.
       - Reads are exempt when a trim took their result away (`ctx_epoch`). `shrink_old_steps` counted the older
         copy of a file read again as lost, although its newer copy was still whole. Every repeat therefore moved
         the epoch on, and the round guard never saw two equal rounds.
       - Now `history.py` marks older copies whose newest read stays whole as superseded, not lost. On a simulated
         history, 12 reads of one file count 0 lost; 12 different files over the read budget still count 9.
  - Live checks, l3_rest_api, AI IQ only:

    | Run | EVREN checks | EVREN end | Most identical failed commands in a row, no change | 120B checks |
    |---|---|---|---|---|
    | Round 2 | 12/13 | 1,117 s | the same batch 13 times | 13/13 |
    | `_1633_step7-e3a` | 9/13 | tools closed by the same-reply guard (fault 1) | 2 | 13/13 |
    | `_1639_step7-e3a-b` | 12/13 | 60-turn budget, 44 identical reads (fault 2) | 0 | 13/13 |
    | `_1643_step7-e3a-c` | 11/13 | answer, 220 s | 1 | 13/13 |

  - Criterion met in all three runs: no failed command ran more than 3 times without a change. 120B 13/13 each time
    (no regression).
  - Not verified live (rule 10):
    - The 13-batch curl loop did not come back, so "Not run again" did not have to fire.
    - In the third run EVREN did not loop on reads, so the fix for fault 2 was not seen firing either.
    - Both are fixed in the source, and the faults behind them were seen live.
  - EVREN's lost checks are hidden API tests (`test_list_returns_all`, `test_delete`, `test_persisted_in_sqlite`):
    the content of the model's code.
  - Third run:
    - 194 s of its 220 s were outside the model. That was tool time: the model's own test script took 31–42 s a
      run, about 3 s a request to `localhost`.
    - Hypothesis: Windows tries `::1` first while uvicorn listens on IPv4 only. Not measured yet.

- [x] **Step 8 (L1, X2, L3), done 2026-12-11.**
  - Code:
    1. **L1, `learning.py`:** B8 decides on the prompt time per token: the switch turn against the next turn, with a
       factor of 2.5 and at least 8 s.
       - The decision is stored under the model, its Ollama manifest digest (weights + template + parameters, from
         `/api/tags`) and the window size, so a re-pulled model or another `num_ctx` is measured again.
       - Learned in the middle of a task, it no longer turns reasoning back on in that task. That flip was a second
         full re-read (request 4 of the step 3 capture, 43 s).
    2. **X2, working memory (`orchestrator.py`):** the block is written into the history for every provider, only
       its new lines, as the local path already did. It no longer rides on a copy of the latest message.
    3. **X2, shortening (`history.py`):** on the cloud, old steps are shortened in batches of 8 messages
       (`SHRINK_BATCH`); between two moves nothing earlier is rewritten. Locally it is unchanged (shortened only
       near the budget).
    4. **L3:** the debugging guidance is no longer put into the system prompt after a failed command. It goes once
       per task with the failing result, in the history. A role the user chose (`@debugger`) stays the system role.
  - Found on the way:
    - `local_runtime.models_dir()` looks in `~/.ollama/models` on this machine: Ollama's store is set in the Ollama
      app, not in `OLLAMA_MODELS`, and the newer `manifests-v2` layout is not known. The model identity therefore
      comes from `/api/tags`.
    - `model_blob()` uses the same path and is probably wrong here too. Not measured; left for a later step.
  - Live check 1, 120B, the 17 round-2 tasks, AI IQ only (`2026-12-11_1652_step8-x2-120b`, captures in
    `captures/step8-120b`):

    | Measure | Round 2 | Step 8 | Criterion |
    |---|---|---|---|
    | Fresh input | 680,652 | **584,057** (−14.2%) | lower ✓ |
    | Total input | 1,795,004 | **1,737,433** (−3.2%) | ≤ 1.80M ✓ |
    | Output tokens | 81,970 | 84,541 (+3.1%) | ±10% ✓ |
    | Median TTFT | 0.88 s | 0.86 s | not higher ✓ |
    | Total time | 795 s | 704 s (−11.5%) | not higher ✓ |
    | Checks | 199/200 | 199/200, no task lost one | ✓ |

    - The cached share went from 62.1% to 66.4%. The base prompt did not grow.
    - The mechanism was checked in the captures: requests that only appended to an earlier prefix went from 7 of 20
      (step 3) to 85 of 131.
    - Still changing mid-task (optimization opportunity, not this criterion): a few system-message changes at 4–7
      messages, and assistant messages at the batch boundaries.
  - Live check 2, local Cyber Coder, the 8 simple tasks (`_1706_step8-l1-local`, captures in `captures/step8-local`):

    | Measure | Round 1 | Step 8 | Criterion |
    |---|---|---|---|
    | Request-2 TTFT, median | 18.65 s | **6.4 s** | < 8 s ✓ |
    | Checks | 46/46 | 46/46 | ✓ |
    | s_add_function | 162 s (one request 82 s) | 61 s | — |
    | s_rename | 641 s | 217 s | — |

    - B8 learned the switch in the second task: 6.66 ms per prompt token on the switch turn against 1.34 on the
      next (5×). From then on, reasoning did not switch again. No mid-task flip back, and no mid-task system-prompt
      change in any of the 34 requests.
  - Recheck after the identity fix (the key had an empty digest because the app's model ids carry `ollama:`):
    `_1718_step8-l1b-local` stored the decision under `…|3cb2ce321fc9|32768`, 3 tasks 13/13, request-2 TTFT
    median 7.1 s (the first task learns, 23.4 s).
  - Not covered (optimization opportunity): the first request of every new task re-reads about 3,300 tokens (about
    21 s), because the system message differs from task to task (86% shared prefix). This is the X7/B12 area, not
    this step's criterion.

- [x] **Step 9 (E3b, E4b, E4d, #35), done 2026-12-11; two regressions found, now items R1 and R2 of §A.**
  - Code:
    - `checks.py`: an `ERROR_PLAYBOOK` entry for curl exit 3/6 and bad URL errors: send the body from a file
      (`-d @body.json`) or use Python `urllib`.
    - `registry.py`: F841 and B904 come back in one "Tidy-up" line after a write; they are not counted as errors and
      never fixed by the app.
    - `verify.py` + `shell_tools.py` (#35): a check command (a test script, `python -c`, a script shell) that changes
      a data file (.db, .sqlite, .json, .jsonl, .csv) which existed before it gets one note: it wrote into the real
      data; restore it and test against a copy. Once per file per task; the run's result is unchanged.
  - Live check, AI IQ only (runs `2026-12-11_1728_step9-evren`, `_1745_step9-120b`, `_1754_step9-550b`,
    `_1802_step9-local`):

    | Task | EVREN | 120B | 550B | Local | Round 2 (EVREN / 120B / 550B) |
    |---|---|---|---|---|---|
    | l2_cli_tool | 9/9 | 9/9 | — | — | 8/9 / 9/9 / 9/9 |
    | l3_migrate_storage | 6/17 | 17/17 | 17/17 | 10/17, closed (`same_reply_3x`) | 6/17 / 17/17 / 17/17 |
    | l3_rest_api | 10/13 | 13/13 | — | — | 12/13 / 13/13 / 13/13 |
    | l5_feature_spec | 14/18, closed (`same_calls_6x`) | 18/18 | — | — | 13/18 / 17/18 / 18/18 |
    | l6_long_project | 11/17, closed (`same_calls_6x`) | 17/17 | 16/17, step limit | — | 16/17 / 17/17 / 16/17 |
    | w_search_docs | 5/5 | 5/5 | — | — | 4/5 / 5/5 / 5/5 |

  - 120B: 79/79, one check more than round 2 (78/79), no regression.
  - EVREN l3_rest_api 10/13: the same three hidden API tests as in step 7. Round 2 and the three step 7 reruns on the
    same VL model gave 12, 9, 12 and 11. This is the model's spread on this task, not a new failure class; it is
    measured again in the X1 rerun.
  - What fired:
    - The #35 data note: VERIFIED LIVE on EVREN l5_feature_spec (`used_coupons.json`, after the model's pytest run).
    - The curl playbook: no curl error in any run, so it did not have to fire (E3b SYMPTOM ABSENT).
    - E4b: w_search_docs 5/5 on EVREN and 120B (SYMPTOM ABSENT).
    - The tidy line: not seen firing.
  - Regressions, with their causes (no hypothesis):
    1. **550B l6_long_project** finished in round 2 and ended on the step limit here. 61 requests, 34 of them 429,
       27 model answers: provider retries count as steps (R1). Step 6 made the retries short and more frequent, which
       exposed it.
    2. **The same task delivered two F401 imports**, because the unused-import cleanup runs only on a finished task
       (R2).
    3. **EVREN l6_long_project 16/17 → 11/17.** All 44 requests went to `qwen3-vl-30b-a3b` (119 of 119 in the whole
       EVREN run), and the round guard closed the task after 6 identical reads. In round 2 part of this task's
       requests went to the flash model. Cause: X1; item R5 waits for the X1 rerun.
  - Local l3_migrate_storage 10/17 (step 4: 6/9 on the time limit): the model read every input first, then wrote
    the new `storage.py` in a mixed call form that the parser dropped without a word. Its `run` calls in the same form
    were hidden three times, the same-reply guard closed the tools, and the answer was raw call syntax: items P1 and
    P2. No `library.db` was created, so #35 could not be measured locally.
  - EVREN l3_migrate_storage: the model replaced `library/storage.py` without reading it, then changed the given
    tests and `service.py` to fit: items R3 and R4.

## 10. Round 1: local Cyber Coder, simple tasks (unchanged)

| Task | AI IQ 300 | Cline |
|---|---|---|
| s_hello | 3/3, 86 s | 3/3, 177 s |
| s_add_function | 13/13, 162 s | 13/13, 124 s |
| s_fix_syntax | 4/4, 69 s | 4/4, 100 s |
| s_word_count | 4/4, 48 s | 1/4, 224 s |
| s_json_config | 6/6, 47 s | 6/6, 110 s |
| s_rename | 6/6, 641 s | 6/6, 394 s |
| s_csv_sum | 5/5, 67 s | 5/5, 173 s |
| s_readme | 5/5, 48 s | 5/5, 100 s |

## Runs

| Run | Model | Agents | Tasks | State |
|---|---|---|---|---|
| 2026-12-10_2054_simple-cyber | Cyber Coder (local, CPU, 32K) | AI IQ 300, Cline | 8 simple | finished |
| 2026-12-10_2254_full5-nvidia | Nemotron 120B + 550B | all five | 17 | deleted (H4) |
| 2026-12-11_0000_full5-nvidia | Nemotron 120B + 550B | all five | 17 | deleted (H1) |
| 2026-12-11_0135_full5-evren | evren:auto | all five | 17 | finished; models differ per agent (X1) |
| 2026-12-11_0641_full5-nvidia | Nemotron 120B, then 550B | all five | 17 + 17 | finished |
| 2026-12-11_2317_speed-same-time | evren:auto | AI IQ 300, OpenCode | 2 | finished; same hour: 13/13 + 17/17 both; per-model speed swings both ways (l3 deepseek AI IQ 58, OpenCode 17 tok/s) |
| 2026-12-11_2336_speed-s1 | evren:auto | AI IQ 300, OpenCode | 2 | finished; S1 (no preserve_thinking on a router alias, as OpenCode sends): no measurable speed change; l3 gap = one 2,482-token write routed to qwen3.8 (189 s) vs OpenCode's 1,923-token write routed to deepseek (61 s) |

Reports: `runs/<id>/report/REPORT.md` and `REPORT.tr.md`. The run logs were checked for keys: none found.
