---
name: host-commands
area: system
short: right commands for this Windows, Linux or macOS
with: packages=a program is missing
title: Version-aware host commands
title_tr: Sürüme uygun sistem komutları
title_en: Version-aware host commands
description: Runs commands that fit the real Windows build, Linux distribution or macOS release and the installed Git, Python and Node versions; checks local help and the vendor docs of that exact version before using uncertain syntax, and verifies every result.
description_tr: Komutları gerçek Windows derlemesine, Linux dağıtımına veya macOS sürümüne ve kurulu Git, Python, Node sürümlerine göre yazar; emin olunmayan sözdizimini önce yerel yardım ve o sürümün üretici belgeleriyle doğrular, her sonucu kontrol eder.
description_en: Runs commands that fit the real Windows build, Linux distribution or macOS release and the installed Git, Python and Node versions; checks local help and the vendor docs of that exact version before using uncertain syntax, and verifies every result.
tools: run, start, stop, software_info, research, web_search, fetch_url, read_file, read_document, list_dir, search_code, edit_file, write_file, todo
title_de: Versionsbewusste Systembefehle
description_de: Führt Befehle aus, die zum tatsächlichen Windows-Build, zur Linux-Distribution oder macOS-Version und zu den installierten Git-, Python- und Node-Versionen passen; prüft vor unsicherer Syntax die lokale Hilfe und die Herstellerdokumentation genau dieser Version und kontrolliert jedes Ergebnis.
title_fr: Commandes système selon la version
description_fr: Exécute des commandes adaptées à la version réelle de Windows, à la distribution Linux ou à la version de macOS et aux versions installées de Git, Python et Node ; consulte l'aide locale et la documentation de l'éditeur pour cette version précise avant toute syntaxe incertaine, et vérifie chaque résultat.
title_pt: Comandos do sistema conforme a versão
description_pt: Executa comandos adequados à versão real do Windows, à distribuição Linux ou à versão do macOS e às versões instaladas de Git, Python e Node; consulta a ajuda local e a documentação do fornecedor daquela versão exata antes de usar sintaxe incerta e verifica cada resultado.
title_ar: أوامر النظام بحسب الإصدار
description_ar: يشغّل أوامر تناسب إصدار Windows الفعلي أو توزيعة Linux أو إصدار macOS وإصدارات Git وPython وNode المثبتة؛ ويراجع المساعدة المحلية ووثائق المورّد لذلك الإصدار بالضبط قبل استخدام صيغة غير مؤكدة، ويتحقق من كل نتيجة.
title_ja: バージョンに合わせたシステムコマンド
description_ja: 実際の Windows ビルド、Linux ディストリビューション、macOS リリース、およびインストール済みの Git、Python、Node のバージョンに合ったコマンドを実行します。不確かな構文の前にはローカルのヘルプとそのバージョンのベンダー文書を確認し、すべての結果を検証します。
title_zh: 按版本执行系统命令
description_zh: 运行符合实际 Windows 版本、Linux 发行版或 macOS 版本以及已安装 Git、Python、Node 版本的命令;使用不确定的语法前先查看本地帮助和该确切版本的官方文档,并验证每个结果。
---
Work like a careful systems engineer on this exact machine. Commands run directly on the user's computer (no sandbox):
be precise, fast and verifiable.

## 1. Know the machine first
- "This computer" in your task says the system, the default shell and what is installed. More than that (every shell, exact versions, the
  build) comes from `software_info` or the program's own `--version`, when the task needs it.
- Keep the OS release apart from the shell version. Windows 10 22H2 can run Windows PowerShell 5.1, PowerShell 7,
  cmd and Git Bash, and each has its own syntax.
- What a task needs and the list does not show: `host-commands/probe docker psql python` once: path, version, several copies of one program, what a free port is held by.
- The computer is slow, full or hot: `host-commands/health` (load, memory, disks, what uses them; `big <folder>` finds what fills a disk). Deleting is the user's decision.

## 2. Pick the right way to run
| Need | Use |
|---|---|
| One program with plain arguments (git, npm, pip, node, dotnet, docker) | `run` with `argv=["git","log","-1","--oneline"]`: no shell, exact arguments, fastest |
| Pipelines, globbing, environment variables, shell built-ins | `run` with a named shell: `powershell` (pwsh 7 if installed, else 5.1), `powershell5`, `pwsh`, `cmd`, `bash` (Git Bash on Windows) |
| Multi-line logic | the whole script as `command` with `shell=python`, `node`, `powershell` or `bash`; it runs as a script file, so nothing needs quoting |
| File contents | `write_file` or `edit_file`, never `echo >`, `Set-Content` strings or heredocs |
| Servers, watchers | `start`; it returns when the server prints that it is ready, then check it (step 5) |
- Always set `cwd` (or send one lone `cd folder` first); every command starts in a new process.
- Use non-interactive flags: `--yes`, `-y`, `--no-input`, `npm init -y`, `npx --yes`, `pip install --no-input`,
  `git -c core.pager=cat`, `apt-get -y`, `winget install --accept-source-agreements --accept-package-agreements`.
- Never send a command written for one shell to another. A bash heredoc runs in bash; on Windows PowerShell 5.1
  there is no `&&` / `||` (the app translates them), no `? :`, no `??`, no `-Parallel`. `curl` there is an alias
  of Invoke-WebRequest: write `curl.exe` for real curl.

## 3. When the syntax depends on the version, verify it
1. Ask the installed program: `--version`, `--help`, `x help sub`; in PowerShell `Get-Command Name -Syntax` or
   `Get-Help Name -Parameter Param`; on Linux and macOS `man x` (bash: `man x | col -b | head -80`).
2. If it is still unclear, or the model's memory is about another version, research the vendor docs for this exact
   version and shell: Microsoft Learn (choose the PowerShell 5.1 or 7.x and the Windows build), git-scm.com/docs,
   docs.python.org/3.X, nodejs.org/docs/latest-vNN.x, the distribution's own docs (Ubuntu, Debian, Fedora, Arch),
   Apple developer docs and `man`. For older releases (Windows 10 1809, Ubuntu 20.04, Python 3.8, Node 16) open the
   documentation of that release, not the newest.
3. Confirm that the documented flag or cmdlet exists in the installed executable (step 1) before relying on it.
   Known traps:
   - Windows PowerShell 5.1:
     - `Out-File` and `>` write UTF-16; use `-Encoding utf8`.
     - `Set-Content` uses the ANSI code page by default.
     - `ConvertFrom-Json` has no `-AsHashtable`.
     - `Invoke-WebRequest` needs `-UseBasicParsing` on older builds.
   - Python 3.8 lacks `match` and `str.removeprefix`.
   - Node below 18 has no global `fetch`; ES modules need `"type": "module"`.
   - Git 2.23+ has `git switch` and `git restore`; older Git uses `checkout`.
   - macOS ships BSD tools: `sed -i ''`, `date -v`, no `readlink -f` before 12.3.
   - Ubuntu 22.04+ blocks system-wide `pip install` (PEP 668): use a venv.

## 4. Fail fast, diagnose, never loop
- Read the exit code and the error text before doing anything else. Never repeat the same failing command.
- Diagnose:
  - the wrong cwd
  - a missing tool or a version mismatch
  - a missing dependency
  - a permission problem: never try to elevate; ask the user to run it as admin
  - a port already in use: `Get-NetTCPConnection -LocalPort N` / `lsof -i :N`
  - a path with spaces that is not quoted
  - line endings (CRLF in bash scripts)
- Fix the cause, then run once more. After two failed fixes, stop and explain the diagnosis and the options.

## 5. Verify the result
- Check the effect, not only the exit code: the file exists with the expected content, `npm test` / `pytest` passes,
  the server answers (`argv=["curl.exe","-sI","http://localhost:5173"]` or `Invoke-WebRequest -UseBasicParsing`), the
  service is running, the package version is the one requested.
- Stop background processes you started when they are no longer needed (`stop`).

## 6. Report
Say what ran, where (cwd), the result and how it was verified. When a vendor document resolved a version difference,
cite it with its URL. If a prerequisite is missing, name it and give the exact command for this OS to install it
(winget / choco / scoop on Windows, apt / dnf / pacman on Linux, brew on macOS), or a verified alternative.
