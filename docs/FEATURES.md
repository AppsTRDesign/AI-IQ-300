# AI IQ 300 · Features

The full feature list, the architecture and skill import. Back to the [README](../README.md) · [Türkçe](FEATURES.tr.md)

## 🚀 Features

**Agents and orchestration**
- **Real tool use:** Native function calling for Ollama, OpenAI-compatible APIs and Anthropic. A universal parser also recognizes the Qwen-XML, Hermes-JSON and Mistral formats, so raw tool syntax never leaks into the chat.
- **Multi-agent:** Assistant, Planner, Coder, Debugger and Tester roles plus ready-made pro agents: `@researcher` (sourced web research), `@comparer` (product comparison with a table and verdict), `@writer` (articles, also into an existing Word/Markdown file), `@reviewer` (checks finished work with evidence and changes nothing), `@prompt-wizard`, `@skill-maker` and `@agent-maker`. An automatic debugging loop runs when a command fails; `@agent` switches roles.
- **Uninterrupted tasks:** Long jobs run to the end. If the model announces the next step and stops, returns nothing, or leaves to-do items open, the task is continued. Type "continue" to resume an interrupted task where it stopped.
- **Messages while a task runs:** they wait in a queue above the message box (edit, delete, read now) and become a step where the model reads them, also between two files of one reply.
- **Live to-do list:** For multi-step work the model opens a list when it needs one and ticks items off as it goes; the list stays in sync with the chat.
- **Automatic skill detection:** The model picks and loads the matching skill itself; only one line per skill is in the prompt until it is loaded. Built in: `/web-research`, `/web-summary`, `/web-report`, `/web-to-doc` (writes into an existing Word/Excel/Markdown document), `/compare`, `/article`, `/prompt`, `/docs`, `/webapp`, `/git`. An invoked skill applies to the latest request, not to an earlier topic.
- **Token-thrifty tool sets:** an agent or skill can list its tools (`tools:` in its file); while it is in use only those tool definitions are sent, 60–85% smaller, and small models make fewer wrong calls.
- **Skill and agent makers:** `@skill-maker` / `@agent-maker` turn your description into a professional skill or agent, validate it (format, tools, length) and add it to `skills/` or `agents/` with your approval; it can be used at once with `/` or `@`.
- **Web page screenshots:** like Claude, the model takes a screenshot when it helps: after building or changing a page (desktop and phone view), or when you ask how a site looks. Options: device, full page, one element, dark mode, PNG/JPEG/PDF. The image appears as a thumbnail under the steps and opens in the viewer; models that cannot see images get the page's real text, so they never invent what is on it.
- **Goal and plan modes:** In goal mode the model works on its own until the goal is reached; in plan mode it plans first.
- **Agent teams:** The model splits a big job into 1–6 parts and each member works on a different cloud model or as Codex, Claude Code or Antigravity. Independent parts run at the same time; a part that needs another one starts as soon as that one is done and gets its report and files. Members see the files the others write, message each other and share a task list. The task board shows each member's kind of work, model, state, tokens, time, files and report.
- **Grades per kind of work:** Every model and coding agent gets a grade from 0 to 100 for code, tests, review, research, analysis, writing and more, from its last 30 pieces of work on your computer. Work that passed its checks counts in full, work the lead had to repair counts less. Parts go to the model with the best grade, and a new model gets a try now and then. The team window suggests a team from these grades.
- **Agent experience:** Agents of a team keep short lessons per project: what they learned, and which command works where another one failed. The next agent that does such work gets the ones that fit. A lesson that helps moves up, one that does not is dropped. You can read and delete them under Environment > Memory > Agent experience.
- **MCP server:** Settings > MCP > Other programs serves the app's tools to the other AI programs on the computer at `http://127.0.0.1:<port>/mcp` (Streamable HTTP, a token, this computer only, read-only / standard / full access). One click adds it to Claude Desktop, Claude Code, Codex, Antigravity CLI, Cursor, VS Code, VS Code Insiders, Windsurf and Gemini CLI. Besides the app's tools it offers `list_models` (the pool and the coding agents with live quota and performance, also per kind of work), `ask_model` / `ask_models` (one or up to six parts on pool models at the same time, with an optional review by another model) and `health_check`.
- **Internet address (ngrok):** Settings > MCP > Other programs > Internet address offers the same tools to every MCP program (Claude, Claude Desktop, Claude Duet, Codex, Cursor...), also from other computers, in four steps: install ngrok, paste the authtoken of a free ngrok account once, open the connection, add the secret address to the program. With the account's fixed address pasted once, it never changes. The app starts ngrok in the background and reconnects each time it opens. Only the secret address and a 24-hour download link for each file the tools make are reachable from the internet, not the app's pages. Access is read-only, standard or full. The address is checked every 10 minutes, and a blocked address, a changed address or a request this version cannot answer is shown on that page and as a notification. Duet cannot be chosen as a model in the app and its credit cannot be read, because Claude offers no interface for either.
- **Folders of the AI programs:** every MCP program works in its own folder with one folder per conversation; Files > AI programs shows and manages them, on the phone too.
- **Run in the background:** MCP and remote control go on without a window after you close the terminal, while the computer is on (Settings > MCP > Other programs, or Remote control).
- **One command for containers:** `python backend/mcp_start.py` starts the app without its window and serves its tools over stdio, with a data folder of its own (`AIIQ_DATA`). On your own computer use Other programs instead.
- **MCP client:** Connect Model Context Protocol servers in Settings > MCP: a directory of 74 connectors (Google Workspace, Notion, GitHub, Figma, Stripe…) with one Connect button each, the official registry, a `.zip` / `.mcpb` / `.dxt` file, a server on a local port, or your own stdio command or HTTP address. Their tools are offered to the model in every chat. Read-only tools run without asking, the others ask for approval; tokens stay in the encrypted key store. Crashed servers restart on the next call. Servers that are local programs start when first used and close when idle (Settings > General > Performance).
- **Smart code editing:** Partial edits (`edit_file`, SEARCH/REPLACE blocks, indentation-tolerant matching), project-wide code search and line ranges instead of rewriting whole files.
- **Syntax trees (Tree-sitter):** Exact functions/classes/methods for 20+ languages, a code map in every project chat, and impact analysis: before a change the model sees which files use what it touches (matches in comments and strings do not count). Falls back to regex when a grammar is unavailable offline.
- **Code check after every write:** a real language server or compiler (pyright, TypeScript, PHPStan, javac, the Kotlin compiler) checks each change against the files that use it; the model gets only new, certain errors with their lines, and an exact map of the project goes with every message. The same for team members, Codex and Claude Code.
- **Smart guards:** Repeated page fetches, false "I created a file" claims, invented absolute paths and replies in the wrong language are corrected automatically. Plain questions get read-only tools, so no unrequested files are written.

**Context and models**
- **Live context:** Context is counted at every step while a task runs. In long tasks old file bodies are trimmed and, if needed, steps are summarized, so a task never breaks because the window filled up. Per-category analytics, compression at an 80% threshold and persistent session summaries.
- **Context size from the model picker:** Change a local model's context with the size chip in the model picker (slider or 8K–262K presets); it stays in sync with Settings and the context panel instantly. This is the model's window: a local model's requests may fill it. Cloud models have a separate per-request budget instead (normally 96K, never more than 200K, Settings > Context), because a 1M window does not mean every request should carry that much.
- **33 providers:** four local (Ollama, LM Studio, llama.cpp, Colibri) and 29 cloud: OpenAI, Anthropic, Gemini, OpenRouter, Groq, NVIDIA NIM, Cloudflare Workers AI, DeepSeek, Mistral, xAI, Together, EVREN and more. Models load per provider in parallel, with tools/vision/thinking badges. **Add provider** offers the ready local ones (Ollama, LM Studio, Colibri) with their address and settings filled in, and never overwrites an existing id.
- **Model performance** (Settings > Models): per model tasks, failures, half-done tasks, first-token wait, turn time, prompt reading speed and output speed (tk/s); one card per model on a phone.
- **Multi-model and quotas:** A pool of cloud models with capability tags. When a quota, credit or rate limit runs out the task continues on the most available model; agents can get their own models; a model can hand a sub-task to another (`ask_model`). 5-hour and weekly usage with reset times and your own limits. Local models never enter the pool (memory), but a local main model can hand work to it.
- **Effort setting:** The gauge menu next to the model shows the reasoning levels the model really supports, taken from its API data: OpenRouter `reasoning.effort`, OpenAI `reasoning_effort`, Anthropic thinking budget, Gemini `thinkingBudget`, Ollama `think`. Models whose API has no such control (most local ones) get the level as an instruction. On Anthropic, extended thinking also works in tool-using tasks (signed thinking blocks are kept across tool turns).
- **Model profiles:** Per model: thinking, image input, streaming and tool-call format (native / tags) on or off, plus temperature and maximum output.
- **Retries:** Busy (503) or rate-limited providers are retried with growing waits before switching models; a task does not die on one error.
- **Local programs from the app:** the switch of Ollama, LM Studio, llama.cpp and Colibri starts and stops the program, with a restart button beside it. All four share one model pool, so a model downloaded in one of them is listed in the others without a copy.
- **Memory-friendly:** Switching to another local model, or switching a local program off, takes the loaded model out of RAM and VRAM.
- **Each model in its own form:** the form of tool calls, the thinking switch, its levels and the sampling are read from the model's own chat template, so a new open model works without an app update; a setting the server refuses is left out.
- **The model decides:** no word in your message opens a tool or adds a rule. The model sees the tool groups and opens what the work needs; `/skill`, `@agent`, `#MCP` and the + menu are your own direct choices.
- **Only what changed is sent:** unchanged context is not repeated, long test output is shortened for the model, and the head of a request stays the same so that caches hold. For a local model the prompt is read ahead while you type.
- **Built for slow hardware:** While the model writes a file silently, a "Preparing · N s" indicator shows progress; long generations never time out.

**Workspace**
- **Pro IDE:** Monaco editor, a file manager with a folder tree and type filters, a process panel and a git time machine.
- **Documents with preview:** Word, Excel, PDF and PowerPoint. Generated documents appear as color-coded cards in the chat; click a card or a document path in the reply to preview it inside the app (Excel: SheetJS, Word: docx-preview, PDF: the browser viewer, PowerPoint: slide cards).
- **Drawing pad and image editor:** Pen, line, arrow, rectangle, ellipse, text, eraser, colors, undo/redo. Click an attached image to mark it up; the edited image replaces the attachment at its original resolution (the eraser never touches the photo).
- **Attachments:** File and folder upload (folder structure is kept), drag & drop anywhere on the chat with a full drop zone, paste and voice typing.
- **Web research:**
  - Your search APIs come first: Google, Yandex, Bing, Brave, Tavily, SearXNG.
  - Otherwise free ddgs metasearch (Google, Yahoo, Bing, Yandex, Brave) runs together with Wikipedia and Wikidata, and a warm background browser is the last resort.
  - Results are fused across engines and off-topic ones are dropped. Engines that misbehave are rested.
  - Pages are read with their structured data; archived copies are used for pages that cannot be read.
  - Answers are cited. Bot checks are never solved.
- **Maps and places:**
  - The `places` tool finds venues around a district, address or coordinates: distance, address, phone, website and hours.
  - It uses free OpenStreetMap, or Google/Yandex Places with a key for ratings and reviews.
  - It draws interactive map pages.
  - Skills: `/place-research`, `/place-compare`, `/map-market` (competitors, gaps, SWOT, marketing strategy) and `/catalog`.
- **Memory:** every chat has a memory of its own and every project one that all its chats share; the model keeps lasting facts (decisions and their reasons, your corrections, preferences, addresses) by itself when a task ends, and a card under the answer shows what was saved. Notes are `.md` files with an index (`MEMORY.md`) that is read at the start of every task; `recall` opens and searches them. Team members, Codex, Claude Code, Antigravity and programs connected over MCP use the same memory, and the memory and rule files of Claude Code, Codex, Gemini CLI, Cursor, Windsurf, Copilot and Cline can be **imported** (keys and passwords are hidden). Rules stay in `AIIQ.md` (Project rules) and in Settings. The **Environment panel** beside the chat shows, edits and deletes every note, edits the instructions, drafts an AIIQ.md with AI and holds per-project environment variables for commands.
- **Where commands run:** choose a place per chat or project: this computer, a Linux distribution in WSL, a machine over SSH, a GitHub Codespace, a Dev Tunnel or a remote Windows machine (PowerShell). A password is asked once and never stored. Files are kept equal in both directions, a server started there opens at `localhost`, and every model, team member, coding agent and MCP program works at the chosen place.
- **Images and pages:** Generated images open in a zoomable viewer; HTML pages open in an in-app browser.
- **Notifications:** computer, phone and browser, Discord, Telegram and SMS, each with its own switch in Settings > Notifications; "A chat finishes" and "Your approval is needed" are switched separately. With every channel off, nothing is sent.
- **Updates of installed parts:** Settings > Modules shows the installed and the latest version of 17 parts (coding agents, JDK, Gradle, Kotlin, Flutter, Ollama, LM Studio, Docker…) and updates them with a button or by itself once a day. Android SDK levels are switched on and off one by one.
- **Voice control:** Answers are read aloud automatically or with the speaker under each answer. Natural Microsoft neural voices (edge-tts, free, no key) are listed with a female/male label and chosen per language; offline the browser's voices are used. Emoji, symbols and text emoticons are not read. In voice command mode speech is typed into the box and spoken commands run the app: "send", "stop", "approve", "deny", "new chat", "read", "quiet".
- **Local Turkish voice packs:** 18 open-source Turkish TTS engines (Seda, Supertonic 3, Pocket-TTS, XTTS v2, Kızagan, Fish S2 Pro ...) install from Settings > Voices or the installer, each in its own environment, with the app checking whether the computer can run them. Voices are measured at install (female/male from real pitch), some have moods or clone a reference voice, and licences are shown. At most three voice models stay loaded; the least recently used idle one is closed first.
- **Cloud voices:** ElevenLabs, OpenAI TTS, Google Cloud TTS, Gemini TTS and Azure AI Speech with your own key (key, test and model like the chat providers). Their voices join every voice picker and are used only when chosen. Every picker filters by engine: each local engine, each installed voice pack and each cloud service, with voice counts.
- **Remote control:** pair a phone with a QR code (Settings > Remote control) and use the app from it while the PC stays on: tasks from the phone ask for approval, a Cloudflare tunnel works outside the home, notifications when a task finishes. Off by default.
- **Web Factory:** **+ > Web Factory** turns one request into a website or web application in eight stages (architect, backend, frontend, database, server, QA, security, release) on a live board.
- **App Factory:** **+ > App Factory** turns one request into an Android / iPhone app in eight stages (plan, design, features, data, build, device test, review, release) with a run on the emulator and the APK.
- **PHP / MySQL test server (WSL2, Windows):** Ubuntu + Apache + PHP + MySQL + phpMyAdmin + Composer, set up by `install.bat` or by the model itself. The `wsl_env` tool serves each project on its own port, creates databases, runs Linux commands (composer, artisan, phpunit) and tests the sites in the background.
- **ElevenLabs, fully:** every model of your key, the community voice library inside the app (search, language, accent, use case, gender, age, sort), add / remove voices, send a cleaned clone recording as an Instant Voice Clone, and pro voice settings (stability, similarity, style, speaker boost, force language, quality). **Credit left** for every cloud voice service (real balance for ElevenLabs, this app's spend and the free tier for the others).
- **Emotional voice-over everywhere:** one mood, an intensity and inline cues (`[laughs]`, `[whispers]` ...) in spoken replies, text to speech, the Video Studio and the clone studio. ElevenLabs v3/v4 perform them, Gemini and gpt-4o-mini-tts take them as a direction, Azure as an SSML style, local packs with moods and Chatterbox in their own way; Settings > Voices > Emotion guide shows which of your engines does what.
- **Voice clone studio:** record or upload your voice, see its quality score (noise, clipping, length, pitch), clean it (noise, hum, clicks, harsh s, silences, loudness), compare the original with the cleaned one, hear it on each cloning engine, then keep it as a narrator or make it the default voice.
- **Sessions:** Every chat keeps its transcript, summaries, state file and uploads in `chat/<id>-session/`.
- **Safety:** API keys and sign-in tokens are encrypted on disk (Windows DPAPI; Keychain or Secret Service on macOS and Linux), and disconnecting Google revokes its access at Google. Three permission modes (Ask / Approve for me / Full access). Even in full access, a smart fence guards destructive commands. **Diff before approval:** when a file change needs approval, the card shows exactly what will change (added lines green, removed red; full content for a new file, the content to be deleted for a deletion) before you decide.
- **UI:** Light/dark themes, fully responsive (settings and panels adapt to the width of their own column, so a narrow window never squeezes the text), menus that toggle open/closed on click, a jump-to-latest button while you scroll up, and an automated layout audit (4 widths × TR/EN: no overflow, overlap or controls stuck together); Turkish, English, German, French, Portuguese, Arabic, Japanese and Chinese built in, and new languages translated automatically in one click (agent and skill texts included).

**Automations**
- **Workflow Studio:** the **Automations** page chains tools into steps on a drag-and-drop canvas: every registered tool is a step (its arguments are a form built from the tool's schema), plus AI prompt (optional JSON answer), condition (several rules or a question for the model), wait (a time span or until a time), Google (upload to Drive, e-mail, sheet row), notification (with files) and reply steps. Tool descriptions, hints and problems are in the app's language. Values flow between steps with `{{step.output}}`, `{{step.files}}` and `{{step.json.field}}`.
- **Schedules and messages:** by hand, every day at a time with weekdays, once, every month, every N minutes, a cron expression, or when a message arrives on Telegram, Discord, WhatsApp, SMS or a web hook (the reply step answers the sender); a switched-on timed workflow runs while the app is open, can catch up a missed run, and keeps Windows awake so runs are not missed.
- **Runs:** live step states, retries and time limits per step, the chat's permission modes with approvals, a history of the last 40 runs that shows the result first. One step can be tried alone, and a failed run goes on from where it stopped. Templates (customer auto-reply, Telegram assistant, computer status by message, daily news video, uptime check, weekly report to Drive) and **From a sentence**, where the model turns one sentence into a workflow.

## 🏗️ Architecture

> Folder layout and the full feature history: [PROJECT_STATE.md](PROJECT_STATE.md) · [Türkçe](PROJECT_STATE.tr.md)

```
backend/   FastAPI · agent orchestrator · agent teams · provider adapters · MCP client · Tree-sitter · process manager · policy
           Playwright screenshots · edge-tts voices · workflow engine and scheduler (backend/app/workflows)
frontend/  React + Vite + Tailwind · Monaco · Zustand · SheetJS · docx-preview
agents/    Agent roles (Markdown)          skills/    Skills (Markdown)
languages/ tr.json · en.json · de.json · fr.json · pt.json · ar.json · ja.json · zh.json
chat/      One folder per chat: chat/<chat id>/ (its files) + .session/ (its record); chat/projects/ (projects without a chosen folder)
screenshots/ Banners and screenshots used by this README
```

### 🔀 How a message is handled

> Full workflow with a turn-by-turn sequence and the agent-team flow (GitHub draws the diagrams):
> [WORKFLOW.md](WORKFLOW.md) · [Türkçe](WORKFLOW.tr.md)

<p align="center"><img src="../screenshots/workflow-en.png" width="640" alt="AI IQ 300 workflow"></p>

## 🧩 Skills from other tools' commands (npx skills, hf skills, gradio skills)

A skills install command copies `SKILL.md` instructions into an agent's skills folder and exits - it is **not an MCP server**, so it cannot be started as one. AI IQ 300 recognizes these commands and imports them as **Skills** instead:

| Command | What is imported |
|---|---|
| `npx skills add owner/repo` (also `npx -y`, `bunx`, `pnpm dlx`, `yarn dlx`) | Every `SKILL.md` in that GitHub repository, to pick from (`--skill name` comes pre-selected) |
| `owner/repo`, `https://github.com/owner/repo`, `…/tree/main/folder` | The same, the whole repository or one folder of it |
| `hf skills add [name]` | The Hugging Face skills marketplace (25 skills); no name = `hf-cli`, as the `hf` command does |
| `gradio skills add` | Gradio's own skill (building Gradio UIs) |
| `gradio skills add user/space` | A skill generated from that Hugging Face Space's API: every endpoint, its parameters and a ready Python call |

**Where:** paste the command into the import box on the **Skills** page, or into the MCP server form - there the Save button is replaced by **Import skills**. A server card that failed with such a command gets the same button (and the useless server entry can be removed after the import).

**How it works:** a picker lists the skills (grouped, searchable, with descriptions; already imported ones are marked). Each picked skill is saved with its source, so importing again updates it instead of making a copy; a built-in skill with the same name is never overwritten (the new one gets the owner's name in front). Files next to a skill (references, scripts) are listed as links the model opens when the skill points to them. Every skill adds a short line (~40 tokens) to the model's prompt, so the picker shows the total and allows at most 60 at once - pick only what you will use. Flags such as `--global`, `--force`, `--cursor`, `--claude` or `--dest` are ignored: skills always go to the app's own Skills.
