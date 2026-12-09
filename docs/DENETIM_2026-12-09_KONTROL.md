# Audit checklist: tools, skills, agents, MCP · 9 December 2026

Turkish: [DENETIM_2026-12-09_KONTROL.tr.md](DENETIM_2026-12-09_KONTROL.tr.md)

This list maps one by one to the findings in sections 3–6 of [DENETIM_2026-12-09.md](DENETIM_2026-12-09.md). Every row marked "problem", "minor" or "compatible" is here; where a "compatible" row had a note in its finding column, that note became an item too.

- `[x]` done (how it was done is written next to it).
- `[ ]` open (why it is open is written next to it).

Tests:
- `tests/test_audit_lists.py`
- `tests/test_p0_docs_tools.py`
- `tests/test_p1_orchestrator.py`
- `tests/test_p2_cleanup.py`

## 1. Tools (section 3)

- [x] **browser_batch, browser_click, browser_find, browser_form, browser_handoff, browser_inspect, browser_key, browser_navigate, browser_screenshot, browser_scroll, browser_snapshot, browser_tabs, browser_type, browser_wait: ⚠️ icon.** A globe icon and "Browser action" were added for the step kind `browser` (`ActivityTrace.jsx`). Seen in the preview with the Guidexy chat.
- [x] **browser_form ↔ Playwright `browser_fill_form` mapping.** The mapping already exists in `pw_bridge.ALIASES`; no change needed.
- [x] **browser_inspect, browser_screenshot, browser_scroll, browser_tabs, browser_wait missing from the prompt map.** Added by name to the full map (`CAPABILITIES`) and the lean map (`CAPABILITIES_LEAN`).
- [x] **browser_scroll: direction and amount lost on Playwright.**
  - With `ref`, it moves to the element with `browser_hover`.
  - `amount ≥ 8` uses the End and Home keys.
  - Left and right use the arrow keys.
- [x] **delete_file: description too short and wrong.** It said "always asks", but the real behaviour differs. The description was rewritten: it can be undone with Undo, it does not ask in full access or in auto mode for the task's own file, and the .session folder cannot be deleted.
- [x] **doc_template missing from the prompt map.** Added to both maps: "templates for make_doc: list them, copy the look of a reference file, create one".
- [x] **edit_video: description 2,998 characters.** In compact mode descriptions are already cut at 160 characters (`registry._short`); no further change needed.
- [x] **hardware_info missing from the docs skill list.** Added; `software_info` was added too.
- [x] **make_doc: K1–K7.** Done with P0 items 1–6. Details are in the audit document.
- [x] **mcp: offered on every turn, test server visible.** Done with P1-9:
  - The MCP group opens only when the request names a server or asks for account data.
  - `everything` is hidden from the model.
- [x] **need_tools: the `files` group.** Done with P2-15.
- [x] **remember defined in two places (core and memory).** Removed from the memory group. Moved to the core line in the prompt map.
- [x] **render_diagram: ⚠️ icon and raw name.** Kind `diagram` added to `TOOL_TITLES`, an icon to the KIND table and a "Diagram drawn" key (TR/EN).
- [x] **run: K4 and K12.** With P0-2 the document-script note opens the docs group. With P1-11 a whole-drive scan is stopped the first time.
- [x] **software_info: items 12 and 14.**
  - The real numbers are given in the `counts` field.
  - Packages and MCP tools come as a summary; details come with `query=`.
- [x] **stop: description 43 characters.** Rewritten:
  - It stops the child processes too.
  - A process can also be found by a port or a word of its command.
  - A process that already ended is not an error.
- [x] **use_skill: K1.** Done with P0-1: the tool groups of the loaded skill open.
- [x] **ask_model: no skill or agent uses it.** An informational note. It is used through `team`; no action needed.

## 2. Skills (section 4)

- [x] **ads-manager.** `google`, named in the text, added to the list.
- [x] **catalog.** `browser_navigate` and `browser_snapshot`, named in the text, added to the list.
- [x] **docs.**
  - K1 fixed.
  - `hardware_info` and `software_info` added.
  - Dead `triggers:` line removed.
  - The full-page HTML rule written into the text: "without its own `<style>` only the body is used" (matches P0-5).
- [x] **flowchart.** `generate_image` and `run`, named in the text, added to the list.
- [x] **git.** The 180-character text was expanded:
  - Look first, then commit steps.
  - Creating a branch.
  - Commands that wait for an editor or a password.
  - Forbidden operations.
  - `run git` is used even when a git MCP server is connected.
- [x] **github.** `delete_file`, named in the text, added to the list.
- [x] **graphics.** `generate_image`, `stock_photo` and `inspect_media` added; the result can now be checked visually.
- [x] **localhost-project.** `software_info` added, dead `triggers:` line removed.
- [x] **mobile-app-test.** `stock_photo` added, dead `triggers:` line removed.
- [x] **site-test: 7 Playwright names.**
  - Kept on purpose: `pw_bridge.PLAYWRIGHT_NAMES` treats them as valid while the bridge is on. Tools like `browser_handle_dialog` are offered only because of this.
  - The text is written with built-in names that also work while Playwright is off.
- [x] **video-studio.** Dead `triggers:` line removed.
- [x] **web-to-doc.** `read_document` added to the list explicitly.
- [x] **webapp.** A "done means" criterion was added to the short text: it starts with the README command, tests pass, no console errors, phone width and todo checks.
- [x] **The dead `triggers` mechanism.** `catalog.matching_skills` was never called in the app.
  - The function and the `triggers` parsing code were removed.
  - Its test was replaced by a "no skill has triggers" test.
- [x] **The other 17 skills** (article, code-review, compare, google, host-commands, map-market, mcp-servers, packages, place-compare, place-research, prompt, remote-server, social-media, web-design, web-report, web-research, web-summary). Compatible.
  - Automatic scan: every tool named in the text is in the list or among the companions.
  - `test_skill_and_agent_texts_match_their_tool_lists` keeps this fixed.

## 3. Agents (section 5)

- [x] **agent-maker.** The text now says plainly that the `edit_file` / `run` examples are for the agent being written; the agent itself only reads and saves with `save_catalog`.
- [x] **debugger.** The text was rewritten together with the K8 error-signature fix:
  - The line that names the error counts, not the traceback's first line or the `exit_code` header.
  - The same error kind coming back means changing the route.
  - Running the tests again is always allowed.
  - `software_info` and `where` are used instead of drive scans.
- [x] **skill-maker.** The same explanation added.
- [x] **writer.** `read_document` added to the list explicitly.
- [x] **assistant, coder, comparer, planner, prompt-wizard, researcher, tester.** Compatible; no problem in the automatic scan.

## 4. MCP servers (section 6)

User decision (9 December): every server switched on in Settings reaches the model, a server switched off does not. The user can add any number of servers, so there is no text written by hand per package. The model sees each server only through what the MCP itself gives: the server's `instructions` and each tool's own description. The model decides which one fits; the app only explains how to call them.

- [x] **All 13 entries were tried live (9 December).** Each server was started and a harmless tool was really called:
  - deepwiki (`read_wiki_structure`), context7 (`resolve-library-id`), huggingface (3 tools), fetch (`fetch`).
  - everything (`echo`), memory (`read_graph`), sequential-thinking, time (`get_current_time`).
  - git (`git_status`), github (`get_me`, 46 tools), javascript-pluserb-mcp (20 tools).
  - playwright (off in Settings; switched on for the try, `browser_navigate` worked).
  - All compatible; no change to the settings file was needed.
- [x] **everything is not hidden.** The "hide the test server" rule added in the previous round was removed (user decision). It is on, so it reaches the model; what it does is in its own descriptions.
- [x] **MCP is offered on every turn.** The "only when the request names the server" limit was removed. With a running server, the MCP section goes out on every turn.
- [x] **Every tool shows with its description.** The first 40 tools went with their arguments, the rest by name only. Now the rest go with the first sentence of their own description. The text comes from the server, not from the app.
- [x] **The server's own introduction.** The `instructions` from the MCP `initialize` answer are kept and their first sentence goes to the model (deepwiki, context7, huggingface and everything send one).
- [x] **No text per package.** The fetch / memory / git routing notes and the server table added for a while were removed. Only the Playwright bridge note stays: it explains the relation to the app's own browser.
- [x] **microsoft-learn.** The `null` in the settings file is not an error: it is how the app marks an entry the user removed. `_clean` does not load it. The audit's "empty entry" finding was wrong. If an entry with no command and no URL still comes, it does not start and shows with a warning in Settings.
- [x] **sequential-thinking.** With P1-9b it does not count as a work step and stays out of the loop signature.
- [x] **playwright while off.** The `site-test` text is written with built-in names; while the bridge is off, the Playwright names are not offered.
- [x] **github sign-in and permissions.** Signed in, `get_me` returned the account, 46 tools come.

## 5. Live rerun (9 December)

The incident's sentence: "report all hardware and capabilities of this PC as Word and PDF". Eval task: `hw_report`.

- [x] **nemotron-3-ultra-550b: 7/7, 169 s.** In the incident the same model took 31 steps and 6 min 28 s.
  - 6 steps: system_info, hardware_info, software_info, mobile_info, make_doc (PDF), make_doc (Word).
  - No `run` call for a document script.
  - The PDF came out with the template (Segoe UI); verification PASS.
  - Report: `eval/reports/20261209-140602/report.md`.
- [x] **EVREN auto: 7/7, 107 s.**
  - The same 6 steps, no `run`, verification PASS.
  - The model wrote a full page with its own `<style>` block (Arial). A page with its own design is left as it is (P0-5), so the PDF came out with its design.
  - Report: `eval/reports/20261209-140904/report.md`.

Nothing is left open. Nothing was committed, as the folder is not a git repository.