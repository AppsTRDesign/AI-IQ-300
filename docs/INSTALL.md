# AI IQ 300 · Installation and usage

Requirements per system, the installers, the setup wizard and first steps. Back to the [README](../README.md) · [Türkçe](INSTALL.tr.md)

## 📦 Requirements

| Component | Version | Status | Used for |
|---|---|---|---|
| **Python** | 3.12 | ✅ Required | Backend (FastAPI) |
| **Node.js** (with npm) | 20+ (22 LTS recommended) | ✅ Required | Building the UI |
| **Git** | 2.40+ | ⭐ Recommended | Time machine, automatic commits |
| **Ollama** or **LM Studio** | latest | ⭐ For local models (either one) | Running models on your computer |
| **FFmpeg** | 7+ (the app downloads it when missing) | ⭐ Recommended | Video Studio, video tools, speech to text |
| **PHP** + Composer | 8.2+ | Optional | Running PHP projects (the `localhost-project` skill installs it on request) |
| **.NET SDK** | 8+ | Optional | Running ASP.NET projects (classic ASP / ASP.NET Framework: Windows + IIS) |
| **WSL2 + Docker** | latest | Optional | Running projects in containers; the planned sandbox |
| **Browser** | Chrome / Edge / Firefox | ✅ Required | The UI |

> Python packages for the media features come with `requirements.txt`: `gradio_client` (free AI image-to-video), `uv` (Python MCP servers via `uvx`), `edge-tts` (voices), `faster-whisper` (speech to text), `numpy` + `Pillow` (music generator, logo cut-out). Video text uses the system fonts (Arial / Georgia / Impact on Windows and macOS; `install.sh` adds DejaVu on Linux). No new npm packages are needed.

> Syntax-tree grammars download automatically on first use (an internet connection is needed once). Many MCP servers are started with `npx` (Node.js) or `uvx` (Python).
> Don't want local models? Enter a cloud API key (OpenRouter, OpenAI, Anthropic, Gemini, EVREN…) in Settings > Providers.
> Recommended hardware: 16 GB+ RAM. With a GPU, 8 GB+ VRAM for 7B–14B models and 16–24 GB VRAM for 30B+ models. On systems without a supported GPU, 30B MoE models (e.g. `qwen3-coder:30b`) also run on the CPU with 32 GB RAM, just more slowly.

### 🪟 Windows 10 / 11

Run the commands in PowerShell. [winget](https://learn.microsoft.com/windows/package-manager/winget/) ships with Windows 11; or download the installers from the links.

| Component | Download | Install with winget |
|---|---|---|
| Python 3.12 | [python.org/downloads/windows](https://www.python.org/downloads/windows/) — tick **"Add python.exe to PATH"** | `winget install Python.Python.3.12` |
| Node.js LTS | [nodejs.org/en/download](https://nodejs.org/en/download) | `winget install OpenJS.NodeJS.LTS` |
| Git | [git-scm.com/download/win](https://git-scm.com/download/win) | `winget install Git.Git` |
| Ollama | [ollama.com/download/windows](https://ollama.com/download/windows) | `winget install Ollama.Ollama` |
| LM Studio | [lmstudio.ai](https://lmstudio.ai/) | `winget install ElementLabs.LMStudio` |
| PHP 8.2+ | [windows.php.net/download](https://windows.php.net/download/) — unzip and add the folder to PATH | — |
| Docker Desktop | [docs.docker.com/desktop/setup/install/windows-install](https://docs.docker.com/desktop/setup/install/windows-install/) | `winget install Docker.DockerDesktop` |
| ngrok (for the MCP internet address) | [ngrok.com/download](https://ngrok.com/download) | `winget install Ngrok.Ngrok` |

After installing, reopen the terminal and check the versions:

```bash
python --version
```
```bash
node --version
```

**WSL2 + Docker (optional):**

1. Open PowerShell **as administrator**, install WSL2 and restart the computer:
   ```bash
   wsl --install
   ```
2. Update WSL and check that the default version is 2:
   ```bash
   wsl --update
   ```
   ```bash
   wsl --status
   ```
3. Install Docker Desktop (table above), start it and make sure **Settings > General > Use the WSL 2 based engine** is ticked.
4. Verify it works:
   ```bash
   docker run hello-world
   ```

> Virtualization (Intel VT-x / AMD-V) must be enabled in the BIOS. Details: [learn.microsoft.com/windows/wsl/install](https://learn.microsoft.com/windows/wsl/install)

### 🐧 Linux (Ubuntu / Debian / Fedora)

**Ubuntu 24.04 / Debian 13** (Python 3.12+ in the repositories):

```bash
sudo apt update && sudo apt install -y python3 python3-venv python3-pip git curl
```

**Ubuntu 22.04** (Python 3.12 from the deadsnakes PPA):

```bash
sudo add-apt-repository -y ppa:deadsnakes/ppa && sudo apt update && sudo apt install -y python3.12 python3.12-venv git curl
```

**Fedora:**

```bash
sudo dnf install -y python3.12 git curl nodejs npm
```

**Node.js 22 LTS** (Ubuntu/Debian, [NodeSource](https://github.com/nodesource/distributions)):

```bash
curl -fsSL https://deb.nodesource.com/setup_22.x | sudo -E bash - && sudo apt install -y nodejs
```

**Ollama** ([ollama.com/download/linux](https://ollama.com/download/linux)):

```bash
curl -fsSL https://ollama.com/install.sh | sh
```

**LM Studio:** download the AppImage from [lmstudio.ai](https://lmstudio.ai/) and make it executable.

**PHP (optional):**

```bash
sudo apt install -y php-cli php-sqlite3 php-mbstring
```

**Docker Engine (optional,** [docs.docker.com/engine/install](https://docs.docker.com/engine/install/)**):**

```bash
curl -fsSL https://get.docker.com | sh
```
```bash
sudo usermod -aG docker $USER
```

Log out and back in, then verify:

```bash
docker run hello-world
```

### 🍎 macOS

With [Homebrew](https://brew.sh/): `brew install python@3.12 node git` · Ollama: [ollama.com/download/mac](https://ollama.com/download/mac) · Docker: [Docker Desktop for Mac](https://docs.docker.com/desktop/setup/install/mac-install/)

## 🛠️ Installation

**Installers** (on GitHub releases; built with `python packaging/build.py`, see [packaging/README.md](../packaging/README.md)):

| System | File | What it does |
|---|---|---|
| Windows 10 / 11 | `AI-IQ-300-Setup.exe` | Installs for your user in `%LOCALAPPDATA%\Programs\AI IQ 300` (no admin rights), adds Start menu / desktop shortcuts and an uninstaller, then opens the setup wizard |
| Debian / Ubuntu | `ai-iq-300_all.deb` | `sudo apt install ./ai-iq-300_all.deb`, then start **AI IQ 300** from the menu or with `ai-iq-300`; the app runs from `~/.local/share/ai-iq-300` |
| Any Linux | `AI-IQ-300-linux.run` | `sh AI-IQ-300-linux.run`: no root, installs into `~/.local/share/ai-iq-300` with a menu entry |
| macOS 12+ | the zip | Run `install.command` (below). The releases carry no `.dmg` / `.pkg`: they are built only on a Mac with `python packaging/build.py macos` |

**Windows, from PowerShell:** this line downloads the newest installer (about 94 MB) and opens it:

```powershell
$ProgressPreference='SilentlyContinue'; $f="$env:TEMP\AI-IQ-300-Setup.exe"; iwr -UseBasicParsing https://github.com/AppsTRDesign/AI-IQ-300/releases/latest/download/AI-IQ-300-Setup.exe -OutFile $f; Start-Process $f
```

With the zip, the scripts below do the same:

`install.bat` (Windows), `./install.sh` (Linux) or a double-click on `install.command` (macOS) makes sure Python 3.12 is there and opens the **setup wizard** in a window of its own, in Turkish, English, German, Japanese, Chinese, Arabic (right to left), Portuguese or French:

1. **Welcome:** the install folder, free disk, NVIDIA GPU and internet connection.
2. **Required tools:** Python 3.12, Git, GitHub CLI and Node.js + npm; the ones already here are skipped, the rest are installed (winget on Windows, Homebrew on macOS, apt / dnf / pacman / zypper on Linux).
3. **Features:** a preset (Chat, Developer, Creator, Everything) or your own choice, grouped: **Media** (the local image engine with SD-Turbo), **Local servers and search** (PHP with the PHPStan code check, the .NET SDK with the C# code check, the PHP / MySQL test server in WSL2, the SearXNG search engine, Docker Desktop), **Mobile development** (Android SDK, JDK 21, Gradle, the Kotlin compiler and cmdline-tools: each found on its own, installed together; emulator, virtual phone, Maestro, Flutter SDK, the JDK registered with the system), **Voices** (local voices and each Turkish voice pack), **Tools** (llama.cpp, LM Studio, the experimental Colibri engine, ngrok for the MCP internet address on Windows), **Video making** (ffmpeg, HyperFrames, Remotion, OpenMontage) and **Coding agents**. Each one says what it is for, its download size and whether it is already installed.
4. **Summary:** total download, disk needed, estimated time; a warning when the disk is too small or a module needs admin rights.
5. **Install:** downloaded / total, speed and time left from the bytes the computer really receives, each step with its own bar, and the details log.
6. **Finish:** what worked, what gave a warning, first steps and a button that starts AI IQ 300.

If setup stops (connection, restart), open the wizard again: finished steps are not repeated. Anything you skip can be added later in **Settings > Modules**, which opens the same wizard and also shows and installs updates of the parts you have; untick an installed module there to remove it (the core and the WSL Ubuntu with your databases are never removed there); a feature whose module is missing stays off and offers to install it. The console setup is still there: `AIIQ_CONSOLE=1`, or unattended with `AIIQ_PROFILE=chat|developer|creator|ultimate` or `AIIQ_MODULES="developer,-wsl,mobile,tts.seda"` (`AIIQ_WSL`, `AIIQ_MOBILE`, `AIIQ_SEARXNG`, `AIIQ_TTS` still work); a Linux server without a desktop uses it too.

### Windows

```bash
install.bat
```
```bash
run.bat
```

### Linux / macOS

```bash
chmod +x install.sh run.sh
```
```bash
./install.sh
```

`install.sh` also installs what desktop notifications need: `libnotify` (`notify-send`) and `xdg-utils` on Linux, `terminal-notifier` on macOS.
```bash
./run.sh
```

If Playwright's system libraries are missing (Linux):

```bash
sudo .venv/bin/python -m playwright install-deps
```

The browser opens `http://127.0.0.1:8300` as soon as the server answers (another port: `run.bat 9000` / `./run.sh 9000`). On first start the UI uses your system language: Turkish, English, German, French, Portuguese, Arabic (the whole layout right to left), Japanese or Chinese are built in, any other language starts in English and can be added in Settings > Languages.

**First model:** switch Ollama on in **Settings > Providers** (the app starts it) and pull a model; LM Studio, llama.cpp and Colibri list the same file too when they can run it:

```bash
ollama pull qwen3-coder:30b
```

or add a cloud provider in Settings > Providers and press **Test**.

### Where the tools are: the AIQ_ variables

The tools the app installs or uses are known on the whole computer under names of their own, so they never mix with your `ANDROID_HOME`, `JAVA_HOME` or `PATH`:

`AIQ_HOME` · `AIQ_DATA` · `AIQ_PYTHON` · `AIQ_ANDROID_HOME` · `AIQ_ADB` · `AIQ_EMULATOR` · `AIQ_CMDLINE_TOOLS` · `AIQ_SDKMANAGER` · `AIQ_AVDMANAGER` · `AIQ_AVD_HOME` · `AIQ_JAVA_HOME` · `AIQ_GRADLE_HOME` · `AIQ_FLUTTER_HOME` · `AIQ_MAESTRO_HOME` · `AIQ_KOTLIN_HOME` · `AIQ_NODE` · `AIQ_NPM` · `AIQ_PHP` · `AIQ_COMPOSER` · `AIQ_GIT` · `AIQ_FFMPEG` · `AIQ_FFPROBE`

Only those that exist are set. Windows: user environment variables. Linux: `~/.config/aiiq/tools.sh`, read by your shell. macOS: the same file, and `launchctl` for programs with a window. The app renews them when it starts and after an installation or update; uninstalling on Windows removes them. By hand: `python -m app.tool_homes` writes them, `python -m app.tool_homes --remove` takes them away (run in `backend/`). Your own variables and the `PATH` are never changed for this.

## 🧭 Usage

1. Create a project with **+** in the sidebar and pick a folder; the agent writes its output there.
2. Pick the model and the permission mode under the message box; set the context size from the chip in the model picker.
3. Type your request. Use `@coder`, `@tester` for agents and `/web-design`, `/docs` for skills, or let the model choose.
4. Use the **+** menu to add files or folders, draw, or turn on Goal or Plan mode.
5. While a task runs, click the step group for details and follow the to-do list. The context ring shows usage, outputs and background tasks.
6. Click a generated document's card to preview it inside the app.
7. Set the thinking level with the gauge menu next to the model; per-model details are in Settings > Models > Model profiles.
8. Connect tools in Settings > MCP; build a cloud model pool in Settings > Multi-model so the model can switch on quota and form agent teams.
9. Turn on spoken replies in Settings > General and pick a voice (female/male), or click the speaker under an answer.
10. Drop files anywhere on the chat; click an attached image to draw or write on it before sending.
11. Ask how a page looks (or let the model check its own pages): screenshots appear under the steps; click to open them.
12. Use `@skill-maker` / `@agent-maker` to add your own skills and agents.
13. Only Ollama is enabled out of the box; saving an API key for a cloud provider turns it on.

See the in-app **Guide** for details.
