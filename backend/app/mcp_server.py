"""AI IQ 300 as an MCP server (2026-12-17): other programs on this computer (Claude Desktop, Claude Code, Codex CLI,
Cursor, VS Code, Gemini CLI, any MCP client) use this app's tools at http://127.0.0.1:<port>/mcp.

Transport: MCP Streamable HTTP, JSON-RPC 2.0 over POST, a JSON answer per request (no server-sent stream: every tool
answers once). Methods: initialize, ping, tools/list, tools/call (and the notifications, answered 202).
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
import secrets
import time
from collections import deque
from pathlib import Path

from .config import DATA_DIR, get_secret, load_settings, redact, save_settings, set_secret

SECRET = "mcp_server_token"
NAME = "aiiq-300"  # the server's name in the clients' configurations
PROTOCOLS = ("2025-06-18", "2025-03-26", "2024-11-05")
ACCESS = ("read", "auto", "full")
# Looking up only: nothing on disk or elsewhere changes
READ_TOOLS = {"read_file", "read_document", "list_dir", "search_code", "symbols", "impact", "web_search", "fetch_url",
              "research", "system_info", "hardware_info", "software_info", "mobile_info", "recall", "inspect_media",
              "mcp_search", "places"}
# Tools that work only inside one of the app's own chat tasks (its task list, its tool groups, its team board, its
# browser hand-over to the user), or that would let a caller reach other MCP servers' secrets-backed tools blindly
NEEDS_TASK = {"need_tools", "todo", "team", "browser_handoff", "use_skill", "save_catalog", "mcp_add",
              "my_location"}  # the user's location is never handed to an outside program

# Tool groups as Settings > MCP shows them (and the MCP annotations clients use to judge a call)
GROUPS = {
    "files": ["read_file", "write_file", "edit_file", "delete_file", "list_dir", "search_code", "symbols", "impact",
              "read_document"],
    "commands": ["run", "start", "stop", "process"],
    "web": ["web_search", "fetch_url", "research", "places", "browser_check", "web_screenshot", "stock_photo"],
    "browser": [],  # every browser_* tool
    "documents": ["make_doc", "doc_template", "render_diagram"],
    "media": ["inspect_media", "generate_image", "edit_video", "animate_image", "generate_video", "speech_to_text",
              "text_to_speech"],
    "system": ["system_info", "hardware_info", "software_info", "mobile_info", "mobile_env", "wsl_env"],
    "agents": ["ask_model", "external_agent"],
    "memory": ["remember", "recall"],
    "mcp": ["mcp", "mcp_search"],
}
DESTRUCTIVE = {"delete_file", "run", "start", "stop", "process", "edit_video", "wsl_env", "mobile_env"}
OPEN_WORLD = {"web_search", "fetch_url", "research", "places", "browser_check", "web_screenshot", "stock_photo", "mcp",
              "mcp_search", "ask_model", "external_agent", "generate_image", "generate_video", "animate_image"}


def group_of(name: str) -> str:
    if name.startswith("browser_"):
        return "browser"
    return next((g for g, names in GROUPS.items() if name in names), "other")


LOG: deque = deque(maxlen=60)  # the latest calls, shown in Settings > MCP
_sessions: dict[str, dict] = {}  # Mcp-Session-Id -> {client, version, at, last, calls}


# the names clients give themselves in initialize, as people know them
CLIENT_NAMES = {"claude-ai": "Claude Desktop", "claude-code": "Claude Code", "codex-mcp-client": "Codex",
                "codex_cli_rs": "Codex", "cursor-vscode": "Cursor", "visual studio code": "VS Code",
                "windsurf-client": "Windsurf", "gemini-cli-mcp-client": "Gemini CLI"}


def client_label(name: str) -> str:
    return CLIENT_NAMES.get(name.lower(), name) if name else "?"


def clients_seen(within: float = 86400) -> list[dict]:
    """One row per program (a program opens a new session each time it starts or checks its servers)."""
    now, rows = time.time(), {}
    for s in _sessions.values():
        last = s.get("last") or s.get("at") or 0
        if now - last >= within:
            continue
        key = client_label(s.get("client") or "")
        r = rows.setdefault(key, {"client": key, "version": "", "since": s.get("at"), "last": 0, "calls": 0, "listed": 0,
                                  "sessions": 0})
        r["calls"] += s.get("calls", 0)
        r["listed"] = max(r["listed"], s.get("listed", 0))
        r["sessions"] += 1
        if last >= r["last"]:
            r["last"], r["version"] = last, s.get("version") or r["version"]
        r["since"] = min(r["since"] or last, s.get("at") or last)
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
    return [n for n in names if n in READ_TOOLS] if access == "read" else names


def schemas(access: str | None = None) -> list[dict]:
    """The tools in MCP form: whole descriptions (an outside client has no app prompt that explains them) and the
    standard annotations (read-only, destructive, open world) a client uses to decide what to confirm."""
    from .agent_bridge import _lean
    from .tools.registry import tool_schemas
    return [{"name": s["name"], "title": s["name"].replace("_", " ").capitalize(), "description": s["description"],
             "inputSchema": _lean({"type": "object", **{k: v for k, v in s["parameters"].items() if k != "type"}}),
             "annotations": {"readOnlyHint": s["name"] in READ_TOOLS,
                             "destructiveHint": s["name"] in DESTRUCTIVE,
                             "openWorldHint": s["name"] in OPEN_WORLD}}
            for s in tool_schemas(set(tool_names(access)))]


def allowed_request(headers, client_host: str, remote: bool) -> str:
    """'' when the request may use the server, else why not (the answer's message)."""
    if not cfg()["enabled"]:
        return "The AI IQ 300 MCP server is off (Settings > MCP > AI IQ 300 MCP)."
    if remote or headers.get("cf-connecting-ip") or headers.get("x-forwarded-for") or \
            client_host not in ("127.0.0.1", "::1", "localhost"):
        return "The AI IQ 300 MCP server answers programs on this computer only."
    origin = (headers.get("origin") or "").lower()
    if origin and not any(origin.startswith(p) for p in ("http://127.0.0.1", "http://localhost", "http://[::1]")):
        return "Origin not allowed."
    got = (headers.get("authorization") or "").removeprefix("Bearer ").removeprefix("bearer ").strip()
    want = token(create=False)
    if not want or not hmac.compare_digest(got.encode(), want.encode()):
        return "Missing or wrong token (Authorization: Bearer ...)."
    return ""


def _ok(rid, result: dict) -> dict:
    return {"jsonrpc": "2.0", "id": rid, "result": result}


def _err(rid, code: int, message: str) -> dict:
    return {"jsonrpc": "2.0", "id": rid, "error": {"code": code, "message": message}}


INSTRUCTIONS = ("AI IQ 300 lends its tools: files in its MCP workspace folder (read, write, edit, search, code symbols), "
                "commands and servers, web search, page reading and research, documents (Word, Excel, PowerPoint, "
                "PDF), images and video, the computer's hardware and software, the browser, other MCP servers the "
                "user connected, its memory, its model pool (ask_model) and the installed coding agents "
                "(external_agent). Paths are relative to the workspace folder. Which tools are listed depends on the "
                "access level the user chose.")


async def handle(msg, session_id: str = "") -> dict | None:
    """One JSON-RPC message -> its answer (None for a notification)."""
    if not isinstance(msg, dict) or msg.get("jsonrpc") != "2.0" or not isinstance(msg.get("method"), str):
        return _err(msg.get("id") if isinstance(msg, dict) else None, -32600, "Invalid request")
    rid, method, params = msg.get("id"), msg["method"], msg.get("params") or {}
    if session_id in _sessions:
        _sessions[session_id]["last"] = time.time()
    if rid is None:  # notifications/initialized, notifications/cancelled: nothing to answer
        return None
    if method == "initialize":
        from .config import VERSION
        want = str(params.get("protocolVersion") or "")
        client = (params.get("clientInfo") or {}) if isinstance(params, dict) else {}
        if session_id:
            if len(_sessions) > 200:  # forgotten sessions of clients that never said goodbye
                for k in sorted(_sessions, key=lambda k: _sessions[k].get("last") or 0)[:100]:
                    _sessions.pop(k, None)
            _sessions[session_id] = {"client": str(client.get("title") or client.get("name") or "")[:60],
                                     "version": str(client.get("version") or "")[:20], "at": time.time(),
                                     "last": time.time(), "calls": 0}
        return _ok(rid, {"protocolVersion": want if want in PROTOCOLS else PROTOCOLS[0],
                         "capabilities": {"tools": {"listChanged": False}},
                         "serverInfo": {"name": "AI IQ 300", "title": "AI IQ 300", "version": VERSION},
                         "instructions": INSTRUCTIONS})
    if method == "ping":
        return _ok(rid, {})
    if method == "tools/list":
        tools = schemas()
        if session_id in _sessions:  # shown in Activity: the program really received the tools
            _sessions[session_id]["listed"] = len(tools)
        return _ok(rid, {"tools": tools})
    if method == "tools/call":
        name, args = str(params.get("name") or ""), params.get("arguments") or {}
        if name not in tool_names():
            return _err(rid, -32602, f"Unknown tool or not allowed at this access level: {name}")
        if session_id in _sessions:
            _sessions[session_id]["calls"] = _sessions[session_id].get("calls", 0) + 1
        ok, text, ms = await call(name, args if isinstance(args, dict) else {},
                                  (_sessions.get(session_id) or {}).get("client", ""))
        return _ok(rid, {"content": [{"type": "text", "text": text}], "isError": not ok})
    # the other list requests clients send at start (Codex asks for resource templates too): empty, never an error
    # that a strict client could count as a broken server
    empty = {"resources/list": "resources", "resources/templates/list": "resourceTemplates", "prompts/list": "prompts"}
    if method in empty:
        return _ok(rid, {empty[method]: []})
    if method in ("logging/setLevel", "completion/complete"):
        return _ok(rid, {} if method == "logging/setLevel" else {"completion": {"values": [], "hasMore": False}})
    return _err(rid, -32601, f"Method not found: {method}")


async def call(name: str, arguments: dict, client: str = "") -> tuple[bool, str, int]:
    from .agents.tooling import path_alias
    from .tools.registry import TOOLS, ToolContext, clip, split_args
    c = cfg()
    root = Path(c["root"])
    root.mkdir(parents=True, exist_ok=True)
    ctx = ToolContext(run_id="mcp:" + secrets.token_hex(4), root=root, mode="full" if c["access"] == "full" else "auto",
                      cancel=asyncio.Event(), session_dir=root / ".aiiq", owner="mcp-server",
                      lang=str(load_settings().get("language") or "en"), goal=f"A call from an MCP client ({client or 'unknown'})")
    t0 = time.monotonic()
    try:
        args, body = split_args(name, path_alias(name, arguments))
        res = await TOOLS[name].fn(ctx, args, body)
        ok, text = res.ok, res.output or ""
    except PermissionError as e:
        ok, text = False, f"DENIED: {e}"
    except KeyError as e:
        ok, text = False, f"Missing required argument: {e}"
    except Exception as e:  # noqa: BLE001 - a tool bug goes back to the caller as its result
        ok, text = False, f"{type(e).__name__}: {e}"
    ms = int((time.monotonic() - t0) * 1000)
    what = next((str(arguments.get(k)) for k in ("path", "url", "query", "command", "name") if arguments.get(k)), "")
    LOG.appendleft({"at": time.time(), "tool": name, "ok": ok, "ms": ms, "client": client_label(client) if client else "", "what": what[:120]})
    return ok, clip(redact(text), 60_000), ms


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
