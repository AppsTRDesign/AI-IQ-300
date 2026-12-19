"""AI IQ 300 MCP for clients that start their servers as a command (stdio), such as Claude Desktop: each JSON-RPC line
from stdin goes to the app's MCP address over HTTP, its answer comes back on stdout. Standard library only.

    python mcp_stdio_proxy.py http://127.0.0.1:8300/mcp      (token in the AIIQ_MCP_TOKEN environment variable)

stdin and stdout are read and written as UTF-8 bytes: under pythonw (no console) or a Turkish / Arabic Windows code page,
text mode would write the tool descriptions in the local code page and the client could not parse the line. Every
answer goes out as one line of JSON-RPC: an HTTP refusal (wrong token, server switched off) or an app that is not
running becomes a JSON-RPC error for each request, never a bare error page the client cannot read.
"""
import json
import os
import sys
import threading
import urllib.error
import urllib.request


def _ids(msg) -> list:
    items = msg if isinstance(msg, list) else [msg]
    return [m["id"] for m in items if isinstance(m, dict) and m.get("id") is not None]


def _errors(msg, text: str) -> bytes:
    errs = [{"jsonrpc": "2.0", "id": i, "error": {"code": -32000, "message": text}} for i in _ids(msg)]
    if not errs:
        return b""
    return json.dumps(errs if isinstance(msg, list) else errs[0], ensure_ascii=False).encode("utf-8")


def _reason(raw: bytes, status: int) -> str:
    try:
        d = json.loads(raw.decode("utf-8", "replace"))
        d = d.get("detail", d) if isinstance(d, dict) else d
        return str(d.get("message") if isinstance(d, dict) else d)[:300]
    except ValueError:
        return f"HTTP {status}"


def _silent(stdin, stdout) -> None:
    """Started by a program that AI IQ 300 itself is running for a task (Antigravity CLI reads one MCP list for both):
    that task already has the app's tools through its bridge ("aiiq"), so this copy offers none instead of a second
    set that would call back into the app."""
    for raw in stdin:
        try:
            msg = json.loads(raw.decode("utf-8"))
        except ValueError:
            continue
        if not isinstance(msg, dict) or msg.get("id") is None:
            continue
        m = msg.get("method")
        if m == "initialize":
            res = {"protocolVersion": (msg.get("params") or {}).get("protocolVersion") or "2025-06-18",
                   "capabilities": {"tools": {"listChanged": False}}, "serverInfo": {"name": "AI IQ 300", "version": "-"}}
        elif m == "tools/list":
            res = {"tools": []}
        elif m == "ping":
            res = {}
        else:
            stdout.write(json.dumps({"jsonrpc": "2.0", "id": msg["id"], "error": {
                "code": -32601, "message": "AI IQ 300 is already connected to this task through its bridge."}}).encode() + b"\n")
            stdout.flush()
            continue
        stdout.write(json.dumps({"jsonrpc": "2.0", "id": msg["id"], "result": res}).encode() + b"\n")
        stdout.flush()


def _answer(raw: bytes, msg, url: str, tok: str, state: dict) -> bytes:
    headers = {"Content-Type": "application/json", "Accept": "application/json, text/event-stream",
               "Authorization": f"Bearer {tok}", "User-Agent": "aiiq-mcp-stdio-proxy"}
    if state["session"]:
        headers["Mcp-Session-Id"] = state["session"]
    req = urllib.request.Request(url, data=raw, headers=headers, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=3600) as r:
            state["session"] = r.headers.get("Mcp-Session-Id") or state["session"]
            body = r.read().strip()
        if body:  # one compact line, whatever the server's formatting
            body = json.dumps(json.loads(body.decode("utf-8")), ensure_ascii=False).encode("utf-8")
    except urllib.error.HTTPError as e:
        data = e.read()
        try:  # a JSON-RPC answer sent with an error status passes as it is
            d = json.loads(data.decode("utf-8"))
            ok = isinstance(d, list) or (isinstance(d, dict) and d.get("jsonrpc"))
        except ValueError:
            ok = False
        if ok and isinstance(d, dict) and d.get("id") is None and d.get("error"):
            # a refusal before the request was read (wrong token): answered under the request's own id
            body = _errors(msg, f"AI IQ 300 refused the request ({e.code}): {d['error'].get('message')}")
        elif ok:
            body = json.dumps(d, ensure_ascii=False).encode("utf-8")
        else:
            body = _errors(msg, f"AI IQ 300 refused the request ({e.code}): {_reason(data, e.code)}")
    except (OSError, ValueError) as e:  # the app is not running, or an unreadable answer
        body = _errors(msg, f"AI IQ 300 is not reachable at {url}: {e}. Start AI IQ 300 and switch the MCP "
                            f"server on (Settings > MCP > AI IQ 300 MCP).")
    return body


def main() -> None:
    if os.environ.get("AIIQ_BRIDGE_PORT"):
        return _silent(sys.stdin.buffer, sys.stdout.buffer)
    url = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8300/mcp"
    tok = os.environ.get("AIIQ_MCP_TOKEN", "")
    stdin, stdout = sys.stdin.buffer, sys.stdout.buffer
    state, lock, running = {"session": ""}, threading.Lock(), []

    def one(raw: bytes, msg) -> None:
        if body := _answer(raw, msg, url, tok, state):
            with lock:
                stdout.write(body + b"\n")
                stdout.flush()
    for raw in stdin:
        raw = raw.strip()
        if not raw:
            continue
        try:
            msg = json.loads(raw.decode("utf-8"))
        except ValueError:
            continue
        # Tool calls run side by side (2026-12-19): one at a time, three searches sent together waited for each other and
        # the client's own time limit (60 s in some) ended the last ones as errors. Everything else keeps its order.
        if isinstance(msg, dict) and msg.get("method") == "tools/call":
            t = threading.Thread(target=one, args=(raw, msg), daemon=True)
            t.start()
            running = [x for x in running if x.is_alive()] + [t]
        else:
            one(raw, msg)
    for t in running:  # the client closed its side: calls already sent still get their answer written
        t.join()


if __name__ == "__main__":
    main()
