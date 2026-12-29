"""AI IQ 300 as an MCP server (2026-12-17): other programs on this computer (Claude Desktop, Claude Code, Codex CLI,
Cursor, VS Code, Gemini CLI, any MCP client) use this app's tools at http://127.0.0.1:<port>/mcp.

Transport: MCP Streamable HTTP, JSON-RPC 2.0 over POST, a JSON answer per request; a call that takes longer answers as
server-sent events (how far it is, then the answer), and one that takes very long goes on and is fetched with task_result. Methods: initialize, ping, tools/list, tools/call (and the notifications, answered 202).
Security: off until the user switches it on; this computer only (loopback, never the remote-control port or the tunnel,
a browser's foreign Origin is refused); a Bearer token of its own, kept with the app's secrets and renewable.
The tools run in one folder of the user's choice with the app's own guards, at the access level chosen in Settings > MCP:
read (looking up only), auto (files in the folder; commands the app judges risky are refused) or full. Nobody sits at an
approval card for an outside caller, so an operation that would ask the user is refused instead of waiting.

The tools are the same ones the subscription agents get through agent_bridge (minus those that need a chat task of
their own), described by the same schemas.
"""
from __future__ import annotations

import asyncio
import hmac
import logging
import re
import secrets
import time
from collections import deque
from pathlib import Path

from . import mcp_icons, mcp_live, mcp_prefs, mcp_spaces, mcp_texts, mcp_view
from .agents.prompts import BUILD
from .config import DATA_DIR, get_secret, load_settings, redact, save_settings, set_secret
from .events import bus

log = logging.getLogger("aiiq.mcp")
SECRET = "mcp_server_token"
NAME = "aiiq-300"  # the server's name in the clients' configurations
PROTOCOLS = ("2025-11-25", "2025-06-18", "2025-03-26", "2024-11-05")
ACCESS = ("read", "auto", "full")
# Looking up only: nothing on disk or elsewhere changes
READ_TOOLS = {"show_progress", "task_result", "open_folder", "send_file", "health_check", "app_settings", "list_models", "model_performance", "read_file", "read_document", "list_dir", "search_code", "symbols", "impact", "web_search", "fetch_url",
              "research", "system_info", "hardware_info", "software_info", "mobile_info", "recall", "inspect_media",
              "mcp_search", "places", "use_skill"}
# Hand work to models, which then use this connection's tools themselves. At the read level too: they get READ_TOOLS.
ASKING = {"ask_model", "ask_models", "team"}
LOOKS_ONLY = READ_TOOLS | {"browser_snapshot", "browser_find"}  # marked read-only for the client; the read level itself has no browser
CARD_TOOLS = ASKING | {"external_agent"}  # models at work for a while: the user always gets to see them
LOOKS = READ_TOOLS | {"remember", "process", "stop", "mcp"}  # one of these alone is no task to follow on a card
# Tools that work only inside one of the app's own chat tasks (its task list, its tool groups, its browser hand-over to
# the user), or that would let a caller reach other MCP servers' secrets-backed tools blindly
NEEDS_TASK = {"need_tools", "todo", "browser_handoff", "save_catalog", "mcp_add",
              "my_location"}  # the user's location is never handed to an outside program

# Tool groups as Settings > MCP shows them (and the MCP annotations clients use to judge a call)
GROUPS = {
    "files": ["read_file", "write_file", "edit_file", "delete_file", "list_dir", "search_code", "symbols", "impact",
              "read_document", "send_file", "open_folder", "show_progress", "task_result"],
    "commands": ["run", "start", "stop", "process"],
    "web": ["web_search", "fetch_url", "research", "places", "browser_check", "web_screenshot", "look_over", "stock_photo"],
    "browser": [],  # every browser_* tool
    "documents": ["make_doc", "doc_template", "render_diagram"],
    "media": ["inspect_media", "generate_image", "edit_video", "animate_image", "generate_video", "speech_to_text",
              "text_to_speech", "sound_effect"],
    "system": ["app_settings", "health_check", "system_info", "hardware_info", "software_info", "mobile_info", "mobile_env", "wsl_env"],
    "agents": ["list_models", "model_performance", "ask_model", "ask_models", "team", "external_agent"],
    "social": ["social"],
    "memory": ["remember", "recall", "use_skill"],
    "mcp": ["mcp", "mcp_search"],
}
# google, mcp, office and doc_template can delete too (Glama found their texts and these marks at odds, 2026-12-29)
DESTRUCTIVE = {"external_agent", "delete_file", "run", "start", "stop", "process", "edit_video", "wsl_env", "mobile_env",
               "google", "mcp", "office", "doc_template"}
OPEN_WORLD = {"web_search", "fetch_url", "research", "places", "browser_check", "web_screenshot", "stock_photo", "mcp", "social", "google",
              "mcp_search", "ask_model", "ask_models", "team", "external_agent", "generate_image", "generate_video", "animate_image", "sound_effect"}


def group_of(name: str) -> str:
    if name.startswith("browser_"):
        return "browser"
    return next((g for g, names in GROUPS.items() if name in names), "other")


LOG: deque = deque(maxlen=60)  # the latest calls, shown in Settings > MCP
CALLS = DATA_DIR / "logs" / "mcp-calls.jsonl"  # the same calls with why one failed, also after a restart
_sessions: dict[str, dict] = {}  # Mcp-Session-Id -> {client, version, at, last, calls}


# the names clients give themselves in initialize, as people know them
CLIENT_NAMES = {"claude-ai": "Claude Desktop", "claude-code": "Claude Code", "codex-mcp-client": "Codex",
                "codex_cli_rs": "Codex", "cursor-vscode": "Cursor", "visual studio code": "VS Code",
                "vscode-agent-host": "VS Code", "github-copilot-developer": "VS Code",
                "windsurf-client": "Windsurf", "gemini-cli-mcp-client": "Gemini CLI"}


_local = {"base": ""}  # http://127.0.0.1:<port>/connect, told by main.py with each call from this computer


def card_base(via: str) -> str:
    """Where the links of the cards lead: the internet address, or the app itself for a program on this computer."""
    from . import aiiq_connect
    return aiiq_connect.file_base() if via else _local["base"]


INTERNET = "ngrok"  # how a call arrived: over the secret internet address (aiiq_connect.py), not from this computer

# These draw a tool's card while the tool works, so asking a model opens the live card by itself there (VS Code's own code,
# 2026-12-20). Claude draws it after the call; there and everywhere else gate() holds the work back until a card is open.
SELF_CARDS = {"VS Code", "Cursor"}
WITH_CARDS = {"Claude Desktop", "VS Code", "Cursor"}  # show cards; not every version of them says so when it connects


def client_label(name: str) -> str:
    if name.startswith("local-agent-mode-"):  # Claude Desktop's own name for its Cowork and Code sessions
        return "Claude Desktop"
    return CLIENT_NAMES.get(name.lower(), name) if name else "?"


def _log(row: dict) -> None:
    import json
    LOG.appendleft(row)
    try:
        CALLS.parent.mkdir(parents=True, exist_ok=True)
        if CALLS.is_file() and CALLS.stat().st_size > 1_000_000:
            keep = CALLS.read_text(encoding="utf-8").splitlines()[-1000:]
            CALLS.write_text("\n".join(keep) + "\n", encoding="utf-8")
        with CALLS.open("a", encoding="utf-8") as f:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
    except OSError:
        pass


def _read_log() -> None:
    """The calls of before the restart (2026-12-19: why five of Duet's calls had failed was gone with the process)."""
    import json
    try:
        lines = CALLS.read_text(encoding="utf-8").splitlines()[-60:]
    except OSError:
        return
    for ln in lines:
        try:
            LOG.appendleft(json.loads(ln))
        except ValueError:
            continue


_read_log()


def clients_seen(within: float = 86400) -> list[dict]:
    """One row per program (a program opens a new session each time it starts or checks its servers). last: any message,
    also the pings and checks an open program sends on its own; used: its last tool call, which is what the screen shows
    (2026-12-20: Codex and VS Code said "just now" while nobody used them)."""
    now, rows = time.time(), {}
    logged: dict[str, float] = {}  # calls of before a restart are known from the log only
    for row in list(LOG):
        logged[row.get("client") or ""] = max(logged.get(row.get("client") or "", 0), row.get("at") or 0)
    for s in list(_sessions.values()):
        last = s.get("last") or s.get("at") or 0
        if now - last >= within:
            continue
        # what Claude sends over the internet address is the one Claude account: its parts (chat, Duet, Code...) name
        # themselves differently and looked like four programs (2026-12-19). Codex and others stay what they are.
        raw = s.get("client") or ""
        part = client_label(raw)
        account = bool(s.get("via")) and mcp_spaces.claude_account(raw)
        key = "via:" + s["via"] if account else part
        used = max(s.get("used") or 0, logged.get(f"{part} ({s['via']})" if s.get("via") else part, 0))
        r = rows.setdefault(key, {"client": key, "version": "", "since": s.get("at"), "last": 0, "used": 0, "calls": 0, "listed": 0,
                                  "sessions": 0, "parts": {}, **({"via": s["via"]} if account else {})})
        if True:  # noqa: SIM108 - one block
            q = r["parts"].setdefault(part if account else raw, {"client": part if account else raw, "version": "", "last": 0, "used": 0, "calls": 0, "listed": 0})
            q["used"] = max(q["used"], used)
            q["calls"] += s.get("calls", 0)
            q["listed"] = max(q["listed"], s.get("listed", 0))
            if last >= q["last"]:
                q["last"], q["version"] = last, s.get("version") or q["version"]
        r["used"] = max(r["used"], used)
        r["calls"] += s.get("calls", 0)
        r["listed"] = max(r["listed"], s.get("listed", 0))
        r["sessions"] += 1
        if last >= r["last"]:
            r["last"], r["version"] = last, s.get("version") or r["version"]
        r["since"] = min(r["since"] or last, s.get("at") or last)
    for r in rows.values():
        parts = sorted(r.pop("parts").values(), key=lambda x: -x["last"])
        if r.get("via") or len(parts) > 1:
            r["version"], r["parts"] = "", parts
    return sorted(rows.values(), key=lambda x: -x["last"])


def cfg() -> dict:
    c = dict(load_settings().get("mcp_server") or {})
    c.setdefault("enabled", False)
    c["access"] = c.get("access") if c.get("access") in ACCESS else "read"
    c["root"] = str(c.get("root") or DATA_DIR / "mcp-workspace")
    return c


def token(create: bool = True) -> str:
    tok = get_secret(SECRET) or ""
    if not tok and create:
        tok = "aiiq_" + secrets.token_urlsafe(32)
        set_secret(SECRET, tok)
    return tok


def renew_token() -> str:
    set_secret(SECRET, None)
    return token()


def end_session(session_id: str) -> None:
    _sessions.pop(session_id, None)


def tool_names(access: str | None = None) -> list[str]:
    from . import agent_bridge
    access = access or cfg()["access"]
    names = [n for n in agent_bridge.offered() if n not in NEEDS_TASK]
    names = [n for n in names if n in READ_TOOLS | ASKING] if access == "read" else names
    return [n for n in names if n not in OWN_TOOLS] + list(OWN_TOOLS)  # this server's own tools, each once (look_over is also an app tool: finding 1427)


def grant(access: str) -> frozenset:
    """The tools of a connection, as the models it asks get them: all of it, but not the tools that hand work on (a model
    asking models that ask models would never end) and those that serve the program itself."""
    from .tools.registry import TOOLS
    return frozenset(n for n in tool_names(access) if n in TOOLS and n not in ASKING)


def _skills_note() -> str:
    """An outside program has no app prompt with the list of skills: the tool's own description carries it."""
    from .agents import catalog
    return "\nThe skills now:\n" + "\n".join(f"- {x}" for x in catalog.skill_list(width=80))


def _pool_note() -> str:
    """The models ask_model / team can reach now (2026-12-18): an outside program has no app prompt that lists them,
    so it could not name one the user asked for."""
    from . import external_agents as ext
    from .cli_agents import REGISTRY
    from .llm import modelstats, router
    try:
        pool, agents = router.pool(), ext.enabled()
    except Exception:  # noqa: BLE001
        return ""

    def row(name: str, tags: list, grades: str) -> str:
        return f"- {name}" + (f" ({', '.join(tags)})" if tags else "") + (f" - measured: {grades}" if grades else "")
    out = ["\nMulti-model pool now (give one as model / a member's agent, by id or words of it):",
           *(row(e["model"], e["tags"], modelstats.brief(e["model"])) for e in pool[:20])] if pool else [
        "\nThe multi-model pool is off or empty now: the user turns it on in Settings > Multi-model."]
    if agents:
        cfg_a = ext._cfg()
        out += ["Coding agents, named the same way:",
                *(row(a, [], modelstats.brief(f"{REGISTRY[a].pid}:{(cfg_a.get(a) or {}).get('model') or ''}")
                      or modelstats.brief("", REGISTRY[a].pid)) for a in agents)]
    if any("measured: " in x for x in out):
        out.append("measured = how well its work of that kind held up here (0-100): give each kind of work to the better one. "
                   "More: model_performance.")
    return "\n".join(out)


# 2026-12-18 ("a tool to reach the model pool and pick the model it wants", then Codex's own list: parallel
# hand-out, token / quota numbers, models reviewing each other's work, a health check). The app's own models have
# all this in their prompt and in the team tool; the parallel call is specific to the server.
_FOLDER = {"type": "string", "description": "Conversation folder, when not the open one"}
CARD_FIRST = "Open the live card with show_progress before it: the user then sees the models at work. "
CARD_OWN = "It shows the user its live card by itself. "
OWN_TOOLS = {
    "open_folder": {
        "name": "open_folder", "title": "Open folder",
        "description": "The folder of this conversation on the user's computer. Call it once before the first file of a "
                       "conversation, with a short name for the work in the user's language (\"Telegram page\"): all file "
                       "tools, commands and documents then work in it and relative paths start there. Give the same name to "
                       "go on with earlier work. Without a name: the folders of earlier conversations. One folder per "
                       "conversation, with subfolders inside it for parts, tests and results.",
        "inputSchema": {"type": "object", "properties": {
            "name": {"type": "string", "description": "Short name of the work; empty = list the folders"}}},
        "annotations": {"readOnlyHint": True, "destructiveHint": False, "openWorldHint": False}},
    "show_progress": {
        "name": "show_progress", "title": "Show progress",
        "description": "Opens a live card for the user: every step of this conversation's work appears in it as it happens "
                       "(research, commands, what the asked models do, files made) and the files can be opened there. Call it "
                       "FIRST, once, for every task that needs more than two tool calls, also for a new task in the same "
                       "conversation. When the answer has a link, give it to the user at once, before the next step.",
        "inputSchema": {"type": "object", "properties": {
            "title": {"type": "string", "description": "The task in a few words, in the user's language"},
            "earlier": {"type": "boolean", "description": "Decide from the user's last message. true: they want to see work that is "
                        "already done (\"show its steps too\", \"show the card\"): the card shows it and nothing is run again. false: "
                        "new work begins"},
            "folder": {"type": "string", "description": "Conversation folder to work in, as in open_folder: a short name, not a path"}},
            "required": ["title", "earlier"]},
        "annotations": {"readOnlyHint": True, "destructiveHint": False, "openWorldHint": False}},
    "task_result": {
        "name": "task_result", "title": "Task result",
        "description": "The answer of a tool call that was still working when its time was over: such a call says so and gives "
                       "an id. Waits for it; call it again while it says the work goes on. id=\"done\" ends the live card of "
                       "show_progress: call it once, when the whole task is finished, right before your last answer.",
        "inputSchema": {"type": "object", "properties": {"id": {"type": "string", "description": "The id the unfinished call gave, or done"}}, "required": ["id"]},
        "annotations": {"readOnlyHint": True, "destructiveHint": False, "openWorldHint": False}},
    "send_file": {
        "name": "send_file", "title": "Send file",
        "description": "Hand finished files from the user's computer to the user. Call it once at the end with every file they asked for, also "
                       "those made with write_file and those that were there before; to read a file yourself use read_file or read_document.\n"
                       "Pictures come back as images, every file with its full path and, over the internet, with a download link. Programs that "
                       "can show files present them in the chat with a preview. Files that do not exist are named and the others are still "
                       "sent. The files themselves are not changed.",
        "inputSchema": {"type": "object", "properties": {
            "paths": {"type": "array", "minItems": 1, "maxItems": 12, "items": {"type": "string"},
                      "description": "Files, relative to the conversation's folder; a folder is sent as one .zip"},
            "folder": _FOLDER}, "required": ["paths"]},
        "annotations": {"readOnlyHint": True, "destructiveHint": False, "openWorldHint": False}},
    "look_over": {
        "name": "look_over", "title": "Look over pages and screens",
        "description": "Call it before you hand over a web site or an Android app you made or changed in the conversation's folder. The app "
                       "opens every page the site links to in a real browser on a copy (a computer, a tablet, a phone), sends its forms once, or goes "
                       "through every screen of the built APK on the running emulator; with see=true a model that sees also judges the pictures. You get the "
                       "errors with file and line, what is measured wrong on the pages, what looks wrong with the change it needs, and the pictures. Put all of that right in one go, that is the last revision. "
                       "For a single page, or a site that is not yours, use browser_check.",
        "inputSchema": {"type": "object", "properties": {
            "goal": {"type": "string", "description": "What the site or app is for and what the user asked for, in a few sentences"},
            "see": {"type": "string", "enum": ["true", "false"], "description": "true: a model that sees also judges the pictures (slower)"},
            "folder": _FOLDER}, "required": ["goal"]},
        "annotations": {"readOnlyHint": False, "destructiveHint": False, "openWorldHint": False}},
    "model_performance": {
        "name": "model_performance", "title": "Model performance",
        "description": "How well each model and coding agent of this computer has really worked, measured by the app: a grade per kind "
                       "of work (code, tests, review, research, writing...), its record as a member of a team (parts finished, passed a "
                       "check, had to be repaired), speed. Call it before you hand out work with team or ask_models and give each part "
                       "to the model with the better grade for its kind. Quota and availability: list_models.",
        "inputSchema": {"type": "object", "properties": {
            "model": {"type": "string", "description": "Only this one (id or words of it); empty = all"},
            "kind": {"type": "string", "description": "Rank for this kind of work only",
                     "enum": ["code", "tests", "review", "research", "analysis", "writing", "translation", "documents", "browser",
                              "media", "commands"]}}},
        "annotations": {"readOnlyHint": True, "destructiveHint": False, "openWorldHint": False}},
    "ask_models": {
        "name": "ask_models", "title": "Ask models in parallel",
        "description": "Hand 1-6 separate, self-contained parts to pool models AT THE SAME TIME (each on a different model when "
                       "the pool has enough), e.g. code on one, research on another, tests on a third. The models do not see each other's work: "
                       "when their files must fit together or one part needs another's result use team, for a single task ask_model. "
                       + CARD_FIRST + "Every model has the "
                       "same tools and the same access as you here: it searches the web, reads pages, reads and writes files in "
                       "the conversation's folder, runs commands and makes documents itself. So give each part its goal and "
                       "let the model do the work; do not do its research for it. Each part: task, optional model (id or words "
                       "of it, from list_models; also an installed local model, codex, claude or agy) and need. Parts that "
                       "write must use different files. review=true: one more pool model, one that "
                       "wrote none of the parts when possible, checks every answer (bugs, wrong results, missing "
                       "cases) and lists fixes. The result gives each answer with the model that wrote it, its tokens "
                       "and its time, then the review and the totals.",
        "inputSchema": {"type": "object", "properties": {
            "parts": {"type": "array", "minItems": 1, "maxItems": 6, "items": {"type": "object", "properties": {
                "title": {"type": "string", "description": "Short name of the part"},
                "task": {"type": "string", "description": "The complete part: goal, file paths, what to answer or make"},
                "model": {"type": "string", "description": "A model (id or words of it); empty = chosen by need"},
                "need": {"type": "string", "enum": ["code", "reasoning", "fast", "vision", "long_context", "writing"]},
                "effort": {"type": "string", "enum": ["off", "low", "medium", "high", "xhigh", "max"],
                           "description": "How long it may think. Only when the user asks for it; empty = the level set for the model"},
                "kind": {"type": "string", "description": "The kind of work, kept in the model's per-kind record",
                         "enum": ["code", "tests", "review", "research", "analysis", "writing", "translation", "other"]}},
                "required": ["task"]}},
            "review": {"type": "boolean", "description": "Another pool model reviews all the answers"},
            "review_model": {"type": "string", "description": "The reviewer (id or words of it); empty = chosen"},
            "folder": _FOLDER},
            "required": ["parts"]},
        "annotations": {"readOnlyHint": False, "destructiveHint": False, "openWorldHint": True}},
}
# What the app's own description says of these is about a chat of the app
DESCRIPTIONS = {
    **mcp_texts.TEXTS,
    "ask_model": "Hand ONE complete task to ONE other model: one of the app's multi-model pool, a model installed on this computer "
                 "(Ollama, llama.cpp) or a coding agent (codex, claude, agy). For several separate tasks at the same time use ask_models, for "
                 "parts of one job that must fit together team, for a coding agent that may only read or works in the background external_agent. "
                 + CARD_FIRST + "It has the same tools and the same access as you "
                 "here and works by itself: it searches the web, reads pages, reads and writes files in the conversation's "
                 "folder, runs commands, makes documents. When the user wants a model to research, write or build something, "
                 "give it the whole task: do not research for it and do not say that it has no tools or no web access. Its "
                 "complete answer comes back with the model's name. model: an id or words of it (e.g. 'nemotron 120b') when "
                 "the user names one; empty = the most available pool model for the need.",
    "team": "A team of 1-6 models on ONE job whose parts must fit together, in the same folder, such as a site with its database and pages. For "
            "separate questions without teamwork use ask_models, for a single task ask_model. " + CARD_FIRST + "Each part is done by its own agent, with the same tools and "
            "the same access as you here (web, files, commands, browser, documents); they can message each other. Parts "
            "run at the same time and every file has one owner: before anybody starts, list in each part's files what it writes, what each "
            "file gives to the others (functions with parameters and result, tables, ids) and which files it uses; [] for a part that writes "
            "none. The app settles what is missing, hands every member its own files with their links and keeps the others out "
            "of them. Nobody waits for common files: gives says what they will hold. after is only for a real result (tests of finished pages): "
            "that part starts the moment the other is done and receives its report and files. Give each part a complete task "
            "and its kind of work. agent: who does it (a model id or words of it, codex, claude or agy); empty = the free "
            "pool model with the best record for the kind. "
            "You get every report with the model that wrote it.",
}


def _use_line(mid_or_prov: str) -> str:
    """'5 h: 12 requests, 48,210 tokens (limit 100 requests) · 7 d: ...' for a model ('prov:model') or a provider."""
    from .llm import router, usage
    lim = (router.multi_settings().get("limits") or {}).get(usage.provider_of(mid_or_prov.rstrip(":") + ":x")) or {}
    out = []
    for name, label in (("5h", "5 h"), ("week", "7 d")):
        w = usage.window(mid_or_prov, name)
        caps = [f"{lim[k]:,} {k.split('_')[0]}" for k in (f"requests_{name}", f"tokens_{name}") if lim.get(k)]
        out.append(f"{label}: {w['requests']} requests, {w['tokens']:,} tokens" + (f" (limit {', '.join(caps)})" if caps else ""))
    return " · ".join(out)


def _perf(st: dict | None) -> str:
    """A model's track record (Settings > Models) in one line: tasks, success, time to first token, a turn's time,
    output speed, the last error."""
    if not st or not st.get("tasks"):
        return "no record yet"
    bits = [f"{st['tasks']} tasks, {st.get('ok', 0)} ok" + (f", {st['failed']} failed" if st.get("failed") else "")
            + (f", {st['partial']} unfinished" if st.get("partial") else "")]
    if st.get("first_ms"):
        bits.append(f"first token {st['first_ms'] / 1000:.1f} s")
    if st.get("turn_ms"):
        bits.append(f"a turn {st['turn_ms'] / 1000:.1f} s")
    if st.get("tps"):
        bits.append(f"{st['tps']:.0f} tokens/s")
    if st.get("last"):
        bits.append("last used " + time.strftime("%Y-%m-%d %H:%M", time.localtime(st["last"])))
    if st.get("failed") and st.get("last_error"):
        bits.append(f"last error: {str(st['last_error'])[:100]}")
    line = ", ".join(bits)
    if kinds := st.get("kinds"):  # per kind of work: code, tests, review... (the team lead's question)
        per = []
        for k, v in sorted(kinds.items(), key=lambda kv: -kv[1].get("tasks", 0)):
            ok_pct = round(100 * v.get("ok", 0) / v["tasks"]) if v.get("tasks") else 0
            per.append(f"{k} {v.get('tasks', 0)}x {ok_pct}% ok" + (f" grade {v['grade']}" if v.get("grade") is not None else "") + (f" {v['turn_ms'] / 1000:.1f} s" if v.get("turn_ms") else "")
                       + (f" {v['tps']:.0f} t/s" if v.get("tps") else ""))
        line += "; by kind: " + ", ".join(per)
    return line


async def list_models() -> str:
    from . import external_agents as ext
    from .cli_agents import REGISTRY
    from .llm import modelstats, router
    stats = modelstats.all_stats()
    shown: set[str] = set()
    pool = router.pool()
    lines = []
    if pool:
        lines.append("Multi-model pool (ask_model / ask_models model=..., team agent=..., or empty to let the app pick by "
                     "need). Each of them works with the same tools and access as this connection: web, files, commands, documents:")
        for e in pool:
            ok, why = router.availability(e["model"])
            try:
                info = await asyncio.wait_for(router.context_info(e["model"]), 5)
            except Exception:  # noqa: BLE001
                info = {}
            bits = ["usable now" if ok else f"not usable now: {why}"]
            if info.get("max"):
                bits.append(f"context {int(info['max']):,} tokens")
            if info.get("vision") or "vision" in e["tags"]:
                bits.append("reads images")
            lines.append(f"- {e['model']}" + (f" [{', '.join(e['tags'])}]" if e["tags"] else "") + " - " + ", ".join(bits))
            lines.append(f"  used: {_use_line(e['model'])}")
            lines.append(f"  performance: {_perf(stats.get(e['model']))}")
            shown.add(e["model"])
    else:
        lines.append("The multi-model pool is off or empty: the user turns it on in AI IQ 300, Settings > Models > "
                     "Multi-model. Until then ask_model / ask_models / team work only with a local model or coding agent "
                     "named below.")
    agents = ext.enabled()
    if agents:
        cfg_a = ext._cfg()
        lines.append("Coding agents on this computer (external_agent agent=..., or as model / agent in ask_model, ask_models, "
                     "team; they get this connection's tools too):")
        for a in agents:
            model = (cfg_a.get(a) or {}).get("model") or ""
            key = f"{REGISTRY[a].pid}:{model}" if model else ""
            mine = [k for k in stats if k.startswith(REGISTRY[a].pid + ":")]
            lines.append(f"- {a} = {ext.NAMES[a]}, model {model or 'its default'}")
            for k in ([key] if key in stats else []) + [k for k in mine if k != key]:
                lines.append(f"  performance ({k.split(':', 1)[1]}): {_perf(stats[k])}")
                shown.add(k)
    providers = load_settings()["providers"]
    rest = sorted((k for k in stats if k not in shown and stats[k].get("tasks")), key=lambda k: -(stats[k].get("last") or 0))
    if rest:  # the main models the user chats with: local (Ollama, llama.cpp) and cloud, as the app measured them
        lines.append("Other models' performance in this app (main chat models; of these the installed local ones can be named "
                     "in ask_model / ask_models / team, a cloud model only when it is in the pool):")
        for k in rest[:20]:
            prov = providers.get(k.partition(":")[0]) or {}
            kind = "CLI" if k.split(":", 1)[0] in modelstats.CLI_PREFIXES else ("local" if prov.get("local") else "cloud")
            lines.append(f"- {k} ({kind}): {_perf(stats[k])}")
    local = {k: v for k, v in providers.items() if v.get("local") and router.usable(k, v)}
    for pid, v in local.items():  # installed local models, measured or not (they run on this computer's CPU/GPU)
        try:
            got = await asyncio.wait_for(router.models_for(pid), 5)
        except Exception:  # noqa: BLE001
            got = {}
        names = [m.get("id") or m.get("name") for m in (got.get("models") or []) if isinstance(m, dict)]
        names = [n for n in names if n and f"{pid}:{n}" not in shown and f"{pid}:{n}" not in rest[:20]]
        if names:
            lines.append(f"Local models installed in {v.get('name', pid)} (name one in ask_model / ask_models / team; they run on "
                         "this computer and are slower):")
            lines += [f"- {pid}:{n}: {_perf(stats.get(f'{pid}:{n}'))}" for n in names[:20]]
    lines.append("Performance is the app's own measure over real tasks (Settings > Models): first token and turn time "
                 "are averages that follow recent use; tokens/s is output speed while writing.")
    return "\n".join(lines)


async def ask_models(ctx, arguments: dict) -> tuple[bool, str, str]:
    """The parts at the same time, each reserved its own pool model first (so two parts do not land on one model while
    others are free), then the optional review. (ok, text, the models used for the log)."""
    from .agents.team import named as find_named, run_alone
    from .llm import router
    parts = [p for p in (arguments.get("parts") or []) if isinstance(p, dict) and str(p.get("task") or "").strip()][:6]
    if not parts:
        return False, "parts is empty: give 1-6 parts, each with a task.", ""
    if not router.pool() and not all(str(p.get("model") or "").strip() for p in parts):
        return False, ("The multi-model pool is off or empty: the user turns it on in AI IQ 300, Settings > Models > "
                       "Multi-model. Without it every part needs the name of a local model or a coding agent."), ""
    taken: set[str] = set()
    chosen: list[str] = []
    for p in parts:  # the named ones first, then the rest spread over the models still free
        mid, why = await find_named(p["model"], ctx) if str(p.get("model") or "").strip() else ("", "")
        if why:
            return False, f"{p.get('title') or p['model']}: {why}. Name another model or leave it empty.", ""
        chosen.append(mid)
        taken |= {mid} if mid else set()
    for i, p in enumerate(parts):
        if str(p.get("model") or "").strip():
            continue
        mid, _ = await router.pick(p.get("need") or None, len(str(p["task"])) // 3 + 2000, exclude=taken, kind=str(p.get("kind") or ""))
        chosen[i] = mid or ""
        taken |= {mid} if mid else set()
    t0 = time.monotonic()

    # a model that was not named by the caller and fails hands its part to the next free one by itself
    results = await run_alone(ctx, [{"task": str(p["task"]), "title": str(p.get("title") or f"#{i + 1}"), "model": chosen[i], "effort": str(p.get("effort") or ""),
                                     "only": bool(str(p.get("model") or "").strip()), "need": p.get("need") or None,
                                     "kind": str(p.get("kind") or "")} for i, p in enumerate(parts)])
    out, used = [], []
    tok_in = tok_out = 0
    for i, (p, r) in enumerate(zip(parts, results, strict=True), 1):
        title = str(p.get("title") or f"Part {i}")
        out.append(f"## {i}. {title}\n{r.output}")
        if r.ok:
            used.append(r.data.get("model") or "")
            tok_in += int(r.data.get("input") or 0)
            tok_out += int(r.data.get("output") or 0)
    if arguments.get("review") and any(r.ok for r in results):
        answers = "\n\n".join(f"### Part {i}: {p.get('title') or ''}\nTask:\n{p['task']}\n\nAnswer ({r.data.get('model')}):\n"
                              f"{r.output}" for i, (p, r) in enumerate(zip(parts, results, strict=True), 1) if r.ok)
        reviewer = str(arguments.get("review_model") or "").strip()
        rid, why = await find_named(reviewer, ctx) if reviewer else ("", "")
        if not rid:  # one that wrote none of the parts, when there is one
            rid = (await router.pick("reasoning", len(answers) // 3 + 4000, exclude=set(used)))[0] or ""
        [rev] = await run_alone(ctx, [{
            "task": answers + (f"\n\n(Wanted reviewer not available: {why})" if why else ""), "title": "Review", "model": rid,
            "only": bool(reviewer and not why), "need": "reasoning", "kind": "review",
            "system": "You review answers that other AI models wrote for the tasks given. Check them: open the files they name, "
                      "run what can be run, look up doubtful facts with your tools. For each part: the concrete problems "
                      "(bugs, wrong results, unhandled cases, claims that are not true) with the fix, or 'no problems found'. "
                      "Be specific and short; do not change their files and do not rewrite answers that are right."}])
        out.append(f"## Review\n{rev.output}")
        if rev.ok:
            used.append("review " + str(rev.data.get("model") or ""))
            tok_in += int(rev.data.get("input") or 0)
            tok_out += int(rev.data.get("output") or 0)
    done = sum(r.ok for r in results)
    out.append(f"## Totals\n{done} of {len(parts)} parts answered · {tok_in:,} in / {tok_out:,} out tokens · "
               f"{time.monotonic() - t0:.1f} s (parts ran at the same time)")
    return done > 0, "\n\n".join(out), ", ".join(dict.fromkeys(m for m in used if m))


async def health_check(fields=None, compact=False, access: str = "") -> str:
    import shutil

    import httpx

    from . import external_agents as ext
    from . import mcp_client
    from .config import VERSION
    from .llm import router, usage
    from .tools import info_fields
    selected, compact, unknown = info_fields.options({"fields": fields, "compact": compact}, info_fields.HEALTH)
    wanted = set(info_fields.HEALTH) if selected is None else selected
    default = selected is None and not compact
    lines, data = [], {}
    if wanted & {"app", "version", "access", "workspace", "disk"}:
        c = cfg()
        c["access"] = access or c["access"]  # the internet address has a level of its own
        if default:
            lines.append(f"AI IQ 300 {VERSION} · MCP access: {c['access']} · workspace: {c['root']}")
        else:
            for k, v in (("app", "AI IQ 300"), ("version", VERSION), ("access", c["access"]), ("workspace", c["root"])):
                if k in wanted:
                    data[k] = v
    if "disk" in wanted:
        try:
            free = shutil.disk_usage(Path(c["root"]) if Path(c["root"]).exists() else DATA_DIR).free
            if default:
                lines.append(f"Free disk space there: {free / 1e9:.1f} GB")
            else:
                data["disk"] = f"{free / 1e9:.1f} GB"
        except OSError:
            pass

    async def reach(url: str) -> str:
        try:
            async with httpx.AsyncClient(timeout=3) as cl:
                await cl.get(url.rstrip("/"))
            return "reachable"
        except Exception as e:  # noqa: BLE001
            return f"NOT reachable ({type(e).__name__})"

    if "providers" in wanted:
        providers = load_settings()["providers"]
        usable = {k: v for k, v in providers.items() if router.usable(k, v)}
        if default:
            lines.append("AI providers:" if usable else "AI providers: none set up (Settings > Models).")
        else:
            data["providers"] = {}
        for k, v in usable.items():
            st = await reach(v.get("base_url") or "") if v.get("local") and v.get("base_url") else ""
            cds = [f"{m} until {time.strftime('%H:%M', time.localtime(d['until']))} ({d.get('code')})"
                   for m, d in (usage._load().get("cooldowns") or {}).items()
                   if (m == f"{k}:*" or m.startswith(k + ":")) and d.get("until", 0) > time.time()]
            status = (f"{v.get('name', k)} ({'local' if v.get('local') else 'cloud'})" + (f", server {st}" if st else "")
                      + (f", cooling down: {'; '.join(cds)}" if cds else ", no cooldown")
                      + ("" if v.get("local") else f" · used {_use_line(k + ':')}"))
            if default:
                lines.append("- " + status)
            else:
                data["providers"][k] = status
    if "pool" in wanted:
        models = []
        for entry in router.pool():
            model = entry["model"]
            ok, reason = router.availability(model)
            models.append(f"{model} ({'ok' if ok else reason})")
        if default:
            lines.append("Model pool: " + (", ".join(models) or "off or empty."))
        else:
            data["pool"] = models
    st = mcp_client.status() if "mcp" in wanted else {}
    if st or ("mcp" in wanted and not default):
        on = [k for k, s in st.items() if s["enabled"]]
        run = [k for k in on if st[k]["running"]]
        bad = [f"{k} ({str(st[k]['error'])[:80]})" for k in on if not st[k]["running"] and st[k]["error"]]
        # the app starts a server the first time a tool of it is needed: not started yet is not an error
        if default:
            lines.append(f"Connected MCP servers: {len(on)} switched on, {len(run)} running, "
                         f"{len(on) - len(run) - len(bad)} start when first used"
                         + (f"; with an error: {', '.join(bad)}" if bad else ""))
        else:
            data["mcp"] = {"enabled": len(on), "running": len(run), "pending": len(on) - len(run) - len(bad),
                           "errors": bad}
    if "agents" in wanted:
        agents = ext.enabled()
        if default:
            lines.append("Coding agents: " + (", ".join(ext.NAMES[a] for a in agents) if agents else "none switched on"))
        else:
            data["agents"] = [ext.NAMES[a] for a in agents]
    if default:
        return "\n".join(lines)
    return info_fields.render(data, compact, info_fields.HEALTH, unknown)


def schemas(access: str | None = None, cards: bool = False, own_card: bool = False) -> list[dict]:
    """The tools in MCP form: whole descriptions (an outside client has no app prompt that explains them) and the
    standard annotations (read-only, destructive, open world) a client uses to decide what to confirm."""
    from .agent_bridge import _lean
    from .tools.registry import tool_schemas
    reading = (access or cfg()["access"]) == "read"

    def params(s: dict) -> dict:
        if s["name"] in mcp_spaces.FILE_TOOLS:
            s = {**s, "parameters": {**s["parameters"], "properties": {**s["parameters"]["properties"], "folder": _FOLDER}}}
        if s["name"] != "make_doc":
            return s["parameters"]
        # in the app the user picks a template with a chip; an outside program has to know them to choose one
        props = s["parameters"]["properties"]
        return {**s["parameters"], "properties": {**props, "template": {
            **props["template"], "description": _template_note()}}}
    # the title is what the program shows the user, so it is in their language
    out = [{"name": s["name"], "title": mcp_live.label(s["name"]),
             "description": DESCRIPTIONS.get(s["name"], s["description"]) + (_pool_note() if s["name"] in ASKING else _skills_note() if s["name"] == "use_skill" else ""),
             "inputSchema": _lean({"type": "object", **{k: v for k, v in params(s).items() if k != "type"}}),
             "annotations": {"readOnlyHint": s["name"] in LOOKS_ONLY or (reading and s["name"] in ASKING),
                             "destructiveHint": s["name"] in DESTRUCTIVE or (not reading and s["name"] in ASKING),
                             "openWorldHint": s["name"] in OPEN_WORLD}}
            for s in tool_schemas(set(tool_names(access)) - set(OWN_TOOLS))] + [  # look_over is both: listed twice, a client saw two tools of one name (finding 1427)
                {**OWN_TOOLS[n], "title": mcp_live.label(n), **({"annotations": {
                    "readOnlyHint": reading, "destructiveHint": not reading, "openWorldHint": True}} if n in ASKING else {})}
                for n in tool_names(access) if n in OWN_TOOLS]
    # MCP Apps: a program that can shows the finished files as cards in the chat, the others ignore _meta
    uri = {**dict.fromkeys(mcp_view.TOOLS, "files"), "show_progress": "live"}
    if own_card:
        uri |= dict.fromkeys(CARD_TOOLS, "live")
        out = [{**t, "description": t["description"].replace(CARD_FIRST, CARD_OWN)} if t["name"] in CARD_TOOLS else t for t in out]
    return [{**t, "_meta": mcp_view.link(uri[t["name"]])} if t["name"] in uri else t for t in out] + \
        (APP_TOOLS if cards else [])


# What the cards ask for themselves. Programs with cards never offer them to the model ("visibility": ["app"]).
APP_TOOLS = [{"name": n, "title": t, "description": d, "inputSchema": {"type": "object", "properties": {
                  "token": {"type": "string"}, **more}, "required": ["token"]},
              "annotations": {"readOnlyHint": n != "file_save", "destructiveHint": n == "file_save", "openWorldHint": False},
              "_meta": {"ui": {"visibility": ["app"]}}} for n, t, d, more in (
    ("live_view", "Live view", "Used by the live card itself, not by the model.", {"have": {"type": "string"}, "part": {"type": "string"}, "input": {"type": "object"}}),
    ("file_view", "File view", "Used by the file card itself, not by the model.", {"page": {"type": "integer"}, "part": {"type": "string"}}),
    ("file_color", "Code colours", "Used by the file card itself, not by the model.", {"text": {"type": "string"}}),
    ("file_save", "Save file", "Used by the file card itself when the user presses Save, not by the model.",
     {"text": {"type": "string"}, "sha": {"type": "string"}}))]


async def _app_tool(name: str, args: dict, via: str, access: str = "read", who: str = "", session: str = "") -> dict:
    """The token a card was given is its permission: it names one file or one task."""
    from . import mcp_files
    tok, data = str(args.get("token") or ""), None
    if name in ("live_view", "file_view") and (m := re.fullmatch(r"card(\d)", str(args.get("part") or ""))):
        data = mcp_view.card_piece("live" if name == "live_view" else "files", int(m[1]))  # the card brings itself up to date
    elif name in ("live_view", "file_view") and args.get("part") in ("open", "save"):
        data = {"opened": True} if await asyncio.to_thread(_open_own, name, tok, via, args["part"] == "save") else None
    elif name == "live_view" and not tok:
        # the card of a call that is still at work knows what was asked, not yet its token
        data = {"live": got["aiiq/live"]} if (got := _shown.get((session, _asked(args.get("input"))))) else None
    elif name == "live_view":
        data = await asyncio.to_thread(mcp_live.state, tok, Path(cfg()["root"]), card_base(via))
        if data:
            data = {**mcp_live.changed(data, str(args.get("have") or "")), "card": mcp_view.version("live")}
    elif p := mcp_files.linked(tok):
        from . import mcp_code
        writes = "write_file" in tool_names(access)
        try:
            if name == "file_view":
                data = await asyncio.to_thread(mcp_view.view, p, max(0, int(args.get("page") or 0)), str(args.get("part") or ""))
                if "edit" in data:
                    data["edit"] = data["edit"] and writes
            elif name == "file_color":
                data = {"runs": await asyncio.to_thread(mcp_code.recolor, p.name, str(args.get("text") or "")[:mcp_code.COLOR_MAX])}
            elif not writes or not isinstance(args.get("text"), str) or len(args["text"]) > 2_000_000:
                data = {"why": "access"}
            else:
                why = await asyncio.to_thread(mcp_code.save, p, args["text"], str(args.get("sha") or ""))
                data = {"why": why} if why else {"sha": (await asyncio.to_thread(mcp_code.read, p))[1]["sha"]}
                _log({"at": time.time(), "tool": "write_file", "ok": not why, "ms": 0, "client": client_label(who) if who else "",
                      "what": redact(p.name)[:120], "folder": "", **({"why": why} if why else {})})
        except Exception:  # noqa: BLE001 - a broken file: the card says that it cannot show it
            data = {"why": "error"} if name == "file_save" else {"html": "", "pages": 0}
    return {**_text("ok" if data else "gone", data is not None), **({"structuredContent": data} if data else {})}


def _open_own(name: str, tok: str, via: str, save: bool) -> bool:
    """The user pressed a button of a card whose program opens no page of this computer (Codex): the app opens its own page
    in the browser. Only what the token names, and never for a program that came over the internet."""
    from urllib.parse import quote

    from . import environment, mcp_files
    if via or not _local["base"]:
        return False
    if name == "live_view":
        path = f"/live/{tok}" if mcp_live.state(tok, Path(cfg()["root"])) else ""
    else:
        path = f"/file/{tok}/{quote(p.name)}{'?dl=1' * save}" if (p := mcp_files.linked(tok)) else ""
    try:
        return bool(path) and environment.browse(_local["base"] + path)
    except OSError:  # no browser here (a server without a screen): the card tries the program's own way
        return False


_shown: dict[tuple[str, str], dict] = {}  # (session, what was asked) -> the live card of that call


def _asked(args) -> str:
    import hashlib
    import json
    return hashlib.sha256(json.dumps(args, sort_keys=True, ensure_ascii=False, default=str).encode()).hexdigest()


def _self_card(name: str, args: dict, session: str, via: str) -> dict:
    """2026-12-20: "do not leave it to the model, it must open". The card comes with the call itself; small: only its head, when
    the work it belongs to is shown on a card already."""
    group = args.get("parts") or args.get("members") or []
    title = ", ".join(str(p.get("title") or "") for p in group if isinstance(p, dict) and p.get("title")) if isinstance(group, list) else ""
    title = redact(title or " ".join(str(args.get("title") or args.get("task") or args.get("prompt") or "").split())[:80] or mcp_live.label(name))
    tok, small = mcp_live.attach(session, title)
    base = card_base(via)
    for k in list(_shown)[:-200]:
        _shown.pop(k, None)
    _shown[(session, _asked(args))] = meta = {"aiiq/live": {"token": tok, "url": f"{base}/live/{tok}" if base else "", "small": small},
                                             "aiiq/card": mcp_view.version("live")}
    return meta


async def gate(name: str, session: str, via: str) -> str:
    """Work that the user cannot see does not start: '' or what the program has to do first. One quick look-up needs no card,
    a second step, a model at work and everything that makes or changes something does. The same for every program, here and
    over the internet. It is said once in a conversation; from then on the server opens the card itself ("open"): a program
    that never opens one had two of three calls refused, again and again (2026-12-26)."""
    own = _sessions.get(session) or {}
    if not own.get("client") or own.get("inner") and mcp_live.asking() or name in mcp_live.QUIET | {"send_file", "remember", "recall", "list_models", "model_performance"}:
        return ""
    for wait in (0.8, 0, None):  # show_progress may have been sent together with this call
        if mcp_live.covered(session) or name in LOOKS and not mcp_live.begun(session):
            return ""
        if wait is not None:
            await asyncio.sleep(wait)
    now = time.monotonic()
    if now - own.get("held_at", -9) > 0.5:  # several calls sent together are told once, not three times
        own["held"] = own.get("held", 0) + 1
    own["held_at"] = now
    if own["held"] > 1:
        return "open"
    return ("NOT RUN YET. The user follows all work on a live card, and none is open. Call show_progress with a short title now (a "
            "tool of this same connection, called like this one, not through mcp; when your program loads tools on demand, search "
            f"for it by that name), then call {name} again with the same arguments.")


def _template_note() -> str:
    from .tools import doc_templates as dt
    kinds = {k: ", ".join(t["id"] for t in dt.all_templates(k)) for k in ("pdf", "docx", "pptx", "xlsx")}
    return ("Ready design (layout, cover, fonts, tables): the ID of the one that fits the document, or the one the user "
            "asked for; empty = the general design. doc_template action=list tells more. " +
            ". ".join(f"{k}: {v}" for k, v in kinds.items() if v))


def allowed_request(headers, client_host: str, remote: bool) -> str:
    """'' when the request may use the server, else why not (the answer's message)."""
    if not cfg()["enabled"]:
        return "The AI IQ 300 MCP server is off (Settings > MCP > AI IQ 300 MCP)."
    if remote or headers.get("cf-connecting-ip") or headers.get("x-forwarded-for") or \
            client_host not in ("127.0.0.1", "::1", "localhost"):
        return "The AI IQ 300 MCP server answers programs on this computer only."
    origin = (headers.get("origin") or "").lower()
    if origin and not re.fullmatch(r"http://(127\.0\.0\.1|localhost|\[::1\])(:\d+)?", origin):
        return "Origin not allowed."
    got = (headers.get("authorization") or "").removeprefix("Bearer ").removeprefix("bearer ").strip()
    want = token(create=False)
    if not want or not hmac.compare_digest(got.encode(), want.encode()):
        return "Missing or wrong token (Authorization: Bearer ...)."
    return ""


turned: dict = {}  # the last program of this computer that came with an old token: {client, at}


def turned_away(headers, why: str) -> None:
    """2026-12-20: a program with an old token just had no tools, and nothing in the app said so. "" = it may come in."""
    who = re.sub(r"[^\w ./()+-]", "", headers.get("user-agent") or "")[:60]
    if "token" in why:
        turned.update(client=who, at=time.time())
    elif not why and turned.get("client") == who:
        turned.clear()


def _ok(rid, result: dict) -> dict:
    return {"jsonrpc": "2.0", "id": rid, "result": result}


def _err(rid, code: int, message: str) -> dict:
    return {"jsonrpc": "2.0", "id": rid, "error": {"code": code, "message": message}}


INSTRUCTIONS = ("AI IQ 300 lends its tools. A task with more than two steps starts with show_progress: the user then sees live "
                "what happens; give them its link at once, and end it with task_result id=\"done\" right before your last answer. The models you can ask (ask_model, ask_models, team: the app's model "
                "pool, models installed on this computer, the coding agents) have the same tools and the same access as you "
                "here: web search and research, files, commands, browser, documents. When the user wants one of them to do "
                "something, hand it the whole task; do not do its research for it and never tell the user that these models "
                "have no tools or no web access. The tools: files in a folder of this conversation (open_folder names it, first; read, write, edit, search, code symbols), "
                "commands and servers, web search, page reading and research, documents (Word, Excel, PowerPoint, "
                "PDF), images and video, the computer's hardware and software, the browser, other MCP servers the "
                "user connected, its memory, its model pool and the installed coding agents. model_performance shows who has done which kind of work well; list_models shows the "
                "pool (with quota use) and the agents; ask_model asks one pool model, ask_models several at the same "
                "time with an optional review by another model, team lets several work together on one job, external_agent hands a task to Codex / Claude Code / "
                "Antigravity; app_settings has the user's own settings, health_check tells what works now. A call that says it is still working goes on: fetch its answer with "
                "task_result. make_doc makes finished, designed documents and has ready "
                "templates (template=). Files a tool made are listed at the end of its answer: give the user those files, "
                "never a version of your own; send_file does it for any other file. Paths are relative to the conversation's folder; folder= picks another conversation's. Which tools are listed depends on the "
                "access level the user chose.")


HOLD = 200  # seconds: Claude ends a call after 240 (claude.com/docs/connectors/building)
_calls: dict[tuple[str, str], tuple] = {}  # (session, request id) -> (cancel event, task) of the calls at work
_late: dict[str, dict] = {}  # calls handed over to task_result
_keep: set = set()


def _text(text: str, ok: bool = True) -> dict:
    return {"content": [{"type": "text", "text": text}], "isError": not ok}


def _own_tool(args: dict, access: str | None = None) -> str:
    """2026-12-20, VS Code: told to open the card, its model looked for show_progress on "aiiq-300" through the mcp tool, which
    reaches the other servers only, and a red step stood on the card. It is told the way; nothing runs through here, since the
    user's program asks for its permissions by the tool's own name."""
    from . import mcp_client
    server, tool = str(args.get("server") or ""), str(args.get("tool") or "")
    if not server and "/" in tool:
        server, tool = tool.split("/", 1)
    if re.sub(r"[^a-z0-9]", "", server.lower()) not in ("aiiq300", "aiiq") or server in mcp_client.servers_cfg():
        return ""
    what = tool if tool in tool_names(access) else "each of its tools"
    return (f"Nothing was run. {NAME} is this connection itself, and mcp reaches only the other servers. Call {what} directly, "
            "as you called this tool; when your program loads tools on demand, search for it by that name first.")


async def _cancel(event: asyncio.Event, task: asyncio.Task) -> None:
    """The program gave the call up (it went on unseen until 2026-12-20): the tools stop on the event, what does not
    listen to it is ended."""
    event.set()
    await asyncio.wait({task}, timeout=5)
    task.cancel()


async def _wait(job: dict, jid: str = "") -> dict:
    """The call's result, or after HOLD seconds where to get it: the work itself goes on."""
    task = job["task"]
    done, _ = await asyncio.wait({task}, timeout=HOLD)
    if done:
        return _text("Cancelled.", False) if task.cancelled() else task.result()
    if not jid:
        for k in [k for k, v in _late.items() if v["task"].done() and time.time() - v.get("done_at", v["at"]) > 7200]:
            _late.pop(k)
        jid = secrets.token_hex(8)
        _late[jid] = job
        task.add_done_callback(lambda _t: job.__setitem__("done_at", time.time()))  # kept for two hours from its end, not from its start
    return _text(f"{job['name']} is still working after {int(time.time() - job['at'])} seconds and goes on. Call "
                 f"task_result with id=\"{jid}\" for its answer. Do not start the same work again.")


async def _result(name: str, args: dict, session_id: str, access: str | None, via: str, cancel: asyncio.Event) -> dict:
    pictures, cards = [], []
    who = client_label((_sessions.get(session_id) or {}).get("client", "")) if session_id in _sessions else ""
    ok, text, _ = await call(name, args, (f"{who} ({via})" if who else via) if via else who, access, via, pictures, cards,
                             session_id, cancel)
    out = {"content": [{"type": "text", "text": text}, *pictures], "isError": not ok}
    if cards and name == "show_progress":
        out["_meta"] = {**mcp_view.link("live"), "aiiq/live": cards[0], "aiiq/card": mcp_view.version("live")}
    elif cards and name in mcp_view.TOOLS:
        out["_meta"] = {**mcp_view.link("files"), "aiiq/files": cards, "aiiq/card": mcp_view.version("files")}
    return out


async def answer_or_stream(msg, session_id: str, access: str | None, via: str, stream: bool):
    """(the answer, None), or for a tool call that takes longer (None, its server-sent events): how far it is every few
    seconds for a program that asked for it (progressToken) and a sign of life for every other, so that no proxy on the
    way takes a long silence for a dead connection; the answer is the last event."""
    import json
    task = asyncio.create_task(handle(msg, session_id, access=access, via=via))
    _keep.add(task)
    task.add_done_callback(_keep.discard)
    quick = not stream or not isinstance(msg, dict) or msg.get("method") != "tools/call"
    done, _ = await asyncio.wait({task}, timeout=None if quick else 3)
    if done:
        return task.result(), None

    async def events():
        params = msg.get("params")
        meta = params.get("_meta") if isinstance(params, dict) else None
        tok = meta.get("progressToken") if isinstance(meta, dict) else None
        t0 = time.monotonic() - 3
        while not task.done():
            if tok is None:
                yield b": working\n\n"
            else:
                yield b"event: message\ndata: " + json.dumps({"jsonrpc": "2.0", "method": "notifications/progress", "params": {
                    "progressToken": tok, "progress": round(time.monotonic() - t0), "message": mcp_live.current(session_id)}},
                    ensure_ascii=False).encode() + b"\n\n"
            await asyncio.wait({task}, timeout=8)
        yield b"event: message\ndata: " + json.dumps(task.result(), ensure_ascii=False).encode() + b"\n\n"
    return None, events()


async def together(calls: list, body: list) -> list:
    """The answers of a list of messages, in its order: at the same time, or one by one when a sign-on is among them."""
    if any(isinstance(m, dict) and m.get("method") == "initialize" for m in body):
        return [await c() for c in calls]
    return list(await asyncio.gather(*(c() for c in calls)))


async def handle(msg, session_id: str = "", access: str | None = None, via: str = "") -> dict | None:
    """A message this server stumbles over is answered as an error of its own: the program would wait for it for ever."""
    try:
        return await _handle(msg, session_id, access, via)
    except Exception as e:  # noqa: BLE001
        log.exception("MCP message failed")
        rid = msg.get("id") if isinstance(msg, dict) else None
        return None if rid is None else _err(rid, -32603, f"{type(e).__name__}: {redact(str(e))[:300]}")


async def _handle(msg, session_id: str = "", access: str | None = None, via: str = "") -> dict | None:
    """One JSON-RPC message -> its answer (None for a notification). access: the level of a connection that has its own
    (aiiq_connect.py), else the one set for the programs on this computer. via: shown with the program's name in Activity."""
    if not isinstance(msg, dict) or msg.get("jsonrpc") != "2.0" or not isinstance(msg.get("method"), str):
        return _err(msg.get("id") if isinstance(msg, dict) else None, -32600, "Invalid request")
    rid, method, params = msg.get("id"), msg["method"], msg.get("params") or {}
    if not isinstance(params, dict):
        return None if rid is None else _err(rid, -32602, "params must be an object")
    if session_id in _sessions:
        _sessions[session_id]["last"] = time.time()
    if rid is None:  # a notification: nothing to answer
        if method == "notifications/cancelled" and (c := _calls.get((session_id, str(params.get("requestId"))))):
            t = asyncio.create_task(_cancel(*c))
            _keep.add(t)
            t.add_done_callback(_keep.discard)
        return None
    if method == "initialize":
        from .config import VERSION
        want = str(params.get("protocolVersion") or "")
        client = (params.get("clientInfo") or {}) if isinstance(params, dict) else {}
        if session_id:
            if len(_sessions) > 200:  # forgotten sessions of clients that never said goodbye
                for k in sorted(_sessions, key=lambda k: _sessions[k].get("last") or 0)[:100]:
                    _sessions.pop(k, None)
            _sessions[session_id] = {"client": (str(client.get("title") or client.get("name") or "")[:60]
                                                or "?").strip(), "via": via,
                                     "version": str(client.get("version") or "")[:20], "at": time.time(),
                                     "last": time.time(), "calls": 0,
                                     # a coding agent that a call of ours just started: what it does is on that call's card
                                     "inner": not via and mcp_live.asking() and client_label(str(
                                         client.get("title") or client.get("name") or "")) not in WITH_CARDS,
                                     "ui": "io.modelcontextprotocol/ui" in ((params.get("capabilities") or {}).get("extensions") or {})}
            mcp_spaces.know(session_id, _sessions[session_id]["client"])
        return _ok(rid, {"protocolVersion": want if want in PROTOCOLS else PROTOCOLS[0],
                         "capabilities": {"tools": {"listChanged": False}, "resources": {},
                                          "extensions": {"io.modelcontextprotocol/ui": {"mimeTypes": [mcp_view.MIME]}}},
                         "serverInfo": {"name": "AI IQ 300", "title": "AI IQ 300", "version": VERSION,
                                        "websiteUrl": "https://github.com/AppsTRDesign/AI-IQ-300", "icons": mcp_icons.LOGO},
                         "instructions": INSTRUCTIONS + mcp_prefs.hint() + _place_hint()})
    if method == "ping":
        return _ok(rid, {})
    if session_id and session_id not in _sessions and (name := mcp_spaces.known(session_id)):
        # the app restarted and the program goes on with its session: still the same program, its folder and its name
        _sessions[session_id] = {"client": name, "via": via, "version": "", "at": time.time(), "last": time.time(), "calls": 0}
    if method == "tools/list":
        own = _sessions.get(session_id) or {}
        # Claude's parts do not all say that they show cards, so the internet address always lists what cards need
        tools = schemas(access, bool(own.get("ui") or via or client_label(str(own.get("client") or "")) in WITH_CARDS),
                        self_cards := client_label(str(own.get("client") or "")) in SELF_CARDS)
        if own:  # shown in Activity: the program really received the tools
            own["listed"] = sum(t not in APP_TOOLS for t in tools)
            mcp_spaces.carded(session_id, self_cards)
        return _ok(rid, {"tools": tools})
    if method == "tools/call":
        name, args = str(params.get("name") or ""), params.get("arguments") or {}
        args = args if isinstance(args, dict) else {}
        if any(t["name"] == name for t in APP_TOOLS):
            return _ok(rid, await _app_tool(name, args, via, access, str((_sessions.get(session_id) or {}).get("client") or ""), session_id))
        if name == "mcp" and (own := _own_tool(args, access)):
            return _ok(rid, _text(own))
        if name not in tool_names(access):
            return _err(rid, -32602, f"Unknown tool or not allowed at this access level: {name}")
        if session_id in _sessions:
            _sessions[session_id]["calls"] = _sessions[session_id].get("calls", 0) + 1
            _sessions[session_id]["used"] = time.time()
        if name == "task_result":
            if str(args.get("id") or "").strip().lower() == "done":
                mcp_live.finish(session_id)
                return _ok(rid, _text("The live card shows the task as finished. Give the user your answer now."))
            if not (late := _late.get(str(args.get("id") or ""))):
                return _ok(rid, _text("No such task: its answer was kept for two hours, or the app restarted.", False))
            return _ok(rid, await _wait(late, str(args["id"])))
        card, opened = {}, ""
        # not by the program's name alone: one that started while the app was closed has the list without these cards
        if name in CARD_TOOLS and session_id in _sessions and mcp_spaces.carded(session_id):
            card = _self_card(name, args, session_id, via)
        elif (held := await gate(name, session_id, via)) == "open":
            folder = (mcp_spaces.bound(session_id) or "").rsplit("/", 1)[-1]
            tok = mcp_live.open_live(redact(str(args.get("title") or folder or mcp_live.label(name)))[:80], "", session_id)  # the card of the whole work, not of this call alone
            opened = f"{base}/live/{tok}" if (base := card_base(via)) else ""
        elif held:
            return _ok(rid, _text(held))
        cancel = asyncio.Event()
        task = asyncio.create_task(_result(name, args, session_id, access, via, cancel))
        if session_id:
            key = (session_id, str(rid))
            _calls[key] = (cancel, task)
            task.add_done_callback(lambda _t: _calls.pop(key, None))
        out = await _wait({"task": task, "name": name, "at": time.time()})
        if card:  # also with "still at work": the card goes on by itself
            tok = card["aiiq/live"]["token"]
            now = await asyncio.to_thread(mcp_live.state, tok, Path(cfg()["root"]), card_base(via))
            out = {**out, "_meta": {**mcp_view.link("live"), **card, "aiiq/live": {**card["aiiq/live"], "state": now}}, "content": [*out["content"], {
                "type": "text", "text": "[The user saw every step of this call on its live card, which is in the chat. When they ask for "
                "the steps or the card, call show_progress with earlier=true and run nothing again. When the whole task is finished, "
                "call task_result with id=\"done\" right before your last answer.]"}]}
        if opened:
            out = {**out, "content": [*out["content"], {"type": "text", "text": f"The user follows this work here; give them this link: {opened}"}]}
        return _ok(rid, out)
    if method == "resources/list":
        return _ok(rid, {"resources": [{"uri": mcp_view.uri(k), "name": f"AI IQ 300 {k}", "mimeType": mcp_view.MIME,
                                        "_meta": mcp_view.display(k)}
                                       for k in mcp_view.KINDS]})
    if method == "resources/read":
        # the address changes with the card, so that no program goes on with the copy it kept (2026-12-20: Claude showed
        # the old card after an update); an older address gets the new card
        want = re.fullmatch(r"ui://aiiq/(files|live)(?:-[0-9a-f]+)?", str(params.get("uri") or ""))
        if not want:
            return _err(rid, -32002, "Resource not found")
        return _ok(rid, {"contents": [{"uri": params["uri"], "mimeType": mcp_view.MIME, "text": mcp_view.html_of(want[1]),
                                       "_meta": mcp_view.display(want[1])}]})
    # the other list requests clients send at start (Codex asks for resource templates too): empty, never an error
    # that a strict client could count as a broken server
    empty = {"resources/templates/list": "resourceTemplates", "prompts/list": "prompts"}
    if method in empty:
        return _ok(rid, {empty[method]: []})
    if method in ("logging/setLevel", "completion/complete"):
        return _ok(rid, {} if method == "logging/setLevel" else {"completion": {"values": [], "hasMore": False}})
    return _err(rid, -32601, f"Method not found: {method}")


def _place_hint(folder: Path | None = None) -> str:
    """Where run and start work for connected programs, when the user chose another place than this computer."""
    from . import places
    if not (at := places.of("s:mcp-server")):
        return ""
    return ("\n\n" + places.section(at, folder)) if folder else (
        f"\nCommands (run, start) work on {places.line(at)}, the place the user chose, in bash; open_folder tells more.")


def _folder_text(root: Path, svc: str, here: Path, opened: bool) -> str:
    rows = mcp_spaces.folders(root, svc)
    if opened and here not in (root, root / svc):
        items = sorted((p for p in here.iterdir() if not p.name.startswith(".")), key=lambda p: (p.is_file(), p.name.lower()))
        return (f"Folder of this conversation: {here}\nFile tools and commands work here now. If a later answer names "
                f"another folder, give folder=\"{here.name}\"." + _place_hint(here) + "\n"
                + ("Empty." if not items else "In it: " + ", ".join(p.name + ("/" if p.is_dir() else "") for p in items[:60]))
                + "\n\n" + BUILD + "\nIn step 5 the app opens the pages for you when you call look_over, once.")
    return (("There is no folder with that name. " if opened else "") +
            ("Folders of earlier conversations (newest first):\n" + "\n".join(
                f"- {r['name']} ({r['files']} files, {time.strftime('%Y-%m-%d %H:%M', time.localtime(r['mtime']))})" for r in rows[:40])
             if rows else "No folders yet.") + "\nopen_folder name=... opens one or makes a new one.")


MAX_TEXT = 60_000  # characters of one answer (Claude Code takes 25,000 tokens, Claude about 150,000 characters)


def _progress(arguments: dict, where: str, session: str, via: str, cards: list | None, root: Path) -> str:
    tok = mcp_live.open_live(str(arguments.get("title") or "AI IQ 300"), where, session,
                             str(arguments.get("earlier") or "").lower() == "true")
    base = card_base(via)
    url = f"{base}/live/{tok}" if base else ""
    steps, title, n = mcp_live.done_before(session, tok)
    only = str(arguments.get("earlier") or "").lower() == "true" and bool(steps) and not mcp_live.working(session)
    if only:
        mcp_live.finish(session)
    if cards is not None:
        cards.append({"token": tok, "url": url, "state": mcp_live.state(tok, root, base)})
    from .agents.checks import ui_text
    from .config import ui_lang
    if only:
        return (f"The card shows the finished work ({len(steps)} steps) to the user. That is all they asked for: run nothing again, "
                "answer now in one or two sentences." + (f" Link to the same view: {url}" if url else ""))
    was = ""
    if steps:
        was = (f"It already shows {len(steps)} finished step(s): {'; '.join(steps[-6:])}. Their answers are in this conversation: never "
               "run them again. If the user only asked to see the steps, call task_result with id=\"done\" now and answer.\n")
    elif title:
        was = (f"The work before it (\"{title}\", {n} steps) is finished. If the user only asked to see its steps, run nothing again: call "
               "task_result with id=\"done\" now, the card then shows them, and answer. For a new task go on.\n")
    return ("The live card is open. " + was + (f"Give the user this link now, in one short line: "
            f"[{ui_text(ui_lang(), 'mcpf_follow', 'Follow live in the browser')}]({url})\n" if url else "") + "Go on with the work: every step appears there by itself. Finish with send_file "
            "when files were made. When everything is done, right before your last answer, call task_result with id=\"done\": "
            "the card then ends at once.")


def _made(name: str, ctx, res, since: float) -> list[Path]:
    """The files this call made: the ones the tool names, else what changed in the working folder meanwhile."""
    from . import mcp_files
    from .tools.registry import _path
    out = []
    for rel in dict.fromkeys(ctx.files_changed):
        try:
            out.append(_path(ctx, str(rel)))
        except (PermissionError, OSError, ValueError):
            continue
    if not out and res is not None and name in mcp_files.SCANNED and (res.ok or name != "edit_video"):  # a failed cut left its plan
        out = mcp_files.changed_since(ctx.root, since)
    return out


_jobs: set[asyncio.Task] = set()


async def _job_end(step: dict, name: str, ctx, res, since: float) -> None:
    """The live card showed an agent in the background as finished after two seconds (2026-12-20): its step ends with it."""
    info = step["job"]
    await info.done.wait()
    files = await asyncio.to_thread(_made, name, ctx, res, since)
    for c in step["sub"]:
        c["state"] = "done" if info.exit_code == 0 else "error"
    mcp_live.end(step, info.exit_code == 0, "", files)


async def call(name: str, arguments: dict, client: str = "", access: str | None = None, via: str = "",
               pictures: list | None = None, cards: list | None = None,
               session: str = "", cancel: asyncio.Event | None = None) -> tuple[bool, str, int]:
    """pictures: filled with MCP image content for the pictures the call made; cards: with what the card in the chat
    shows of each file. session: the MCP session, which remembers the conversation's folder (mcp_spaces.py)."""
    from . import mcp_files
    from .agents.tooling import path_alias
    from .config import ui_lang
    from .tools.registry import (
        ToolContext,
        ToolResult,
        clip,
        invalid_call,
        split_args,
    )
    c = cfg()
    c["access"] = access or c["access"]
    root = Path(c["root"])
    root.mkdir(parents=True, exist_ok=True)
    svc = mcp_spaces.service(client_label(client) if client else "", via)
    arguments = dict(arguments)
    wanted = str(arguments.pop("folder", "") or "") if name in mcp_spaces.FILE_TOOLS else ""
    if name == "open_folder":
        wanted = str(arguments.get("name") or arguments.get("folder") or "")
    if name == "show_progress":
        wanted = str(arguments.get("folder") or "")
    here = await asyncio.to_thread(mcp_spaces.space, root, svc, session, wanted, name, c["access"] != "read",
                                   str(arguments.get("title") or "") if name == "show_progress" else "")
    if here.parent != root.parent:
        mcp_spaces.note_service(svc)
    arguments = mcp_spaces.find_inputs(arguments, name, here, root, svc)
    ctx = ToolContext(run_id="mcp:" + secrets.token_hex(4), root=here, mode="full" if c["access"] == "full" else "auto",
                      cancel=cancel or asyncio.Event(), session_dir=here / ".aiiq" if here not in (root, root / svc) else root / ".aiiq", owner="mcp-server",
                      lang=ui_lang(), grant=grant(c["access"]), goal=f"A call from an MCP client ({client or 'unknown'})", tab=f"{session}|{here}")
    ctx.extra_dirs = [str(root)]  # earlier conversations' files can be read at every access level
    mem = mcp_spaces.remember(ctx, session, here)
    t0, since = time.monotonic(), time.time() - 0.02
    used, res, files, sent, ok = "", None, [], "", False
    where = here.relative_to(root).as_posix() if here != root else ""
    step = mcp_live.begin(name, redact(mcp_live.target(name, arguments)), where, session, client_label(client) if client else "")
    # the models at work inside this call (team.py) report here: the live card shows what each of them does
    def live(_kind, _title, _status, data, sid=None) -> str:
        step.update(sub=data.get("members") or [], talk=data.get("messages") or [], jobs=data.get("tasks") or [])
        mcp_live.tell(session)
        return sid or ""
    ctx.step_id, ctx.live = step["id"], live
    # what each model does, finds and writes, for its own place on the live card
    ctx.web_fn = report = lambda tool, a, r=None, **kw: mcp_live.note(step, ctx.root, tool, a, r, **kw)
    ctx.job_fn = lambda info: step.update(job=info)  # a coding agent that goes on after this call (external_agent wait=false)
    try:
        if name == "show_progress":
            ok, text = True, _progress(arguments, where, session, via, cards, root)
        elif name == "open_folder":
            mcp_live.moved(session, where)
            ok, text = True, await asyncio.to_thread(_folder_text, root, svc, here, bool(wanted))
        elif name == "send_file":
            from .tools.registry import _path
            want = arguments.get("paths") or arguments.get("path") or []
            want = [want] if isinstance(want, str) else list(want)[:mcp_files.MAX_LISTED]
            files = [_path(ctx, str(p)) for p in want]
            files = [await asyncio.to_thread(mcp_files.zipped, p, root) if p.is_dir() else p for p in files]
            gone = [str(w) for w, p in zip(want, files) if not p.is_file()]
            ok = bool(files) and len(gone) < len(files)
            text = "Give paths=[...]." if not want else ("Not found: " + ", ".join(gone) + "\n" if gone else "")
        elif name == "ask_models":
            ok, text, used = await ask_models(ctx, arguments)
        elif name == "look_over":
            ok, text, files = await _look_over(ctx, str(arguments.get("goal") or ""), str(arguments.get("see", "true")).lower() not in ("false", "0", "no"))
        elif name == "model_performance":
            from .llm import modelstats
            kind = str(arguments.get("kind") or "").strip().lower()
            ok, text = True, modelstats.performance(str(arguments.get("model") or ""), kind if kind in modelstats.KINDS else "")
        else:
            args, body = split_args(name, path_alias(name, arguments))
            issue = invalid_call(name, args, body)
            from .tools.servers import reaching
            res = ToolResult(False, issue) if issue else await reaching(name)(ctx, args, body)
            report(name, arguments, res)
            ok, text, used = res.ok, res.output or "", str((res.data or {}).get("model") or "")
            files = await asyncio.to_thread(_made, name, ctx, res, since)
    except PermissionError as e:
        ok, text = False, f"DENIED: {e}"
    except KeyError as e:
        ok, text = False, f"Missing required argument: {e}"
    except Exception as e:  # noqa: BLE001 - a tool bug goes back to the caller as its result
        ok, text = False, f"{type(e).__name__}: {e}"
    finally:
        mcp_spaces.keep(ctx, mem)
        if step.get("job") and ok:
            job = asyncio.create_task(_job_end(step, name, ctx, res, since))
            _jobs.add(job)
            job.add_done_callback(_jobs.discard)
        else:
            mcp_live.end(step, ok, redact(mcp_live.target(name, arguments, used)), files)  # also when the call was cancelled
        if name in ASKING and here not in (root, root / svc):
            try:
                here.rmdir()  # a folder for a question that needed none goes again; one with anything in it stays
            except OSError:
                pass
        if getattr(ctx, "scratch", None):
            from .process_manager import manager
            from .tools.task_scratch import cleanup
            if not any(p.owner == ctx.owner and p.state in ("running", "queued") for p in manager.procs.values()):
                cleanup(ctx)
    if files or ctx.files_changed or name == "open_folder":  # Files > AI programs shows it at once
        bus.publish("files", "changed", {"session_id": "mcp"})
    if files:
        base = card_base(via)
        sent, pics = await asyncio.to_thread(mcp_files.deliver, files, root, base, cards if name in mcp_view.TOOLS else None)
        if pictures is not None:
            pictures += pics
    ms = int((time.monotonic() - t0) * 1000)
    # the target shown in Settings > MCP: the model that answered (ask_model), the agent, the path / address / query
    what = mcp_live.target(name, arguments, used)
    text = redact(text)
    if len(text) > MAX_TEXT:  # nothing is lost: the whole answer is a file the program can read on in
        if c["access"] != "read":
            f = here / ".aiiq" / f"answer-{time.strftime('%H%M%S')}-{secrets.token_hex(2)}.txt"
            f.parent.mkdir(parents=True, exist_ok=True)
            f.write_text(text, encoding="utf-8")
            text = (text[:MAX_TEXT] + f"\n\n[The first {MAX_TEXT:,} of {len(text):,} characters. The whole answer: read_file "
                    f"path=\"{f.relative_to(here).as_posix()}\", further on with its line range]")
        else:
            text = clip(text, MAX_TEXT)
    if ok and name not in mcp_live.QUIET and mcp_live.unseen(step):
        # VS Code loads tools by name and never read the instructions: its model worked without a card (2026-12-20)
        sent = (sent + "\n\n[The user sees no live card of this work yet. When another step follows, call show_progress with a "
                "title before it: a tool of this same connection, called like this one, not through mcp.]").strip()
    row = {"at": time.time(), "tool": name, "ok": ok, "ms": ms, "client": client_label(client) if client else "",
           "what": redact(what)[:120], "folder": where}
    if not ok:  # a command's reason is at its end, every other tool's at the beginning
        row["why"] = (text[-600:] if name in ("run", "start") else text[:600]).strip()
    _log(row)
    return ok, (text.rstrip() + "\n\n" + sent).strip() if sent else text, ms


async def _look_over(ctx, goal: str, see: bool = True) -> tuple[bool, str, list[Path]]:
    """The pages or screens of the folder's project as a visitor sees them (tools/look_tools.py, the same look as in the app's own tasks)."""
    from .tools import look_tools
    return await look_tools.over(ctx, goal, see, ctx.session_dir / "look")


def set_config(enabled: bool | None = None, access: str | None = None, root: str | None = None) -> dict:
    patch = cfg()
    if enabled is not None:
        patch["enabled"] = bool(enabled)
        if enabled:
            token()  # a token exists before the first client asks
    if access is not None:
        if access not in ACCESS:
            raise ValueError("access must be read, auto or full")
        patch["access"] = access
    if root is not None:
        p = Path(root.strip()).expanduser()
        if not p.is_absolute():
            raise ValueError("Give the folder as a full path")
        p.mkdir(parents=True, exist_ok=True)
        patch["root"] = str(p)
    save_settings({"mcp_server": patch})
    return cfg()


def proxy_script() -> Path:
    return Path(__file__).with_name("mcp_stdio_proxy.py")
