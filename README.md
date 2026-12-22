<p align="center"><img src="screenshots/banner_en_2.png" alt="AI IQ 300" width="100%"></p>

<h3 align="center">You already have an AI assistant. Now give it a team.</h3>

<p align="center">
  <b>AI IQ 300</b> is an open-source, local-first AI agent platform that orchestrates coding agents, local models and cloud LLMs through a single MCP server.<br>
  <a href="README.tr.md">Türkçe</a> · <a href="https://github.com/AppsTRDesign/AI-IQ-300/releases/latest">Releases</a> · <a href="https://t.me/AIIQ300Official">Telegram</a>
</p>

<p align="center">
  <a href="https://github.com/AppsTRDesign/AI-IQ-300/releases/latest"><img src="https://img.shields.io/github/v/release/AppsTRDesign/AI-IQ-300?logo=github&label=release&color=2563eb" alt="latest release"></a>
  <a href="https://github.com/AppsTRDesign/AI-IQ-300/releases"><img src="https://img.shields.io/github/downloads/AppsTRDesign/AI-IQ-300/total?logo=github&label=downloads&color=16a34a" alt="total downloads"></a>
  <a href="https://github.com/AppsTRDesign/AI-IQ-300/stargazers"><img src="https://img.shields.io/github/stars/AppsTRDesign/AI-IQ-300?logo=github&label=stars&color=eab308" alt="GitHub stars"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-16a34a?logo=opensourceinitiative&logoColor=white" alt="MIT license"></a>
  <img src="https://img.shields.io/badge/platform-Windows%20%7C%20Linux%20%7C%20macOS-555?logo=data:image/svg%2Bxml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAyNCAyNCIgZmlsbD0id2hpdGUiPjxwYXRoIGQ9Ik0wIDBoMTEuNHYxMS40SDB6TTEyLjYgMEgyNHYxMS40SDEyLjZ6TTAgMTIuNmgxMS40VjI0SDB6TTEyLjYgMTIuNkgyNFYyNEgxMi42eiIvPjwvc3ZnPg==&logoColor=white" alt="Windows, Linux, macOS">
  <img src="https://img.shields.io/badge/MCP-server%20%2B%20client-7c3aed?logo=modelcontextprotocol&logoColor=white" alt="MCP server and client">
  <img src="https://img.shields.io/badge/languages-8-db2777?logo=googletranslate&logoColor=white" alt="8 languages">
</p>

https://github.com/user-attachments/assets/432c7c36-d5d4-4584-b428-7778c1c38847

<p align="center">▶ <a href="https://www.youtube.com/watch?v=_nV8ldMJAvk"><b>Full video</b> on YouTube</a> · <a href="https://www.youtube.com/watch?v=yKLe3h8cD8Y">🇹🇷 Türkçe video</a></p>

<p align="center">
  <a href="https://github.com/AppsTRDesign/AI-IQ-300/releases/latest/download/AI-IQ-300-Setup-1.6.0.exe"><img src="https://img.shields.io/badge/Windows-Download%20.exe-0078D4?style=for-the-badge&logo=data:image/svg%2Bxml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAyNCAyNCIgZmlsbD0id2hpdGUiPjxwYXRoIGQ9Ik0wIDBoMTEuNHYxMS40SDB6TTEyLjYgMEgyNHYxMS40SDEyLjZ6TTAgMTIuNmgxMS40VjI0SDB6TTEyLjYgMTIuNkgyNFYyNEgxMi42eiIvPjwvc3ZnPg==&logoColor=white" alt="Download for Windows"></a>
  <a href="https://github.com/AppsTRDesign/AI-IQ-300/releases/latest/download/ai-iq-300_1.6.0_all.deb"><img src="https://img.shields.io/badge/Linux-Download%20.deb-E95420?style=for-the-badge&logo=ubuntu&logoColor=white" alt="Download for Debian and Ubuntu"></a>
  <a href="https://github.com/AppsTRDesign/AI-IQ-300/releases/latest/download/AI-IQ-300-1.6.0-linux.run"><img src="https://img.shields.io/badge/Linux-Download%20.run-FCC624?style=for-the-badge&logo=linux&logoColor=black" alt="Download for any Linux"></a>
  <a href="https://github.com/AppsTRDesign/AI-IQ-300/releases/latest/download/AI_IQ_300_v1.6.0.zip"><img src="https://img.shields.io/badge/macOS-Download%20.zip-111111?style=for-the-badge&logo=apple&logoColor=white" alt="Download for macOS"></a>
</p>

---

## ✨ What is AI IQ 300?

AI IQ 300 runs on your own computer behind a clean chat. Give it a goal and it plans, writes and edits files, runs commands, tests the result in a real browser and reports back. Its tools, its model pool and the coding agents you already pay for (Codex, Claude Code, Antigravity) are one MCP address away for every other AI program on the computer, so Codex or Claude can hand parts of a job to a team of models and get their work checked.

### 🆕 What's new in v1.6.0

**A memory that stays, commands on any machine, and models that work faster.** Every chat and project keeps its own memory with the reasons for its decisions. Commands run on this computer, in WSL, over SSH, in a GitHub Codespace or on a remote Windows machine. Each model is spoken to in the form its own template describes, unchanged context is not sent twice, and local models answer sooner.

| | |
|---|---|
| 🧠 | **Memory rebuilt:** one per chat, one per project, as `.md` notes with an index; decisions keep their reasons, and the notes of Claude Code, Codex, Gemini CLI, Cursor and others can be imported |
| 🖥️ | **Choose where commands run:** this computer, WSL, SSH, GitHub Codespaces, a Dev Tunnel or remote Windows; files are kept equal and servers open at `localhost` |
| 🎯 | **The model decides, not a word list:** about 60 word patterns that opened tools or added rules are gone |
| 🧬 | **Each model in its own form:** tool calls, thinking levels and sampling are read from the model's own chat template, so new models work without an update |
| ⚡ | **Faster local models:** the system prompt is less than half as long and is read while you type; the same five-message chat took 399 s instead of 692 s with GLM 4.7 Flash |
| 💸 | **Fewer tokens:** unchanged context is not sent again and long test output is shortened for the model; the fourth message of a local chat went from 4,213 to 2,531 tokens |
| 🔌 | **Ollama, LM Studio, llama.cpp and Colibri:** started, stopped and restarted from the app; one shared model folder without copies, and RAM is freed when you switch |
| 📱 | **Two factories:** App Factory now makes only Android / iPhone apps, tested on an emulator, with an installable APK; Web Factory makes sites and web apps |
| 🔄 | **Updates in one place:** Settings > Modules checks 17 installed parts (Codex, Claude Code, Antigravity, JDK, Flutter, LM Studio…) and updates them by hand or by itself; new coding-agent models appear on their own |
| 🎛️ | **Settings and Voices redesigned:** shorter pages, one page for every voice, and a switch changed in one window shows in all of them at once |
| 🔔 | **Notifications only through what is on:** with every channel off, nothing is sent |
| 🌍 | **Translations reviewed:** about 11,800 texts corrected in six languages |

Every version: [CHANGELOG.md](CHANGELOG.md)

## 🏆 Why AI IQ 300

| | |
|---|---|
| 🔌 **One MCP server for every AI program** | Codex, Claude Desktop, Claude Code, Cursor, VS Code, Windsurf, Gemini CLI and Antigravity get 65 tools, the model pool and the coding agents with one click |
| 🌐 **Your computer from anywhere** | Claude, Claude Duet, Codex or Cursor on another computer reach the same tools through one secret https address, at the access level you choose |
| 🧠 **Remembers why** | Each chat and project has its own memory of decisions, reasons and your corrections, shared by every model, team member and coding agent |
| 🖥️ **Works where your code is** | Commands, files and servers on this computer, in WSL, over SSH, in a Codespace or on a remote Windows machine |
| 📡 **You see the work** | A live card in the chat shows each step, model, page and file while it happens, and finished files open right there |
| 🤝 **A team, not a chatbot** | Parts of a job run in parallel on different models, an independent model reviews them when one is free, staged teams pass results on, and Multi-agent mode mixes cloud models with your coding agents |
| 🏠 **Local first** | Ollama, LM Studio, llama.cpp and Colibri on your own hardware, no telemetry, keys encrypted on disk; 29 cloud providers when you want them |
| 🛠️ **Real work, verified** | Files written and edited in place, commands and long jobs, a real browser that checks pages, and no "done" while the asked-for file is missing |
| 📊 **Knows its models** | Live 5-hour and weekly quota, speed and success per model and per kind of work, and an automatic switch when a quota runs out |
| 🎬 **Creates and automates** | Word, Excel, PDF and PowerPoint, a video studio, 400+ voices, images, a workflow studio with schedules and message triggers, a Web Factory for sites and an App Factory for Android / iPhone apps |

## 🧭 How it fits together

```mermaid
flowchart LR
  subgraph You["Your AI programs"]
    C1["Codex"]
    C2["Claude Desktop / Claude Code"]
    C3["Cursor · VS Code · Windsurf"]
    C4["Gemini CLI · Antigravity"]
  end
  U(["You, in the AI IQ 300 chat"])
  You -- "MCP · one address · one token" --> S["AI IQ 300"]
  U --> S
  D["Claude · Claude Duet<br/>programs on other computers"] -- "secret https address" --> S
  S --> T["65 tools<br/>files · commands · web · browser<br/>documents · media · memory"]
  S --> P["Cloud model pool<br/>parallel parts · review · quota"]
  S --> L["Local models<br/>Ollama · LM Studio · llama.cpp · Colibri"]
  S --> A["Coding agents<br/>Codex · Claude Code · Antigravity"]
  S --> W["Where commands run<br/>this computer · WSL · SSH<br/>Codespaces · Dev Tunnel"]
  S --> M["Your MCP connectors<br/>GitHub · Google · Notion · 70 more"]
```

## 🔬 A real run: one call, a team of models

Codex, working as the lead, made **one** `ask_models` call to AI IQ 300: build a backend on one NVIDIA model, write its tests on another, then review both (by a different model when one is free; here the 120B that wrote the tests also reviewed them).

| Part | Model | Time | Tokens |
|---|---|---|---|
| Backend | Nemotron 3 Ultra 550B | 64.4 s | 4,582 |
| Tests (21) | Nemotron 3.5 Super 120B | 51.1 s | 7,039 |
| Review | Nemotron 3.5 Super 120B | 85.2 s | 14,001 |
| **Total** | **one MCP call, three requests** | **149.5 s** | **25,622** |

- The backend and the tests ran **at the same time**; the review started when both were done.
- The first test run gave **20 / 21**: one test expected a wrong result. The review found that mistake in the tests and named the fix, and the run went to **21 / 21**.
- Codex then checked the code on its own: **175,779 / 175,779** algorithm cases, **33 / 33** invalid requests and **3 / 3** inputs of 200,000 items.
- The quota counters and tokens AI IQ 300 recorded matched the calls one to one.

## ⚡ Install in three steps

1. **Download** the installer for your system with the buttons above (macOS: the zip, then `install.command`).
2. **Install:** the setup wizard brings Python 3.12, Git and Node.js and asks what to add; the **Chat** preset is the smallest.
3. **Start** AI IQ 300 from the menu (or `run.bat` / `./run.sh`), pick a local model or add a cloud key in Settings > Providers, and ask.

To let your other AI programs use it: **Settings > MCP > Other programs**, switch it on and press **Add** next to each program. Details for every system: [INSTALL.md](INSTALL.md).

## 🔒 Privacy and security

- **Stays on your computer:** chats, settings, keys and files; there is no telemetry. With a local model your messages never leave it.
- **Goes out only when you choose:** a cloud model gets your messages, web tools send queries, MCP connectors and media services reach their own services, remote control may use a Cloudflare tunnel, and commands go to another machine only when you pick one. For an open cloud model the app reads the publisher's public template on Hugging Face; only the model's public name is sent, never that of a local model.
- **Keys and sign-ins** are encrypted on disk (Windows DPAPI, Keychain, Secret Service). The MCP server answers this computer only, needs a token and has read-only, standard and full access levels.
- **You approve:** three permission modes and a diff of every file change before it is made. Commands run on your computer and the command filter is not a sandbox, so keep **Ask** mode in sensitive environments.
- Report a vulnerability privately: [SECURITY.md](SECURITY.md).

## 📚 Documentation

| | |
|---|---|
| [INSTALL.md](INSTALL.md) | Requirements per system, installers, the setup wizard, first steps |
| [FEATURES.md](FEATURES.md) | Every feature, the architecture and skill import |
| [SCREENSHOTS.md](SCREENSHOTS.md) | Every screen, light and dark, desktop and phone |
| [WORKFLOW.md](WORKFLOW.md) | How a message is handled, step by step, with diagrams |
| [PROVIDER_COMPAT.md](PROVIDER_COMPAT.md) | What each AI provider supports |
| [CHANGELOG.md](CHANGELOG.md) | Every version from v0.6 to today |
| [PROJECT_STATE.md](PROJECT_STATE.md) | The full project state, decisions and folder layout |

The app also has a built-in **Guide** with search, in every app language.

## 🤝 Community and contributing

- **Telegram:** 📢 [@AIIQ300Official](https://t.me/AIIQ300Official) for news and releases · 💬 [@AIIQ300Community](https://t.me/AIIQ300Community) for questions and help
- **Contribute:** [CONTRIBUTING.md](CONTRIBUTING.md) · [Code of conduct](CODE_OF_CONDUCT.md) · [Accessibility](ACCESSIBILITY.md)
- **Bugs and ideas:** [open an issue](https://github.com/AppsTRDesign/AI-IQ-300/issues/new/choose)

## 📄 License

[MIT](LICENSE) · Made by **Onur Öztaş** · [GitHub/AppsTRDesign](https://github.com/AppsTRDesign) · [wplugins.shop](https://wplugins.shop)
