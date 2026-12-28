"""Stdio MCP server started by Codex CLI / Claude Code for the AI IQ 300 bridge (agent_bridge.py).

Standard library only: it forwards tools/list and tools/call to the app over a 127.0.0.1 socket and answers the MCP
handshake itself. Usage: python agent_mcp.py PORT TOKEN
"""
import json
import socket
import sys

import os

# From the arguments (Codex / Claude Code get them per task) or, for Antigravity CLI (its MCP list is a file of its
# own, registered once), from the environment the app starts it with. Without either (agy opened by hand in a
# terminal) the server answers with no tools.
PORT = int(sys.argv[1]) if len(sys.argv) > 2 else int(os.environ.get("AIIQ_BRIDGE_PORT") or 0)
TOKEN = sys.argv[2] if len(sys.argv) > 2 else os.environ.get("AIIQ_BRIDGE_TOKEN") or ""
_sock = None
_file = None


def ask(req: dict) -> dict:
    global _sock, _file
    if not PORT:
        return {"ok": False, "text": "AI IQ 300 is not running this task.", "tools": []}
    for attempt in (1, 2):
        try:
            if _sock is None:
                _sock = socket.create_connection(("127.0.0.1", PORT), timeout=None)
                _file = _sock.makefile("rwb")
            _file.write((json.dumps({**req, "token": TOKEN}) + "\n").encode())
            _file.flush()
            line = _file.readline()
            if line:
                return json.loads(line)
        except OSError:
            pass
        _sock = _file = None
    return {"ok": False, "text": "AI IQ 300 is not reachable (the task ended?)."}


def send(msg: dict) -> None:
    sys.stdout.write(json.dumps(msg, ensure_ascii=False) + "\n")
    sys.stdout.flush()


def news() -> None:
    """Started by Claude Code after each of its steps and before it ends (hooks, cli_agents/claude.py): what teammates wrote to
    it meanwhile goes into its context right there (2026-12-24, finding 477)."""
    sys.stdin.reconfigure(encoding="utf-8")
    sys.stdout.reconfigure(encoding="utf-8")
    try:
        event = json.loads(sys.stdin.read() or "{}")
    except ValueError:
        event = {}
    end = event.get("hook_event_name") == "Stop"
    if end and event.get("stop_hook_active"):  # it was held once: what comes now stays unread, and the app gives the part back with it
        return
    r = ask({"method": "call", "name": "team_news", "arguments": {"end": True} if end else {}})
    text = (r.get("text") or "").strip() if r.get("ok") else ""
    if not text:
        return
    if end:  # only what wants something of it comes here (team.wants): a wish of the user read in its last moment was lost (2026-12-26)
        print(json.dumps({"decision": "block", "reason": text + "\nDo or answer this, then give your report again."}, ensure_ascii=False))
        return
    print(json.dumps({"hookSpecificOutput": {"hookEventName": event.get("hook_event_name") or "PostToolUse", "additionalContext": text}}, ensure_ascii=False))


def main() -> None:
    sys.stdin.reconfigure(encoding="utf-8")
    sys.stdout.reconfigure(encoding="utf-8")
    for line in sys.stdin:
        try:
            msg = json.loads(line)
        except ValueError:
            continue
        mid, method = msg.get("id"), msg.get("method")
        if mid is None:
            continue  # notifications (initialized, cancelled)
        if method == "initialize":
            ver = (msg.get("params") or {}).get("protocolVersion") or "2025-06-18"
            send({"jsonrpc": "2.0", "id": mid, "result": {
                "protocolVersion": ver, "capabilities": {"tools": {"listChanged": False}},
                "serverInfo": {"name": "aiiq", "version": "1.0"},
                "instructions": "Tools of the AI IQ 300 app this task runs in: browser, documents, images, web "
                                "research, the user's connected services. They run on the user's computer."}})
        elif method == "tools/list":
            send({"jsonrpc": "2.0", "id": mid, "result": {"tools": ask({"method": "list"}).get("tools") or []}})
        elif method == "tools/call":
            p = msg.get("params") or {}
            r = ask({"method": "call", "name": p.get("name"), "arguments": p.get("arguments") or {}})
            send({"jsonrpc": "2.0", "id": mid, "result": {"content": [{"type": "text", "text": r.get("text") or ""}],
                                                          "isError": not r.get("ok")}})
        elif method == "ping":
            send({"jsonrpc": "2.0", "id": mid, "result": {}})
        else:
            send({"jsonrpc": "2.0", "id": mid, "error": {"code": -32601, "message": f"Unknown method {method}"}})


if __name__ == "__main__":
    news() if "--news" in sys.argv else main()
