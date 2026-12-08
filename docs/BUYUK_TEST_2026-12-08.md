# Big test, findings and fix plan — 8 December 2026

Turkish: [BUYUK_TEST_2026-12-08.tr.md](BUYUK_TEST_2026-12-08.tr.md)

Four models ran the same 20 tasks, one model at a time and one task at a time. Each task ran in its own isolated app instance (temporary data folder, port 8251, no real keys copied). The tasks covered App Factory, Workflow Studio automations, to-do lists, file create/read and calculation, web research, documents, a web project (e-shop) and system tests: MCP calls, real-browser navigation, the Playwright MCP, agents, the team tool, commands and skills. This report lists the errors found and the plan. The plan has **not** been applied yet.

## 1. Setup

- Models: `evren:auto`, NVIDIA Nemotron 3 Ultra 550B (`nemotron-3-ultra-550b-a55b`), NVIDIA Nemotron 3.5 Super 120B (`nemotron-3.5-super-vl-120b-a12b`) and the local Cyber Coder (`ollama:cyber-coder-uncensored`, CPU).
- Tasks (eval/tasks.py, eval/tasks_big.py): research, documents, fix_python, multi_file, storefront, translation, skill_flowchart, file_calc, todo_project, eshop, browser_nav, cmd_skill, agent_tester, agent_team, mcp_tools, wf_news, wf_table, wf_video, factory and mcp_playwright. The Playwright MCP task runs as a separate run, because with the Playwright MCP switched on the whole run sends the built-in browser tools to the MCP (B1).
- Time limits: 30 min per task by default, 45 min for App Factory, 15 min for the Playwright MCP task.
- Reports: [EVREN](../eval/reports/20261208-132629/report.md) · [550B](../eval/reports/20261208-143243/report.md) · [120B](../eval/reports/20261208-154431/report.md) · [Cyber Coder](../eval/reports/20261208-183744/report.md). The Playwright MCP runs are in the folders next to them (132650, 143313, 154829, 185248).

## 2. Results

Score = passed checks / checks. A failed draft or an early stop runs fewer checks, so totals are compared with the number of fully passed tasks. The todo_project row of the three cloud models is rescored from the traces. The old check counted steps, not to-do events (EVREN 5, 550B 7, 120B 3 to-do updates).

| Task | EVREN auto | 550B | 120B | Cyber Coder |
|---|---|---|---|---|
| research | 10/10 | 9/10 dead link | 10/10 | 9/10 dead links |
| documents | 2/4 budget | 7/7 | 7/7 | 7/7 |
| fix_python | 3/3 | 3/3 | 3/3 | 3/3 |
| multi_file | 2/4 budget | 4/4 | 4/4 | 4/4 |
| storefront | 0/3 8 s | 7/7 | 7/7 | 7/7 |
| translation | 3/3 | 3/3 | 3/3 | 3/3 |
| skill_flowchart | 0/1 9 s | 7/7 | 7/7 | 7/7 |
| file_calc | 4/6 wrong totals | 6/6 | 6/6 | 6/6 |
| todo_project | 5/7 | 8/8 | 8/8 | 8/8 |
| eshop | 8/12 | 12/12 | 11/12 | 3/9 timeout |
| browser_nav | 1/5 | 5/5 | 5/5 | 4/5 |
| cmd_skill | 5/5 | 5/5 | 5/5 | 5/5 |
| agent_tester | 5/6 | 6/6 | 6/6 | 6/6 |
| agent_team | 0/4 3 s | 3/4 no team | 3/4 no team | 0/4 timeout |
| mcp_tools | 5/5 | 5/5 | 5/5 | 5/5 |
| wf_news | 0/4 draft 422 | 9/9 | 8/9 no URLs | 9/9 |
| wf_table | 6/7 no version | 7/7 | 6/7 no version | 7/7 |
| wf_video | 10/10 | 10/10 | 10/10 | 0/2 draft not JSON |
| factory | 7/8 budget | 4/8 timeout | 6/8 budget | 4/8 timeout |
| mcp_playwright | 2/3 no MCP | 2/3 no MCP | 2/3 no MCP | 0/3 timeout |
| **Total** | **78/110** | **122/129** | **122/129** | **97/118** |
| **Fully passed tasks** | **6/20** | **16/20** | **14/20** | **13/20** |

- **No model used the Playwright MCP in any run.** The cause is in the app (B17), not in the models.
- **No model could build a team.** The tool refuses when no multi-model pool is set up (B21).
- The cloud NVIDIA models are close. Their remaining losses are App Factory time and the two app errors above.
- Cyber Coder (local CPU, about 16 tokens/s) passes most single-goal tasks. It runs out of time on long ones (eshop, team, factory, MCP), and the main cause is long reasoning with no action (B25).
- EVREN auto loses mostly to early stops after an announcement (B3), answers it never checked (B5, B6) and broken workflow drafts (B9).

## 3. Closed before the test

These open items from the morning were closed first. Each has its own tests (69 pass):

- **CHANGE_CLAIM in 16 languages.** "I updated / created it" in an answer is recognised in Turkish, English, German, French, Spanish, Italian, Portuguese, Dutch, Russian, Ukrainian, Arabic, Persian, Chinese, Japanese, Korean and Hindi. A plain answer is not taken as a change claim (`tests/test_intents_third_language.py`).
- **Web document reading.** A page or document is downloaded once and kept for 10 minutes. Paging (`start_index`) and document questions read from that copy. Errors are not cached, and local or private addresses are always read live (`tests/test_fetch_page_cache.py`).
- **Screenshot load.** File, gallery and search cards ask for a 400 px WebP thumbnail of the whole image instead of the full file, with ETag/304 so it is not downloaded again. The viewer still opens the original (`tests/test_image_thumbnails.py`).
- **Call-syntax leaks (added mid-task).** `query="..."`, `q=...`, `url=...` pairs and JSON fragments written into a tool body no longer reach the search text or the step title. The parser lifts them into arguments, `clean_query` strips them, and the step title shows the clean words (`tests/test_call_syntax_leaks.py`, 11 tests).

Still the user's own step: the first real send of each notification channel (SMS, Discord, Telegram, push) with the **Test** button and the user's own keys. No real key was used in these tests.

## 4. Findings

### 4.1 App errors (to fix)

- **B17 (critical) Playwright MCP is always refused.** `mcp server=playwright` returns "Do not use the playwright MCP server: use the built-in google tool…". `mcp_client.hidden_servers()` holds the Playwright server too, and the refusal text was written for the Google servers. Every model tried or was told to use the MCP and got 0 calls (mcp_playwright 2/3, 2/3, 2/3, 0/3). Source: `backend/app/tools/agent_tools.py` `hidden_servers` check.
- **B23 (critical) No guard against runaway disk growth.** In the App Factory release stage the 120B model wrote `make_dist.py` with `os.walk('.')`. The script zipped `dist/` into itself (66.7 GB + 4.6 GB), and drive C: reached 0 bytes free. The app has no limit on a command's disk growth and no free-space floor. The release stage offers no ready packager that leaves out `dist/` and archives. Evidence: `eval/reports/zip_evidence.txt`.
- **B24 Processes started by the model outlive the task.** MariaDB (`mysqld.exe`), downloaded and started by the model from the task folder, kept running after the task and the app closed. The model also downloaded Windows MariaDB instead of using the configured WSL MariaDB.
- **B21 The team tool needs a multi-model pool.** It returns "No multi-model pool is set up; do the work yourself." even when the user asks for an agent team (`backend/app/agents/team.py`). A team of sub-agents on the same model should be possible. Cyber Coder's own team call had the wrong shape ("Give 1-6 parts as {"members": …}"), so the tool should also accept looser shapes.
- **B3 An announcement with a code block ends the turn.** `is_announcement` requires no code fence, so a "plan first" answer with a ```mermaid or ```todo block counts as the final answer (EVREN: agent_team 3 s, storefront 8 s, skill_flowchart 9 s).
- **B4 A fenced ```todo JSON list is not taken as the todo tool** (EVREN storefront).
- **B5 A calculation without a tool is accepted.** EVREN computed the region totals in its head, all five totals and the grand total were wrong, and the task ended "ok" in 4 s. A calculation request should require a run or a calculation tool.
- **B6 "Tests passed" without a test file is accepted.** EVREN wrote "10/10 tests passed", but `test_library.py` did not exist and no test ran.
- **B7 The app's own note is written into a file.** The model copied "[older step shortened …]" into a document. The write was refused, the model did not recover, and no DOCX was made (EVREN documents).
- **B8 A third-party page's warning blocks the task.** A Mixed Content warning on a site the user did not make became a "fix the page" blocker in `browser_check` (browser_nav).
- **B9 Workflow drafts fail.** EVREN referred to `{{title}}` / `{{source}}`, which name no step, in 2 of 2 drafts, and three repair rounds did not fix it. Cyber Coder gave invalid JSON in all three attempts (wf_video). Drafts need a JSON mode (Ollama `format`) and repair hints that list the valid step names.
- **B10 A run whose steps were all skipped is "ok".** A workflow run that did no work is reported as a success.
- **B12 App Factory stages are not in the run's end record.** `open_todos` is empty (None) in every factory trace, so the open-stage check cannot be made.
- **B19 App Factory runs out of time before the documents and the browser test.** 550B and Cyber Coder hit 45 min without `SECURITY.md`, `README.md` or a browser test, and 120B stopped on the budget without a browser test. The stage order and stage budget let early stages use all the time.
- **B20 Dead source links are delivered.** 550B added a trailing "/" (`sqlite.org/copyright.html/` → 404). Cyber Coder made up two URLs. The research delivery check should open each cited link before the final answer.
- **B22 A partial to-do update leaves the first item running.** The "Next:" message then points to an item that is already done.
- **B25 Long reasoning with no action is not cut on the local model.** In the Cyber Coder Playwright task one turn wrote about 10,400 tokens in 900 s without one tool call. In agent_team one turn wrote 7,070 tokens in 767 s. The cut (`LOCAL_THINK_CAP`, `backend/app/agents/streaming.py`) fired twice in eshop but not in these two turns. Its conditions must be checked.
- **B26 The app's own repository hint leaks into unrelated tasks.** In agent_team, Cyber Coder ran `gh repo view AppsTRDesign/AI-IQ-300` and `gh api repos/...` (with wrong arguments). The repository hint in `backend/app/agents/prompts.py` should be given only for questions about the app itself.
- **B2 The MCP error text is only "### Error".** The real message from the server is lost, so the model cannot see why the call failed.
- **B1 With the Playwright MCP on, the built-in browser tools go to the MCP.** The MCP cannot open `file://` pages and there is no fallback to the built-in engine.
- **B15 A page with runtime errors is delivered.** EVREN's e-shop threw `products.find is not a function`, its cart stayed at 0, and the task ended "ok". The app's browser check should block delivery on page errors of the user's own project.
- **B11 The workflow CSV had no version number** (EVREN and 120B, wf_table). 550B and Cyber Coder passed with the same flow. To be investigated: the search step result or the ai step prompt.

### 4.2 Model behaviour (not app errors)

- EVREN `multi_file`: an old name was left in `inventory.py` and hidden tests failed.
- EVREN / 120B `eshop`: they used selectors other than the ones asked for (`.add-btn`), or the cart was lost on reload.
- Cyber Coder `eshop`: in 30 min it wrote only `index.html` and `style.css`, with no `app.js` or `products.json` (B25 is part of the cause).
- 550B / 120B `agent_team`: they wrote the report themselves after the team tool refused (B21).

### 4.3 Test harness errors (already fixed)

- The workflow speech step was searched as "tts". The tool is `text_to_speech`, and the match is now by substring.
- An empty `wf_news` file passed the "no unfilled reference" check. Content is now required.
- `todo_project` ran pytest from the wrong folder (ModuleNotFoundError). It now runs from the project root first.
- To-do use was counted from steps. It is now counted from `todo` events, and the three cloud models were rescored.
- In the first EVREN run (130459) the Playwright MCP was on for every task (B1). That run is kept as evidence only, and the fair run is 132629.

## 5. Incident: disk full

- During the 120B App Factory release stage the model's zip packed itself (B23). Drive C: reached 0 bytes free, and the Cyber Coder and 120B Playwright runs could not start.
- **Deleted:** the two runaway zips (66.7 GB and 4.6 GB) in the kept test folder, and one leftover key copy (`secrets.json`) in a test folder that could not shut down cleanly. The stray `mysqld.exe` (B24) was stopped by its PID.
- The test runner now has a disk guard. Below 15 GB free it cancels the run and deletes files over 2 GB in the test folder. The two runs were then repeated.
- After the tests: 25 kept test folders (about 0.6 GB) hold no key copy, and no stray database or server process is left.

## 6. Plan

Priority order. Each item gets a test, then the failed tasks are run again for the four models, one at a time.

- [x] **P1 (B17, B2, B1)** Only the Google servers are refused, each with its own message. The Playwright MCP gets real calls. The MCP's real error text is passed through. A `file://` page or an MCP failure falls back to the built-in browser engine.
- [x] **P2 (B23)** A per-task disk growth limit and a free-space floor for commands, with the run stopped and the user told. The App Factory release stage gets a packager that leaves out `dist/`, archives, `node_modules` and `.git`.
- [x] **P3 (B24)** Processes started by a task belong to that task and are stopped when it ends, and when the app closes. Projects that need a database prefer the configured WSL MariaDB.
- [x] **P4 (B21)** The team tool works on the current model when there is no pool, and accepts looser member shapes.
- [x] **P5 (B3, B4, B22)** An announcement or plan with a code block does not end the turn. A fenced ```todo list becomes a todo call. A partial to-do update moves the "Next:" pointer correctly.
- [x] **P6 (B5, B6, B15, B20)** Delivery evidence: a calculation needs a run, "tests passed" needs a real test run, page errors in the user's own project block delivery, and cited links are opened before the final answer.
- [x] **P7 (B25, B26)** Long reasoning with no action is cut on local models in every task type. The repository hint is given only for questions about the app.
- [x] **P8 (B9, B10, B11)** Workflow drafts: JSON mode for local models, repair hints with the valid step names, a run with no step done is not "ok", and the wf_table version loss is investigated.
- [x] **P9 (B12, B19, B7, B8)** App Factory stages are written to the run record. The stage budget keeps time for documents and the browser test. The app's own notes are never written into files. Warnings from third-party sites do not block a task.
- [ ] **P10** Run again: the failed tasks for all four models, one model at a time. Then the full suite, e2e, TR/EN docs and a clean zip.

P1–P9 are applied. Retest results and open items: [INCELENECEKLER_2026-12-08.md](INCELENECEKLER_2026-12-08.md).
