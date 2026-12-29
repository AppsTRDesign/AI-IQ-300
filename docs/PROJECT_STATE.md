# AI IQ 300 - PROJECT_STATE.md

[Türkçe](PROJECT_STATE.tr.md) · **English**

## Project Vision
A full-scale software development and command center: autonomous, multi-agent, working with local and cloud LLMs.

## Current State
- **Date:** 2026-12-29
- **Current version:** v1.8.4 (2026-12-29, `VERSION` and frontend package files).
- **Active task:** what v1.7.7 leaves open: findings 1233, 1360 and 1368, a real phone, the ngrok address itself, Kimi and MiniMax (NVIDIA did not answer). F13 (whether two NVIDIA keys share one quota) can only be checked in the account; the 429 wait from the server (N2) is in place but not yet run live.
- **Last release:** v1.8.4 (2026-12-29): clearer MCP tool texts; before it v1.8.3.
- **Recent releases:**
  - v1.8.4 (2026-12-29): clearer MCP tool texts
  - v1.8.3 (2026-12-29): security fixes
  - v1.8.2 (2026-12-29): video studio preview
  - v1.8.1 (2026-12-29): social media, start to finish
  - v1.8.0 (2026-12-29): messages to a working coding agent
  - v1.7.9 (2026-12-28): social accounts open in a real browser window
  - v1.7.8 (2026-12-28): skills with strong tools, video templates and sounds, Android Studio and Xcode, setup fixes
  - v1.7.7 (2026-12-28): messages while the work goes on, documents with their own design, talking to the app
  - v1.7.6 (2026-12-25, not published on its own): the virtual office, pages checked by picture, nothing forgotten
  - v1.7.5 (2026-12-24): switches that work, wide settings, a live card with thoughts
  - v1.7.4 (2026-12-23): teams wait less, pictures never stop a task
  - v1.7.3 (2026-12-23): agent teams that learn and are measured
  - v1.7.2 (2026-12-23): security fixes
  - v1.7.1 (2026-12-23): deleted chats go at once, one download name for good
  - v1.7.0 (2026-12-23): messages while a task runs, new automations, far less RAM
  - v1.6.0 (2026-12-22): a memory that stays, commands on any machine, faster models
  - v1.5.6 (2026-12-21): models no longer forget their own code
  - v1.5.5 (2026-12-20): the live card is the same in every view
  - v1.5.4 (2026-12-20): live card, files in the chat, folders per conversation, background
  - v1.5.3 (2026-12-19): Claude Duet connection, checked results, safer long tasks
  - v1.5.2 (2026-12-18): field selection for system tools
  - v1.5.1 (2026-12-18): the model pool over MCP, performance per kind of work, a new README
  - v1.5.0 (2026-12-17): AI IQ 300 as an MCP server, subscription agents measured live, a Multi-agent team that shows its work
  - v1.4.9 (2026-12-17): every model knows the team, a clearer Multi-agent window
  - v1.4.8 (2026-12-17): one-click connectors, MCP from a file, Google with one button
  - Older ones: the version sections below and [CHANGELOG.md](../CHANGELOG.md)
- **Release notes:** [CHANGELOG.md](../CHANGELOG.md) (user-facing, newest first). The sections below are the technical record per version, newest first.
- **Older milestones:** v0.10.x–v0.16.0 (document engine, resume after interruption, parallel tools, weak-model tool parsing, RAM / VRAM guard, internet-drop recovery, AI video, MCP); v0.6 (uninterrupted orchestration, todo tool, automatic skills). Their earlier summary, kept for history:
- **v0.16.0 and before:** v0.16.0 done (connection check of silent streams, paid + free AI video, media model pickers, live model lists without embeddings / retired models, MCP tabs, installer progress). v0.15.1 done (internet drops: detected, shown, tasks wait and resume on the same model; installer offline / proxy handling). v0.15.0 done (step-log fixes, modular orchestrator / registry, pro installer). v0.12.0 done (weak models: plain-text tool calls run, requested files checked on disk, system_info, chat search, model record, LM Studio memory relief, test suite, orchestrator split). v0.11.0 done (full audit: lean prompt, continuity after drops and model switches, RAM / VRAM guard that keeps the model loaded, exact WebSocket reconnects, race fixes). v0.10.7 done (bulk select/delete, abilities from the first message, tool detection in 14 languages, no-split writing). v0.10.6 done (web design + stock_photo, page JS/broken-image testing, context anchored on real counts, local window growth, Markdown live answers). v0.10.5 done (real token data, vision model, settings audit). v0.10.4 done (settings, local GPU, MCP, toolchain, skills). v0.10.3 done (live tests: Evren auto, NVIDIA Nemotron 3 Ultra 550B, Groq).
- **v0.10.0** added:
  - a professional document engine (Chromium PDF/HTML + KaTeX, designed DOCX/PPTX/XLSX)
  - adjustable stream timeouts and chunked writing
  - resume after interruption with run_state.json
  - parallel tool execution and live todos
  - a multilingual intent table
  - a rich message box with message paging, copy, delete and quote
  - right-click menus and a grouped changes card
  - media players, service cards and a quota/balance screen
- **v0.6** added:
  - uninterrupted orchestration: resume, heartbeat during silent tool writing, in-task context trimming and summarizing, live context counting, cleanup of stuck steps, guards against repeated calls and unfounded file claims
  - the todo tool with a live to-do list
  - automatic skill detection (use_skill)
  - read-only tools for knowledge questions
  - a search relevance filter and Bing URL resolution
  - live grouped steps
  - context editing from the model picker (synced with settings)
  - toggle popovers, a drawing pad, folder upload and goal mode
  - document cards and preview (xlsx/docx/pdf/pptx)
  - removal of the unneeded docs/ folder from the project root

## v1.8.4 (2026-12-29): clearer MCP tool texts

- **MCP tool texts:** 11 more tools (search, computer info, model tools) name when to use them and their neighbour, in `mcp_texts.py` and `mcp_server.py`. Names, parameters and marks of the 71 tools are the same as in v1.8.3. Finding 1510, from the Glama score.

## v1.8.3 (2026-12-29): security fixes

- **MCP client:** `mcp_client.py` takes only http(s) sign-in, token and registration addresses, and `_keep_out` / `_guard` stop a remote server from sending the app to this computer, redirects included. `authTab.js` and `MediaViewer.jsx` open only http(s).
- **Paths:** `policy.py` `other_share` refuses a foreign network share before the disk is touched; `registry.py` and `external_main.py` follow it.
- **Video:** `video_edit.py` checks the colour of scene texts and quotes an apostrophe in a font path.
- **Patterns:** seven regular expressions made linear, compared with the old ones on random texts and 80 real files.
- **MCP tool texts:** `mcp_texts.py` and the delete / read-only marks in `mcp_server.py`. Findings 1502–1509, from the Glama score and the 111 open CodeQL alerts (14 fixed, 97 false).

## v1.8.2 (2026-12-29): video studio preview

- **Layer videos:** `VideoStudio.jsx` `LayerVideo` keeps a video on a layer in step with the clock (play, pause, seek) and hides it past its own end, as `eof_action=pass` does in the render. Tried in a browser with a project of the `menu` template.
- **Small:** `WorkflowsView.jsx` names the Run button on narrow screens; `content/pages.js` says 71 MCP tools. Findings 1499–1501, found while trying the website's demo.

## v1.8.1 (2026-12-29): social media, start to finish

- **State told live:** `social.note()` goes to every model (`prompting.py`, `external_main.py`, `member_guard.py`); `social.ON_CHANGE` → `runstate.tell_tasks` and the bus; `tools/browser.py` looks again after a page of these sites; `social.name_of` reads the account's name.
- **Tool `social`** (`tools/social_tools.py`): accounts, connect, profile, posts, compare, search, read, analytics, publish. Works in the app's browser with the user's session; consent categories `social_publish`, `social_signin`, `social_out`. YouTube figures come from each video's own page.
- **Tried:** reading on real public pages, sign-in window, Claude Code, Codex, an office team; publishing on stand-in pages only, not on a real account. TikTok and Instagram posts need a sign-in.
- **Office and automations:** `Give.jsx` `READY`, work type `social`, templates `competitor_watch` and `daily_post`. Findings 1494–1498.

## v1.8.0 (2026-12-29): messages to a working coding agent

- **Messages:** `CliAgent.hears_steps` (Claude Code, Codex): `steering.news` hands over pictures as files, `steering.reach` never cuts. Codex gets them by `turn/steer` (`codex_live.heard`), Claude Code also after a failed tool (`PostToolUseFailure`). Antigravity as before.
- **Answer:** `runstate._reply` keeps the model's words after a message in `data.said` of its step as soon as work follows; `ChatView.jsx` `unsaid` leaves them out of the text.
- **Live thoughts:** `store.js` `saidLast` tells whether a thought or words came last.
- **Numbers and files:** `_Turn.sent` / `answered` (speed), `team.run_alone` (tokens), `steering.not_given` (the user's own files). Findings 1488–1493.

## v1.7.9 (2026-12-28): social accounts open in a real browser window

- **Sign-in window:** `social.signin()` starts the browser of the settings with the app's profile and no driver; `_helper()` writes a small extension (`data/signin-helper`) that closes the window when the site's sign-in cookie appears (own Chromium only). `finish()` closes it, `_after()` looks at the result; meanwhile `BrowserAgent.ensure` refuses.
- **`--disable-field-trial-config`:** without it the first window of a profile stayed blank.

## v1.7.8 (2026-12-28): skills with strong tools, video templates and sounds, Android Studio and Xcode, setup fixes

- **Kits:** `skills/<name>/kit/`, `agents/<name>/kit/`, `skills/_lib/`; `.link` files share a tool; `skills/kit.py` finds and runs them; `catalog.skill_list / skill_text` give the light list and the full text with the tools.
- **Video:** `video_studio.py` (HyperFrames, Remotion, OpenMontage), `skills/video-studio/kit/templates.py` + `_parts.py` + `_stick.js`, `VideoPrograms.jsx`, `VideoSounds.jsx`.
- **Sound:** `tools/sfx.py` (numpy), `tools/sound.py` (ElevenLabs, Openverse with CREDITS.txt), `voice/voicefx.py`, `voice/emotion.py` `act()`; tool `sound_effect`, `effect` on `text_to_speech`.
- **Images:** `image_models.py` + `LocalImageCard.jsx`, `/api/image/local*`.
- **Phones:** `find_tools.py` (`studio_info`, `xcodes`), `tools/ios.py`; tests with a stand-in for xcrun (`tests/test_ios.py`), a real Mac was not available.
- **README logos:** `docs/make_logos.py` draws `screenshots/logos/` from Simple Icons (CC0) and Lobe Icons (MIT).
- **Setup:** `step_tools` (PHP + PHPStan) now comes after `build`; `php_ready()` and `dotnet_sdk()` decide both whether the step is skipped and what counts as installed; notes go to `ui.cur`.
- **Module texts:** `setup_kit/wizard/i18n.json` and `languages/*.json`; a module without a text shows its catalog name, `check_docs.py` (`module_texts`) finds missing ones.
- **Updates:** `updates.py` carries PHPStan (same major version), the .NET SDK (10.0) and stable-diffusion.cpp (by hand); the checksum is read from the publisher.
- **SearXNG:** `repair_settings()` turns JSON on in the template the container wrote; a container bound to another folder is made again.
- **MCP:** the setup wizard opens through Explorer (`aiiq300.iss`); with `redirection_guard()` on, `uvx` uses the app's Python (os error 448).
- **Seda TTS:** `tokenizers<1`.
- **Progress:** `setup_kit/eta.py` `account()`: the work done is counted in seconds at the average speed (60 s); the step's bar, the percentage and the time left move by the same share. `checkers_setup.py` weighs all files of a kind by MB.
- **Android rows:** `catalog.MOBILE_BASE`; parts of others `installer.not_ours()`; `find_tools.cmdline()`, `avd_home()`.
- **Uninstaller:** `aiiq300.iss` `SweepFolder`, `RemoveSkillPacks`.
- **Video Studio chat:** the main composer in the studio; `/video/live` shows the project a model changes. `edit_video` with `render: "no"` saves the project without a video file. `video_edit._run_ffmpeg` watches the progress and starts a stuck run once more.
- **Office teams:** named teams and deleting in `office_team.py` / `office_api.py`; chosen in `Give.jsx` and `ComposerModes.jsx`.
- **Social accounts:** `social.py` (state only, no cookie value), `SocialAccounts.jsx`; the session lives in `data/browser-profile`; since v1.7.9 the sign-in is a real window.
- **Live output:** `cli_agents/codex_live.py`, `claude.py` partial messages; `procs.py` (`ended`, `said`) for programs that leave a child on the pipe.
- **Evidence:** `docs/BULGULAR_2026-12-24.md` 1446–1486.

## v1.7.7 (2026-12-28): messages while the work goes on, documents with their own design, talking to the app

- **Messages:** `agents/steering.py` (`news`, `reach`, `beside_team`) hands a message to a running CLI lead through the Claude Code hook (`agent_bridge.py`) or a tool result (`external_main.py`); "Read now" cuts a turn only without a team and after 20 s without a step.
- **Stop:** `runstate.cut_step` closes the step and the members; `office._member` and `TaskBoard.jsx` do the same for old records.
- **Lead rule:** `agents/lead_rule.py`, `fileplan.py`, `factory.py`: stage 1 is a short plan, shared files are the members', no returns (`team.LEAD_RETURNS = 0`), the lead tests and repairs at the end.
- **CLI sessions** are kept while they work (`external_main.keep_place`), silence counts from the program's last line.
- **Documents:** `docs_gen.py`, `tools/word_look.py`: own design (`plain`), `pages`, `add`; nested tables, boxes and SVG in Word.
- **look_over** (`tools/look_tools.py`): called by the model; automatic opinions on pictures and pages were removed.
- **Kits:** `skills/<name>/kit`, `agents/<name>/kit`, read through `catalog._parse` by every model path. Video programs: `video_packs.py`.
- **Checks:** C# (`langserver._Csc`) and Dart; `code_links.py`, `code_place.py`.
- **Evidence:** `docs/BULGULAR_2026-12-24.md` (809–1442), `docs/CANLI_KOSU_BULGULARI_2026-12-26.md` (runs 1–52). Open: 1233, 1360, 1368. Not tried: a real phone, macOS, and the new message path with the real Claude Code program.

## v1.7.6 (2026-12-25): the virtual office, pages checked by picture, nothing forgotten

- **Office:** `backend/app/office*.py` runs jobs, the calendar, meetings and talk (`office_talk.py`); `frontend/src/office/` draws the 3D scene only when something changes. Plan and measurements: `SANAL_OFIS_PLANI_2026-12-24.md`.
- **Picture check:** `tools/pagewalk.py` (sites) and `tools/appwalk.py` (Android screens) take the pictures, `design()` asks the model that sees. The way: the maker, a second look, the manager. Over MCP it is `look_over`.
- **Tools and thinking are decided in one place:** `families.py`; the call form is read from the model's own template. gpt-oss is written and read in its own format.
- **Context:** the files a model wrote stay whole until its window is really full, after a change of model and in a team too.
- **Code check:** PHP, Java, Kotlin, JavaScript, TypeScript, Python; 31 of 31 planted faults found, no false alarm in three large open projects.
- **Shell:** stopping a process the model started itself needs no approval, closing every PHP by name is refused with the reason; background servers start apart in PowerShell too.
- **About:** `content/pages.js` in eight languages; `docs/BULGULAR_2026-12-24.md` holds findings 460–808.
- **Really tried:** cloud teams (NVIDIA, EVREN), Claude Code, gpt-oss 20B on this computer, MCP, the Android emulator. Last run: a three-page site, two people, 710 seconds, no failed tool call. Not tried: a real phone, the ngrok address, macOS.

## v1.7.5 (2026-12-24): switches that work, wide settings, a live card with thoughts

- **Modules:** real state and a real on/off switch (`programs.py`). `winget_fetch.py` downloads with progress, cancel and resume, checks the SHA256 and keeps the file after a refused Windows permission; `winget` still installs.
- **Local servers** (Ollama, LM Studio) start with the first request, not with the app (`localservers.wake`). Docker is started apart from the app's own process tree (`searx_local.start_docker_desktop`).
- **Settings** use up to 1,720 px in two columns; `parts.jsx` holds the shared card and row.
- **Live card:** opens in the chat again, shows what the models think, small window also from the browsers inside programs (`mcp_view.display` / `link`, `mcp_live.note(mind=)`, `aiiq_connect._window`).
- **Scan of backend, engine and frontend (384–443):** data that could be lost, Stop, coding-agent turns, provider errors, touch, keyboard and right-to-left.
- **Tools (449–454):** one lock for PDFium (`docread.pdfium`), single characters in the browser summary, formulas of Excel files that were never calculated.
- **Linux without a desktop (458):** `browser.start_problem` names the missing library, `installer._chromium_lacks` finds it with `ldd`.
- **Formulas (378, 379):** KaTeX 0.19.1 through `overrides`, matrices inside `$$` (`mathText.js`).
- **Tried for real:** cards in Claude and Codex, Android 16 emulator, Safari's engine, Ubuntu 24.04, a Docker update through the app. Not tried: VS Code, macOS, a physical phone.

## v1.7.4 (2026-12-23): teams wait less, pictures never stop a task

- **Team** (`agents/team.py`): `Shared.sync` keeps the shared tasks at the members' real state (waiting, in_progress, done, failed). `team_tasks` "done" on the own part sets `handed` and calls `release`, so waiting parts start before the report is written. `Shared.finished` posts the result of a member that wrote nothing (`auto`, not repeated in the lead's answer).
- **Coding agents in the team:** `external_agent(_lend=(schemas, fn))` and `agent_bridge.Bridge(extra=)` lend them `team_message` and `team_tasks`.
- **Record** (`llm/modelstats.py`): `by` (chat / team / asked) and the last 30 `recent` rows; `brief()` rounds grades to five and keeps them six hours (prompt cache), `performance()` is the text of the MCP tool `model_performance`.
- **Grades for everyone:** `prompting.roster` and the MCP tool descriptions carry them.
- **Live card** (`mcp_live._sub`, `_talk`, `_jobs`, `mcp_card.js`): kind, tokens, `after`, reason, messages, shared tasks; `skipped` has its own state. `CLI_TOOLS` maps the coding agents' tool names to the app's.
- **Helpers** (`llm/router.py`): `vision_helper` / `pool_eyes` (cloud models only; a local model's pictures stay with the chosen vision model), `fallback()`.
- **Pictures (376, 377):** `orchestrator._see_images` never sends pictures to a model that takes none: helpers one after another, then the app's own reading; `run.blind` remembers a server that refused them. `docread.enlarge` and `_rows` read small screenshots row by row.
- **Interface:** `settings/PerformancePane.jsx`, one box per provider in `MultiModelPane.jsx`, simpler helper models in `ModelsPane.jsx`.

## v1.7.3 (2026-12-23): agent teams that learn and are measured

- **Grades** (`llm/modelstats.py`): `WORTH` turns a result into 0–1, the last 30 `marks` per model and per kind make `grade()` (prior 75, weight 4), `choice()` adds an exploration bonus. `router.pick(kind=)` ranks by grade in steps of 5; `agent_model` uses the role's kind.
- **Looking back** (`agents/experience.py` `settle`): at the end of a task with a team, a member whose file the lead repaired after a failure becomes `fixed`, one under passed checks `verified` (`modelstats.remark`).
- **Experience** (`agents/experience.py`): `memory/<space>/agents/<kind>.md`, 30 lessons at most, 6 or 1,200 characters given. Sources: `LESSON:` lines of a report and a failed command followed by a working one. `OUTDATED: <id>` removes one. Off with auto memory off and over MCP.
- **Team** (`agents/team.py`): `after` makes a dependency graph (`_graph`), stages still work. `Shared.wrote` hands new definitions to the others. `_collect(cap=)` puts the main task's `THINK_CAP` on members; a turn with neither a call nor a word is sent on twice, then the part goes to another model.
- **Coding agents as members:** plan, file news, project rules, role and lessons go into their prompt; `sub_shell = False` (Claude Code) lends the app's `run`, `start`, `process` and `stop` over the MCP bridge.
- **Interface:** `KindGrades.jsx`, grades and "Suggested team" in the Multi-agent window, a fuller `TaskBoard.jsx`, the Agent experience tab (`GET /api/memory` `lessons`, `DELETE /api/memory/lessons/{role}/{id}`).
- **Agents and skills:** `kind:` in the agent files, new `reviewer` and `teamwork`; 12 agents, 31 skills. Study and findings: [COKLU_AJAN_PLANI_2026-12-23.md](COKLU_AJAN_PLANI_2026-12-23.md) (Turkish).
- **Patterns (345):** 13 more expressions run in linear time.

## v1.7.2 (2026-12-23): security fixes

- **Requests (340):** `main._foreign` guards `/api`: the `Host` must be a loopback name or an allowed origin's (DNS rebinding sends no `Origin` on GET), and a cross-site request that is not a navigation is refused. `mcp_server.allowed_request` compares the whole origin.
- **Files (341):** `policy.shown` answers `/fs/raw`, `/upload/raw` and the automations' files: `nosniff`, and `Content-Security-Policy: sandbox` without `allow-same-origin` for HTML, XML and SVG. Every new address that returns a file uses it.
- **Patterns (342):** `factory.RUN_LINE`, `catalog.REPO_SPEC`, `stream_parser.ATTR`, the headings in `memory_import._sections` and the delivery line in `Runs.jsx` match in one way only.
- **Packages (343):** `jspdf`, `exceljs`, `pptxgenjs`, `mathjs`, `echarts` and `zod` removed (nothing imported them), `sharp` 0.35, `dompurify` 3.5. `katex` is 0.19.1 everywhere since finding 378: an `overrides` entry gives `rehype-katex` and `mermaid` the same version, and `doc_assets/katex` (documents) holds the same files.
- **GitHub (344):** CodeQL default setup and Dependabot alerts are on, `ci.yml` has `contents: read`. The triage of the 311 alerts: [BULGULAR_2026-12-23b_GUVENLIK.md](BULGULAR_2026-12-23b_GUVENLIK.md) (Turkish).

## v1.7.1 (2026-12-23): deleted chats go at once, one download name for good

- **Deleting** (`leftovers.py`, `tools/langserver.py`): `purge()` first calls `langserver.release(folder)`, which stops the language servers working in that folder or below it; their working folder kept it locked on Windows. The `leftover` event is only sent when files are left, `leftover_gone` only when the user had heard of them (finding 339).
- **Release files:** exactly four, without a version: `AI-IQ-300-Setup.exe`, `ai-iq-300_all.deb`, `AI-IQ-300-linux.run`, `AI_IQ_300.zip`. `packages.yml` renames what it builds; the rule is in `docs/TEMIZ_ZIP_KURALLARI.md`.
- **Glama:** `glama.json` (maintainer) and `backend/mcp_start.py`: starts uvicorn on a free loopback port, switches the MCP server on (level `auto`, `AIIQ_MCP_ACCESS`) and runs `mcp_stdio_proxy` against it. Build steps on Glama: `uv venv --python 3.12 .venv`, `uv pip install --python .venv/bin/python -r requirements.txt`. What outside programs read about the tools is in `backend/app/mcp_texts.py`; the app's own models keep the short texts.
- **Documents:** ten document pairs moved from the root to `docs/`; `set_version.py` checks `docs/PROJECT_STATE*.md`. The README demos are `screenshots/media/demo-en.gif` and `demo-tr.gif` (in the zip too since v1.7.8).

## v1.7.0 (2026-12-23): messages while a task runs, new automations, far less RAM

- **Steering** (`agents/steering.py`): queue in `run.steer`, endpoints for "read now" and delete, `steer_back` returns unread messages to the composer. `_stream_turn` stops between two writer calls of one reply when a message waits.
- **Cut replies** (`agents/continuity.py` `finished_calls`): calls whose arguments are whole run; `_partial_call` takes the latest one; `run.truncated["by"]` (user / connection) tells `_salvage` why. Applies to transient provider errors too.
- **Sleeping MCP servers** (`mcp_client.py`): tool lists in `data/cache/mcp/`, `wake()` / `sleep()` / `sleeper()` (60 s unused, 600 s after a call and only without a running task); setting `performance.lazy`. `searx_local.py` opens Docker once, at the first search. `app/__init__.py` imports numpy with one OpenBLAS thread (363 to 41 MB).
- **Browser drivers:** `tools/browser.py` and `tools/web.py` end the Playwright driver with its window.
- **Automations:** `workflows/steps.py` (Google steps, several questions, rules), schedules `once` and `monthly`, `resume`, one-step try, `on_error`; frontend split into `components/workflows/`.
- **Context:** window and compression point are published together; old steps of local models are shortened in batches; the ledger knows a running task.
- **Findings:** [docs/BULGULAR_2026-12-22d_OTOMASYONLAR.md](BULGULAR_2026-12-22d_OTOMASYONLAR.md) (open: 289 and 306, they need the user's devices and Google account) and [docs/BULGULAR_2026-12-23.md](BULGULAR_2026-12-23.md) (partly: 330, 334, 337).

## v1.6.0 (2026-12-22): a memory that stays, commands on any machine, faster models

- **Memory:** one folder of `.md` notes per chat and per project with an index (`MEMORY.md`), written by a small call when a task ends (`agents/memory_keeper.py`); an exchange no model could be asked about is retried after 90 s, 7 min and 25 min. Import of other agents' files with a preview and hidden keys. Proven on an eight-message project with five compressions, two model changes and a restart: all five decisions were named without opening a file.
- **Where commands run** (`backend/app/places.py`): this computer, WSL, SSH, Codespaces, Dev Tunnel, remote Windows (PowerShell). Files are synced both ways, ports forwarded to `localhost`, one connection kept open (4.9 to 1.1 s per command), passwords never stored.
- **The model decides:** the word patterns over the user's text are gone; what remains and why is in [docs/MODEL_KARAR_SISTEMI.md](MODEL_KARAR_SISTEMI.md).
- **Model facts** (`llm/template_facts.py`): the chat template is rendered with probe chats in jinja2's sandbox; call form, thinking switch, levels and sampling are read from the result. Local: the model's own file. Open cloud model: the publisher's repository on Hugging Face, kept in `data/model_facts.json` for 45 days. `llm/families.py` holds closed models and measured behaviour. A parameter refused by name is left out for that model.
- **Tokens:** `agents/context_delta.py` sends only what changed in the context blocks; test output is condensed; the tool list only grows within a chat; history slides in steps, so the cached share rose from 33% to 84% in a chat of 30 tasks.
- **Local speed:** `llm/warm.py` reads the prompt ahead when a model is chosen or typing starts; the local system prompt is about 1,640 tokens; thinking is limited per step.
- **Local programs:** `llm/localservers.py` starts, stops and restarts Ollama, LM Studio, llama.cpp and Colibri; `llm/localpool.py` links one model file into each program's folder (hard links, no copies); `llm/local_runtime.py` frees RAM on a switch. On an RX 580, LM Studio's Vulkan engine writes nonsense, so its CPU engine is used there.
- **Factories:** `agents/factory.py` has two kinds. Mobile: plan, design, features, data, build, device test, review, release. Web: the earlier eight stages.
- **Updates** (`backend/app/updates.py`): one row per updatable part, tied to its module; related parts move together (JDK, Gradle, Android level); the automatic check runs once a day.
- **Live switches and notifications:** every change is announced over the WebSocket and followed in all windows; the page sends no notification of its own, only the channels switched on in Settings > Notifications do.
- **Findings, all measured:** [docs/BULGULAR_2026-12-21.md](BULGULAR_2026-12-21.md), [docs/BULGULAR_2026-12-22.md](BULGULAR_2026-12-22.md), [docs/BULGULAR_2026-12-22b.md](BULGULAR_2026-12-22b.md), [docs/BULGULAR_2026-12-22c_AYARLAR.md](BULGULAR_2026-12-22c_AYARLAR.md). Partly verified: the Dev Tunnel line on a separate computer and the first password sign-in to a real Windows SSH server.

## v1.5.6 (2026-12-21): models no longer forget their own code

- **Code check after every write** (`tools/langserver.py`): `watch` takes the diagnostics of the written file and of the project files that use its names before and after the write; `_judge` keeps only certain errors about the project's own code (a class is "closed" when it is defined once in the project and every parent is a project class), `_new` only those the write added. Servers: pyright and `tsc --lsp` (npm, frontend/package.json); batch checkers `_Stan` (PHPStan 2.4.0 phar, level 2), `_Javac` (the JDK's javac, `-XDrawDiagnostics`) and `_Kotlinc` (kotlinc 2.5.0 via the preloader, @argfile). Java/Kotlin type errors only in files whose every name resolves. Codex / Claude Code: `external_main._program_breaks` checks the files they changed (`check_changed`).
- **Context that does not forget:** `symbols.project_map` (signatures, classes with methods, page ids, uses; 9000 chars for cloud, 1800 lean), `request_cap` 30–45% of windows ≥400K, SHRUNK notes carry an outline, trails of the last task go whole. Team members get the map in their system prompt, the CLI programs through `_context`.
- **Installer:** `step_tools` installs PHP with winget / brew / apt / dnf / pacman / zypper and then `toolchain.install_checkers(["php"])`; the mobile setup ends with `toolchain._kotlinc`; `detect()` counts php, mobile.sdk and core only with their checkers. New module `mobile.flutter` (`mobile.install_flutter`, `data/mobile/flutter`). `java_shadow` finds a java.exe before the JDK in machine + user PATH; `step_java` prepends the JDK to the machine PATH elevated. The app's Modules texts are the wizard's (`m.*` → `mod_*`).
- **Ends of a task:** `untouched_todos` (items whose files were never written go back once, `settle_open_todos(run, changed)` leaves them open); `task_proof.finish` marks expected outputs a command did not make as `unchanged_only` (told to the model, no "not finished" row).
- **Files renewed on 21 December** (wizard bytes): our setup scripts' PROGRESS details carry `x MB / y MB`, read by `UI.script_bytes` into `ui.dl`; Playwright's `N% of X MiB` too; PHPStan / kotlinc come down through `backend/checkers_setup.py` and `toolchain._download` (`ON_BYTES`); the wizard's total for a scripted step = known files + size × (1 − fraction), bytes counted before the first number stay (`run.pre`), the speed of a step without numbers is the computer's (`shown_speed`), and a last step past its prediction sends `finishing`. One time left on a new progress card. `mcp_clients._vscode` counts only the program's own traces (`globalStorage`, `CachedData`, command, install folder), `add` writes nothing for a program that is not installed. `/ws/events` waits on the queue and on `ws.receive()` together (the page sends nothing, so a receive is the close): the app ends in 1.3 s instead of 4.3 s with a `CancelledError` traceback.
- **Grouped steps (21 December):** `ActivityTrace.jsx` `groupsOf` cuts the steps at each thinking step that follows tool work: one turn = one `Group` card (heading = the turn's first line of the model's note, else the tools' labels; icons with counts per `stepKey`, error count, time; open while it runs, then the user's choice). The live card (`mcp_card.js` `paint`) joins equal `kind`s in a row into one row (`.grp`, `.gt` button, inner `.steps.inner`); a step with models or pages at work stays alone. `mod_g_core` added in the 8 languages. `TimingRow` is tiles (auto-fit 118px), a `SPLIT` bar (model/tools/team/side/retry/app) and a `dl`; new key `timing_where` in 8 languages.
- **Measured** (docs/BULGULAR_2026-12-20.md item 65): Nemotron 30B / 120B 0–3/9 → 9/9 in five languages, team 120B + Qwen4 5/9 → 9/9 (Java), 0/9 → 9/9 (Kotlin), Codex / Claude Code / Qwen4 9/9 both ways; Qwen4 florist 10/10 in 624 s instead of 1361 s.

## v1.5.5 (2026-12-20): the live card is the same in every view

- **One state for all views:** `mcp_live.state` joins equal steps (`_joined`: `n`, `count`, `hidden`), gives a step only to the card of its own session (`_steps`) and counts working time without breaks (`_spent`). `mcp_card.js` adds the time since the answer (`since`) and folds steps and files (`fold`).
- **The end of a task:** `task_result` with `id="done"` (`mcp_live.finish`); without it silence ends the card (`IDLE`, `IDLE_LAST` after the steps of `LAST`, the same for every program), and a card that came with a call (`own`) ends with it. A card with `done` is closed: later steps need the next one. `mcp_live.forget` and `mcp_files.forget_links` drop only what went out over the internet address (`net`). The small window is offered only to browsers that name their maker (`pip` in `mcp_card.js`).
- **The card is not optional:** `gate()` in `mcp_server.py` answers "NOT RUN YET" to `CARD_TOOLS`, to everything outside `LOOKS` and to a second step without a card, for every program; after two refusals the server opens it (`_self_card`). For `SELF_CARDS` (they draw a tool's card while it works) the card is attached to `CARD_TOOLS` and finds its place with `live_view` and what was asked.
- **Links to this computer:** `go` in `mcp_card.js` lets the program open a link (`ui/open-link`). Codex takes only https and reports nothing, so there, after a refusal and on a second press, the card asks with `part=open|save` and `_open_own` in `mcp_server.py` opens the page of that token (`environment.browse`); never for a program that came over the internet.
- **The card renews itself:** `mcp_view.version(kind)` goes with every live answer and card result (`aiiq/card`). A card with another version fetches the new one with `part=card0..n` of its own tool and takes over in the same frame (`renew`); where the frame refuses scripts, the old one stays.

## v1.5.4 (2026-12-20): live card, files in the chat, folders per conversation, background

- **MCP folders:** `backend/app/mcp_spaces.py` gives `<MCP folder>/<program>/<conversation>` (12 h idle starts a new one), keeps what a conversation read between calls and finds older files; `GET /api/mcp-files`, session id `mcp` on the `/api/sessions/.../fs/*` routes. `mcp_view.py` draws the file card of MCP Apps and the download page.
- **Internet address:** `aiiq_connect.py` (`duet.py` until v1.7.7; the settings key `duet`, `/api/duet` and the `duet_*` texts keep their names, so saved connections go on); the path is `/connect/<key>/mcp` (was `/duet/`, which no longer answers); `mcp_server.INTERNET` marks its calls.
- **Background:** `background.py` (switch, sign-in entry) and `launcher.py --keep` (starts again after a crash; with `--after PID` it waits until the windowed app's terminal is closed, one per data folder by `app_keep.lock`). The page waits in `lib/appMove.js`. Screen: `BackgroundCard.jsx`.
- **Live work and asked models:** `mcp_live.py` keeps every MCP call from its start (live card, `/connect/live/<token>`, Activity); `mcp_card.js` is the script of both cards, its `ui://` address holds a hash. `ToolContext.grant` (the connection's tools) reaches `team.py` (`run_alone`, `named`) and, over `agent_bridge`, the CLI agents. A call over 200 s is handed to `task_result`.
- **Live card after a restart:** `mcp_live.py` writes the cards and their steps to `data/mcp-live.json` at most every 2 seconds in a thread of its own and reads them at the start (24 h; tokens only as SHA-256, never what a tool answered). `aiiq_connect._forget` deletes it with the links.
- **Documents in the MCP cards:** `mcp_office.py`. Word and PowerPoint are drawn by the app's own viewers (`frontend/render.html`, `src/render.jsx`) in a hidden browser and kept in memory as PDF; each page goes to the card as SVG with a layer of real text (`file_view` part `leaf`, pieces of 61.5 KB), to the file's page as `?page=`. Excel and CSV become HTML tables. A frontend build is needed for `render.html`.
- **Local equals internet:** `mcp_server.card_base(via)` gives the programs of `WITH_CARDS` the card tools over `/mcp` too; `/connect/*` is served by the app itself (404 for remote control). `mcp_icons.LOGO` is the server's icon. `McpConfig.jsx` holds the connection settings of both tabs.
- **Deleting:** `chat_data.py` knows every place a chat leaves data (notes, commands, variables, CLI sessions, search index) and lists what older versions left (`GET /api/leftovers`, `POST /api/leftovers/clear`). Photo and music caches live in the chat's record folder.
- **Windows in step:** `main._tell_windows` publishes `lists` / `files` events after each change; `GET .../fs/stamp` notices changes made outside the app.
- **Models:** `model_down` and `model_closed` errors rest the model and switch; `router.fast_alternative`, `POST /api/sessions/{sid}/switch_model`. `catalog.uses` opens the tools a skill or agent names.
- **Open checks:** notification clicks on Linux and macOS.

## v1.5.3 (2026-12-19): Claude Duet connection, checked results, safer long tasks

- **Duet:** `backend/app/aiiq_connect.py` runs a loopback server that answers only `/duet/<key>/mcp` and single files the tools made, `/duet/file/<token>` (`mcp_files.py`) (`mcp_server.handle` with its own access level) and ngrok in front of it; `_watch` checks the address every 10 minutes, `S.refused` keeps a request of Claude this version could not answer, `docs/aiiq-notice.json` on main brings announcements. Screen: `AiiqConnectPanel.jsx`. ngrok is a module of `installer.py` and `setup_kit`. Verified with a real Claude Duet account on 2026-12-19. `backend/aiiq_probe.py` is the earlier one-tool test.
- **MCP sign-in:** `mcp_client.py` (`set_credentials`, `own_client`) and `GET/PUT /api/mcp/{sid}/credentials` for services without dynamic registration.
- **Plan of 2026-12-18:** items 01 to 62 of `docs/AI_IQ_300_MODEL_BAGIMSIZ_SORUNLAR_VE_COZUMLER_2026-12-18.md` are in code. Not measured: a full run with a real model (Nemotron 3.5 120B) and the Android items on a device.

## v1.5.2 (2026-12-18) — Field selection for system tools

- `tools/info_fields.py` provides shared field names, aliases, schemas and compact output. `health_check` joined the app's system tools. MCP exposes all five tools from the same registry.
- Hardware and software requests reuse cached results where available. On a cache miss, only the requested sections run. Mobile SDK directories and health checks can also be selected individually. `compact=true` emits one `key: value` per line.

## v1.5.1 (2026-12-18): the model pool over MCP, performance per kind of work, a new README

- **Pool tools:** `list_models` is a registry tool (`agent_tools`, text from `mcp_server.list_models`: pool with `_use_line` quota and `_perf` record, coding agents, other models, installed local models); `mcp_server.OWN_TOOLS` holds `ask_models` (parts reserved on different models first, then `asyncio.gather`; optional review with `kind="review"`) and `health_check`. `agent_tools.ask_one` is the shared ask (named model via `router.find_pool`, token `meter` and `first_ms` from `router.complete`, `_stats` into `modelstats`).
- **Per kind:** `modelstats.record(kind=)` keeps `kinds[kind]` (tasks, ok, failed, partial, turn_ms, tps); `task_kind(steps)` picks the kind of a main task from its tool steps (orchestrator and external_main pass it).
- **Docs:** README.md / README.tr.md rewritten (identity line, videos, download buttons, six features, a mermaid diagram, a real run, install in three steps); SCREENSHOTS, FEATURES and INSTALL (EN + TR) hold the moved sections.

## v1.5.0 (2026-12-17): AI IQ 300 as an MCP server, subscription agents measured live, a Multi-agent team that shows its work

- **MCP server:** `mcp_server.py` (`cfg`/`set_config` in settings: enabled, access read/auto/full, root; token in secrets `mcp_server_token`; `allowed_request` loopback only; `list_models` (registry tool in agent_tools, text from `mcp_server.list_models`, groups team/external), `OWN_TOOLS` ask_models / health_check (this server's own, `OWN_WRITE` hides ask_models at read access; `agent_tools.ask_one` is the shared ask with a token `meter` from `router.complete`), `_pool_note` appends the pool to ask_model/team descriptions, `router.find_pool` resolves names; `handle` initialize/ping/tools/list/tools/call, empty resources/templates/prompts lists, logging/completion; `schemas` with full descriptions and `annotations`; `GROUPS`, `DESTRUCTIVE`, `OPEN_WORLD`; `NEEDS_TASK` keeps task-bound tools and `my_location` out; `call` runs a `ToolContext` with run id `mcp:…`, `path_alias`, `split_args`, `redact`, 60,000-character clip; `LOG`, `_sessions` with `clients_seen` one row per program via `CLIENT_NAMES`). `main.py`: `POST/GET/DELETE /mcp`, `GET/PATCH /api/mcp-server`, `POST /api/mcp-server/token` (then `mcp_clients.refresh_added`), `POST/DELETE /api/mcp-server/clients/{id}`. `approvals.request` returns False at once for `mcp:` runs.
- **Clients:** `mcp_clients.py` (Claude Desktop stdio entry, Claude Code via `claude mcp add/remove --scope user`, Codex `[mcp_servers.aiiq_300]` in `config.toml`, Cursor, VS Code and VS Code Insiders `servers` type http (`_vscode` finds them by settings folder, command or install folder), Windsurf `serverUrl`, Gemini `httpUrl`; `.aiiq-backup`, atomic write, unreadable JSON refused, `status`, `refresh_added`; `_package` finds Store installs, `_claude_desktop` writes `Claude-Data/claude_<id>` (`_claude_data`), else the MSIX `LocalCache/Roaming/Claude` file, else `%APPDATA%/Claude`, and takes the entry out of the older copies; Antigravity `~/.gemini/config/mcp_config.json`). The proxy answers with no tools when `AIIQ_BRIDGE_PORT` is set (an agy task started by the app). `mcp_stdio_proxy.py` (standard library, UTF-8 byte streams, `Mcp-Session-Id`, JSON-RPC errors under the request's id). `cli_agents/codex.py` `_not_ourselves` adds `-c mcp_servers.aiiq_300.enabled=false` when the user's Codex has the entry; `cli_agents/agy.py` `_OWN_MCP` hides reads under `~/.gemini/antigravity-cli/mcp/`.
- **Panel:** `McpServerPanel.jsx` (status header with stats, sub-tabs Overview / Programs / Tools / Activity, connection test over `/mcp`, masked snippets with real-token copy) in `McpPane` view `server`; `mcps_*` keys in all eight `languages/*.json`.
- **Per-request metrics:** `external_main._Turn` keeps one row per model request (`request`, `answered`, `fit`, `req_tps`); Codex rows come from `CodexAgent.requests()` (rollout `token_usage_record`s, polled by `watch_meter`), Claude Code's from `message_start`/`message_delta`, Antigravity's from `agent_response` usage (`split=False`, first-event wait as `read_hint`). Speed events carry `hold` (45 s) for `SpeedMeter`; Read / 1K falls back to the first event's wait over the first request's new tokens. `modelstats` drops subscription-agent speeds above `CLI_TPS_MAX` (400).
- **Team:** `_external_member` passes `_progress` and `_team` to `external_agent`; Claude Code and Antigravity sub-agents use `stream-json` and `sub_line` returns one `tool:` line per call (`base._brief`); Codex counts unknown item kinds. `_close_tasks`, a no-tool final report at `MAX_TURNS` (now 24, card `limit`), narrower `DEPENDS`. The external turn closes running steps before `done`. Claude sub-agents get `WebSearch,WebFetch`.
- **Composer:** `flagChips` adds Multi-agent / Web Factory / App Factory / Goal / Plan mode chips to the sent message (`SentChips` kind `flag`); messages keep up to ten chips.

## v1.4.9 (2026-12-17): every model knows the team, a clearer Multi-agent window

- **Roster:** `agents/prompting.py` `roster(model_id, via)` builds "Models and agents you can work with" from `router.pool()` (tags and roles) and `external_agents.enabled()`, the lead left out; `_system_prompt` adds it for every model whatever tool group is open (new `model_id` argument from the orchestrator), with `TEAM_GUIDE` when there is a pool and `external_agents.prompt_section()` when an agent is on. `external_main._context` sends it to a CLI main model in a new session and again only when it changes (`team_sig`).
- **Multi-agent note:** `prompting.team_mode_note(members, lead, via)` is shared by the orchestrator and `external_main.execute` (every turn when `opts.team_mode`); the lead (model id or CLI agent) is removed from the members.
- **Team tool:** the orchestrator offers the `team` group when an external agent is on, also without a pool.
- **Composer:** `TeamPicker` shows the lead card, the members grouped (pool / subscription agents) with select all, counts and tag chips, a "How it works" block; the + menu item opens Settings > Multi-model when Multi-model is off and a chosen team is cleared when it turns off. New `team_mode_*` keys in all eight `languages/*.json`.
- **Installer:** `build_plan` probes `docker` (`_docker`), `java` (new `java_env_ok`: JAVA_HOME and the user PATH), `ffmpeg` and `tools` up front and marks them `skip`/`verified`; `detect()` uses `java_env_ok`. `UI.line` strips ANSI (`plain`), child processes get `NO_COLOR`/`FORCE_COLOR=0`, and the log gets the skipped list, `[ok]` per step and a closing summary.

## v1.4.8 (2026-12-17): one-click connectors, MCP from a file, Google with one button

- **Connector directory:** `mcp_catalog.py` (73 services in seven categories, each probed live; kinds `mcp`, `google`, `microsoft`, `github`), `mcp_extras.py` (icons cached in `data/icons` via `/api/mcp-icon`, `.zip`/`.mcpb`/`.dxt` bundles with `user_config` and `${__dirname}`, Blender add-on zips copied to `mcp_bundles/_addons`, local port scan). `McpPane.jsx`: featured tiles, category blocks, detail window with the connect method and the server's own description (`info.description` from `serverInfo`, its instructions or the bundle manifest).
- **Sign-in:** `lib/authTab.js` opens the tab in the click and follows it, so a closed page no longer leaves the button disabled.
- **Model-facing errors:** `mcp_client.friendly_error` / `configured_down` (labels through `checks.ui_text` in the app language), NOT READY note in `prompt_section`, a signed-out call marks the server down; the stderr reader is awaited and the exit code reported. Media results go to `DATA_DIR/mcp_media` and are copied into `<work>/mcp_media/` with the full path.
- **Google:** built-in Desktop client `backend/app/google_client.json` (`connections.google_builtin`, `_gcred`; a user's own client still wins); the redirect is always the loopback address (`main._loopback_base`), Google removed from the tunnel callbacks. `GOOGLE_DEFAULT` = calendar + people; `GOOGLE_RESTRICTED` (gmail.*, drive.readonly, chat.messages.readonly) marks services with a lock in the Connections card.
- **Key store at rest:** `secret_box.py` seals `data/secrets.json` (Windows DPAPI with fixed entropy; elsewhere Fernet with a per-data-folder key in `keyring`; no key store: plain JSON, 0600). `config._read_secrets` / `_write_secrets` cache the opened dict per file signature, seal an older plain file on first read and set an unreadable sealed file aside (`secrets.unreadable-<time>.json`); `config._lock` is an `RLock`. `keyring` is a non-Windows requirement.
- **Google revoke:** `connections.google_revoke` posts the refresh token to `oauth2.googleapis.com/revoke` before `google_disconnect` deletes it (`invalid_token` counts as revoked); `DELETE /api/connections/google` returns `google_revoked`, and the Connections card warns (`conn_google_revoke_failed`) when Google could not be reached.
- **Fix:** `checks.fix_claimed_names` no longer rewrites the tail of a full path that contains a space.

## v1.4.7 (2026-12-17): steadier long tasks, App Factory with coding agents, servers that go away

- **Agent quality on long tasks:** `agents/workmem.py` reads Flask/Jinja/Express links (`render_template`, `{% extends/include %}`, `url_for('static')`, relative Python imports, `res.render`), lists `url_for()` names with no route, views/templates no other file mentions, and the rows each `.sql` file inserts. `guards._loop_cut` skips closed code fences (a fenced block counts only when the same one appears 3 times); `streaming.py` stops reasoning that repeats an earlier turn; `continuity.py` carries a cut reasoning as "not a verified plan" with the files to re-read, and the record says what is done only when something was done.
- **Stage checks:** `start` requests a server's first page (`_first_page`); the run stage is verified only by a non-empty answer below 500.
- **CLI agents:** factory mode, quota auto-resume (`quota_resume.py`), servers left in the task folder adopted by the process manager (`stray_servers`, `manager.adopt`).
- **Servers and processes:** chat/project delete releases servers, WSL sites and orphans; `childguard.py` ties the tunnel to the app (job object) and ends orphans; `launcher.py` exits cleanly and closes stale instances; Antigravity auto-update off with a hidden daily update.
- **Environment:** `venvlock.py` writes a pip constraint for the app's `.venv`; `config.hf_env()` quiets Hugging Face; SQLite editor, phpMyAdmin auto sign-in, `.md` preview.

## v1.4.6 (2026-12-16): automations that answer messages, in every language
- **Incoming messages:** `workflows/inbox.py` (router `/api/hooks`, started by `main.py` next to the scheduler): trigger kind `message` with `channel` telegram | discord | whatsapp | sms | webhook, `allow`, `match`, `sample`; `deliver()` starts the listening workflows (RATE 30 per 10 min); `watch()` runs the Telegram getUpdates loop and the Discord gateway loop only while an enabled workflow listens; `hook_receive` parses WhatsApp Cloud API and generic / Twilio forms, waits up to 25 s (12 s for Twilio, TwiML) for the reply. Node type `reply` -> `inbox.reply()` per channel; a manual run uses a `test` channel whose reply is only shown. `store.save` keeps a per-workflow `hook_key`; `remote.py` lets `/api/hooks/` through the tunnel. Secrets `notify_discord_bot_token`, `notify_whatsapp_token`, config `whatsapp.phone_id`.
- **Languages:** `nodes.Say` reads `wf_e_*` keys through `ui_text`; `check` / `ref_problems` / engine errors take the app language (strict checks stay English for models); the editor shows `wft_<tool>` / `wfp_<tool>__<arg>` and falls back to the registry text; templates take `wf_tpl_*` for languages other than Turkish and English (`templates.tpl_key`).
- **Editor:** a tool change keeps shared arguments; problems use the step's label; duplicates removed.

## v1.4.5 (2026-12-16): the WSL step installs again
- **WSL step:** `build_plan` no longer turns a blocked `wsl_check` into a warning when the block is the kernel (`KERNEL_GONE`): it sets `WSL_KERNEL[0]` and keeps the step; `step_wsl` calls `ensure_wsl_kernel(ui, force=True)`, which runs `wsl --update` even when `wsl --status` says nothing, and goes on until the distro answers. Other blocks stay warnings. v1.4.4 was not released on its own and ships with this version.

## v1.4.4 (2026-12-16): subscription agents everywhere, sign-in back to the app, patient tunnel
- **CLI side calls:** `external_agents.ask(agent, model, messages, cancel, timeout)` flattens the messages (`flatten`), clips them to `MAX_PROMPT`, runs the adapter's structured one-shot command read-only in a temporary folder and reads the answer with the adapter's own `sub_line` / `sub_result`; `_ASK_SLOTS` allows two at a time per program. `router.stream_chat` sends `main_agent(model_id)` ids there first and yields text, usage and done. `workflows/api.py` draft turns a `ProviderError` into a 502 with the message.
- **Teams:** `team.external_of(field)` maps `codex` / `claude` / `agy` and the programs' model ids to (program, model); `_member` sends a CLI solo / reserved model to `_external_member` (with the model).
- **Sign-in:** `login_start(agent, remote, manual)`; manual uses the remote code flow on this computer (`/api/external-agents/login` takes `manual`). `AgentLogin` opens the tab in the click for a code sign-in and shows `/api/auth/result` in a modal when the program's own tab cannot be moved.
- **Tunnel:** `TUNNEL_VERIFY_SECONDS` 150 (then shown as `tunnel_unverified`), `TUNNEL_CHECK_SECONDS` 20 min, `TUNNEL_RENEW_SECONDS` 10 min (one renewal, `S.tunnel_renewed`); DoH from Cloudflare and Google in turn, then HTTPS to the returned IP with `sni_hostname`. `status()` adds `tunnel_since` and `tunnel_renewed`; `RemotePane` polls every 5 s while unverified, shows the time waited and toasts when it opens.
- **Wizard progress:** `Run.scale` (real / predicted time of finished steps), `Run.shown` (monotonic percentage), percentage = elapsed / (elapsed + time left), asymmetric smoothing of the time left (0.35 down, 0.12 up).

## v1.4.3 (2026-12-16): coding agents one by one, exact progress, eight languages
- **Agents as modules:** `installer.AGENTS` (codex, claude, agy), `AGENT_MOD` (`agent.<cmd>`), `AGENT_DEFAULT` (what `agents` expands to in `catalog.expand`); one `step_agent(ui, cmd)` per agent (npm, then winget). DeepSeek Harness (`dsh`) was tried and left out: it does not run as an agent in the app, and DeepSeek is a cloud provider already. `catalog` has an `agents` group with `agent_item`.
- **Desktop app copies:** `cli_origin` / `cli_copies` / `agents_here` find each copy and its kind (app, winget, npm, native); `agent_removable` is false while a desktop app carries the CLI (`DESKTOP` globs, `%LOCALAPPDATA%\OpenAI\Codex\bin`, the Claude MSIX). The wizard gets `bundled` (agent -> app) and shows `bundled_badge` / `bundled_why`; Settings > Modules shows `mod_bundled` / `mod_bundled_why`.
- **Removal:** `remove_agent` by origin: `npm uninstall --global`, `winget uninstall --force` then `_rm_under` of the `Packages/<id>_*` folder, the user PATH entry (`_user_env(drop_path=)`) and `WinGet/Links`; the native Claude Code files; desktop copies never touched.
- **Wizard:** `fixedItem` (locked in setup, removable in the manager), `toggle` adds needs and marks dependents (`auto_added`, `auto_removed`, `auto_dropped`); German added (`i18n.json`, 8 languages); `t()` replaces every placeholder.
- **Progress:** `UI.dl` / `UI.count` from tool output (pip `--progress-bar raw` "Progress N of M", "Downloading x (15.3 MB)", winget "a MB / b MB", docker layers); `server.account()` keeps per-step real MB, falls back to the meter capped at 98 % of the step, and smooths the ETA from every step's install time plus MB / speed.
- **SearXNG / WSL:** `wsl_kernel_missing` + `ensure_wsl_kernel` (`wsl --update` elevated, then `--web-download`), `docker_engine` waits for the engine; with Docker the backend stays Docker; `searxng` is removed before `docker`.
- **App languages:** `languages/de|fr|pt|ar|ja|zh.json` with every key of `en.json` (translated outside the app; key set and `{placeholders}` checked, key order as in `en.json`), and `title_<lang>` / `description_<lang>` in all 41 `agents/` and `skills/` files. Machine translation through `i18n.translate_parts` with three workers hit Google's 429; for later runs use one worker with pauses.
- **Right to left:** `store.js` sets `<html dir>` from `RTL_LANGS` (also before the first paint from the saved prefs); every component uses logical Tailwind classes (`ms/me`, `ps/pe`, `start/end`, `text-start/end`, `border-s/e`, `rounded-ss/ee`; `left-1/2 -translate-x-1/2` centring stays physical) and `index.css` logical properties; `[dir=rtl]` rules keep code / terminals / editors LTR, give mixed text `unicode-bidi: plaintext` and mirror direction icons; the video stage and timeline, the workflow canvas, the drawing area and the players carry `dir="ltr"`.
- **Clean zip:** `make_clean_zip.py` leaves out the root `unins*.exe/.dat/.msg`.

## v1.4.2 (2026-12-15): installers, setup wizard, module manager
- **Installers:** `packaging/build.py` (standard library) stages the clean zip without `data/` and builds Windows `AI-IQ-300-Setup-<v>.exe` (`packaging/windows/aiiq300.iss`, Inno Setup 6, per user, shortcuts, uninstaller that asks before deleting `data/` `chat/` `workspace/`), Linux `.deb` (`/opt/ai-iq-300`, launcher `packaging/linux/ai-iq-300` copies to `~/.local/share/ai-iq-300`) and `.run`, macOS `.pkg` / `.dmg` (`packaging/macos/launch.sh`). Output in `packages/` (not in the zip). `.github/workflows/packages.yml` builds Windows and Linux on a tag; macOS only on a Mac (no macOS in GitHub Actions since 2026-12-16, CI tests included).
- **Setup wizard:** `setup_kit/wizard/` (server.py, app.js, i18n.json in 7 languages) runs `installer.build_plan()`; progress from received bytes (32-bit counter wrap handled).
- **Module manager:** `GET /api/modules`, `POST /api/modules/manager`; installed modules are not re-run; removal through `installer.removal_steps` / `remove_module` (`REMOVABLE`; never core, deps, wsl), `searxng_setup.py --remove`.
- **Launcher:** `data/app_control.json` (PID, port, key); a new start closes an older app with `POST /api/app/quit`.
- **Coding agents:** `external_main._big_result` (`.aiiq/tool-results/`), `doc_tools._keep_earlier`, `workmem.task_note`, `agent_bridge._lean`.
- **Clean zip:** `docs/make_clean_zip.py` never includes `data/` (also not `data/wsl_env.json`) and aborts if it leaks.

## v1.4.1 (2026-12-14): subscription agents in full sync
- `external_agents.listed()` (switched on and ready) drives `picker_providers`, `picker_models`, `sync_quota`, `/api/usage` and `agents_rev`. `picker_models` rows carry `vision`, `thinking`, all efforts (`EFFORT_LEVELS`) and a window (program value, per-model `windows` in `data/external_usage.json` from `plan_note`, Claude 1M fallback for the measured 5.5 aliases); `router.context_info` reads the same row.
- `external_main`: attached pictures (Codex `-i`, others by path); `compress()` (Claude `-p /compact --resume`, Codex / Antigravity summary in their session -> `sessions.summary`, state reset); `_earlier` starts from the chat's summary. `POST /api/sessions/{sid}/compress` routes agent models there. Antigravity sign-out opens its console.

## v1.4.0 (2026-12-14): Antigravity CLI, agents in setup, the whole app over MCP
- **Antigravity CLI:** `external_agents` gets `agy` (`AGENTS`, `NAMES`, `MAIN_PIDS["antigravity-cli"]`; found in `~/.local/bin` or the winget package folder; `info()` reads `agy models` / `agy usage`; `build()` for the sub-agent, `main_argv()` for the main model with the prompt right after `-p`; `agy_quota()` for the weekly window; sign-in opens its own console window). `agents/external_main.py` `_Turn.agy` reads `init` / `step_update` / `result`. MCP: `agent_bridge.agy_register` adds `aiiq` to `~/.gemini/config/mcp_config.json` once and `agy_env` passes `AIIQ_BRIDGE_PORT` / `AIIQ_BRIDGE_TOKEN`, which `agent_mcp.py` reads when it gets no arguments.
- **Setup:** `installer.py` step `agents` (in `CORE`): `AGENTS` list, `_agent_found`, winget per missing agent.
- **Bridge:** `agent_bridge.SKIP = {"need_tools"}`; `external_main._context` adds rules, memory, the skill list and `/skill` / `@agent` instructions; Codex `tool_timeout_sec=3600`, Claude Code `MCP_TOOL_TIMEOUT=3600000`.
- **Quota:** Claude Code `rate_limit_event.unifiedWindows`; a weekly-only note (`ai_ext_main_quota_week`); reset times kept in `data/external_usage.json`; `external_agents.codex_quota / claude_quota / sync_quota`, `POST /api/external-agents/quota/sync`, `/api/usage` syncs (60 s) and marks `subscription`; `PlanBars` in Quotas; `agents_rev` in the health push reloads the picker; `_agents_watch` re-checks the agents every 5 minutes.

## v1.3.7 (2026-12-14): Codex CLI / Claude Code as the main model, MCP bridge, sign-in
- **Main model:** `agents/external_main.py` (entered from the first line of `orchestrator.execute` only for `codex-cli:` / `claude-code:` ids, `external_agents.main_agent`): runs `codex exec [resume ID] --json -c sandbox_mode=... -` or `claude -p --output-format stream-json --verbose --include-partial-messages --mcp-config ... --strict-mcp-config --permission-prompt-tool mcp__aiiq__approve [--resume ID]` with the prompt on stdin; events become deltas / steps / todos; the session id is kept in `.session/main_agent.json`. Usage: Codex from its own rollout log (`last_token_usage`, `model_context_window`, `rate_limits`), Claude Code from `result` / assistant `usage` / `modelUsage`. Recorded in `usage.record`, `modelstats.record` and `external_agents.plan_note` (`data/external_usage.json`, shown as `plan` in `/api/usage`).
- **MCP bridge:** `agent_bridge.py` (asyncio socket on 127.0.0.1, token, tools from `tool_schemas` minus the program's own, calls through `tooling._run_tool_once`, `decide` for Claude Code's permission questions) + `agent_mcp.py` (stdlib stdio MCP server).
- **Picker and windows:** `/api/models/providers` and `/api/models/of/{pid}` add the signed-in programs from the cached `info()` (warmed at start); `router.context_info` answers for these ids without a provider.
- **Sign-in:** `external_agents.login_start / login_view / login_code / login_cancel / logout`; API `POST /api/external-agents/login`, `GET|DELETE /api/external-agents/login/{id}`, `POST .../login/{id}/code`, `POST /api/external-agents/{agent}/logout`. Remote pages (or `aiiq_remote`) get `codex login --device-auth` and `BROWSER=none`.
- **UI:** `AgentLogin` on the Providers card, the plan line in Quotas, guide article `subscription-agents`.

## v1.3.6 (2026-12-14): external agents, Multi-agent mode, pool roles, key links
- **External agents:** `external_agents.py`: `find` (setting path, Codex `%LOCALAPPDATA%\OpenAI\Codex\bin\*\codex.exe`, Claude Code `~/.local/bin`, the desktop app's packaged copy, the npm shim; a `.bat` wrapper is skipped), `info` (version, `codex login status` / `claude auth status`, models from `~/.codex/models_cache.json` + `config.toml`; never auth files), `build` (`codex exec --skip-git-repo-check --ephemeral -s read-only|workspace-write -C DIR -o FILE`, `claude -p --tools Read,Grep,Glob[,Edit,Write] [--permission-mode acceptEdits]`), `child_env` (drops `CLAUDE*` / `ANTHROPIC_*` / `AIIQ_*`; optional `ANTHROPIC_API_KEY` from secrets for Claude Code), `test`. Tool `external_agent` (group `external`, offered while one is enabled): a background process of the chat (`process_manager`), waited for or `wait=false` with `notify`; `jobs.message` uses the agent's final answer (`result_fn`). API: `GET /api/external-agents`, `POST /api/external-agents/test`; setting `external_agents`.
- **Multi-agent mode:** `ChatIn.team_mode` / `team_members`; the orchestrator adds the split-and-check note and opens `team` + `external`; `team` members take `agent` (pool model reserved for the part, or `codex` / `claude` run through `external_agent` in write mode).
- **Pool roles:** `router.agent_model` picks a pool model tagged with the role (`ROLES`), ordered by `modelstats.rank_key`; `config._clean` turns an old `multi_model.agents` assignment into the tag, and saving the pool drops it. `router.suggest_tags` + `GET /api/models/suggest-tags` (reported vision / tools / thinking / window, family and name).
- **Providers:** `key_url` on every cloud provider; `anthropic_gateway` removed (a saved, disabled copy is dropped); `gateway: true` on the LiteLLM-based ones with a note.
- **Measured:** see the CHANGELOG entry (six live tasks on temp data, all passed). 1149 tests pass.

## v1.3.5 (2026-12-13): in-app browser bridge, remote previews, button / layout audit, language at start
- **Browser:** `browser_bridge.py` (injected into HTML by `preview_server`, `frame_proxy` (asks for identity encoding) and `gateway`) posts `nav` (url, title, load, start) and `log` (errors, warnings, failed resources, unhandled rejections) to the parent, takes `back` / `forward` / `reload`. `MediaViewer.BrowserDialog`: live address (frame-proxy origin mapped back), back / forward / home / reload, zoom, rotate, console drawer (reset on `start`).
- **Remote:** `gateway.py`: `/pv/<token>/…` on the remote server (`RemoteApp`), token = preview-server folder token or a random port token; CSP `sandbox` without `allow-same-origin`, root links / CSS `url(/…)` / `Location` rewritten, X-Frame-Options and frame-ancestors dropped, the app's own listening ports refused (`_own_ports`). `fs/preview` and `servers/wake` hand it out for remote requests only.
- **Layout:** `FilesView`: preview footer `flex-wrap` + `whitespace-nowrap`; the list is an `@container` (toolbar labels `@2xl`, type `@lg`, size `@md`, date `@2xl`), tree hidden below `2xl` while a file is open.
- **Language:** `store.js` keeps the last pack in `localStorage` (`aiiq.dict`) and starts it from there; `bootstrap` loads the language before the chat list; `App` draws `Splash` until words exist and asks every 2 s meanwhile.
- **Measured:** gateway check 17/17 (unpaired 401, sandbox, traversal 404 with raw requests, own ports refused, redirect / links inside); browser: link → address follows, back, console 3 errors + 1 warning then 0 on the next page; reload without the kept pack: splash → text at 248 ms, no raw keys; audit of all views at 1024 px and 375 px: 0 issues. 1149 tests pass.

## v1.3.4 (2026-12-13): model time limit no longer kills a working job, large files before reading
- **Jobs:** `process_manager._expire`: at `keep_for` (the model's `timeout` past the app's limit) a job still working (`_still_working`: output in 15 s or 256 KB of folder growth in 5 s) goes on under `JOB_MAX_HOURS`; an idle one is stopped as before. `/api/servers` sends `job`; `EnvironmentPanel` hides a job's cap over an hour.
- **Downloads:** `web_tools._download` checks `Content-Length` against `SAVE_MAX` (500 MB) before reading, `_too_large` names the size and the background `curl` command; stop gives "download stopped". `web.fetch` streams with the `MAX_DOC_BYTES` cap (`_too_large_to_read`). `errors.js`: `te_too_large`, `te_not_file`, stopped → `te_blocked`.
- **Measured:** local server: 5.5 GB save 0.36 s (was about 60 s and 500 MB), no-length 700 MB stopped at 500 MB, 5.5 GB read 0.19 s and 0 MB held, page and small file unchanged; process manager with app limit 8 s and model limit 20 s: a 40 s download finished whole, an idle command stopped at 20 s. 1149 tests pass.

## v1.3.3 (2026-12-13): GitHub import progress, remote control switches, tunnel callbacks
- **GitHub import:** `connections.github_import` starts `git clone --progress` in the background (`_IMPORTS`, `_clone`, `_GIT_PROG` phases weighted into one percent); `GET /api/connections/github/imports`, `POST .../import/cancel` (`_kill_tree`: `taskkill /T` on Windows, Git's `git.exe` is a wrapper), `_remove_dir` retries; `POST /api/connections/github/remove` (`github_remove`: files deleted only inside `PROJECTS_DIR`). `ConnectionsPane` `GitHubRepos`: row bar, cancel, open, remove panel, in-place list updates; `GitHubProjects` checks only new projects after an event.
- **Remote control:** `remote.save_conf` turns the tunnel off with remote control; `status()` reports `tunnel` only while enabled; the tunnel reader clears a dead address. `RemotePane`: Safety and tunnel dimmed and disabled while off, "opening" state, 2 s polling until the address comes.
- **Callbacks:** `main.CALLBACKS`, `_callback_base` (tunnel https address when on and the choice is `auto`), `GET/PUT /api/connections/callbacks` (`callback_base` setting); Google and MCP OAuth starts use it; `remote.OPEN_PATHS` lets the two callbacks through without pairing (unknown state refused). `CallbackBox` in Connections, Google guide step uses the suggested address.
- **Measured live** on a separate test copy (own data): import progress, cancel (no folder or git process left), open, remove with files; remote off / on / tunnel; callbacks through a real tunnel (400 for an unknown state, other `/api` 401); phone pairing through the tunnel with a fake model: Full access ran the command without asking, default mode waited for approval. 1149 tests pass.

## v1.3.2 (2026-12-13): research evidence, prompt cache, background jobs
- **Research (items 1-10):** `fetch_url` / `read_document` query passages keep a table whole with its header and label grouped rows; long MCP / JSON results compacted per entry and saved whole under `.tool-results/`; `PARTIAL READ` line on clipped reads; `web.py` `_by_weight` ranks pages by rare query words, no address fetched twice a task; MCP names count as evidence tools; assistant numbers are no evidence, read figures go to `.session/figures.json`; misplaced-number note in `make_doc` and the answer; `tools_ms` as wall-clock union; static rule on instructions inside tool results; addresses are no deliverables (`checks.missing_deliverables`).
- **Cache (item 11):** `context.task_context` defaults to `all`; task context after the stable prefix for every provider, ordered least to most changing; tool order kept per chat (`cachediag.py`); provider cache hints in `llm/providers.py`.
- **Background jobs (items 12-15):** `process_manager` (job / notify / keep_for, `detach()`, `JOB_MAX_HOURS = 6`, exit hooks, progress frames, `read_pct` / `read_meter`, `stop_owner(keep_jobs=)`); `shell_tools` (`process` tool with steer-aware wait, `start notify`, `_port_of` ignores URL ports, run detaches on steer); `agents/jobs.py` (job notes in the running task, `open_jobs` / `wait_jobs` per chat, `running_note` for the next task, `wake` after a task with a rate limit); orchestrator waits for the chat's jobs before ending, keeps a steer's answer written in a tool turn; frontend `ProcProgress` (figures, one bar per job on its latest live step), chat list percent, app-event note.
- **Measured:** live in the app: side work during a download, Stop / Continue / new message, wake after an error end; 1149 tests pass.

## v1.3.1 (2026-12-12): side fetches, soft model timeouts
- **U1:** `guards.FETCH_CMD` / `ASKS_FETCH` / `side_fetch()`; orchestrator `fetch_failed` clears `unresolved` / `last_cmd_failed` when write_file / edit_file or a committed make_doc succeeds after a failed fetch; the "last command FAILED" note asks to fix it only if the result depends on it.
- **U2:** `process_manager._supervise(hard_timeout=)` and `tree_bytes()` (os.stat sizes, capped at 30,000 entries / 0.6 s); `shell_tools` passes the app's `command_timeout` as the hard limit; a model timeout is extended by 15 s while the command prints or its folder grows by more than 256 KB.
- **Measured:** `git clone --depth 1` of the repository with timeout 60: exit 0 after 108 s (was killed at 60 s); an idle process with timeout 8 ends at 8 s; 1149 tests pass.

## v1.3.0 (2026-12-12): reliability fixes
- **Fixes, part 1:** mixed / wrapped tool calls parsed and dropped calls reported (`P2b`), provider retries off the step count (`run.free_steps`), ruff findings named during the work, read-before-replace and given-test guards, test data in delivered files, EVREN `auto` family from the answering model, 429 pacing (`usage.pace`, AIMD caps per key and model), `127.0.0.1` instead of `localhost`, Ollama models folder.
- **Fixes, part 2:** F01 step limit ends with an answer; G1 `controlled_exit` (intended error exits are no failures); F05 / L4 cloud `pressed` at 0.3 of the window; F11 skills `_short_desc(v, 100)`; G2 shortening mark kept out of files; G3 `ruff --fix` note; G4 app notes in traces; F02 Turkish-locale note (`hostinfo.locale_line`); L5 report cover as shaded paragraphs with a real Heading 1 (`docs_gen.band`); E2 `_unread_files` removed; E3b `php -r` / `node -e` via stdin (`shell_tools.PY_C`, `INLINE_FLAG`); `verification.engine.open_checks` lists only FAILED; `patch_check` judges sequential blocks together; L6 `checks.WORD_DOC` (Word only as a file or format; `report` in a file name opens no document group); N2 429 waits: `usage.told_wait` (Retry-After, retry-after-ms, x-ratelimit-reset-*, RateLimit-Reset), `usage.window_free_at` / `mark_sent` (one wait until the per-minute window has room), `ProviderError.guessed` (no model switch on our own estimate).
- **PHP:** `backend/app/php_setup.py` (`ensure_extensions`: bundled extensions in `data/bin/php.d/aiiq-extensions.ini` with `PHP_INI_SCAN_DIR`, or `PHPRC` without a php.ini), used by `toolchain._php_ini` and `installer._php_extensions` (user environment variable).

## v1.2.0 (2026-12-10): KV cache plan (docs/KV_ONBELLEK_PLANI_2026-12-10.md)
- **Layer 1 (local models):** `prompting.TASK_SPLIT_MARK`, `split_prompt()`, `split_mode()` (`context.task_context` = local / all / off), `with_task_context()` puts the task part in front of the request; `history._history(stepped=)` / `history_step()` moves the local window in steps; `orchestrator.LOCAL_OFFER` keeps the native tool order between tasks; `providers.keep_alive()` 30m (10m under 8% free RAM); `agents/cachediag.py` writes the first turn's `cache` reason, `cached_tokens` / `fresh_tokens` go to traces and `_timing.first_turn_cache`.
- **1.4:** `history.summary_model()` hands a local chat's summary to `router.side_model()` (`context.local_summary` = side / local), with the local model as fallback.
- **Layer 3:** `llm/llamacpp.py` (GGUF paths from Ollama `/api/show`, else manifests; `llama-server -fa on -ctk/-ctv q8_0 -t <physical> -tb <logical> -lm none --jinja --slot-save-path`; `CURRENT_CHAT` context variable set in `start_run`; `/slots/0?action=save|restore` on chat switch, model switch, `release()` and app exit; files `<chat>-<hash>.bin` capped at 20 GB; `forget_chat()` on delete; `data/llamacpp.pid` + `stop_orphan()`); `providers.LlamaCppProvider` (kind `llamacpp`) and llama-server `timings` → `cached` / prefill times; `router.activate` / `context_info` / `stream_chat` handle the kind; `/api/llamacpp`, `/api/llamacpp/install`; health = installed, never auto-enabled; `LlamaCppRuntime` panel in `SettingsView.jsx`, `llamacpp_*` keys in `languages/*.json`.
- **Install:** `backend/llamacpp_setup.py` (newest `bNNNNN` release of ggml-org/llama.cpp, platform asset, `--version` check, swap into `data/bin/llama.cpp`), `installer.py` step `llamacpp` in CORE, note in `requirements.txt`.
- **Checks:** `checks.ANNOUNCE` / `PROMISE` know read / check / run verbs ("okuyorum", "I'm reading").
- **Findings B3/B8/B9/B12 (live):** `prompting.stable()` / `clocked()` move this computer, the user's rules and the environment (without its clock) to the system message when split (task context 758 → 304 tokens; memory stays in the task context); `learning.learn_think_switch()` / `think_switch_breaks_cache()` (`data/think_switch.json`, per-turn `think_off` in traces) keep reasoning on for models whose template rewrites the prompt when it goes off; `history.save_sent_request()` stores the first turn's request in `meta.sent` and the local history repeats it (`/messages` drops it); orchestrator `same_raw`: 3 identical replies close the tools, 6 end the task (`same_output_loop`, `ai_note_same_output`).
- **Tests:** `tests/test_kv_cache_plan.py`, `tests/test_llamacpp_layer3.py`; 1149 passed.

## v1.1.0 (2026-12-10): reliability fixes, plan 2026-12-09
- **Plan 2026-12-09 (docs/NIHAI_DUZELTME_PLANI_2026-12-09.md):** a false open record no longer sets `budget` (`meta.warn`, `settle_ok`); approve / filler words in `agents/intents.json`; long skills load by section (`part=`); no web-search note on a first error; cloud first-token wait from the p95 of the last 30 waits (60 s minimum).
- **Fixes, part 1:** native-format leak and `missing_divider_pair` repairs, split SEARCH/REPLACE joined, `breaks_syntax` refuses edits that break a Python / JSON file, `history.shrink_old_steps`, quoted-attribute parsing, native tools for NVIDIA (`router.native_tools`), family profiles (`llm/families.py`) used by every caller, `OpenAICompatProvider` Responses API fallback (`RESPONSES_API`, `_wants_responses`), `MODEL_CAPS` from `/models/{id}`, `mcp_client.native_specs` (max 24), EVREN routed-model header, `thinking: false`, 429 kinds.
- **Fixes, part 2:** `checks.INLINE_CODE` (commands in backticks are not missing files), `workspace.summarize_tree` lists each folder's files first, `read_file` resolves the only same-name file, `delete_file` of a missing file is not a failure, `shell_tools.ps_script` (`DEV_NULL`, `_py_inline` here-string for `python -c`, per-logical-line chaining), WORK_RULES line on test data.
- **About page:** `content/pages.js` has no `roadmap`; `InfoPages.jsx` shows the advantages full width.
- **Tests:** `tests/test_plan_20261209.py`, `tests/test_findings_20261210.py`, `tests/test_findings_run3_20261210.py`, `tests/test_catalog_consistency.py`.

## v1.0.1 (2026-12-09): v1.0.0 tested and fixed
- `requirements.txt` gains `pymupdf>=1.24` (doc_check reads PDFs with it; a fresh install refused every PDF as FILE_UNREADABLE).
- `tooling._auto_todo`: a make_doc PASS also closes an `other` item that asks to read / verify / check that document (Y6 had made such items "other", so they stayed open).
- Colibri: preset name "Colibri"; `colibri.status()` connect timeout 0.8 s; the panel shows empty numeric fields as Auto.
- Tests updated to the v1.0.0 rules; `test_media_check` expects UNVERIFIED without ffprobe.
- Checked: 1018 tests passed, Colibri save / start / ready / models / stop in the app against a stand-in `coli`, CI green.

## v1.0.0 (2026-12-09): first stable release, plan 2026-12-08b
- **Dialogs (M1/M2):** `ui.jsx` `Modal` body breaks long words, `max-h-[90vh]`, footer wraps; `Feedback.jsx` confirm dialog `max-h-[80vh]`, scrolling body, `items` list (UndoCard passes its files); `index.css` wraps text inside every `[role=dialog]` / `[role=alertdialog]`.
- **To-dos (T1-T4):** `agents/tooling.py` `TODO_STATES = pending / in_progress / completed`, `todo_states()` without verified / unverified / stale (only an item whose own check failed is open again); `deliverables_ready()` + `settle_open_todos()` close forgotten ticks when the work is on disk; `superseded_failure()`, `rebuilt_sources()`, `side_document()`, `explained_in_answer()` keep the status block to real gaps; lookups, verified documents and written scripts close their item in the same step. `progress.state_block` and `workmem` no longer print states or STALE lines; `TodoList.jsx` has no badges.
- **Documents (Y1/Y2):** `docs_gen.py` writes `.callout` as shaded Word paragraphs (`DOCX_VISUAL_SELECTOR` rasterizes only KPI cards, bars and SVG), `repair_html()` closes unbalanced fragments, `rasterized_text()` tells `doc_check` which text became a picture; `CONTENT_LOST` is a non-repairable converter error; `original_headings()` keeps the source's capitals; `doc_tools.make_doc` dropped the same-content refusal (REPAIR_LIMIT after 3 identical findings) and says CONVERTER ERROR when only converter findings remain.
- **Repeat penalty (Y3):** `Run.penalty_next`, set by a reasoning loop or a degenerate reply, used for one turn; file loops no longer add a penalty.
- **False alarms (Y4-Y8):** `EVIDENCE_TOOLS` includes the info tools; `registry._not_a_figure()` / `_derived()`; `shell_tools.command_line()` strips heredocs and long quoted code before `SERVER_CMD`; `ToolContext.doc_sources` and `delivery_files()` leave documents out of app checks; `VERIFY_ASK` / `TEST_ASK` without verify words, `TODO_TEST_WORDS`; `doc_tools.placeholder_verdict()`; `web_tools.clean_query()` reads JSON arguments.
- **Parser and edits (Y9-Y11):** `stream_parser.parse_tool` strips trailing batch tags for every tool; `file_tools.missing_divider_pair()`; `tooling.hand_doc_script()` with `DOC_SCRIPT` / `FONT_ERROR`.
- **App notes (Y12):** `nudges_sent` / `nudge_ok()` in the orchestrator: at most 2 notes per task, advice only as the first; shorter open-items note; `recurring_error` gives one exact instruction for the same error in the same file twice.
- **Local speed (H1-H5):** system prompt frozen for the task (`tree_v`), `prompting._task_clock()`, tool schemas in first-offered order; `cached` in every provider's usage event, `cached_tokens` / `fresh_tokens` per turn and in `_timing`; `local_runtime.RECOMMENDED`, `apply_profile()`, `models_dir()`, `disk_kind()`, `model_blob()`, `prefetch()`; `/api/local/{pid}/profile` and `/prefetch`; `OLLAMA_KEEP_ALIVE`; settings `local_profile` (keep-alive, fixed window per model in `router.context_info`); provider preset `colibri` (experimental, off, `colibri: true`, port 8000); `llm/colibri.py` starts / stops `coli serve` (settings `colibri`, log `data/colibri.log`, stopped with the app by PID), reads `/health` and `/v1/models`; `/api/colibri` (GET / PUT), `/api/colibri/start`, `/api/colibri/stop`; the RAM guard and the LM Studio unload / shrink skip it.
- **Not done in this round:** no tests were run (the user asked for repairs only); some existing tests still assert the removed behaviour (to-do states, the same-content refusal).

## v0.26.0 (2026-12-05): Workflow Studio, community files
- **`backend/app/workflows/` (new package):** `store.py` (`data/workflows.json`, runs in `data/workflow_runs/<wid>/`, last 40 kept, files in `chat/workflows/<wid>/`; `normalize()` cleans nodes, ids, retries 0-5, timeouts 5-7200 s, edges and `cond` true/false), `nodes.py` (`catalogue()` built-ins + every registry tool with its schema except `AGENT_ONLY`; `check()`; `order()` Kahn topological sort; `render()` `{{id.output|files|file|ok|json.a.0}}`, `{{trigger.X}}`, `{{now}}`, `{{workflow.name}}`, JSON-escaped inside JSON texts; `compare()`), `schedule.py` (`parse_cron` 5 fields with names / ranges / steps, `next_due` daily / interval / cron, `plan()` with `catch_up`, `watch()` every 20 s started in `lifespan`, Windows keep-awake via `SetThreadExecutionState`), `engine.py` (`start` / `stop` / `running`; nodes run in order when a live incoming edge exists, else skipped; retries with backoff; `asyncio.wait_for` time limit; AI via `router.pick("writing")` / `complete`; tools through the registry with `ToolContext(run_id="wf-<rid>", mode=permission_mode)` so policy and approvals apply; bus topic `workflow` events `run` / `node` / `notify`), `templates.py` (daily news video, uptime check, weekly report; TR / EN), `api.py` (`/api/workflows`: list, node-types, templates, create, get / put / delete, run, stop, runs, file, folder, `draft` with one repair round).
- **Frontend:** `components/WorkflowsView.jsx` (list, canvas with pan / zoom / ports / edges, phone `StepList`, palette, `NodeForm` per type, schema-driven tool forms, variable chips, run history, templates and draft dialogs, approval bar); `IconRail` / `App.jsx` route `workflows`; store `wfLive`, `wfApprovals`, `wfTick` from bus topic `workflow` and `wf-` approvals; 126 `wf_*` keys in `languages/en.json` and `tr.json`; guide category `flows` (icon `flow` → `Workflow`); About highlights and roadmap.
- **Community:** `CONTRIBUTING`, `CODE_OF_CONDUCT`, `SECURITY`, `ACCESSIBILITY` (`.md` English, `.tr.md` Turkish), `.github/ISSUE_TEMPLATE/` (bug_report.yml, feature_request.yml, config.yml) and `.github/pull_request_template.md`; README Community section.
- **Tests:** `tests/test_workflows.py` (graph order and checks, normalize, catalogue, render and compare, engine with a mocked model: order, branches, retries, stop, time limit, folder confinement; cron / daily / interval / catch-up; templates in both languages; API CRUD, run, history, draft repair).

## v0.25.2 (2026-12-05): MCP Try tool picker, About roadmap
- **`components/Select.jsx`:** options are `{ value, label }`; `SettingsView.McpTry` and `McpArgs` (enum fields) passed `{ id, label }`, so a pick set the value to `undefined` (every row ticked, no schema found, "takes no arguments"). Both pass `value` now (the tool picker also shows each tool's description as `hint`), and `Select` maps an `id`-only option to `value` itself.
- **`content/pages.js`:** the four roadmap items (video studio, image generation, stock media, WSL2 server) moved to `features` with Remote control; the roadmap lists the v0.26 automation studio plan.

## v0.25.1 (2026-12-04): native tools for first-party providers, WSL keep-alive, safer edits, memory notes
- **`llm/router.py`:** `_STREAMS_ARGS` also holds `anthropic`, `openai`, `gemini`, `xai`, `deepseek`, `mistral`, so `native_tools()` gives them native function calling (it was EVREN only; the rest got the text tag protocol). Saved `_NO_NATIVE_TOOLS` entries of those providers are dropped on load.
- **`llm/families.py`:** `FRONTIER` and `frontier(model)`; the orchestrator's soft "answer from knowledge" gate skips frontier models.
- **`llm/providers.py`:** `claude_safe()` strips the thinking-language reminders (every `languages/*.json` `ai_think_reply`) and rewrites the "think in X" rules to reply-only ones for the Anthropic system prompt and user texts.
- **`agents/orchestrator.py`:** a `ProviderError` with code `refused` from a cloud model switches back to the task's first model (or `_busy_alternative`) with the hand-over note, at most 3 switches. `continuity.HANDOVER` is worded without "another model".
- **`tools/wsl.py`:** `keep_alive(distro)` (a hidden `wsl.exe ... sh -c "exec cat >/dev/null"` with stdin open), `release()`, `site_ports()`, `wake_for(url)`; `ensure()` and `status()` start the keep-alive, `services(stop)` releases it. `browser.goto` and `web_screenshot` call `wake_for` and retry once on `ERR_CONNECTION_REFUSED`. `_ident` strips quotes and explains an empty name; `test()` is not ok when lint reports an error. `wsl_tools` resolves `/mnt/` paths and reads the db name from a JSON body.
- **`policy.resolve_in`:** `/mnt/<drive>/...` maps to `<DRIVE>:/...` on Windows.
- **`tools/editing.py`:** `line_blocks()` (line-based SEARCH / REPLACE reader, a new SEARCH closes an open block) used first by `parse_blocks`; `_near_unique` also requires equal `_defs()` and matching first / last lines (`_same_line`). `file_tools._edit_file` refuses a result that defines a name more often than expected.
- **`agents/tooling.py`:** `JSON_BODY_TOOLS` + `_json_body_args()` lift a JSON-object body into the arguments; in an App Factory run a retyped to-do list is mapped onto the eight stages (leading finished items tick that many stages).
- **`shell_tools.run`:** on Windows a `php` / `mysql` / `composer` "not found" with WSL set up adds a note pointing to `wsl_env action=run|sql|db`.
- **`backend/app/memory.py` (new):** notes in `data/memory/<slug>.md` with frontmatter (`name`, `description`, `type` user|feedback|project|reference, `scope` global|project:<id>, `created`, `updated`); `all_notes`, `notes_for`, `get`, `save` (same name + scope updates), `delete`, `prompt_block` (6000-character budget). The `remember` tool saves notes (main argument `note`; `name`, `description`, `type`, `scope`; secrets refused; `rule` still accepted). `prompting` adds the block and the folder's `AIIQ.md` for chats without a project (`workspace.read_folder_rules` / `write_folder_rules`).
- **API:** `GET/POST /api/memory`, `PUT/DELETE /api/memory/{id}`, `PUT /api/environment/folder_rules`; `GET /api/environment` returns `folder_name`, `rules {text, path, exists}`, `notes`, `git`; the AIIQ.md draft works without a project.
- **Frontend:** `EnvironmentPanel.jsx` rewritten (rows Workspace / Folder / Instructions / Memory / Remote Control, sections Context / Outputs; `EditEnvDialog`, `FolderMenu`, `InstructionsDialog`, `MemoryDialog` with `NoteEditor`; dialogs full height on phones with safe areas).
- **Folders and projects:** `environment.extra_folders` / `set_extra_folders` / `folder_info` (`data/env_folders.json`, per `owner_key`, max 10); `PUT /api/environment/folders`; `GET /api/environment` returns `folders`; `POST /api/environment/open` takes `path` (an added folder); `registry._path` allows paths inside added folders; `prompting` lists them. `POST /api/fs/pick_folder` (local only) opens the system folder dialog (tkinter `askdirectory` in a child process); the page falls back to `FolderBrowser`. `ProjectIn.goal` writes the first `AIIQ.md`, `ProjectIn.folders` adds folders; `store.createProject(name, path, {goal, folders, files})` uploads files to the project. `ProjectDialog.jsx` rebuilt (Name, goal, Context + menu, drop zone), `lib/folders.js` (`pickFolder`, `baseName`).
- **Memory events:** `memory.log_event(project_id, line, lang)` keeps a "Project history" note (last 25 entries), called by the orchestrator after a finished task that changed files; the prompt asks the model to save important events itself.
- **Servers:** `wsl.watch()` (started in `lifespan`) checks the site ports every 30 s with `wsl.answers()` and calls `ensure()` when one is down or no keep-alive client runs; `services(False)` stores `stopped` (the watch leaves it), `ensure()` clears it. `GET /api/servers` (background processes with port from their output / `_port_of`, WSL sites with `up`), `POST /api/servers/wake` (in-app browser, before a `localhost` page), `POST /api/servers/sites/{name}/stop` (`site_down`, name checked). `ProcInfo.public()` / the `started` event carry `background`. `EnvironmentPanel` has `ServersSection` (`useServers`) and `TasksSection`. `server_ttl_minutes` default 0 (servers stay up).
- **Factory and WSL guards:** a factory run never closes the to-do list, open stages send a summary back to work and are not auto-ticked at the end; `_unwrap_args` moves a native `body` argument into the body; `wsl.sql` creates a missing database and retries; `shell_tools.LINUX_SERVER_CMD` refuses Linux-server commands in Git Bash when WSL is set up; `browser_tools._wsl_site_errors` adds the site's error log to a failed / blank WSL page; `policy.resolve_in` maps `/C:/...`, `/c/...` and `/tmp/...`.
- **Tests:** `tests/test_round_1204.py`, `tests/test_environment.py` (notes, memory API, folder rules).
- **Working memory (`agents/workmem.py`, new):** `view(run, root, session_id, lean)` builds the per-turn block from disk (the chat ledger's files + this task's writes): per file lines, symbols (`symbols.file_symbols`), local files it uses (PHP include / require / `Location:`, HTML src / href / action, JS imports), tables (`CREATE TABLE` / `FROM|INTO|UPDATE|JOIN`), i18n keys (lang/locale folders vs `__()` / `t()` / `$lang[...]` / `data-i18n`), plus missing files / tables / keys and the head of `docs/ARCHITECTURE.md`; cached per (mtime, size). `attach()` adds it to the latest user / tool message of the outgoing request only (never stored). `note_events()` writes site / database / server / plan / finished-step lines to memory while the task runs.
- **Memory scopes:** `scope` can be `chat:<id>`; `notes_for(project_id, session_id)`, `prompt_block(..., session_id)`, `log_event(project_id | None, line, lang, session_id=)` ("Chat history" for chats without a project, same line not repeated); `save` / `delete` publish bus topic `memory` (store `memoryTick` reloads the panel). `remember` defaults to the chat (or its project) for project / reference facts and to global for user / feedback. `MemoryDialog` groups notes by scope; `NoteEditor` defaults to this chat / project.
- **Servers, live panel:** `wsl.site_stop` / `site_start` pause and resume a site (`stopped`, `a2dissite`; record, port, files, database kept), `POST /api/servers/sites/{name}/{stop|start}`; `wsl._changed` publishes bus topic `servers` (store `serversTick`); file steps of the open chat are merged into `context.outputs` live and the context endpoint includes the running run's steps. `wsl._apache_ports()` + `answers()` keep a new site off ports other configs or programs use.
- **Frame proxy (`frame_proxy.py`, new):** a per-port local proxy that drops `X-Frame-Options` / CSP `frame-ancestors` and rewrites `Location`; `POST /api/servers/wake` returns `frame_url` and `BrowserDialog` loads it.
- **JavaScript check (`tools/jscheck.py`, new):** Node compiles code with `vm.Script` (modules: imports / exports neutralised inside an async function); `file_errors()` for `.js` / `.mjs` / `.cjs` and inline `<script>` blocks of HTML / PHP / templates (PHP echo parts become `null`), with fix hints; `syntax.syntax_errors` uses it before tree-sitter. `BrowserAgent._on_page_error` locates a placeless "Uncaught SyntaxError" by compiling the page's scripts (`_locate_syntax`, awaited by snapshots and `browser_inspect what=console`).
- **Parser and tools:** `stream_parser` reads `<|tool_call>call:NAME[...]<|tool_call|>` (closers `<tool_call|>`, `<|/tool_call|>` or the next opener) with `loose_args()`; `file_tools.line_range()` maps `count` / `offset` / `limit` / `start_line` / `end_line`; `registry.file_outline()`; the stub refusal of `write_file` carries the file's content and `registry.PLACEHOLDER_BODY` refuses invented one-line stand-in bodies; `edit_file`'s "No edit found" names the missing marker; `browser_inspect what=js` takes `script` / `expression` / ...; `wsl_env` drops trailing closing tags from commands.
- **Live-run fixes:** `StreamSplitter.feed` emits a self-closed `<tool .../>` as soon as the next call starts (`split_unclosed`); `wsl_env action=sql` reads `file` / `source` / `sql_file` / a bare `.sql` name / a `SOURCE` line as the import path and falls back to the task file whose path the guessed one ends with; `shell_tools` refuses a missing `cwd` and sets `MSYS2_ARG_CONV_EXCL=/mnt/`; `tooling._run_tool` keeps `run.todo_log`, written as `{"type": "todo"}` lines by `trace.record(todo_log=)`; `_lift_args` reads `<arg_key>` / `<arg_value>` pairs; `wsl_env` unwraps `<sql>` / `<command>` ...; `shell_tools.wsl_distro()` adds `-d <distro>` to plain `wsl` lines of `run` / `start`; `registry.PLACEHOLDER_BODY` needs bracketed prose, `app_placeholder(whole=False)` for edits (APP_MARKS only), the refusal quotes the matched line; a note-only `write_file` to an existing file is a no-op; `start` drops a trailing `&` / leading `nohup` of a one-line command.
- **Tests:** `tests/test_workmem.py`, `tests/test_round_1205.py`.

## v0.25.0 (2026-12-04): remote control, setup profiles, App Factory
- **`backend/app/remote.py`:** a second `uvicorn.Server` in the same process on `0.0.0.0:<port>` (default 8301) wrapped by `RemoteApp`, which marks `scope["aiiq_remote"]` and refuses unpaired `/api` calls (401 `remote_unpaired`) and websockets (4401). Pairing: `new_code()` (8 characters, `CODE_TTL` 600 s, 10 wrong tries void it), `pair()` -> token in the HttpOnly `aiiq_remote` cookie (SameSite=Strict, Secure on https), sha256 only in `data/remote.json`; `check()`, `devices()`, `forget()`. `lan_ips()`, `qr_svg()`, `keep_awake()` (`SetThreadExecutionState`), Cloudflare quick tunnel (`tunnel_start` / `tunnel_stop`, `install_cloudflared()` with winget).
- **`main.py`:** `GET/PUT /api/remote`, `POST /api/remote/code`, `DELETE /api/remote/devices/{id}`, `POST /api/remote/cloudflared` (all `_local_only`), `POST /api/remote/pair`, `GET /api/remote/whoami`; `_origin_ok(remote=True)` checks the origin against the request host; remote chats get `permission_mode="ask"` while `remote.ask_mode` is on; the lifespan starts and stops the remote server. `/api/health` reports `install_profile`.
- **`backend/app/agents/factory.py`:** `STAGES`, `todos()` (to-do items with a `stage` key, in the active language via `ai_factory_*`), `NOTE` (the stage deliverables added to the run's skill note), `info()` (preview from the WSL site or `ledger.live_servers`, phpMyAdmin, newest zip in `dist/` / `release/`, `database/schema.sql`); `ChatIn.factory_mode`, `run.factory`, `GET /api/sessions/{sid}/factory`.
- **`installer.py`:** `PROFILES` (steps + tools), `PROFILE_ORDER`, `ask_profile()` (`AIIQ_PROFILE`), `save_profile()` / `last_profile()` in `data/install_profile.json`; `step_tools` follows the profile. The profile is a preset of modules: `setup_kit/catalog.py` (groups, sizes, dependencies, presets, `steps_for`, `from_env` for `AIIQ_MODULES`) and `setup_kit/picker.py` (checkbox tree, keys, numbered fallback without a TTY), both standard library only; steps `java` (JDK on the user PATH + JAVA_HOME) and `docker`; SearXNG through `backend/searxng_setup.py` (Docker or WSL); mobile parts through `mobile_setup.py --parts`.
- **`launcher.py`:** `open_when_ready()` polls `/api/health` and opens the browser on the first answer (180 s limit).
- **`process_manager.py`:** `ProcInfo.label` (the command as typed) in `public()` and the `started` event; set by `POST /api/processes` and `run` / `start`.
- **Frontend:** `RemotePane.jsx` (settings tab), `RemotePair.jsx` (pairing screen, `?pair=` auto-submit), `App.jsx` gate on `/api/remote/whoami`, `lib/notify.js` + `public/sw.js`, `FactoryBoard.jsx` (shown by `ChatView` instead of `TodoList` for factory runs), the factory item and chip in `Composer.jsx`, the profile chip on the About page, `ProcessPanel.jsx` on container queries (chip row below `@xl`, wrapped lines, 16 px input, Enlarge).
- **Tests:** `tests/test_remote.py`, `tests/test_factory_profiles.py`, `tests/test_launcher_ready.py`, `tests/test_process_label.py`.

## v0.24.0 (2026-12-04): Environment panel
- **`backend/app/environment.py`:** `get_env` / `set_env` / `masked` / `wsl_exports` (variables per `owner_key`: `p:<project>` or `s:<chat>`, in `data/project_env.json`; `RESERVED` names refused; secrets by `SECRET_RX` never returned), `memory_items` / `edit_memory` (bullets of AIIQ.md and the global rules; `data/memory_log.json` keeps the date the `remember` tool saved each one), `auto_memory()`, `folder` / `reveal` / `open_terminal`, `overview` + `draft_messages` + `clean_draft` for the AIIQ.md draft.
- **API:** `GET /api/environment`, `PUT /api/environment/env`, `POST /api/environment/memory`, `PUT /api/environment/auto_memory`, `PUT /api/environment/global_rules`, `POST /api/environment/open`, `POST /api/environment/draft`; `DELETE /api/projects/{id}` also drops the project's variables.
- **Tools:** `run` / `start` (`shell_tools`) add the variables to the child environment; `wsl_env run` prefixes them as exports; `remember` refuses when `agent.auto_memory` is off and logs the date.
- **Frontend:** `EnvironmentPanel.jsx` (modes dock / drawer / sheet chosen in `App.jsx` by width: 1280 px and 768 px), `CATS` exported from `ContextPanel.jsx`; `Composer.jsx` toolbar breakpoints moved to container queries (`@container`, `@lg` / `@xl` / `@2xl`, `@min-[400px]`).
- **Tests:** `tests/test_environment.py`.

## v0.23.0 (2026-12-04): PHP / MySQL test server in WSL2
- **`backend/app/tools/wsl.py`:** `status()`, `setup(meter, progress)` (WSL feature via an elevated `wsl --install --no-distribution` -> `NeedsRestart`; `Ubuntu-24.04` with `--no-launch --web-download`; apt plan counted with `apt-get install -s`, progress from Unpacking / Setting up lines; MariaDB kept via `HAS_DB`; phpMyAdmin preseeded with dbconfig off; `configure_script()`: Apache on `PORT` 8088, mod_rewrite, MySQL user `aiiq` with a password in `data/wsl_env.json`), `site()` / `site_up()` (one vhost per project on 8090+, `public/` detection, `copy` via rsync to `/var/www/aiiq/<name>`), `run()`, `db()`, `sql()`, `test()`, `logs()`, `services()`. Every script goes in through stdin as root (`wsl -d <distro> -u root -- bash -s`); the distro is chosen by `pick()` (saved, else the newest Ubuntu on WSL 2), never the default distro.
- **`backend/app/tools/wsl_tools.py`:** the `wsl_env` tool (status, setup, start, stop, site, unsite, run, db, sql, test, logs); policy gates on setup, run and DROP DATABASE / USER; setup progress as one live step.
- **Wiring:** `registry` import and order, `GROUP_TOOLS["wsl"]` + `GROUP_WORDS["wsl"]` in `agents/checks.py`, `NEED_GROUPS`, `prompts.py` (rule 4 and the tool groups), `runstate.TOOL_TITLES`, `tooling.VERIFY_TOOLS`, `skills/localhost-project.md`.
- **Installer:** `backend/wsl_setup.py` (`--check`, PROGRESS lines, exit 3 = restart), `installer.py` `wsl_check()` (standard library), `ask_wsl()`, `step_wsl()`; step weights 60 / 420 / 900 s by what is missing; `step_mobile` found by key.
- **Tests:** `tests/test_wsl_env.py` (wsl.exe faked).

## v0.22.0 (2026-12-04): full ElevenLabs, cloud balance, one emotion system
- **`backend/app/voice/cloud.py`:** live model lists (`live_models`, `MODEL_INFO`, `EXPRESSIVE`), ElevenLabs library / add / IVC clone / delete (`eleven_library`, `eleven_add`, `eleven_clone`, `eleven_delete`, `ElevenError.code`), balance (`balance()`, `_eleven_balance()`, usage ledger `data/voice_cloud_usage.json` via `record()` / `usage()`, free tiers in `FREE`), emotion delivery per service (`MOODS`, `tags_supported`, `strip_tags`, `direction`, `eleven_text`, `_AZURE_STYLE`, `_NUDGE`), user voice settings `voice_cloud.eleven` applied by `eleven_overrides()` (stability, similarity, style, boost, lang, format; plain retry on 400/403/422), disk-backed list cache `data/voice_cloud_lists.json` (`_SEEDED`, background `_fetch`).
- **`backend/app/voice/emotion.py`:** local engines: `local_opts` (pack moods via `pack_mood`, leading cue as the sentence mood, Chatterbox exaggeration, prosody nudge), `support(vid)`, `table()`; `/api/voices/emotion`.
- **Mood through every path:** `render(..., mood)`, `tts.py`, `media_tools.text_to_speech(mood)`, `video_edit._voice`, `VoicePreviewIn` / `TTSFileIn` / `VoiceClipIn`; cues glued to their sentence and stripped from subtitles.
- **Frontend:** `CloudVoiceExtras.jsx` (`CloudBalance`, `ElevenStudio`, `EmotionGuide`, `VoiceModelSelect`, `ElevenSettings`, `BalanceLine`, `CloudEnginePanel`), `VoicesPane.jsx` tabs (`aiiq_voices_tab`), `VoicePicker.onEngine`, `MoodSelect` / `CueBar` / `EmotionBadge` in `VoiceLibrary.jsx`, ElevenLabs IVC in `CloneStudio.jsx`, `useStageSize` callback ref in `VideoStudio.jsx`.
- **Tests:** `tests/test_eleven_full.py`, `tests/test_voice_emotion.py`.

## v0.21.0 (2026-11-26): local Turkish voice packs
- **`backend/app/voice/packs.py`:** the 18-pack registry (tier, env, size, needs, licence, clone, emotion), `hardware()` / `fit()`, `install()` / `remove()` with uv, `Worker` (JSON lines, 600 s idle stop) and `voices(lang)`.
- **`backend/app/voice/pack_worker.py`:** runs inside a pack's venv, one adapter per engine. Its stdout carries only JSON.
- **`backend/voice_packs.py`:** CLI used by the installers (`light|medium|gpu|all|<names>`, `--force`, `--remove`, `--list`).
- **Wiring:** `engines.synth`, `catalog` (voices, install, remove, `voice_id_ok`), `render` (moods), `/api/voices` (hardware), the `VoicePacks` card in the Voices pane, `installer.py` `step_tts` + `install.sh`.
- **Memory guard (`packs.py`):** `RAM_SEEN` (measured RSS per engine), `make_room()` (LRU stop of idle workers, `MAX_LOADED=3`, `HEADROOM_GB=1.5`, a clear error when it still does not fit), `_reaper` thread (idle stop every 60 s), lazy `_learn_gender`, `ref_text()` (faster-whisper transcript cached as `refs/<name>.txt` for F5-style engines).
- **`backend/app/voice/clone.py`:** the clone studio (analyse + score, highpass, declick, spectral denoise, de-ess, trim, normalise; `_studio-*` work files are never listed as voices). Endpoints `/api/voices/studio[...]` in `main.py`, UI `CloneStudio.jsx`. `voice/studio.py` stays the video-studio finish module.
- **Translator jobs:** `i18n.plan_parts` / `translate_parts` (1,800-char parts, 3 at once), `POST /api/languages` returns a job, `GET /api/languages/jobs/{code}` is polled by the Languages tab.
- **Pack voice IDs:** `catalog.voice_id_ok` allows spaces and apostrophes for pack voices; `tts.synthesize` accepts any valid `<engine>:<voice>`.
- **`backend/app/voice/cloud.py`:** `CLOUD` (elevenlabs, openai, google, gemini, azure), `voices(lang)` (keyed + switched-on services, lists cached 1 h, errors in `ERRORS`), `synth`, `test` (key check, nothing spoken), `status`. Settings section `voice_cloud` (`disabled`, `models`, `azure_region`). Endpoints `/api/voices/cloud`, `/cloud/models/{sid}`, `/cloud/test/{sid}`. Multilingual voices carry `langs`; the frontend's `speaks(v, lang)` uses it. Cloud voices are never picked by `defaultVoiceOf` or `render.candidates`.
- **Engine filter:** `VoicePicker` builds its engine options from the voices (groups, packs by `pack_name`, cloud services, counts).
- **Tests:** `tests/test_voice_packs.py`, `tests/test_clone_studio.py`, `tests/test_cloud_voices.py`.

## v0.20.1 (2026-11-23): stream and memory fixes
- **`streaming.py`:**
  - The blank-stream check also covers tool-call deltas.
  - `AFTER_CALL_CHARS=24000`: the stream is cut that far after the last complete call (note `ai_note_after_calls`).
- **`continuity._file_loop_check`:** looks at the longest string argument, not only `content`.
- **`orchestrator`:** blank runs are collapsed before raw text-protocol output goes back into history.
- **Memory:**
  - `prompting`: plain chats get the working folder's file tree.
  - `prompts`: paths only from the list or a tool result, then wait for results; read a file again once its content is gone from the conversation.
  - The break record no longer says "do not read again", and the ledger view says it is a record, not the files.
- **`stream_parser.nemotron_args`:** the `argument key=… type=…` call format; LEAK when no call can be built.
- **`web_search`:** reads the top 2 sources (`web.research(sources=2, deadline=8)`) and marks the cards read.
- **`usage.note_rate_limit` / `effective_rpm`:** pacing lowers the rate for 10 min after a 429.
- **`shell_tools.git_unborn_note`:** the run result explains a repository with no commit yet.
- **`trace.time_split`:** tool time is wall time.
- **`set_version`:** also updates and checks the root README badges.
- **Tests:** `test_nemotron_args`, `test_blank_stream` (+2), `test_trace_tools_wall`, `test_pace_adaptive`, `test_git_unborn_note`.

## v0.20.0 (2026-11-23): traces, document headings
- **`agents/trace.py`:**
  - At the end of each task, `record` writes `.session/traces/<run>.jsonl`: a run line, one line per model turn (from `run.perf`), and one per step in time order. Long values are cut, and the first error line is kept.
  - It never raises, and the last 30 traces are kept. `summary()` counts turns, tool calls and errors, retries, fallbacks and debug rounds.
  - `GET /api/sessions/{sid}/traces/{run}` returns a trace.
- **`docs_gen`:**
  - `_space_headings`: `###Heading` with no space becomes a heading. It runs on the masked Markdown, so code is untouched; a lone `#hashtag` and `#1` are left alone.
  - `_html_md_headings`: `<p>### X</p>` becomes `<h3>` outside pre/code.
- **`browser_tools.key_text`:** keys from `keys` / `text` / `key` / `press`, or from a `ref` that is not an element id.
- **`checks.in_named_folder` / `_in_folder`:** one folder named in the request ("X/ klasöründe", "in the X/ folder") plus bare file names become `X/name`. `missing_deliverables` requires them inside a folder of that name, so a file found only by name elsewhere does not count.
- **Tests:** `test_doc_headings`, `test_trace`, `test_browser_key_args`. `test_round_1122` now builds its PDF with Pillow, because pymupdf is not a dependency (CI failed on it).

## v0.19.0 (2026-11-23): safe parallel writes, undo, edge cases, CI
- **`tools/safe_io.py`:**
  - Per-file asyncio locks: write_file and edit_file run under them.
  - `atomic_write_text`: temp file, fsync, os.replace with Windows retry, sha read-back, restore on mismatch.
  - `VERSIONS` and `seen_sha` refuse a full overwrite by another agent of the same task. read_file notes the version it saw; the write goes through on the 3rd try.
  - ToolContext gains `agent` and `seen_sha`; team members get their own.
- **`continuity.save_partial`:** `clean_tail` drops a broken last character; atomic append; foreign-byte files are appended in place.
- **`tools/undo.py`:**
  - The state before a task's first change to each file is kept in `.session/undo/<run>/`, for the last 5 tasks, files up to 5 MB.
  - `restore` touches only files whose sha is still the task's. The new endpoint is `POST /api/sessions/{sid}/undo/{run}`.
  - Message meta gets `undo`, and `UndoCard.jsx` shows the button. Cancel stops the task's servers at once.
- **`tooling.recurring_error`:** the same `ledger.error_sig` on its 3rd, 6th… time adds what was tried and a root-cause guide; errors from earlier tasks come from `run.prior_errs`. Nothing is blocked.
- **Ledger:** `data()` / `path_data()` quote untrusted fields (no newlines, headings, fences, template or tool markup).
- **Tests:**
  - New: `test_safe_io`, `test_undo`, `test_recurring_error`, `test_stream_fixtures` (+ `fixtures/streams.json`), plus a ledger injection test.
  - CI: `.github/workflows/ci.yml` (windows, Python 3.12, Node 22) and `set_version.py --check [tag]`.
- **WORKFLOW TR/EN:** section 4, edge cases (4 diagrams).

## v0.18.8 (2026-11-23): chat ledger
pytest 322.
- **`backend/app/agents/ledger.py`:** at task end the orchestrator records the steps into `.session/ledger.json`:
  - env facts of the system tools (date left out)
  - files with size (deleted ones dropped; newest last; max 80)
  - commands (40), failures (12), tool counts, task log (20), open to-dos
- **Prompt view:** `prompting.py` puts `ledger.view()` in place of the old PROJECT_STATE.md head. The old file is still read for older chats.
  - Size: 900 chars lean, 1800 chars full.
  - Live servers come from the process manager.
- **`recall` tool:** in the memory group, read-only. Takes `part` and `query`. GROUP_WORDS["memory"] also matches questions about earlier work.

## v0.18.7 (2026-11-23): Mermaid diagrams, flowchart skill, split system tools, log fixes
pytest 318. Chat diagram checked in the browser (inline, expand, edit code, dark theme, no console errors).
- **Diagrams:** `frontend/src/components/Diagram.jsx` (inline diagram, hover menu, full-screen viewer with zoom / pan /
  fit, Monaco edit mode with live preview, PNG / SVG export); `lib/mermaidText.js` detects pasted Mermaid;
  `lib/diagramTheme.js` is the one theme source, also used by the backend.
- **`render_diagram`** (`backend/app/tools/diagram.py`): headless Chromium + the app's Mermaid build and theme, PNG or
  SVG, through the file-write gate. `generate_image` refuses diagram prompts.
- **Flowchart skill** (`skills/flowchart.md`): type choice, shapes, quoting, subgraphs, semantic classes, checks.
- **WORKFLOW.md / WORKFLOW.tr.md** with diagrams; `screenshots/workflow-*.png` in the READMEs.
- **System tools:** `system_info` (summary / now / all), `hardware_info`, `software_info`, `mobile_info`; date first;
  cached (hardware 30 min, software 10 min) and warmed at startup; drive letter -> physical disk type.
- **Log fixes:** only-todo final turn ends the run (no triple answer); todo merge keeps only finished old items;
  structure-aware babble cut ("Ak" truncation); `<|close|>message` template tokens hidden; near-duplicate search
  brake; MCP tools by their own name; `file_path` / `filename` aliases; glued search results split; identity knows
  the repo and version.

## v0.18.6 (2026-11-22): Google / GitHub integration, skills from other tools' commands
Real-model tested (NVIDIA Nemotron, temp AIIQ_DATA instance). pytest 284.
- **Google:** built-in `google` tool (Google REST APIs with the connected account: Gmail incl. drafts, Drive, Sheets,
  Docs, Calendar, Contacts); google-* MCP servers used when they answer, Developer Preview refusals fall back to it;
  the "enable the APIs" warning comes from a real probe.
- **GitHub MCP:** issue / PR / commit / repo words point at the connected github server; wrong owner -> get_me hint;
  "Did you mean" for missing tool names; an enum value sent to the wrong key is moved to its key.
- **Weak-model guards:** `<arguments>{...}</arguments>` / `<argument name="body">` wrappers unwrapped for every tool;
  unquoted `argv=[...]` / `arguments={...}` attributes read; a nested tool tag in an mcp body reported; google / mcp
  calls over 24K characters cut as a generation loop; account answers without the account tool nudged once; to-do
  no-op loop closed.
- **Skills from commands** (`catalog.skill_source`): `npx skills add owner/repo`, owner/repo, a GitHub URL,
  `hf skills add [name]` (Hugging Face marketplace bucket), `gradio skills add [user/space]` (gradio's skill or one
  generated from a Space's API) open a picker (RepoSkillsModal) on the Skills page or in the MCP form instead of
  failing as an MCP server. `source:` frontmatter makes re-imports update; built-ins never overwritten; files next
  to a skill become fetch_url links; at most 60 at once (each costs ~40 prompt tokens). YAML block descriptions
  (`description: >-`) are parsed.
- **Hardware report -> Drive run (fixed for every model):** `google file=` really uploads a local file (multipart up
  to 5 MB, resumable 8 MB chunks above; plain Drive URL turned into the upload one; /files/<id> = PATCH; the size
  Drive reports is checked). `save=` is download-only and a JSON answer never overwrites a .pdf (the earlier run
  replaced a good PDF with 128 bytes of JSON). fetch_url save= refuses a web page under a .pdf / .zip / image name.
  Skill `tools:` lists no longer block the basic tools (run, list_dir, read/write/edit_file, system_info...).
  Parser: an unclosed opening tag ends at the first `<`, `<parameter name=…>` / `<parameter=…>` / `<path>` /
  `<arguments>` blocks become arguments (the step label leaked "…Raporu</h1>"). Appended markup: an orphan closing
  fragment at the seam is dropped and an open table / list is closed. make_doc without a path names the file from
  its title. use_skill takes the name from any argument. Live: NVIDIA Nemotron did it in 4 turns / 24 s, a valid
  3-page PDF uploaded with a matching size; evren:auto too (446 s, one provider stall recovered by continuing the
  saved part). pytest 291.
- **No more thrown-away answers on questions about past work:** "…test ettin?" / "çalıştırdın mı" / "did you run
  it" matched the run-request words, so a finished answer that reported earlier commands in code blocks was erased
  with "a command was written but not run". `checks.asks_for` ignores past-tense / perfect forms (also Turkish
  "test et-" tenses) in every answer-rewriting guard (printed code, command not run, change claims, missing
  deliverables, code not written); the "printed only" guard needs real code (a source block or a command line), not
  pasted output. pytest 294.
- **Final answers no longer stopped by a status poll:** the loop guard turns the 3rd identical result into a failure
  so the model changes course; a poll that exited 0 (`ruflo task status`, 6 times) then counted as "the last command
  failed", the finished answer was erased ("…model bitti diyordu; önce düzeltmesi isteniyor") and the debugger role
  started. Such results carry `repeat_ok`: still a loop note for the model, never an unresolved failure or a debug
  turn. An answer that itself says a step failed / did not finish (`admits_failure`) is kept by the unresolved,
  not-delivered (after one retry) and open-to-do (after one reminder) guards.
- **Commands that leave a background child return at once:** `ruflo daemon start` (a daemon holding the inherited
  pipes) waited the full 10 s after exit each time; the pipes are now read only while output still comes (1.2 s
  quiet). pytest 297.
- **Removing a tool is no longer a string of "errors":** `Remove-Item … -ErrorAction SilentlyContinue` / `2>$null`
  as the last statement exits 0 (PowerShell still set `$?` false); lookups that find nothing (`Get-Command x`,
  `where`, `npm ls -g x`, `pip show`, `Test-Path`, `grep` …) are a result, not a failure; another state-changing
  call between two polls resets the loop count; an app tool typed as a command (`run list_dir`) runs the tool. The
  error playbook covers paths with spaces split into two arguments and npm EUSAGE from `@latest`. Opening a file
  outside the work folder shows a toast instead of an uncaught 403 in the console.
- **From the 8300 history scan:** MCP arguments with raw line breaks / a sentence after the object (long Linear /
  Notion bodies) are parsed; `head` / `tail` work in PowerShell; browser js code with a top-level `return` or an
  IIFE runs. A vendor call wrapper split between two stream chunks (`</minimax:` + `tool_call>`, nemotron on NVIDIA)
  showed as a note: every short tag-shaped tail is now held until whole and `<x:tool_call>` wrappers are dropped.
  pytest 305.

## Project Status: v0.18.5
Huge files and what comes after them (2026-11-21), for every provider, not per model. Live: NVIDIA Nemotron 3 Ultra
wrote a 152,690-character game in one call (660 s, no break, one doctype), tested it in the browser, fixed its one bug
with edit_file. pytest 199.
- **Live disk write:** a streaming write_file is written into the real file every 2 s (whole lines); after a break
  the written part stays, the model continues from it (append) and a restart is never appended (starts_over /
  trim_overlap: one document, never two doctypes). Salvage undoes todo items ticked without work.
- **Request time limit:** some providers stop sending at ~300 s from the request start without closing the
  connection. Measured on NVIDIA Nemotron 3 Ultra with direct streams (no app logic): with max_tokens=32000 the data
  stopped at 302 s and 308 s (2/2); without it a plain stream ran past 360 s, one with native tools finished normally
  at 697 s, the app's own run streamed 660 s (0/3). The app sends max_tokens only to local models; the user's earlier
  cuts happened without it, so the limit is treated as a provider behaviour, not a model's: learned per provider
  (request_caps.json: one break at a round gateway limit, or two close breaks), the stream is cut 12 s after it (not
  90), files are then written in parts that fit it.
- **Native tool calls only where the provider streams their arguments** (otherwise silent "preparing" phases); text
  protocol elsewhere. Notes to the user follow the UI language (_ui).
- **Self-kill guard:** a model freed a port with `taskkill /f /im python.exe` and killed the app itself mid-task.
  Killing python / node / the app's interpreter by name (taskkill /im, Stop-Process -Name, pkill, killall, wmic,
  Get-Process | Stop-Process) or the app's own PID is refused in every mode; one PID or the stop tool stays possible.
- **Ports:** `python -m http.server 8080` (bare port) is now seen: our old server is replaced, a foreign one gets a
  free port (a second server had bound the same port on Windows and every request went to the broken old one).
- **Browser tools (full audit):**
  - clicks look first (elementFromPoint + getAnimations): a pulsing button is clicked at once, a covered one names
    the layer over it (`covered by <div#cover>`) - 0.2-0.3 s instead of 6 s per click;
  - hold (`hold=800`), drag (`drag="120,0"`, `to:x,y`, onto a ref, in small pointer moves) for click and batch
    (drag / swipe / longpress), key hold (`hold=1500`);
  - js runs several statements, returns `undefined` as such (was null), elements / NodeLists as HTML (were {}),
    Maps / Sets / functions / errors / cyclic objects readably;
  - uncaught errors carry their type and place (`ReferenceError: ... (at index.html:3106:21)`), also in the
    write-time JS check, browser_check and web_screenshot;
  - favicon / apple-touch-icon / source maps / .well-known are no page errors; a failed earlier navigation is not
    reported on the next page; console listing filters them too;
  - browser_batch accepts fences, raw newlines in js code and trailing commas, and says where the JSON broke;
  - numbers as models send them ("3s", "200px", "1.5s" = 1500 ms) never stop a step;
  - opacity-0 screens (a game HUD under its title) are not read as visible;
  - back / forward with no history keeps the page (went to about:blank);
  - ERR_EMPTY_RESPONSE / connection reset / certificate errors explained; scroll / screenshot by a stale ref found
    again; wait text matches the visible copy;
  - browser_check no longer fails on pages that never go network-idle and always closes its Chromium; the window
    closed by the user no longer leaks the Playwright driver; closed tabs free their logs; downloads never overwrite
    each other and failed ones are reported.
- **Todo:** a started server no longer ticks "test in the browser and fix the errors"; items that ask to fix / debug
  or check in the browser are closed only by the model.
- **Playbook:** `timeout /t` (no console) -> Start-Sleep; ERR_EMPTY_RESPONSE / connection closed -> an old broken
  server holds the port, use another one.
- Earlier fixes in this round: system_info clean_text import fallback, MCP _read_stderr crash, MCP search inputs
  touching the divider, /fs/exists instead of a 404 HEAD.

## Project Status: v0.18.4
MCP: backend catalog (mcp_catalog.py, 16 servers, auth "" / oauth / header), /api/mcp-catalog, /api/mcp-registry
(search_servers), /api/mcp/{sid}/call (user runs a tool), tool input_schema in status; Settings MCP catalog with
category + search, registry search, Try modal, Use in chat; composer # trigger (CatalogPicker "#", RichInput
#server/tool chips recognised by shape, paste chipify, mode "mcp" chip, paste of a mode instruction restores chips);
prompt_section(request) puts picked tools first and reports missing ones; orchestrator ensures the picked server.
Search cards (SearchCards.jsx: favicon via icons.duckduckgo.com, lazy) from web_search / research data.results;
stock_photo data.photos grid. SpeedMeter in the trace header (live "speed" event 1/s, avg timing.tps 2 decimals);
steps get t0 / ms, export shows ms + tps. Todo status aliases ("done" -> completed), ticking a missing list ends.
Openverse license_type / mature filter restored (was inside a comment).

## Project Status: v0.18.3
LaTeX in ThinkText (katex on math markers only) + composer MathPreview; tokens/s per turn (streaming gen counter,
usage output when sent) in timing.tps and live step data.tps; stall cut: text max(PROBE_CUT, 6 x tgap, <=150),
thinking max(min(60, PROBE_CUT), ...), re-probe before cutting when the alive answer is >15 s old; finished thinking
keeps 30K characters; uvicorn ws_ping_timeout 60 s. Measured browser load / stress (see README).

## Project Status: v0.18.2
Reasoning view, template designs, gallery (2026-11-21). Raw reasoning measured (deepseek / gpt-oss one block, Nemotron
lines + lists, qwen3.8 paragraphs): ThinkText.paragraphize splits plain blocks; HTML / Markdown / code rendered, no
other decoration. xlsx_design.py (dashboard, budget, pipeline, tracker + Gantt, calendar sheet, scorecard, inventory)
applied in docs_gen._xlsx; template_thumbs.py draws xlsx / pptx thumbnails per layout; doc_templates._sample_html per
document layout. Gallery: STRIP 8 + View all modal (IntersectionObserver, 12 per page), arrows disabled at the ends.
make_doc: refuses the built-in template's name as title; header= / footer= per document (doc_templates.with_lines);
official_letter keeps only sample_header / sample_footer for its thumbnail.

## Project Status: v0.18.1
Streams, templates as real designs, weak-model guards (2026-11-21). pytest 173, mock e2e passed; live: evren qwen3-vl /
auto / deepseek-v4.1-flash / qwen3.8-flash, NVIDIA Nemotron 3.5 Super, Gemini, Groq, Cloudflare.
- **Stall cuts (streaming.py, router._heartbeat):** measured EVREN sends file arguments in 5-12 s batches; the probe
  cut healthy streams at 4 x gap (48 s). Now: PROBE_CUT 90, cut = max(90, 8 x gap), never while SSE keep-alives
  arrive (heartbeat idle events carry `keepalive`), MIDCALL_STALL 150; a thought stopped mid-sentence (token pace
  `tgap`) is continued after max(45, 6 x tgap); phase `think_stalled`; "no data" / end of live reasoning only after
  max(15, 2 x gap) s.
- **Reasoning view (ThinkText.jsx, thinkfmt.thinkParts):** a light parser (line breaks, basic HTML -> Markdown,
  headings, bold/italic, lists, tables, quotes, links) + code in CodeBlock (Monaco); open fences stay plain text;
  thinking steps 10/s. Live box, note and saved "Thought" all use it.
- **Templates (doc_templates.py):** 35 built-ins, 8 layouts (report, letter, memo, academic, magazine, invoice,
  resume, minimal) with font_family, margins (@page + pdf), header / footer lines (`**bold**`), logo (data/
  doc_templates/assets), own CSS (clean_css). docs_gen.TEMPLATE_SPEC drives PDF (`layout_body`, footer template),
  DOCX (plain_cover, h2 / table styles, footer lines, logo), PPTX (look: dark / hero / split / minimal / corner /
  band) and XLSX (header look solid / dark / band / soft / lines). Gallery thumbnails = `_real_page` (the engine).
  doc_template: inspect (palette, fonts, `_page_facts` lines with zone / align / mm, `save_reference_images`: page
  PNG + logo crops without guide lines), create (layout, margins, header, footer, logo, css, font_family), preview
  (PNG). Template instruction = design only; make_doc refuses repeated filler and the sample outline as headings.
- **Broken PDF font maps (docread):** `broken_chars` (U+FFFD, private use, a lone other-script letter in words) +
  OCR of the page + `repair_glyphs` voting per code; language guessed from the text.
- **Weak models:** skill tool lists bring companions (SKILL_COMPANIONS; /docs gets doc_template); delivery / promise
  checks run in skill-limited tasks (`work_mode`); `_same_as_before` sends a word-for-word repeated answer back;
  `_list_cut` ends comma-list loops; `request_core` keeps app instructions out of auto to-dos; old tool outputs keep
  up to 16K characters on large windows.
- **UI:** sent / copied mode messages show chips (meta.chips, chipsFromText); file chips only for files that exist
  (HEAD); reload returns to the same chat and viewer (sessionStorage aiiq_tab); all viewers preloaded; model pickers
  open on the selected model; landscape PDFs, KPI fit, short tables kept whole.
- **Other:** system_info `now` (date, time, weekday, zone) and the time in the prompt; MiniMax / Moonshot / Z.ai /
  Requesty / Vercel / Poe / Baseten direct URLs (DIRECT_NOW migration).

## Project Status: v0.18.0
Document templates, mode chips, made-vs-found steps, readable errors (2026-11-20). pytest 158, e2e 54/54.
- **Document templates** (tools/doc_templates.py): 14 built-in (PDF / DOCX: design report, experiment analysis,
  investment memo, project proposal, meeting notes, résumé; XLSX: analytics dashboard, financial budget, operating
  calendar, project tracker; PPTX: business review, market trends, operating review, pitch deck) + the user's own in
  data/doc_templates. A template id is a make_doc theme (colours in docs_gen.THEMES, type / cover CSS in
  TEMPLATE_CSS) and an outline. make_doc `template=`, tool `doc_template` (list / create / delete; Template Creator).
  API: GET /api/doc-templates, GET /api/doc-templates/{id}/preview (real HTML thumbnail), DELETE.
- **Composer modes** (ComposerModes.jsx): the (+) entries (image, promo video, AI clip, image to video, web shot,
  Word / PDF / Excel / PowerPoint) are coloured chips; the instruction goes with the message. Document modes open the
  template gallery (iframe thumbnails, Create template = Template Creator chip + brief). Image to video opens a picker
  of the chat folder's pictures, attachments and uploads.
- **Step kinds**: generate_image = image_gen, generate_video / animate_image = video_gen, edit_video = video_edit,
  inspect_media = inspect, text_to_speech = speech, speech_to_text = transcribe (was "Photo searched" / "Visual
  test"); a finished reasoning step says "Thought".
- **Reasoning rendering**: single line breaks kept (hard breaks), <br> and escaped \n become breaks.
- **Errors**: `providers.message_of` reads every error shape (Gemini's JSON list, Python repr, Cloudflare errors,
  nested) - no JSON in the UI; services use it too. UI: a translated hint per cause (high demand, per-minute, daily
  quota, GPU quota, payment, missing / retired model, timeout, safety, auth); the raw text under "technical detail".
- **Model lists**: Gemini only by its chat naming (code-named gemini-4-hydrogen etc. hidden: minutes without an
  answer); `_chat_by_meta` uses the listings' own fields (Together type, Mistral capabilities.completion_chat, Groq
  active, kind); NOT_CHAT_EXTRA (davinci / babbage, moderation, sora, dall-e, tts, whisper, ...).
- **AI video fallback**: a paid service's model that is not found is replaced by its other models; Spaces that added
  a required argument (last_image) get it empty; clips are made one at a time (a lock: parallel calls raced for the
  free GPU quota).
- **Media in chat**: the cards use the full video player and the waveform audio player (inline: no autoplay,
  keys only when hovered); the viewers' chunks are preloaded (an update no longer reloads the page on open); the
  studio's render result kept restarting every few seconds (Date.now() in the src) - fixed.
- **Voice of a file**: after "use this voice" the tone panel opens (speed, pitch, emotion, studio) and writes again.
- **Delivery check**: lines that say a file was NOT made are not counted as claims.

## Project Status: v0.17.1
Fixes from real runs (2026-11-20). pytest 147, e2e 54/54.
- **Drafts per chat** (lib/drafts.js, Composer): text + attachments of each chat's composer kept in localStorage,
  restored when the chat opens again, after a reload or a power cut; images get their base64 back from
  GET /api/sessions/{sid}/upload/raw. A new chat created by its first upload keeps its draft.
- **Reasoning rendering** (lib/thinkfmt.js): unfenced HTML / code in reasoning becomes fenced blocks with a language,
  pipe tables get their |---| line; the live box and the saved "Thinking" step render Markdown (the step was a <pre>).
- **edit_video**: `narration` as an object / text / .mp3 becomes one voiceover (an object crashed with KeyError 0 =
  "Missing required argument: 0" and the voice was dropped); the result says "NO voice-over" when there is none.
  The run's KeyError message now says a value may have the wrong shape.
- **speech_to_text**: audio decoded with ffmpeg (faster-whisper's PyAV reader broke on PyAV 19: metadata_errors).
- **Delivery check**: claimed file names are matched without Turkish letters / case (`checks.real_path`,
  `fold_name`); the final answer gets the real path (`fix_claimed_names`) instead of a false "not created" note.
- **Voices**: preview buttons pause when pressed again; Chatterbox install progress follows the package and model
  folder sizes (it stood at 60 % during the 3 GB model download).

## Project Status: v0.17.0
Local studio voices and pro selects (2026-11-20). pytest 144; real tests: 4 Turkish Piper voices + Kokoro installed
and measured, every engine through the API (Piper 0.7 s, Kokoro 1.2 s, Edge 6.7 s per preview), a narrated video
with burned subtitles (-15.3 LUFS). Chatterbox (3 GB model) real test: Turkish 10 s of speech in 33-45 s on the CPU;
own-voice reference followed (output 97 Hz vs reference 103 Hz; the default voice is female). resemble-perth left
PerthImplicitWatermarker None on Windows ("'NoneType' object is not callable"): the worker falls back to a no-op one.
- **backend/app/voice/** (new): `catalog.py` (Piper index + extra Turkish voices fahrettin / fettah / 99eren99,
  Kokoro v1.0 int8, Chatterbox languages, install / remove with progress, gender from pitch: autocorrelation F0,
  < 160 Hz male; measured dfki 97, fahrettin 108, 99eren99 83 = male, fettah 182 = female), `engines.py` (Piper
  SynthesisConfig, Kokoro, Chatterbox through one long-lived worker in its OWN uv venv data/tts/chatterbox/venv
  because chatterbox-tts pins numpy<2 / torch 2.6 / transformers, Edge decoded through ffmpeg), `studio.py`
  (one ffmpeg pass: presets none/natural/podcast/broadcast/video/warm, pitch with tempo kept, room echo, loudnorm),
  `render.py` (sentence split, trimmed pauses, timings -> .srt, "Name: line" dialogs, fallback chain by language +
  gender + engine order; settings `voice`).
- **Wiring:** `tts.synthesize` (spoken replies / previews) and `speech.text_to_speech` go through render; tool
  text_to_speech gained pitch / emotion / pause / studio / speakers / srt; edit_video voice gets the "video" finish,
  `subtitles: true` burns the voice-over sentences in (`_burn_subs`, libass, .srt next to the video).
- **API:** GET /api/voices, POST /api/voices/install (background, progress), DELETE /api/voices/{id},
  POST /api/voices/preview (tone), POST /api/voices/reference (own voice, consent required); /api/tts/voices merged.
- **Installer:** step "voices" (backend/voice_setup.py: fettah + 99eren99 + Kokoro, PROGRESS lines);
  requirements: piper-tts, kokoro-onnx (Chatterbox is installed from Settings, never into .venv).
- **UI:** Settings > Voices tab (VoicesPane.jsx), new VoicePicker (filters, download, engine / quality badges,
  tone sliders), lib/voices.js; `Select` gained a phone bottom sheet, size="sm", dot / icon options; every native
  <select> replaced (media/video model, Video Studio, Logo maker, STT); global CSS for range / checkbox / radio /
  color / file inputs, 16 px fields on phones.

## Project Status: v0.16.1
Shared-settings sync and the Android toolchain in commands (2026-11-20). pytest 137.
- **Cloudflare sync (UI):** an Account ID typed in the image card re-reads the provider's models at once (the
  provider card kept an old "Account ID is not set" error); service badges reload when a key or switch changes
  anywhere; the image card's field shows the stored value after saving. New error code `missing_account` (TR/EN).
- **Android / Kotlin in commands:** `mobile.add_to_run_env` puts data/mobile's Gradle, adb, emulator, sdkmanager,
  Maestro and the JDK on every `run` command's PATH (after the user's own PATH; ANDROID_HOME/JAVA_HOME if unset);
  `system_info` lists the toolchain (`android_kotlin_toolchain`). A model had reported "no Gradle, no Kotlin".
- **PowerShell 5.1 noise:** `tidy_ps_errors` removes the error-record lines (At ...ps1, + CategoryInfo,
  NativeCommandError) that `2>&1` wraps around a program's stderr; `java -version` no longer looks like a failure.

## Project Status: v0.16.0
Media services, live model lists, connection check (2026-11-20). pytest 133, mock e2e 54/54; real tests with the
user's keys in an isolated temp folder (8 cloud providers, 6 Cloudflare image models, stock, a free Wan 2.2 clip).
- **Connection check (streaming.py `_liveness`, router.ping):** a cloud stream silent for 20 s gets a 1-token probe on
  a new connection: alive -> the stream is continued after 30 s (90 s for providers that send tool calls whole), slow ->
  wait, sick -> server error, down -> netwatch / unreachable. UI: `probe_*` texts in the preparing step.
- **Video services (animate.py, services.CATALOG kind video):** Veo (Gemini key), fal.ai, Replicate, Runway, then the
  free HF Spaces as switchable services, one at a time. `/api/video/test/{sid}` (free key check, `?real=true` makes a
  clip). (+) > Image to video. Settings > Web > AI video replaces the old engines card.
- **Media models (tools/mediamodels.py):** per service default + only-that-kind choices (Gemini / Cloudflare live);
  settings media.models / video.models; `/api/media/models/{kind}/{sid}`; Cloudflare FLUX.2 multipart; Imagen predict.
- **Shared keys:** a key typed in a media card turns on the provider and the reverse; one Cloudflare account id
  (`_sync_shared`, startup migration).
- **Model lists:** Gemini native listing (window, thinking, vision, tools); `NOT_CHAT` hides embeddings / speech /
  guards / image-only models everywhere (also OpenRouter output modalities, Cloudflare); `infer_caps` from names;
  retired models (`model_retired`) hidden and requests moved to the named successor (router.stream_chat); OpenRouter
  "reasoning is mandatory" retried with reasoning on; Gemini reasoning_effort incl. "none".
- **MCP:** presets one-click add with on/off and remove; own servers in a separate tab.
- **Installer:** console-safe glyphs, Android setup live progress (`Meter`, `PROGRESS` lines), ETA from real pace.

## Project Status: v0.15.1
Internet drops and the installer (2026-11-20).
- **Net watcher (`backend/app/netwatch.py`):** probes DNS + TCP (or the system proxy) every 10 s, every 3 s while
  offline; offline after two failed probes, online after one good one. Changes go to the UI (`system`/`net` event,
  also in `hello`): a "connection lost" notice that stays, then "back (down N s)".
- **Tasks:** a network error on a cloud model is checked with `check_now()`; when this computer is offline the task
  waits with no time limit (stoppable), uses no retries against the quota, does not switch models and gets no
  "write in parts" hint, then continues on the same model and conversation (`ai_note_back_online`). A stream that
  goes silent while the watcher says offline is cut after 6 s instead of hanging to the stall limit.
- **Tools:** web tools (search, fetch of non-local URLs, image/video generation, TTS...) wait for the connection
  instead of failing; the repeat guard does not refuse the same call after the drop (`tooling._run_tool`).
- **UI:** an "No internet — waiting" box with the time offline in the chat; TR/EN texts; guide section.
- **Installer:** checks the connection first (3 tries), passes the Windows proxy to pip/npm/playwright, continues
  offline with what is installed (`pip --no-index`) and names the missing package; the log has no blank lines.
- **Clean zip:** no `chat/`, `data/`, `workspace/`, cache or dot folders.
- Tests: `tests/test_netwatch.py`; e2e scenario `NETCUT` (simulated drop with `AIIQ_NET_SIM`).

## Project Status: v0.15.0
Round of 2026-11-20: every error in the step logs of long real runs (PHP shop, Kotlin calculator, Android SDK
update; `hatalar/`) traced to its root and fixed, plus the user's requests of the round. pytest 120, mock e2e 43/43.
- **Tag protocol:** a whole file sent as an attribute (`content="..."`, also `old=`/`new=`) is read to its real end
  (`stream_parser.big_attr_call`); before, every app.js write stopped at `cart: '<svg viewBox=` (the first quote).
  DeepSeek's `<｜DSML｜invoke>` calls are parsed; stray `</parameter>`, `</tool>`, DSML pieces never reach notes (held
  across chunks). `todo` takes trailing commas, single quotes, fenced JSON and plain lines (`loose_json`).
- **edit_file:** SEARCH/REPLACE markers must stand on their own line - JS `===` was taken for the divider and wrote
  `=======` into files. An edit or write that would leave markers is refused.
- **write_file:** empty new files, garbled paths (`b u i l d . g r a d l e`), app bookkeeping lines (`[To-do ...]`)
  are refused / removed; broken characters (U+FFFD) and temporary names are reported.
- **No forced 8K splitting:** the "~8,000 characters, this provider drops long calls" notes follow Settings > Agent >
  split writing (off = one call). The 75 s "sends tool calls only at the end" cut is gone (it threw the call away);
  EVREN is known to stream tool arguments.
- **Loops:** a repetition, word salad (`_salad_cut`) or 48K characters of reasoning without an action is cut and the
  turn redone from the sound part (carried reasoning, no-think, repeat penalty) instead of ending the answer.
- **Memory of the task:** files read and not changed since stay whole in the history (a quarter of the window,
  `_kept_reads`); the to-do list (`todo_board`) goes with every model handover, resume and open-items note; an item
  naming several files is ticked only when all are written; a server start ticks its item; a failed command that
  names `file:line` gets those lines from disk (`error_context`).
- **Steering:** messages sent while a task runs arrive together, fenced as the user's words, with the to-do list and
  a short rule (correction / new direction / question); the old carried plan is dropped.
- **Choice, not keywords:** skills are no longer loaded by trigger words; the model sees every skill and agent with
  its purpose and picks (team members can take an agent role). The read-only limit for "questions" is soft: the model
  lifts it with need_tools.
- **Android:** `mobile_env status` returns every path, the installed platforms / build-tools / images, verified
  version sets (compileSdk 36 = AGP 8.11.1 + Kotlin 2.1.21 + Gradle 8.13 + JDK 17/21) and rules; new actions `gradle`
  and `sdk`; Maestro runs in the working folder; an SDK / JDK already on the machine (Android Studio) is used and only
  updated.
- **Shell UTF-8:** PowerShell output, `Get-Content` and Java tools (Maestro) read and print UTF-8.
- **UI:** live reasoning in a fixed-height box that follows the end and closes when thinking ends; long user and
  steering messages fold (Show more / less) with Markdown and code; no Vite chunk warnings.
- **Install / run:** `installer.py` (called by install.bat): steps, progress bar, elapsed / remaining time, log,
  Turkish on a Turkish Windows else English, mobile setup that reuses what exists. `run.bat` / launcher: banner and a
  readable coloured log (polling hidden, `--verbose` shows all).
- **Code layout:** `orchestrator.py` 4,288 -> 1,988 lines (learning, runstate, guards, history, continuity,
  prompting, streaming, tooling); `registry.py` 2,924 -> 459 lines (shell_tools, file_tools, web_tools, media_tools,
  doc_tools, agent_tools). Every name is re-exported; TOOLS keeps its order.

## Project Status: v0.14.3
Continuity round, proven by a 4 h 16 min real run on `evren:qwen3.8-flash-next` (the BakkalX Expo + Express +
admin + iyzico/PayTR task: 301 model turns, 9/9 to-dos, API smoke test 24/24, `tsc --noEmit` 0 errors on both sides,
one dropped connection recovered in 1 s). pytest 102, mock e2e 43/43.
- **Reasoning survives a break:** `_carry_thinking` puts the reasoning of a turn that broke off (pause, timeout, drop,
  model switch) into the next request (`THINK_CARRY`, at most 14K characters, one message, before a continued answer)
  and that request goes without reasoning (`run.no_think`; EVREN: `chat_template_kwargs.enable_thinking=false`, measured
  0 reasoning tokens; `reasoning_effort` is ignored there). Before, every retry thought the whole task through again
  (18 minutes in "thinking" after a few drops). Timeouts / stalls retry the same model twice before a switch.
- **Streaming providers are not "silent writers":** probes showed EVREN streams native tool arguments chunk by chunk
  (2,289 chunks, longest gap 2.7 s). `router.mark_streams_tool_args` learns this per provider (data/streams_args.json);
  such a provider is never cut at 75 s as "sends tool calls only at the end", never switched to the text protocol, and
  wrongly learned entries in stream_tools.json are dropped. The "after thinking" wait text no longer says the provider
  sends at the end.
- **Instant deletes:** chats disappear at once (optimistic list, busy / done toasts); the server stops their tasks in
  parallel, stops their dev servers, deletes rows, publishes `session.deleted` and removes the folder in a worker thread
  (node_modules used to block the whole app). Deleting messages of a working chat stops the task instead of a 409.
  `db.add_message` writes nothing for a deleted chat.
- **No request flood:** `/api/models/health` is pushed by `_health_watch` over the WebSocket only on a change (the page
  asks at start, on focus at most every 30 s, and once a minute); the context panel refetches every 30 s during a task
  instead of every 4 s.
- **system_info part=software:** working folder and its dependency files, shells, CLI tools, app Python packages,
  global npm packages, MCP servers and tools, active search engines, usable stock / image services, GitHub find and
  download routes, skills, agents, commands, providers.
- **Steps as Markdown:** copy or download (.md) buttons on every task's step list (`stepsMarkdown`).
- **Fixes from the live run:** old file bodies in the history become one line (`_gone_body`) - the model copied the
  "first 300 characters + shortened note" shape into new files and four writes were refused; write_file append without
  path goes to the file being written; search_code takes a pattern sent in `regex=`; browser_wait (max 60 s) ends at
  once on a page that stays blank with errors; browser_navigate waits up to 20 s for a local SPA to render; console
  entries carry their URL and the failed requests; the HTML JS check skips server-only references under file://; the
  preparing step names the file (or says the name has not arrived yet).

## Project Status: v0.14.2
Code scan (ruff, pyflakes, ESLint on the front end, pytest 87, mock e2e 43/43) plus a big real-model test: an Expo +
TypeScript "market super app" built end to end on evren glm-5.3 (503 -> evren auto) and gemma-4-31b.
- **Finishing honestly:** `missing_deliverables` also checks source files the request names (`REQUESTED_SOURCE`,
  e.g. `data/mockProducts.ts`); `_on_disk` walks without node_modules / build folders. Correction notes say they come
  from the app and that the next answer must be the complete final answer (the report was replaced by "fixed it").
- **Syntax check on write:** `syntax.syntax_errors` (Python `compile`, other languages tree-sitter) after
  `write_file` / `edit_file` (`_syntax_note`); a broken file stays `unresolved` (`track_syntax`) until it parses.
- **Debug cap per problem:** `max_debug_attempts` restarts after a command that worked or fewer error lines
  (`ran_ok`, `last_err_count`); a converging tsc loop was cut at 5.
- **Shell argv:** `argv` plus `shell=powershell|bash|cmd` whose program is not on PATH (`Move-Item`, `mv`) runs in
  that shell (`_shell_join`) instead of "not installed".
- **Stall limit:** the adaptive 45 s limit of `_heartbeat` no longer applies right after reasoning (EVREN sends a
  tool call only when complete) and its message says when the limit came from the stream's pace.
- **No circuit breaker (user request):** a count of failures never closes the tools any more (`max_debug_attempts`
  is now the same-error threshold, default 3; `STUCK_STOP` removed, `fail_streak` warns every 4). The same error
  again makes the model research it and take an untried route; only identical repeated calls (`round_sigs`) stop.
- **Install anything:** `mobile.install_java` / `mobile_env action=java` (portable Temurin 17 from the Adoptium API
  into data/mobile/jdk, no MSI, no admin; `setup` calls it); `ERROR_PLAYBOOK` for MSI 1618 (portable / wait route).
- **Per-page check:** `BrowserAgent.news()` reports failed requests (4xx/5xx, failed loads) with console errors after
  every page action and asks to fix them first; `browser_check` lists network errors too.
- **Long tasks:** the progress summary lists every file written in the task (exists on disk; edit, never rewrite);
  work rules: plan a step's files and write them all in one reply, then check once.
- **Waiting:** prep phase `after_think` ("finished thinking, writing its answer") instead of "provider may be busy".
- **UI:** jump-to-latest button and video ping no longer drift sideways (keyframes stacked a second -50% on
  Tailwind 4's `translate`).
- **Real-browser final test:** `_verified` no longer counts a started server; only opening the page (browser tools,
  web_screenshot, mobile_env) does. Work rules / SYSTEM_CONTRACT / mobile skill: web and Expo web apps are opened with
  browser_navigate, every console / network error fixed. `PAGE_ERR` holds `HTTP 5xx`, `JS error`, 404 js/css, refused
  bundles and the page-check note. Failed requests are noted at the response event (`BrowserAgent.bad`); request
  log entries for 404 / 500 had no status before.
- **edit_file:** blocks that match are saved, failed ones are reported with the current file (whole when < 7K).
- **todo:** short updates `advance` / `done` / `start` / `add` (`todo_patch`); the per-result reminder no longer asks
  to resend the whole list (26 full-list rewrites in one Expo task).
- **Late round-6 fixes:** `todo_patch` reads numbers in any shape ("4,5,6", "4-8"); `_babble_cut` stops runs of tiny mixed-language lines ("BOOM.", "LFG.", "火.") with a repeat penalty next; edit_file takes any key spelling (`oldText`, `old_str`, nested `changes` / `replacements`); a missing file lists what its folder really has; local pages load with the browser cache off; the live slot shows the latest note only while nothing newer happened; round signatures skip bookkeeping calls (`BOOKKEEPING`) and only 6 identical rounds close the tools.
- **Chat media:** local-file links in answers (`[x](screenshots/a.png)`) open in the app (as plain links they navigated to the app's own page and the chat looked reloaded); answer images are capped at 460×256; task screenshots are a compact scroll row (phone shots in a phone frame, desktop shots in a browser frame). `wrong_language` also catches other Latin languages (a French answer in a Turkish chat); `ERROR_PLAYBOOK` for Windows long-path errors.
- **Promo video:** tanitim/video (TR/EN, 16:9 and 9:16), real panel scenes, Gemini narration, CC BY trailer music.
- **Misc:** `stop` on a process that already ended is not an error; the front end reloads once when a rebuilt
  bundle's hashed files are gone (`vite:preloadError`, 404 stylesheet).
- **Expo:** `ERROR_PLAYBOOK` for `create-expo-app --template typescript` (scaffolds the TypeScript package) and
  `@types/*` 404s; the `mobile-app-test` skill has a scaffold section (`blank-typescript` / `tabs`, `npx expo install`).
- **Other fixes:** fork copies a project-less chat's folder; `messages.jsonl` cleanup skips half-written lines;
  `process_manager` flushes `\r` progress bars over 64 KB and never waits forever on a killed process; `mobile.py`
  (AVD list without log lines, adb missing, timeouts kill); PROJECT_STATE / summary.md headings in English;
  launcher and e2e runner print UTF-8 on Windows consoles.

## Project Status: v0.14.1
- **Mobile testing:** `tools/mobile.py` (status / setup / start / adb / screenshot / Maestro; Android SDK, emulator, Pixel AVD in data/mobile; `java_home()` finds a JDK 17+ outside PATH), `mobile_env` tool (group `mobile`), `backend/mobile_setup.py` called by install.bat / install.sh on request (`AIIQ_MOBILE`), skill `mobile-app-test`.
- **AI video:** `generate_video` (first frame via `imagegen.generate`, then `animate.animate`), `/api/video/engines` (HF Space runtime stage), Settings `VideoEnginesCard`, (+) > Create > AI clip.
- **Tools:** `venv_pip` / `PIP_CALL` rewrite every pip call to the app Python (argv too); `_unquote_arg`; `INSTALL_HINT` for a program not on PATH; `fetch_url save=` + `_download`; `_github_repo` (4th file-by-file read -> ZIP); `cd` from the task folder; `_port_of` / `_port_busy` in `start`; `ERROR_PLAYBOOK` (+ gh auth, wrong flags); `placeholder_marks` in make_doc; `_provider_of` for stock photos.
- **Orchestrator:** `_auto_todo` only ticks the item in progress; todo merge never reopens finished items and keeps one in progress; title only while `title_auto == 1`; `_step` strips `ACTION_ECHO` lines (whole line); connection-lost retry after 1 s; skills auto-load by `triggers:` (docs, video-studio, localhost-project, mobile-app-test).
- **Front end:** `RangeField` ∞ / Off / Auto buttons; `Markdown` img resolver (chat folder); `stripActionEcho`; `RichInput` deferred execCommand; `DocPreview` slide layout (`tools/slides_view.py`: positioned text / pictures / tables / charts, placeholder defaults) and Excel grid (formula bar, merges, widths, fills); guide sections create / testing / settings-buttons.
- **Late fixes (live suite 9/9 on evren auto and gemma-4-31b):** `editing.parse_blocks` accepts block variants, JSON edit lists and unified diffs, `edit_file` takes old/new aliases or the whole new text; `stream_parser.attrs` reads single-quoted tag attributes; the `mcp` tool takes `arguments` as a JSON string plus top-level extras and names missing required ones; `PLACEHOLDER` no longer matches HTML tags; `meta.docs` lists documents made by scripts (preview cards); `_make_title` retries reasoning models with a bigger budget, then the side model; `request_steps` opens the to-do list from numbered requests; sourced-answer agents are told once to research.
- **Big-task fixes (15-20 min real runs on evren auto / gemma-4-31b / glm-5.3):**
  - Model switching and handover: mid-write stalls need `retries >= 2` before `_busy_alternative`; `_heartbeat(adaptive=True)` for cloud providers; quota / payment / plan_required switch without a pool; `HANDOVER` note at every switch point.
  - Loop and overwrite protection: `editing.collapse_repeats` at write / append / salvage plus `_file_loop_check` while streaming (ProviderError `looping`, `run.file_loops` -> `frequency_penalty`); a salvaged path's plain write appends; unread overwrites of files over 1,500 characters are backed up to `.session/backups`.
  - To-do list and testing: `todos_auto` + merge of the model's list; `plan_steps` from a written plan; a one-time to-do nudge at `tool_turns == 4`; `VERIFY_ASK` / `VERIFY_TOOLS` send untested run-and-test answers back once (`ai_note_not_verified`).
  - Tools: `read_file` returns whole lines up to `ctx.read_limit` (15% of the window, 12K-40K) with the next range, and same-range rereads are answered from `read_seen`; `SERVER_CMD` covers `npm run web/preview`, `expo start`, `flutter run`, `artisan serve`; the failed write step's detail is the tool output; `JAVA_HINT` and the `mobile-app-test` skill use the browser first and the package manager only.
  - Front end: `ProviderIssue` and `toolErrorLine` (`te_*`, incl. `te_binary`).
  - Browser: `BrowserAgent.target()` (stale ref -> role + name from `remember_refs`, label / placeholder / exact-text priority, first visible match, hidden reported at once), script click when covered, `dismiss_popups(cookie_only)` for local sites and after the model acted (`acted`), `_batch_step` / `BATCH_ALIASES`; `start` reads the script file of the chat's own server for its port; `stop` takes a port or the only server; repeated no-op `edit_file` fails.
  - `fail_streak` counts one per model turn (`turn_idx` / `fail_turn`); `_summarize_progress` caps the summary at a quarter of what it replaces; the image refusal in `verify.MAKERS` names `stock_photo` / `generate_image`; `CD_ONLY` stops at the line end; `FIELD_NEAR_JS` (a label without for= -> its field); `_target_keys` (element / target / locator).
  - `SCRIPT_ONLY` runs a lone script name with its interpreter; `read_file` describes SQLite files (tables, rows) and refuses other binaries; `Run.outcomes` turns the third identical result of the same call into a failure; `request_parts` opens the to-do list at tool round 3 when the model has none; select options matched by text/value, `browser_form` takes `{label: value}`.
  - `local_page_instead` (web_screenshot, browser_check, browser_navigate): a dead localhost port opens the page's HTML file; `_verified` / `TEST_CMD` (installs are not tests); `files_nudged` (code printed instead of written); `todo` asks for the user's language; `shell=php|python|node` with a file name runs the file.

  - Final round: `SYSTEM_CONTRACT` (prompts) in every work prompt; `PLAN_GATED` + `plan_refusals` (plan gate, request_parts fallback); `_photo_for` removed (image writes refused with the stock_photo call); `round_sigs` loop detector, `counted` (number-only loops), `MEDIA_CAP`, `tools_off`; `failure_signature`; `shrink_old_steps` (older tool traffic shortened, KEEP_RECENT=6); `ctx_peak` -> `context_stats._peak` (ContextPanel `ctx_peak`); `_anchor_images` in make_doc, file: URIs in `docs_gen._image_bytes`; interpreter flags (`shell=php -S ...`) run as `php -S ...`; `PYTHONUTF8` for child processes; `_wait_online`; `test_every_tool_runs_its_own_function`.
  - Then: `APP_MARKS` / `app_placeholder` refuse the app's shortening notes as file content; `page_state` / `PAGE_ERR` hold a task whose page shows an error; `<option>` clicks select in the parent select; confirm() accepted on local sites; `OLD_STEP_MARK` (it collided with `SHRUNK`).

## Project Status: v0.13.0
Media and tooling round, tested live with EVREN `auto` and GLM 5.3; 49 unit tests (`tests/test_checks.py`, `test_media_services.py`, `test_studio.py`, `test_tools.py`) + 43 end-to-end checks.
- **Services (`tools/services.py`):** `CATALOG` of keyed image (HF, Together, OpenAI, Gemini, Stability, Cloudflare) and stock (Pexels, Pixabay, Unsplash) services plus system ones (Pollinations, Openverse, Commons); `run()` tries usable ones in order, `QuotaError` blocks a service until its reset, the system service answers last; usage in `data/service_usage.json`; `/api/services`, `/api/media/test/{id}`, `/api/stock/test/{id}`.
- **Video engine (`tools/video_edit.py`):** timeline JSON (scenes, clips, music, voice, logo, effects, look, aspect), patch format (`scenes{"n":…}`, `clips{"n":…}`, `add_*`, `remove_*`), `numbered_view` (what models see: `#` + clip type), a guard that refuses text styles sent to a non-text clip, free styled text (`free_text`: x/y %, `size_pct`, color, box, outline, shadow, align, animation), `EFFECTS` + `effect_chain`, zoompan/xfade, loudnorm + sidechain ducking, filter graph via `-/filter_complex`; projects saved as `<name>.timeline.json`.
- **Studio API (`main.py`):** `/video/media`, `/video/project` GET/PUT, `/video/render`, `/video/live` (the project a model is changing; `/video/ai` until v1.7.7), `/video/voice`, `/api/video/music` (`tools/music.py`, 8 offline styles), `/api/music/library` (Openverse with retry/fallback queries), `/music/download` (+ CREDITS.txt), `/api/stt`, logo endpoints (`tools/logo.py` cut-out). `tools/animate.py`: image-to-video on HF ZeroGPU Spaces via `gradio_client`.
- **Front end:** `VideoStudio.jsx` (stage with draggable/resizable texts and layers, inspector, timeline, `focus()` = click anything to open its settings and jump to it, music library, voice-over, effects preview, live AI log; phone layout: fixed stage / toolbar / timeline + scrolling panel, `pointer:coarse` touch handles), `VoiceLibrary.jsx` (VoicePicker, TTS, STT dialogs), `LogoMaker.jsx`, colorful Create section in the (+) menu, `lib/errors.js` service-error translation; every backend `fail()` code has `err_<code>` in TR/EN.
- **MCP (`mcp_client.py`):** OAuth 2.1 (metadata discovery, DCR, PKCE, `/api/mcp/{id}/oauth`, callback), `split_command` (npx `-y`), `search_servers` (registry, npm, GitHub, official first) behind the `mcp_search` tool.
- **Skills:** `video-studio`, `localhost-project` (any stack on localhost: detect, install runtimes/packages/DB on Win/macOS/Linux, start, test, report). New optional `triggers:` regex in a skill's frontmatter (`catalog.matching_skills`): a matching request gets a "use_skill X first" line in the system prompt.
- **Loops and debugging (real EVREN run on a PHP project):** `checks.ERROR_PLAYBOOK` / `error_playbook()` (routes for common failures); the debug branch counts `same_rounds` and, instead of giving up on the second identical failure, lists the commands already tried and demands a different route (gives up after 3, or 6 with unlimited debugging); `Run.fail_streak` (`STUCK_WARN`=4 note, `STUCK_STOP`=10 tools paused, answer required); `Run.fs_epoch` refuses a repeated `list_dir` / `read_file` / `search_code` when nothing changed; read tools are never added to `run.blocked`. `fetch_url` `save=` + automatic download of archives/installers (`_download`, `DOWNLOAD_EXT`), `_github_repo` turns the 4th file-by-file read of a repository into the ZIP instruction, GitHub API 403/429 explained; `list_dir` paths from the working folder, `_did_you_mean` for missing paths. Skills auto-load by `triggers:` (without narrowing the tools), `ai_note_skill_auto`.
- **Tests:** `tests/conftest.py` points `AIIQ_DATA` at a temp folder before any test module loads and stops the run if the real `data/` would be used (an earlier ordering let a test clear a real key; it was restored). `run_e2e.py` keeps its temp folder with `AIIQ_E2E_KEEP=1`.

## Project Status: v0.12.0
Weak-model round: real tests on EVREN `auto` (cloud) and Ollama Qwen2.5-Coder 7B (local CPU); 43 end-to-end mock checks + 6 unit checks in the repo.
- **Honesty checks (`agents/checks.py`):**
  - `stream_parser.cli_calls`: tool calls written as command lines or function calls (`write_file path="a" content="..."`, `run(shell=..., command=...)`, in or out of a fence) become real calls (`ai_note_cli_calls`). Never in chat-only turns.
  - `missing_deliverables(request, answer, root, since)`: a requested PDF/DOCX/XLSX/PPTX (`DELIVERABLES`, `DELIVER_VERB`) with no such file written in the task, or an output file named in the answer (`CLAIMED_FILE`) that is not on disk -> the model is told twice (`deliver_retries`), then `ai_note_not_delivered_final` leads the answer (`flag_unresolved`).
  - `NOT_FOUND`: a failed command naming a file that no tool wrote -> "create it first with write_file" instead of the web-search hint.
  - `tool_hint(request)`: one line naming `system_info` / `make_doc` for the request (not stored). `TAG_PROTOCOL` shows a right and a wrong call.
- **Degenerate output:** `providers.stream_error` maps "token repeat limit" to `degenerate`; the task loop drops the visible text, retries once with `repeat_penalty=1.18, repeat_last_n=256, temperature=0.4` (passed to Ollama options), then raises `err_degenerate_detail`. A final reply that is one repeated character counts as empty.
- **New tool `system_info` (`tools/sysinfo.py`, group `system`):** CPU, GPU + VRAM, RAM modules, board, BIOS, disks, network, monitors, OS; Windows CIM via PowerShell JSON, Linux lscpu/lspci/lsblk/DMI, macOS system_profiler; serial numbers dropped.
- **Model record (`llm/modelstats.py`, `data/model_stats.json`):** tasks, ok, failed (incl. `fallback` steps = switched away), EMA first-token wait and turn time; `GET/DELETE /api/models/stats` (with `SPEED` read speed); Settings > Multi-model > Model performance; `router.pick` ranks by `rank_key` when `multi_model.prefer_fast` (default on).
- **Search:** `messages_fts` (FTS5, `unicode61 remove_diacritics 2`, triggers, one-time rebuild; LIKE fallback), `GET /api/search`, sidebar `ChatSearch` with highlighted snippets.
- **Light chat pages:** `_light_steps` cuts step details over 2000 chars in paged message responses (`lazy: {mid, i, chars}`); `GET /api/messages/{mid}/steps/{i}`; `ActivityTrace.Step` loads the full step on open. Attachments are read/copied in a thread (`_with_attachments`).
- **LM Studio memory relief:** `router.reload_local(model_id, num_ctx)` (REST unload + load, else `lms` CLI); used by the task's memory branch and by `memguard.watchdog(..., other_local)` at critical memory.
- **Refactor and tests:** `orchestrator.py` split into `prompts.py` (prompt texts) and `checks.py` (language, intents, checks); names re-exported. `tests/e2e/run_e2e.py` + `mock_llm.py` (isolated data dir, `AIIQ_TEST_PORT`), `tests/test_checks.py`.
- **Real results:** EVREN `auto`: chat, file write+run, edit, hardware PDF (`system_info` + `make_doc`, 22 s) all passed. Qwen2.5 7B: chat and the hardware PDF passed (≈7 min on the CPU); its file task first failed by running a script it never wrote (now answered by the `NOT_FOUND` hint). After Ollama was restarted it ran on the GPU (first token 2.8 s instead of 40 s) and produced only "@@@@"; the new `degenerate` handling stopped that in 14 s with a clear error instead of five retries and a stored garbage answer. The file task on a healthy Qwen run was not repeated.

## Project Status: v0.11.0
Full audit (backend and frontend, line by line); tested on a scripted model (27 checks) and on EVREN `auto`, EVREN `glm-5.3`, NVIDIA `nemotron-3-ultra-550b-a55b`.
- **Lean prompt:**
  - `WORK_RULES_LEAN`, `CAPABILITIES_LEAN`, `RULE_TOPICS_LEAN`, `BROWSER_GUIDE_LEAN`, `CHAT_NOTE`; `language_rule(code, lean)`; `hostinfo.prompt_section(short=)`; `tools_prompt(.., lean)` / `tool_schemas(.., lean)`.
  - `lean_for(model, info, mode)`: `agent.prompt_mode` (auto | lean | full); auto = local, window ≤ 32K, or `is_slow` (`data/model_speed.json`: ms to the first token per 1K prompt tokens, learned in `_stream_turn`).
  - Prompt order: static part first (rules, index, core tools); tools of opened groups, environment and state at the end. A lean prompt opens a group only for the request's own words; browser tools need `STRONG_BROWSER`.
  - Chat abilities memory: `.session/abilities.json` (`_abilities_load/_open/_save`): groups used in the last 6 tasks start open; "Already open in this chat" section.
  - Measured (tokens): greeting 1333 → 587; local file task 3361 → 1885; local big task 4825 → 2910; cloud native 4732 → 3129 and 9809 → 6133.
- **Continuity:**
  - `broke()`: at a transient error, a model switch or memory relief the written part of an answer is kept (`CONTINUE_TAG`) and continued; `need_record` adds `_ledger(run)` (`RECORD_TAG`: files written/read, commands, lookups, to-dos, carried calls) once.
  - `_for_model(messages, model, native)`: native tool calls as tags for a text-protocol model; `thinking_blocks` / `extra` only for the model that wrote them (`by`).
  - `_history`: `DIGEST_TAG` digest of messages older than the window; `_overflow` + `compress(keep_recent=window)` fold them into the summary. A failed start compression no longer ends the task.
  - Teams: `_team_board` in the checkpoint, `ctx.team_prior`; `run_team` skips finished parts; `_member` keeps a `log` across model switches.
  - New guard: a file change was asked and no file changed (`FILE_EDIT_ASK`, `ai_note_no_edit`).
- **Memory guard (`llm/memguard.py`):**
  - `reserve(total)`, `limits(total)`, `vram_limits(total)`: scaled to the machine. `vram()`: nvidia-smi, Windows registry + PDH counter (any GPU, any language), Linux sysfs.
  - `watchdog(state, busy, notify, relief)`: app caches (`release_app_memory`) → unused models → smaller window (`shrink`, floor 8K; `_CAPS`) → unload only with `local_guard.emergency_unload`.
  - A running task sees `pressure(model)` in `_stream_turn` (ProviderError `memory`), salvages, shrinks and continues. `steady()` keeps num_ctx stable between requests.
  - `router.stream_chat` gives every local request the same `num_ctx`; local turns get `max_tokens` = room left; Ollama `done_reason: length` → `truncated`.
- **Events:** `EventBus` never raises on a full queue (backlog dropped + `gap`), `boot` id, `last_seq`. `/ws/events`: `hello` (reset), `snapshot` per run (with pending approvals), `process` replay, 15 s pings, `_coalesce`. Client: `socket.js` watchdog, `store.resync`, `boot`.
- **Races:** finalization of `execute` wrapped (`run.finishing`, RUNS always popped); `cancel_run` idempotent; `cancel_session` waits; `orchestrator.shutdown`; `ProcessManager.stop` timeout.
- **Other:** message index (`idx_messages_session`), `db.checkpoint`, settings file cache (`config._read`), `changes` text cache limits, `_Slots.limit` live, `_busy_alternative` respects `cloud_fallback`, `list_all_models` tolerant, `_make_title` call fixed.

## Project Status: v0.10.7
- **Bulk delete:**
  - `POST /api/sessions/delete` reuses the `delete_session` logic for each chat.
  - `POST /api/sessions/{sid}/messages/delete` ({ids} or {all}) clears the messages.jsonl lines, the summary (when summary_upto covers them) and run_state/partial; when the chat is emptied, its `.session` folder.
  - store: `chatSel`/`msgSel`, `toggleSel`, `deleteChats`, `deleteMessages`, `startSelect`, `syncIds` (live id → stored id).
  - A replayed "done" event is not added when the same stored answer is among the last 3 messages.
  - UI: Sidebar "Select", ChatView `Selectable` / `SelectBar`.
- **Abilities:**
  - `CAP_HEAD`; a "What you can do" section, the skills and an `# Agents` list in tool-less turns (and agents in task prompts).
  - intents.json `media` and `design` (14 languages); GROUP_WORDS and RULE_TOPICS extended.
- **Writing:**
  - The `write_file` description no longer asks for splitting; `agent.split_write_chars` (0 = off) adds a split rule to the end of the prompt.
  - An output-limit cut continues with `_salvage` and append; the cut call's partial arguments are kept.
- **Fixes:** `NO_CONF` stable selector (React #185); a `media` settings section; no repeats in the preparing label.

## Project Status: v0.10.6
- **Design:** `RULE_TOPICS["design"]` (a build verb plus a page word) and the `design` tool group (`stock_photo`, `web_screenshot`); `skills/web-design.md`; the `design` group in CAPABILITIES and need_tools.
- **stock_photo:** `tools/stock.py`: Openverse (commercial/modification licenses), then Wikimedia Commons. Pillow re-encodes to a 1600 px JPEG in `images/`; returns author, license and source.
- **Page testing:** `shot.capture` collects pageerror, console errors, requestfailed, HTTP ≥400 and broken `<img>` (naturalWidth 0); `web_screenshot` adds a "Problems found" list.
- **Context:** Ollama usage carries `partial: True` (the cached prefix is not counted); its ratio only grows, and a lower count is a cache hit. `Run.anchor` (model, estimate, real) drives `real_of(est)`; limits use the effective ratio (eff). Reasoning is left out of the live meter and the output count. If a local request still does not fit after trims and summaries: `_grow_local_window(need=...)` with `ai_note_ctx_grown_conv`.
- **Live answer:** `closeMarkdown` (open fence, `**`, `*`, `` ` ``, `~~`, half link); `LiveNote thought` (Brain icon, `.note-thought` two lines); `lastSentence` strips wrappers.
- **RAM guard:** `llm/memguard.py`:
  - `kv_per_token` (GGUF model_info) and `safe_window` = (psutil free RAM + loaded models − 3 GB reserve − weights) / (KV × parallel × KV type).
  - `router.context_info` caps the local max/current and returns `ram`.
  - `execute` raises `no_memory` when the weights do not fit, and adds a note when parallel > 1.
  - `watchdog` (`_ram_guard` in the main lifespan) unloads idle Ollama models below 8% free RAM and the running one below 4%, publishing `model/memory`.
  - `OLLAMA_NUM_PARALLEL` defaults to 1; the UI confirms and warns (TR/EN).
- **Faster stock photos:**
  - `stock.find` searches comma-separated subjects in parallel (`_find_one`).
  - `_english` translates the query; `_score` ranks by title and tags; `_simpler` tries shorter fallback queries.
  - A 30 s `wait_for` limit per subject.
  - `data/stock_cache` (`_from_cache` / `_to_cache`).
- **Loop guard:** `_loop_cut`: when the same sentence appears 4 or more times in the last 4000 characters, the stream is cut with `break` and closed with `stream.aclose()`; an `ai_note_loop` note is added.
- **Leaks:** the web_screenshot label shows the file name instead of a file:// path; shot reports `missing file: <relative>`.
- **Changes card:** `lib/changes.js` (`opsByFile`, `fileCounts`, `liveFiles`); write_file now carries diff, added and removed; ChangesCard reviews in place (no modal: accordions, groups, search, total/by-operation); LiveChanges reuses the card with `live`; new `photo` step kind; `MIDCALL_STALL=120` (salvage and continue when a stream stalls mid-file); `_run_jobs` makes a look at a just-written file wait for the write.
- **Vision:** `describe_for` also works when the vision model is the chat model.
- **Media:**
  - `tools/media_inspect.py` and the `inspect_media` tool.
    - Image: EXIF, palette, brightness, Laplacian sharpness, Haar faces, `docread.ocr_images`.
    - Video: ffprobe, scene key frames, `_sheet`, frame OCR, `describe_for("")`, whisper.
  - Attached images get a local inspection when there is no vision model.
  - `tools/speech.py`: `speech_to_text` (faster-whisper, .srt/.txt) and `text_to_speech` (edge-tts, chunked mp3).
  - New `media` group; RULE_TOPICS media extended.
- **Local lean mode:**
  - `router.native_tools` is False for local models (profile "native" turns it on).
  - `LOCAL_DEFAULT_CTX` is 16K.
  - `_budget` is at most 65% for local models.
  - `LOCAL_HISTORY=12`.
  - On overflow, `_summarize_progress` runs before the window grows.
- **Circuit breaker:**
  - `BUSY_CODES` and `_busy_alternative` (order: fallback_model → pool → `<provider>:auto`, never a local model).
  - The switch happens on the second busy answer or when `run.stalls >= 2`; the first retry waits 5 s.
  - The task start checks `usage_cooldown`; the busy cooldown is 90 s.
  - `MIDCALL_STALL=75`.
- **Voice studio and media cards:**
  - `/api/sessions/{sid}/tts-file` regenerates the file and updates `tts.voice` in the message meta.
  - `OutputGallery`: `MediaCard` (audio/video player) and `VoicePicker` (live previews via `/api/tts`).
  - `workspace.OUTPUT_EXTS` includes audio and video extensions.
- **Transcript:** `speech.table` (Time | Text); `media_inspect` shares the same whisper model.
- **Vision:** small local Ollama vision models that fit in RAM are the last candidate; colour names; OpenCV `<5`.
- **RAM guard 2:**
  - `memguard.commit_free` (GetPerformanceInfo) and `free_memory`; the guard runs every 2 s with 12%/6% thresholds and releases whisper.
  - `threads()` = physical cores − 1, sent to Ollama as `num_thread`.
  - `KEEP_ALIVE` is 10 minutes.
- **Streaming performance:**
  - The reasoning step is sent at most 4 times a second (`think_at`).
  - `StreamSplitter` resumes the search for the closing tag with `_scan`.
  - `PREP_NAME` is searched in the first 600 characters only.
- **One call and stalls:**
  - The salvage note asks for the rest in one call; the `write_file` description sets the split limit at 40K; SPLIT_HINT allows at most two parts (25K).
  - `stalled` code: a model using native tools switches to the text protocol (`silent_writer`); `run.stalls` is counted.
  - Labels: `step_retry_stalled` / `cd_stalled`.
  - Append and salvage steps carry added/diff.
  - `stock._photo_name`: the first photo has no suffix.
  - shot suggests the closest match for a missing file (difflib).
- **Diff view:** `OpDiff`; with several operations the default view is "ops"; "Open in code editor" calls `openFile(path, true)`; VoicePicker uses the current voice.
- **Image generation and abilities:**
  - `generate_image` (Pollinations FLUX) is in the media and design groups; `tools/imagegen.py`: logo-free with a token, `save` writes the picture; test endpoint `/api/media/test`.
  - The media words were widened, and a media request is no longer treated as a read-only knowledge question.
  - `_run_tool` runs a tool of a closed group by opening the group (unless `run.restricted`).
  - Attachments are copied to `attachments/`.
  - `lastSentence` shows about 160 characters plus the sentence being written; the reasoning line has at most 3 lines.
  - The permission button is icon-only below `md`.
- **Atomic writes:** `config.atomic_write` (settings/secrets). VERSION had turned into NUL bytes in a blue screen; fixed.
- **Scan:** pyflakes clean (dead `target` and a needless `global` removed); vite build passes.

## Project Status: v0.10.5
- **Real token data:** `usage` (Ollama prompt_eval_count, OpenAI include_usage, Anthropic input_tokens, Gemini usageMetadata). The per-model ratio is written to `data/ctx_ratio.json` by `_learn_ratio`. Trim/summary limits are converted to real tokens with it. Start-of-task compression uses `LAST_REAL` (the chat's last real prompt size).
- **Overflow:** "exceeds the available context size" was added to the provider BODY_PATTERNS. NATIVE_REJECT switches to the text protocol only on tool-related 400s. OVERFLOW_SIZES reads the real size. `_grow_local_window` raises the window to at least 16K and updates the UI through a model event.
- **Vision model:** `visual.describe_for` (web_screenshot / browser_screenshot description for models that cannot see). `router.supports_images` checks the profile first, then the API cache, then the name.
- **Settings audit:** Ollama `streaming`, Anthropic/Gemini "always streamed", compression threshold 40-95%, cloud_fallback description.

- **Speed and layered prompt:**
  - SYSTEM_CORE (identity + behaviour) and CAPABILITIES (capability map) are the static part.
  - RULE_TOPICS (install, media, markdown) are chosen once per task with `rule_topics`; SCREENSHOT_RULE is added separately.
  - ENV_SECTION + hostinfo moved to the end of the prompt. Skills are listed by name and title.
  - The URL and "take a screenshot" triggers were removed from BROWSER_WORDS.
  - Measured: 9.1K → 4.5K tokens; local task 433 → 180 s.
- **Stalls:** `_heartbeat` does not reset the silence clock on keep-alive pings (the 6-minute evren stall is fixed).
- **Vision:** `visual.describe_for` orders candidates by measured speed and tries them in turn with adaptive time limits; one request at a time (no racing requests); speeds are kept in vision_speed.json, VISION_NAMES come first, and a 180-word description takes 3.5-4 s.
- **Coordination:** `whole_calls` (a big call that arrives in one piece at the end → text protocol for good), `_call_open` (a completed call does not switch the guard off), batching rule + todo together with the first actions, `lane="side"` + `_MAIN_ACTIVE` (side jobs never overlap a task request).
- **Side jobs:** `router.side_model`; on a local model the title goes to a cloud model or no model is called. `browser_screenshot` errors on about:blank.

## Project Status: v0.10.4
- **Settings:**
  - Capability icons in every model selector.
  - A capability card for the fallback and profile models.
  - Every numeric field is a slider plus a number box (RangeField, log scale, reset to automatic).
- **Sync:**
  - /api/models/health runs every 5 s and pauses in hidden tabs.
  - Local servers that start or stop update the model list and error state.
  - A changed settings file is re-read.
  - A successful Test clears the model cache.
- **Local runtime** (llm/local_runtime.py):
  - Ollama environment variables are stored per OS:
    - Windows: HKCU\Environment plus WM_SETTINGCHANGE.
    - macOS: launchctl.
    - Linux: data/ollama_env.json.
  - Ollama can be restarted from the card.
  - LM Studio load options go through REST /api/v1/models/load, or `lms --gpu/--ttl`.
- **MCP:**
  - The mcp_add tool, in the mcp_setup group.
  - A fix for Windows .cmd paths that contain spaces.
  - End-to-end tests with npm, GitHub and PyPI servers.
- **Toolchain:**
  - toolchain.py:
    - static-ffmpeg fallback
    - composer.phar with a SHA-256 check
    - php.ini/PHPRC
    - data/bin and NODE_PATH
  - Installers: install.bat uses winget; install.sh uses brew/apt/dnf/pacman.
- **Skills:** site-test, remote-server, social-media, ads-manager, graphics, mcp-servers, packages, code-review.
- **Next:** timeline video editor, image generation, stock services, optional Docker (WSL2) sandbox.

## Architecture and Folder Layout
- `/backend`: FastAPI, Process Manager, LLM Router, Agents.
- `/frontend`: React, Vite, Monaco, i18n.
- `/agents`: Planner, Coder, Debugger, Tester.
- `/skills`: Markdown skill definitions.
- `/languages`: tr.json, en.json.
- `/chat/<chat id>/`: the working folder of every chat without a project. It holds files, downloads, and the documents made under docs/.
- `/chat/<chat id>/.session/`: the hidden session record. It holds session.json, messages.jsonl, summary.md, PROJECT_STATE.md, uploads/ and scripts/.
- `/chat/projects/`: projects created without choosing a folder.
- `workspace/` was removed in v0.10.3; its contents move automatically on the first start.
- `/tanitim`: GitHub README TR/EN, screenshots, banner, R10 BBCode and HTML promo.

## Completed Features (Done)
- [x] install.bat / run.bat / requirements.txt
- [x] Python 3.12 & Node 26 compatibility
- [x] LLM Router (Ollama, LM Studio, OpenAI, Anthropic, Evren API)
- [x] Background Process Manager (asyncio, WebSocket log stream)
- [x] Monaco Editor integration
- [x] i18n (tr/en) and automatic translation

## In Progress / Planned (TODO)
- [x] Multi-agent swarm architecture (agents chat with each other)
- [x] Self-debugging loop (catch the traceback and fix it automatically)
- [x] Visual feedback (Playwright + Base64 vision model)
- [x] Git automation and time machine (smart rollback)
- [x] Office document generation (PDF, Word, Excel, PPT)
- [x] v0.6:
  - uninterrupted orchestration
  - live to-do list
  - automatic skill detection
  - document preview
  - drawing pad

### Roadmap (revised, by priority)
- [x] Partial file edit tool (`edit_file`), in-project code search (`search_code`), `read_file` line ranges
- [x] Image viewer, in-app browser, retry on transient provider errors, stable system prompt (cache)
- [x] Symbol map (regex: functions/classes/methods, `symbols` tool, code map in project chats)
- [x] Multi-model:
  - automatic switch when a quota is full
  - 5-hour/weekly quota tracking
  - a model per agent and `ask_model`
  - local models never join the pool
- [x] Tree-sitter syntax trees: exact definitions, `impact` analysis (grammars download on first use; regex otherwise)
- [x] MCP client: stdio + Streamable HTTP, Settings > MCP, `mcp` tool, tokens in secrets.json
- [x] Project memory: AIIQ.md rules per project, global rules, `remember` tool
- [x] Guide/Settings/About pages enlarged for wide screens
- [x] Diff view before approval: the approval card shows the diff for a new file, edit, overwrite or delete
- [x] Model profiles, set per model in Settings > Models: thinking, vision input, streaming, tool-call format, temperature, max output
- [x] v0.10.0: document engine rewritten:
  - docs_gen.py turns Markdown/HTML into one shared HTML.
  - Chromium + KaTeX make the PDF and HTML.
  - python-docx; python-pptx with two columns; openpyxl.
  - ReportLab + DejaVu as the fallback.
  - make_doc gained source=, theme= and landscape=.
- [x] v0.10.0: Settings > Security:
  - stream_timeout, first_token_timeout, local_stream_timeout, provider_retries
  - parallel work
  - unlimited steps and debugging
- [x] v0.10.0: interrupted tasks:
  - a run_state.json checkpoint
  - recovery of interrupted tasks at startup, with resume_note
  - a second task in the same chat is blocked (409)
- [x] v0.10.0: stream reliability:
  - agents/intents.json (14+ languages)
  - SSE keep-alive and mid-stream error classification
  - detection of cut-off tool calls
  - write_file append and a rewrite guard
  - leak patterns
- [x] v0.10.0: providers:
  - provider rpm rate limit (NVIDIA 40)
  - account balance (OpenRouter/DeepSeek/EVREN)
  - a real "Try now" button
  - Nemotron 3 1M context
  - fixed late binding of map/search API keys
- [x] v0.10.1: answer guards:
  - promise/announcement guard (is_promise)
  - an "image asked but missing from the document" guard
  - image verification
  - figure evidence check (ctx.evidence)
  - XML-namespaced reading
  - document sources in .doc-sources/
- [x] v0.10.1: documents and the live view:
  - HTML components (kpis, bars, callout, badge, cols) with visuals for DOCX/PPTX
  - steering while running (run.steer)
  - tool results kept on resume (results)
  - model-made titles (title_auto)
  - live timer and preparation phase
- [x] v0.10.1: teams:
  - pool selection (provider TPM, spread across providers, per-stage reservation)
  - tag-protocol team members
  - instant model switch on rate limit
  - shared tasks closed when done
- [x] v0.10.2: partial file recovery after a dropped connection (_salvage, partial_call.json, save_partial)
- [x] v0.10.2: a silent provider switches to the text protocol
- [x] v0.10.2: read_file re-read cache and base64 trimming
- [x] v0.10.2: make_doc advances the todo; parallel writes to different files
- [x] v0.10.2: documents and output:
  - HTML utf-8 meta and preview charset
  - JS error check (js_check)
  - no wildcard path chips
  - DOCX cover, headings and page x/y
  - PPTX section band
- [x] v0.10.2: VERSION + set_version.py
- [x] v0.10.2: vision-model descriptions, language sync, fallback-model scope, step window (60)
- [x] v0.10.2 live test: web_screenshot PDF as A4 pages
- [x] v0.10.2 live test: looks_python (Python code without a shell)
- [x] v0.10.2 live test: completing a todo item closes the earlier open one
- [x] v0.10.3: code and output guards:
  - fenced_commands: run the command written in a code block
  - a code_nudges limit
  - tools/verify.py: no text written into a binary format, and command output is checked
  - unresolved: a failed step is never counted as done
  - ffmpeg -y
- [x] v0.10.3: in full access, delete files and run risky commands without approval
- [x] v0.10.3: VideoPlayer.jsx
- [x] v0.10.3: _own_site: in full access, passwords and buttons without approval on the site named in the request (cards excluded)
- [x] v0.10.3: CAPTCHA handoff in a visible window, continuing automatically once solved (CAPTCHA_STATE_JS); file:// %20 fix
- [x] v0.10.3: pop-ups:
  - DISMISS_JS + AGENT.dismiss_popups close modals and cookie bars on every site
  - cookies are always rejected
  - password and card windows are left alone
  - the browser.dismiss_popups setting
- [x] v0.10.3: workspace/ removed:
  - chats move to chat/<id>/ (+ .session/); projects go to chat/projects/
  - workspace.migrate_layout moves old files on first start and updates project paths in the DB
  - empty state for Files in a new chat
- [x] v0.10.3: kept_answers: an answer is kept when a steering message arrives
- [x] v0.10.3: a message sent as the task ends becomes an automatic follow-up task (skip_user_msg/steer_parts)
- [x] v0.10.3: silent providers: SILENT_TOOL_LIMIT=75, persisted in stream_tools.json
- [x] v0.10.3: the race on the store's started time is fixed
- [x] v0.10.3: SteerMessage and steer-step design
- [x] v0.10.3: hostinfo.os_line plus an environment/capability summary
- [x] v0.10.3: router._Slots: a concurrency queue per cloud provider, serial for 5 min after busy/429
- [x] v0.10.3: providers_default concurrency/free_rpm defaults:
  - Ollama Cloud 1
  - DeepSeek 8
  - Mistral rpm 60, concurrency 2
  - SambaNova rpm 20
  - OpenRouter free_rpm 20
  - HF 2, Cerebras 2, evren 3
- [x] v0.10.3: Parallel requests field on the provider card
- [x] v0.10.4: capability icons in model selectors, RangeField sliders, live sync via /api/models/health
- [x] v0.10.4: Ollama/LM Studio runtime settings
- [x] v0.10.4: mcp_add plus the Windows npx fix
- [x] v0.10.4: toolchain (static-ffmpeg, composer, php.ini), tool setup in install.bat/install.sh, 8 new skills
- [x] v0.10.5: context from real usage data (saved ratios, LAST_REAL), Ollama overflow detection + window growth, vision model on screenshots, settings audit
- [ ] Optional Docker (WSL2) sandbox
- [ ] Full timeline video editor (ffmpeg, faster-whisper subtitles)
- [ ] Strong image generation (Pollinations + keyed services, format/size detection)
- [ ] Stock image/video services (free + paid, approval for paid)
- [x] Parallel agent teams (`team` tool, cloud pool) and a live task board
- [x] Spoken replies (browser speech synthesis, auto-read) and voice command mode (send/stop/approve/reject)
- [x] Messaging between team members and a shared task list (team_message / team_tasks)
- [x] Anthropic: extended thinking with tools (signed thinking blocks are kept)
- [x] Active language everywhere: thinking, notes, plans and team reports; app texts from `ai_*` keys in languages/*.json
- [x] Effort setting: real levels from the API data, otherwise by instruction
- [x] Narrow-screen layout (container queries, sidebar as an overlay under 1024 px)
- [x] v0.8: web page screenshot tool (`web_screenshot`): a thumbnail and viewer in the chat; models without vision get the page text
- [x] v0.8: chat-wide file/folder drop zone; draw/text editor on attached images (original resolution)
- [x] v0.8: natural edge-tts voices (female/male, chosen per language); emoji/symbols are not read; browser voice as fallback
- [x] v0.8: 13 professional skills/agents, a token-saving tool set via `tools:`, `save_catalog` (skill/agent maker)
- [x] v0.8: jump-to-latest button, 360 px message box layout, automatic layout check (zero findings)
- [x] v0.8: only Ollama on by default; a provider turns on when its key is saved; runs on any port (origin check)
- [x] v0.8.1: real token counting (built-in tokenizer, tool definitions included), live context counter, compression that keeps the steps done
- [x] v0.8.1: PowerShell 5.1 compatibility (&&/||, rm -rf, del, persistent cd, real exit code)
- [x] v0.8.1: note view, merged team calls, loop lock
- [x] v0.9.0: chat replies go straight to the chat (reply_mode); identity questions count as chat
- [x] v0.9.0: weak-model calls that use the tool name as a tag (`<research .../>`, `<run>..</run>`) work
- [x] v0.9.0: image editor pans with hand/space/middle button and zooms at the cursor
- [x] v0.8.1: provider errors:
  - Retry-After
  - context overflow recovery
  - cutting stuck cloud requests
  - an answer-without-reading lock
- [x] v0.8.1: NVIDIA NIM and Cloudflare Workers AI providers (error codes mapped)
- [x] v0.8.5: leak-free streaming:
  - thinking, reasoning, a lone `</think>`, harmony
  - GLM and harmony tool calls
  - calls written inside thinking
  - retry on an empty answer
- [x] v0.8.5: key masking in tool output and secrets.json protection
- [x] v0.8.5: a working folder per chat; readable step details (no raw JSON)
- [x] v0.8.5: per-category context with the tokenizer
- [x] v0.8.5: context counter fixes:
  - cached prompt and Cloudflare chunk usage
  - ring/card sync (live value + running model)
  - double scaling and the counter after compression
- [x] v0.8.5: incremental live counting, team member context/tokens, Gemini thought signature
- [x] v0.8.5: hallucination-free compression that keeps the action log and matches the language
- [x] v0.8.5: model info cache (background refresh); folder and prompt work on a worker thread
- [x] v0.8.5: research:
  - more site variety
  - short-page filtering and a time limit
  - no needless browser rendering
  - archive error fix
- [x] v0.8.6: dynamic tool groups + need_tools; short tool definitions in small windows; rule sections per tool
- [x] v0.8.6: compression loop fix (fixed share for the static part, hysteresis, a step only on real gain)
- [x] v0.8.6: Ollama "No user query found" treated as context overflow
- [x] v0.8.6: background browser:
  - new headless mode with a full profile (UA, language, screen)
  - crash recovery, blocked after two crashes
  - the visible window closes at task end
- [x] v0.8.6: "Fast reader" option; Saved sessions card redesigned
- [x] v0.8.7: errors and limits:
  - wait/rate-limit errors appear in the chat at once (countdown)
  - fitting under the TPM 413 limit
  - an agent-call delivery note
- [x] v0.8.7: multiple agents (@a @b), YAML tools list
- [x] v0.8.7: installs and commands:
  - current PATH
  - real winget/download rules
  - web search after an error
  - Start-Process URL note
  - shell=python command-line fix
- [x] v0.8.7: live note/thinking view, command details, md opens in Monaco, provider-prefixed model picker
- [x] v0.8.8: the live task in one fixed area (no flicker or leak display); the action-log echo hidden
- [x] v0.8.8: when "run" is asked and only code is printed, it is really run; to-dos complete at task end
- [x] v0.8.9: agent servers:
  - a stop rule and a start reminder
  - timed automatic shutdown after the task (setting, countdown, paused on a new task)
  - a server started with run moves to the background
  - a stopped task's command is closed
  - orphaned processes are cleaned up at startup

## Key Decisions and Notes
- **Security:** PowerShell commands go through a smart safety filter, even in "Full access" mode.
- **VRAM management:** while 30B/35B models load, background jobs such as FFmpeg are paused, or the model unload mechanism steps in.
- **Anti-bot:** bot protections are never bypassed; a blocked site is reported and the model moves to another source.
- **Token saving:** no needless context between agents; only the diff and the traceback are sent.

## Next Step
Suggested next (by value):
1. An automated test suite in the repository (the scripted model server + the 27 end-to-end checks of this round) and a CI run.
2. Split `agents/orchestrator.py` (3,500 lines) into modules: prompt, context, continuity, guards, run loop.
3. Step details and large diffs stored outside the message row (lazy loading in the UI), SQLite FTS search over chats.
4. Reading speed and failure rate per model shown in Settings > Models; automatic choice of the fastest pool model.
5. LM Studio: KV estimate and window shrink like Ollama (today only Ollama models are resized by the guard).
6. Optional Docker (WSL2) sandbox, timeline video editor, stronger image generation, stock services.
