# Open items after the retest — 8 December 2026

[Türkçe](INCELENECEKLER_2026-12-08.tr.md) · Previous report: [BUYUK_TEST_2026-12-08.md](BUYUK_TEST_2026-12-08.md)

This file lists only what still has to be investigated after the plan P1–P9 was applied and each model's failed tasks were run again. The full findings and the plan are in the previous report.

## 1. How the retest ended

- EVREN auto, Nemotron 3 Ultra 550B and Nemotron 3.5 Super 120B finished their failed tasks and the Playwright MCP task.
- Cyber Coder (local, CPU) ran research, eshop and browser_nav. The user then ended the test. agent_team, wf_video, factory and mcp_playwright did not run for this model, and its traces were not saved because the run was stopped before the report.
- After the stop, every test process was ended by its PID. 363 leftover key copies (`secrets.json`) in the temporary test folders were deleted, and no stray process was left.

| Model | Full pass | Still failing |
|---|---|---|
| EVREN auto | documents, skill_flowchart, file_calc, eshop | multi_file, storefront, todo_project, browser_nav, agent_tester, agent_team, wf_news, wf_table, factory, mcp_playwright |
| 550B | research, agent_team, mcp_playwright | factory |
| 120B | wf_table, mcp_playwright | eshop (budget), agent_team, wf_news, factory |
| Cyber Coder | research | eshop (timeout), browser_nav |

## 2. Fixed during the retest (needs a live check)

These app errors were found in the retest traces and fixed with tests (`tests/test_big_test_fixes.py`, 31 tests). They have not been run with a real model yet.

- **R1 A tool call written on one fenced line was not run.** EVREN wrote ```` ```tool name="read_file" path="calc.py"``` ```` and the turn ended with that text as its answer (agent_tester 0/1 in 3 s). `extract_inline_calls` now reads it.
- **R2 The model tried to install the Playwright MCP that was already connected.** EVREN searched and added a made-up npm package (mcp_playwright 0/3). `mcp_search` and `mcp_add` now say that the server is connected and name the browser_* tools. `mcp_search` also accepts `service=` and `name=`.
- **R3 A silent team member stream held the task for 20 minutes.** On 120B, the second team call started the members and no event came until the task was cancelled at 1200 s. A member's stream now stops after 240 s without an event (900 s on a local model), is tried once more, then the part fails with a message.
- **R4 A workflow draft with one extra closing bracket was refused.** 120B wf_news ended with HTTP 422 "Extra data". `draft_json` now drops closers that match nothing and adds missing ones.

## 3. To investigate

### 3.1 App

- **I1 App Factory still runs out of time (B19 not solved).** 550B: 45 min timeout, no `docs/SECURITY.md`, no `README.md`, 2 stages open. 120B: budget, 1 stage open. EVREN: budget at 289 s with 8 of 8 stages still open. The stage clock note is not enough. A stage needs its own time share, and the document stage must run before the end.
- **I2 "budget" endings after a few seconds.** EVREN browser_nav (13 s), multi_file (42 s) and storefront (127 s) ended with status "budget". Check which limit closed them: `task_budget`, the open warning, or the new `closed_by` mapping in the orchestrator.
- **I3 The browser task is answered without the browser.** EVREN used only `browser_check`, wrote "1000 books" (the real count is 11) and no navigate or click step was made. Cyber Coder made 0 browser steps in 15 min. A count or a price taken from a page should need a navigate or snapshot step on that page.
- **I4 "Tests passed" without the tests of the task.** In todo_project EVREN wrote the files at the project root instead of `kutuphane/`, ran one command and claimed the work was done. The delivery check should compare the paths the request names with the files written.
- **I5 A team task is done without the team tool.** EVREN agent_team wrote the report itself (0 team calls). 120B's first team call had a member shape the tool did not accept, and its arguments are not in the trace. Record the refused arguments in the trace and accept that shape.
- **I6 Workflow drafts from cloud models are not valid JSON.** EVREN wf_table: "Expecting ',' delimiter". Local models already get JSON mode. Use the provider's JSON response format for cloud models that support it.
- **I7 Local model speed.** Cyber Coder passed every eshop check but needed more than 30 min, and research took 10 min. Measure where the time goes (prompt reading, thinking, tool results).
- **I8 Traces of a stopped run are lost.** The runner writes traces only with the final report, so a stopped run leaves nothing to inspect. Write each task's trace when that task ends.

### 3.2 Model behaviour (no app change planned)

- EVREN multi_file: an old name stayed in `pricing.py`, and hidden tests failed.
- EVREN storefront: the cart total logic was wrong (2 instead of 50, and lost on reload).
- EVREN wf_news: the summary did not cite source URLs.

## 4. Next steps

1. Run the four fixes R1–R4 with EVREN and 120B on the tasks that showed them: agent_tester, mcp_playwright, agent_team and wf_news.
2. Investigate I1–I8 from the traces in `eval/reports/20261208-193844`, `20261208-203143` and `20261208-211109`.
3. Run Cyber Coder's remaining tasks (agent_team, wf_video, factory, mcp_playwright) when there is time for a long local run.

## 5. Fixes for I1–I8 (no live test)

The user asked for the fixes without a new test run. Each fix has unit tests in `tests/test_big_test_fixes.py` (37 tests). The full suite passes (1018).

- **I1** When an App Factory stage runs for twice its share (12 min on a cloud model, 25 min on a local one), the app sets the next stage in progress. The long stage stays open at the end of the list, and the user sees the note `ai_note_stage_moved`. EVREN's factory run ended through the loop guard on a stale click, not through the clock.
- **I2** An error on someone else's site (books.toscrape.com) no longer counts as an open failure of the task (`guards.page_state`). The other short "budget" endings (multi_file, storefront) were real open failures: failing tests and a wrong cart.
- **I3** A request that names a web address and says to use the page (open, click, navigate) is sent back once when no page step was made: `browser_check` alone does not count (`checks.method_gap`).
- **I4** When the request says to build in a folder ("kutuphane/ klasöründe … yaz"), the files that the next sentences list are expected in that folder. Turkish suffixes (`models.py'de`) are read too. The existing delivery check then names the files that were written somewhere else.
- **I5** A request for a team of agents is sent back once when the team tool was never called. The team tool takes more shapes: a title-to-task map, "Title: task" strings, a Python-style list and a list sent as a string. A refused call names what it received, so the trace keeps it.
- **I6** Workflow drafts ask cloud servers that support it for their JSON mode (`response_format`). The server list is `providers.JSON_MODE_HOSTS`.
- **I7** The note about the request time limit in the system prompt was computed with each turn's speed, so the prompt changed every turn and no prompt cache could be reused. It is now computed once per task. Cyber Coder's time goes mostly to reading the prompt on the CPU (eshop: about 94 s per turn), and compaction of the context still makes it read the prompt again.
- **I8** The eval runner makes the report folder at the start, and writes each task's trace and `partial.json` as soon as that task ends.
