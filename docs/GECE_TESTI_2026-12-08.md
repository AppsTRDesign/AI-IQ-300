# Night repairs and live tests · 8 December 2026

[Türkçe](GECE_TESTI_2026-12-08.tr.md)

This is the record of the scheduled session on the night of 8 December. First the open items of the [final repair plan](NIHAI_ONARIM_PLANI.md) were handled, then four models were tested live. The bugs those tests found were fixed in the order listed below. Nothing was committed, pushed or released.

## Plan items closed

| Item | Result |
|---|---|
| Cyber Coder store report | 7/7, 525 s, normal close (to-do 2/2). About 160 s of the time came from local prompt-cache misses. |
| Local context budget | The local trim threshold went from 55% to 75% of the window. Trims and summaries are now rarer. |
| Project tree within a task | For a local model the tree in the system prompt stays fixed for the task. New files are listed in the working-memory block. |
| Evidence going stale | Document and media changes (README, report, images) no longer make a passing test or browser check "stale". |
| Turkish character corruption | A command-output line with one broken UTF-8 sequence no longer falls back to the OEM code page. |
| Frontend build | `npm run build` passed. |

## Live test results (first round)

| Model | Tasks | Checks | Time | Note |
|---|---|---|---|---|
| EVREN auto | 6 | 29/32 | 32 min | Five-file change 1/4 with a false "done". Two tasks closed with budget status. |
| Nemotron 3 Ultra 550B | 6 | 32/32 | 5.5 min | 3 stale-ref errors; the model recovered. |
| Nemotron 3.5 Super 120B | 6 | 32/32 | 5.1 min | The document title was wrongly refused twice (engine bug). |
| Cyber Coder (local) | 4 | 17/17 | 19 min | Store 697 s; prompt-cache misses remain. |

Tasks: store (cart and persistence), Word and PDF document, broken Python fix, five-file rename, translation in chat, to-do web app. On the local model the document and web app tasks were skipped for time. Reports: [EVREN](../eval/reports/20261208-063649/report.md) · [550B](../eval/reports/20261208-065014/report.md) · [120B](../eval/reports/20261208-065532/report.md) · [Cyber Coder](../eval/reports/20261208-071455/report.md).

## Bugs found in the tests and their fixes

- [x] **H1 · Edit loop (EVREN).** During a rename the model sent the already-changed line five times and never saw the line that still had the old name. The "no change" reply now lists the lines, with numbers, that still use the old name.
- [x] **H2 · False "done" (EVREN).** The task closed as successful while the edits of `pricing.py` and `README.md` had failed. Files whose last edit failed and that nothing changed since are now tracked. The model is sent back once. If they are still open, the final answer gets an "edit NOT applied" row (TR/EN language key).
- [x] **H3 · A copied file reopens to-dos (EVREN).** An item proven by `todo/index.html` reopened when the same name was also written at the root. The task ended "open 4/7". The item stays closed while its proving files still exist.
- [x] **H4 · `browser_find` argument (EVREN).** The model sent `query=""` and `text="25"`. The same empty search ran six times and tools were switched off. `text`, `name`, `label` and `search` are now read as the query, in batch steps too.
- [x] **H5 · Document title (120B).** The report layout's `<h1>` title was not read in the DOCX cover cell. In the PDF it came last because of drawing order. The model had to turn the title into `<h2>`. DOCX headings are now read in document order, table cells included. PDF text is sorted by position on the page. The summary line shows the title too.
- [x] **H6 · Local prompt-cache misses (Cyber Coder).** When a tool group changed between turns, the whole prompt was processed again. Locally the offered tool set now only grows within a task. Each turn records a prompt and tool signature, so a change shows in the trace.
- [x] **H7 · Re-measurement.** After the fixes, EVREN (store, five files, web app), 120B (document) and Cyber Coder (store) were run again. Results are in the table below.
- [x] **H8 · Files in the wrong folder (EVREN).** In the web app task the model wrote the files at the project root instead of `todo/`, and the check found nothing. The delivery reminder now says where files with the same name exist. It asks the model to write them at the requested path and delete the stray copy. Web app went from 5/8 to 8/8.
- [x] **H9 · Undefined name (EVREN).** `models.py` used `@dataclass` without the import, and the task closed. Ruff's F821/F822/F823 lines are now tracked like a syntax error. The problem stays open until a real write changes the file. If it is still open, the final answer gets an "undefined name" row (TR/EN language key).
- [x] **H10 · Local trim causing cache misses (Cyber Coder).** Old steps were shortened on every turn, which rewrote the prompt. On the local model they are now trimmed only when the estimate passes 85% of the budget. Store went from 697 s to 468–476 s (three runs). Only two full prompt passes remain: the turn where a tool group is added and the turn near the budget.
- [x] **H11 · Key copy left by the evaluation (`--keep`).** With `--keep` the temporary folder kept a copy of `secrets.json`. The copy is now deleted at the end in every case; the folders kept for `--rescore` need no keys. Tonight's folders were deleted and the key copies from older runs were removed. The eval README (EN/TR) was updated.

### Re-measurement results

| Model | Task | Before | After | Report |
|---|---|---|---|---|
| 120B | Word and PDF document | 7/7, 110 s, 12 tool errors | 7/7, 35 s, 0 tool errors | [20261208-073248](../eval/reports/20261208-073248/report.md) |
| Cyber Coder | Store | 7/7, 697 s | 7/7, 468 s | [20261208-075106](../eval/reports/20261208-075106/report.md) |
| EVREN | Store | 4/7 | 7/7 | [20261208-075339](../eval/reports/20261208-075339/report.md) |
| EVREN | Web app | 5/8 | 8/8 | [20261208-080121](../eval/reports/20261208-080121/report.md) |
| EVREN | Five-file change | 1/4 | 2/4 | [20261208-080121](../eval/reports/20261208-080121/report.md) |

The five-file change is still a limit of the model. In the last run the logic gave 1.5 instead of 2.0, and the model left `price` as a parameter name. The engine now reports both open problems, so it no longer closes the task with a false "done".

## Observations (no engine change needed)

- In the 550B store task three clicks went to stale refs because the page re-rendered. The engine asked for a snapshot and the model recovered.
- In the five-file task 120B sent `write_file` with only `path` for four files. The engine refused with a clear error and the model wrote them correctly on the next turn.
- EVREN translated in 0.5 s in one turn; the source is short.

## Still open (closed on the morning of 8 December)

- [x] **A1 · Status of an answer with a warning.** An answer that went out under the app's own "not finished" warning was recorded as "ok". The three warnings ("not delivered", the status block, "unresolved") now set an `open_warning` mark. The task is then recorded as `budget`: not finished, and the Continue button shows. A new end-to-end check covers it: `budget resumable=True`.
- [x] **A2 · Source of `WinError 10053`.** The frame proxy's local server (`frame_proxy.py`) printed a traceback to the error stream when the browser closed a connection mid-response. It now uses the same quiet server class as the preview server (`QuietHTTPServer`). A `python -m http.server` started by the model writes the same block to its own output. The run check (`execution_check`) counted it as "an error in the output". It now leaves out only a block that ends in a client disconnect; a real error in the same output is still found. Tests: `tests/test_client_abort_not_error.py`.
- [x] **A3 · TR/EN word rules (P1.5, first part).** Delivery, to-do, test, calculation, how-to, file-edit and failure decisions now reach the same verdict in 14 more languages. Nine new intents were added to `intents.json`. The Turkish / English patterns are unchanged; other languages' words are tried only on text that is not Turkish or English. Stems likely to give false hits (Russian "ошибк", which also matches "ошибок нет") were left out on purpose. Test: `tests/test_intents_third_language.py` (43 cases: TR, EN, DE, ES, FR).
- [x] **A4 · Tool, skill, MCP and agent consistency.** A new test checks that every tool name the engine sets, the skill / agent `tools:` lists and the `<tool name>` examples use is a real tool. All 62 registered tools are in a group. Two fixes came out of it: the `google` group was missing from `need_tools`, so a model could never ask for it; and a generated skill listing Playwright MCP tool names was refused while that server was off. Test: `tests/test_tool_catalog_consistency.py`.
- [x] **A5 · Panel on screen.** An isolated instance (temporary data, mock model) was checked in the browser. The context meter (7K / 64K, components add up), compression (4 messages folded into a summary, "Summary active"), switching to a new chat (0) and back (1K), and the Notes, Ledger and Working memory tabs all worked. The only console errors were three manual calls of the check itself. Not checked: model switching (the mock has one model).
- [x] **A6 · Four end-to-end checks that were already failing.** NOFILE and HELDANS still checked old wording or a Markdown-only scenario, and the small-talk prompt was over its limit by the length of the temporary folder path. The tests now follow the current behaviour. The small-talk prompt was shortened (3576 → 3449) and the check counts the path out. Result: 58/58. One run had a single timing failure; the check now prints the details.
- [x] **A7 · `wsl_env.json` chat isolation (user report).** The served sites were kept in one shared file, without an owner. `wsl_env status` listed every chat's project paths, and another chat then worked on them. Same-named folders (`shop`) also overwrote each other's record. Each site now records its owner: a project, or the chat itself. `status`, `test`, `logs` and `unsite` only see that owner's sites. A record from before owners were kept belongs to the chat whose folder holds it. A same-named site of another chat gets a new name (`shop-2`). A `/var/www/aiiq/<site>` path of another chat's site is never written. The machine's install (WSL, packages, the database user) stays shared. Test: `tests/test_wsl_chat_isolation.py`.
- EVREN five-file change (2/4): the logic error and the leftover parameter name are a limit of the model; the engine shows them.
- The rest of P1.5: the inventory still has rules that read model answers (for example `CHANGE_CLAIM`, past-tense claims). They stay Turkish / English for now.

## Final state

After the morning fixes: 925 tests and 58/58 end-to-end checks pass. Ruff F821/F823/E9 is clean (two findings are the deliberately broken seed files of the eval tasks). `check_docs.py` passes. The clean zip was rebuilt without `data/`, `chat/`, `workspace/` and `docs/`. The previous zip was backed up. `data/` was not wiped because it holds the provider keys. That is the user's decision.
