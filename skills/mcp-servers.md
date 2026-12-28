---
name: mcp-servers
area: system
short: find, connect and use MCP servers
with: google=Gmail, Drive and Calendar are already built in
title: Add MCP servers
title_tr: MCP sunucusu ekleme
title_en: Add MCP servers
description: Finds an MCP server for a need (GitHub, databases, Slack, Notion, files, browsers...) on npm, PyPI or GitHub, connects it with mcp_add, checks its tools and uses them through the mcp tool.
description_tr: Bir ihtiyaç için MCP sunucusu bulur (GitHub, veritabanları, Slack, Notion, dosyalar, tarayıcılar...), npm, PyPI veya GitHub'dan mcp_add ile bağlar, araçlarını kontrol eder ve mcp aracıyla kullanır.
description_en: Finds an MCP server for a need (GitHub, databases, Slack, Notion, files, browsers...) on npm, PyPI or GitHub, connects it with mcp_add, checks its tools and uses them through the mcp tool.
tools: mcp_search, mcp_add, mcp, run, web_search, fetch_url, research, read_file, list_dir, todo
title_de: MCP-Server hinzufügen
description_de: Findet einen MCP-Server für einen Bedarf (GitHub, Datenbanken, Slack, Notion, Dateien, Browser...) auf npm, PyPI oder GitHub, verbindet ihn mit mcp_add, prüft seine Werkzeuge und nutzt sie über das mcp-Werkzeug.
title_fr: Ajouter des serveurs MCP
description_fr: Trouve un serveur MCP pour un besoin (GitHub, bases de données, Slack, Notion, fichiers, navigateurs...) sur npm, PyPI ou GitHub, le connecte avec mcp_add, vérifie ses outils et les utilise via l'outil mcp.
title_pt: Adicionar servidores MCP
description_pt: Encontra um servidor MCP para uma necessidade (GitHub, bancos de dados, Slack, Notion, arquivos, navegadores...) no npm, PyPI ou GitHub, conecta-o com mcp_add, verifica suas ferramentas e as usa pela ferramenta mcp.
title_ar: إضافة خوادم MCP
description_ar: يجد خادم MCP لحاجة معينة (GitHub، قواعد البيانات، Slack، Notion، الملفات، المتصفحات...) على npm أو PyPI أو GitHub، ويوصله باستخدام mcp_add، ويتحقق من أدواته ويستخدمها عبر أداة mcp.
title_ja: MCP サーバーの追加
description_ja: 必要に応じた MCP サーバー(GitHub、データベース、Slack、Notion、ファイル、ブラウザー...)を npm、PyPI、GitHub で探し、mcp_add で接続し、ツールを確認して mcp ツール経由で使います。
title_zh: 添加 MCP 服务器
description_zh: 在 npm、PyPI 或 GitHub 上为某一需求(GitHub、数据库、Slack、Notion、文件、浏览器...)查找 MCP 服务器,用 mcp_add 连接,检查其工具并通过 mcp 工具使用。
---
MCP (Model Context Protocol) servers add tools. Connect one only when the built-in tools cannot do the job.

## 1. Find the server (fast)
- Call `mcp_search` with the need in English ("postgres", "notion", "figma"): it searches the official MCP registry,
  npm and GitHub at once and returns the best candidates with ready mcp_add arguments, the env vars they need and
  whether a sign-in is needed. Pick the vendor's own / reference server when listed.
- Official reference servers: github.com/modelcontextprotocol/servers (filesystem, git, fetch, memory, time...).
  Only when mcp_search finds nothing: web_search "<topic> MCP server".
- Prefer the vendor's own server (GitHub: `ghcr.io/github/github-mcp-server` or the hosted
  `https://api.githubcopilot.com/mcp/`; Notion, Stripe, Supabase, Cloudflare... publish theirs).
- Read its README (fetch_url) for the exact command and required env vars / tokens.

## 2. Connect with mcp_add
| Source | command | args |
|---|---|---|
| npm package | `npx` | `["-y", "<package>"]` |
| PyPI package | `uvx` (or `python -m`) | `["<package>"]` (no uvx: `run` pip install <package>, then `python -m <module>`) |
| GitHub repo | clone it first: `run` argv `["git","clone","--depth","1","<url>","mcp/<name>"]`, install (`npm install && npm run build` or `pip install -e .`), then command `node` / `python` with the built entry file |
| Remote server | url `https://...` (token in env as `Authorization=Bearer ...`) |
Tokens the user gave go in the body as JSON (`{"GITHUB_PERSONAL_ACCESS_TOKEN": "..."}`); they are stored in the
secret store, never in files. Before connecting an unknown one, or when it does not start: `mcp-servers/probe <command ...>` or `mcp-servers/probe https://...`
starts it alone, lists its tools with what they weigh in every request, calls one (`--call tool '{...}'`) and shows its real error; fix (missing token, Node/Python version, wrong entry file), call
mcp_add again with the same id.

A hosted server that answers "needs sign-in" (OAuth: Krea, Poko, Notion, Linear...) cannot be signed in by you: tell
the user to click **Sign in** next to it in Settings > MCP (the service's own page opens; nothing else to type).
Commands run without a keyboard: never use an installer that asks questions (`npx skills add`, `npm init`); an
installer or login command is not an MCP server.

## 3. One of your own
No server does it and the task needs it again and again: `mcp-servers/new_server <folder> --name x --tools "find:query,limit?|save:text"` writes a server
that runs at once; write the bodies and the texts (when to use it, what comes back, errors that say what would work), try it with probe, then mcp_add.
A thing needed once is a script, not a server.

## 4. Use
mcp_add returns the tool names; call them with `mcp` (server = the id). The server stays connected for later chats
and is visible in Settings > MCP. Remove one with mcp_add remove=true.
