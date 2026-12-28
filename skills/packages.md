---
name: packages
area: code
short: install, update and read up libraries and programs
with: security=packages with known holes;localhost-project=the whole project has to run
title: Install packages and projects
title_tr: Paket ve proje kurulumu
title_en: Install packages and projects
description: Installs what a task needs into the working folder or the system: GitHub projects, Composer (PHP), npm, pip, Go, Cargo packages and Windows / macOS / Linux programs (winget, brew, apt), fast and verified.
description_tr: Görevin ihtiyacını çalışma klasörüne veya sisteme kurar: GitHub projeleri, Composer (PHP), npm, pip, Go, Cargo paketleri ve Windows / macOS / Linux programları (winget, brew, apt); hızlı ve doğrulanmış.
description_en: Installs what a task needs into the working folder or the system: GitHub projects, Composer (PHP), npm, pip, Go, Cargo packages and Windows / macOS / Linux programs (winget, brew, apt), fast and verified.
tools: run, start, write_file, read_file, list_dir, edit_file, web_search, fetch_url, todo
title_de: Pakete und Projekte installieren
description_de: Installiert, was eine Aufgabe braucht, in den Arbeitsordner oder ins System: GitHub-Projekte, Composer- (PHP), npm-, pip-, Go- und Cargo-Pakete sowie Windows- / macOS- / Linux-Programme (winget, brew, apt), schnell und geprüft.
title_fr: Installer des paquets et projets
description_fr: Installe ce dont une tâche a besoin dans le dossier de travail ou le système : projets GitHub, paquets Composer (PHP), npm, pip, Go, Cargo et programmes Windows / macOS / Linux (winget, brew, apt), rapidement et avec vérification.
title_pt: Instalar pacotes e projetos
description_pt: Instala o que uma tarefa precisa na pasta de trabalho ou no sistema: projetos do GitHub, pacotes Composer (PHP), npm, pip, Go e Cargo e programas de Windows / macOS / Linux (winget, brew, apt), de forma rápida e verificada.
title_ar: تثبيت الحزم والمشاريع
description_ar: يثبّت ما تحتاجه المهمة في مجلد العمل أو في النظام: مشاريع GitHub وحزم Composer ‏(PHP) وnpm وpip وGo وCargo وبرامج Windows / macOS / Linux ‏(winget، brew، apt)، بسرعة ومع التحقق.
title_ja: パッケージとプロジェクトのインストール
description_ja: タスクに必要なものを作業フォルダーまたはシステムにインストールします:GitHub プロジェクト、Composer(PHP)、npm、pip、Go、Cargo のパッケージ、Windows / macOS / Linux のプログラム(winget、brew、apt)を、すばやく確実に。
title_zh: 安装包和项目
description_zh: 将任务所需内容安装到工作文件夹或系统中:GitHub 项目、Composer(PHP)、npm、pip、Go、Cargo 包以及 Windows / macOS / Linux 程序(winget、brew、apt),快速且经过验证。
---
Install only what the task needs, prefer the project folder over the system, and verify every install.
Check the tool list in the system prompt first: what is listed is already installed (do not reinstall).

## Project-local (default; nothing changes outside the folder)
| Need | Command (run with argv, cwd = the project folder) |
|---|---|
| GitHub project | `["git","clone","--depth","1","https://github.com/OWNER/REPO.git","REPO"]`; a release file: `gh release download -R OWNER/REPO -p "*.zip"` or fetch the asset URL; then read its README for the build steps |
| PHP | `["composer","require","vendor/package"]` (new project: `composer init -n` or `composer create-project laravel/laravel app`); `composer install` for an existing composer.json. composer is on PATH (the app installs it when PHP is present) |
| Node | `["npm","install","pkg"]` (`npm ci` with a lock file); one-off CLIs: `npx -y pkg` |
| Python | a venv in the folder: `["python","-m","venv",".venv"]` then `.venv` pip install; quick scripts may use the app's own Python, which already has many libraries (see requirements) |
| Go / Rust / .NET | `go get`, `cargo add`, `dotnet add package` |

## System programs (only when the task needs a program, e.g. ffmpeg, ImageMagick, PostgreSQL)
- Windows: `winget install --id <Id> --exact --silent --accept-source-agreements --accept-package-agreements`
  (find the id: `winget search <name>`); fallback `choco install -y` or `scoop install`.
- macOS: `brew install <formula>` (casks: `brew install --cask <app>`).
- Linux: `sudo -n apt-get install -y <pkg>` (dnf / pacman / zypper by distribution). `sudo -n` fails instead of
  waiting for a password: then tell the user the one command to run.
- After installing: the new program may not be on this process's PATH yet. Call it by its full path
  (`where`/`which`, or the winget folder under %LOCALAPPDATA%\Microsoft\WinGet\Packages) and verify with --version.

## Rules
- `packages/deps <folder>` first and after installing: declared but not installed, outdated, known security holes
  (npm audit, pip-audit, composer audit). Fix a hole with the smallest version step that closes it.
- How a library is used in the version of today: `packages/find_docs <library> "<question>"` before writing from memory.
- Before something is sold or given away: `packages/licences <folder>` (which licences ask for what).
- Non-interactive flags always (`-y`, `--yes`, `-n`, `--no-input`, `--silent`). Long installs: timeout 600.
- A failure: read the error, fix the cause (version, missing dependency, proxy) and retry once differently; never
  loop on the same command.
- Pin versions in composer.json / package.json / requirements.txt so the project installs the same way again.
