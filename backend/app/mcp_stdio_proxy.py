"""AI IQ 300 MCP for clients that start their servers as a command (stdio), such as Claude Desktop: each JSON-RPC line
from stdin goes to the app's MCP address over HTTP, its answer comes back on stdout. Standard library only.

    python mcp_stdio_proxy.py http://127.0.0.1:8300/mcp      (token in the AIIQ_MCP_TOKEN environment variable)

stdin and stdout are read and written as UTF-8 bytes: under pythonw (no console) or a Turkish / Arabic Windows code page,
text mode would write the tool descriptions in the local code page and the client could not parse the line. Every
answer goes out as one line of JSON-RPC: an HTTP refusal (wrong token, server switched off) or an app that is not
running becomes a JSON-RPC error for each request, never a bare error page the client cannot read.

The app may start after the program (2026-12-19: Claude opened first, its one try failed and AI IQ 300 was missing there
until the user restarted Claude). So the start never fails for that: initialize is answered here, the tools are the ones
of the last time (data/mcp-tools.json), and when the app answers the program is told to read the list again.
"""
import json
import os
import sys
import threading
import time
import urllib.error
import urllib.request


CACHE = os.path.join(os.environ.get("AIIQ_DATA") or os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "data"),
                     "mcp-tools.json")


_who = [""]  # the program this copy serves: the lists differ (which tools bring a card of their own)


def _mine() -> str:
    return CACHE.replace(".json", f"-{_who[0]}.json") if _who[0] else CACHE


def _cached() -> list:
    for path in (_mine(), CACHE):
        try:
            with open(path, encoding="utf-8") as f:
                return json.load(f)["tools"]
        except (OSError, ValueError, KeyError, TypeError):
            continue
    return []


def _known(server: dict | None = None) -> dict:
    """The server's own card (name, logo) and what it can do, as it last said, for a start while the app is closed: a program
    that started first did not know that there are cards and never showed one, also not once the app was open."""
    path = CACHE.replace("mcp-tools", "mcp-info")
    try:
        if server:
            with open(path, "w", encoding="utf-8") as f:
                json.dump(server, f, ensure_ascii=False)
            return server
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {"name": "AI IQ 300", "title": "AI IQ 300", "version": "-"}


def _keep(tools: list) -> None:
    # without the tools only a card calls: a program without cards would offer them to its model
    tools = [t for t in tools if "app" not in (((t.get("_meta") or {}).get("ui") or {}).get("visibility") or [])]
    if tools == _cached():
        return
    try:
        tmp = f"{_mine()}.{os.getpid()}"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump({"tools": tools}, f, ensure_ascii=False)
        os.replace(tmp, _mine())
    except OSError:
        pass


def _offline(msg) -> bytes:
    """The answer to a start-up request while the app is closed; b"" for anything else."""
    m = msg.get("method") if isinstance(msg, dict) else None
    lists = {"resources/list": "resources", "resources/templates/list": "resourceTemplates", "prompts/list": "prompts"}
    if m == "initialize":
        server = _known()
        can = server.pop("_can", None) or {"resources": {}, "extensions": {
            "io.modelcontextprotocol/ui": {"mimeTypes": ["text/html;profile=mcp-app"]}}}
        res = {"protocolVersion": (msg.get("params") or {}).get("protocolVersion") or "2025-06-18",
               "capabilities": {**can, "tools": {"listChanged": True}},
               "serverInfo": server,
               "instructions": "AI IQ 300 lends its tools to this program. The app is closed right now: ask the user to "
                               "open AI IQ 300, then call the tool again."}
    elif m == "tools/list":
        res = {"tools": _cached()}
    elif m == "ping":
        res = {}
    elif m in lists:
        res = {lists[m]: []}
    else:
        return b""
    return json.dumps({"jsonrpc": "2.0", "id": msg.get("id"), "result": res}, ensure_ascii=False).encode("utf-8")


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


def _events(r, tell) -> bytes:
    """The answer of a longer call comes as server-sent events: how far it is goes to the program as it comes, the last
    one is the answer."""
    for line in r:
        if not line.startswith(b"data:"):
            continue
        d = json.loads(line[5:].decode("utf-8"))
        if "method" not in d:
            return line[5:].strip()
        if tell:
            tell(json.dumps(d, ensure_ascii=False).encode("utf-8"))
    raise OSError("the connection ended before the answer")


def _answer(raw: bytes, msg, url: str, tok: str, state: dict, tell=None) -> bytes:
    headers = {"Content-Type": "application/json", "Accept": "application/json, text/event-stream",
               "Authorization": f"Bearer {tok}", "User-Agent": "aiiq-mcp-stdio-proxy/2"}
    if state["session"]:
        headers["Mcp-Session-Id"] = state["session"]
    req = urllib.request.Request(url, data=raw, headers=headers, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=3600) as r:
            state["session"] = r.headers.get("Mcp-Session-Id") or state["session"]
            body = _events(r, tell) if "event-stream" in (r.headers.get("Content-Type") or "") else r.read().strip()
        if body:  # one compact line, whatever the server's formatting
            d = json.loads(body.decode("utf-8"))
            res = d.get("result") if isinstance(d, dict) else None
            if isinstance(res, dict) and msg.get("method") == "initialize":
                if isinstance(res.get("serverInfo"), dict) and res["serverInfo"].get("icons"):
                    _known({**res["serverInfo"], "_can": res.get("capabilities") or {}})
                res.setdefault("capabilities", {})["tools"] = {"listChanged": True}  # sent when the app comes back
            elif isinstance(res, dict) and msg.get("method") == "tools/list" and res.get("tools"):
                _keep(res["tools"])
            body = json.dumps(d, ensure_ascii=False).encode("utf-8")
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
        state["down"] = isinstance(e, OSError)
        body = (_offline(msg) if state["down"] else b"") or _errors(msg, f"AI IQ 300 is not reachable at {url}: {e}. Start AI IQ 300 and switch the MCP "
                            f"server on (Settings > MCP > AI IQ 300 MCP).")
    return body


def main() -> None:
    if os.environ.get("AIIQ_BRIDGE_PORT"):
        return _silent(sys.stdin.buffer, sys.stdout.buffer)
    url = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8300/mcp"
    tok = os.environ.get("AIIQ_MCP_TOKEN", "")
    stdin, stdout = sys.stdin.buffer, sys.stdout.buffer
    state, lock, running = {"session": "", "down": False, "hello": None}, threading.Lock(), []

    def back() -> None:
        """While the app does not answer: looks again every 5 seconds, greets it in the program's name and has the
        program read the tools again."""
        while True:
            time.sleep(5)
            if not state["down"] or not state["hello"]:
                continue
            trial = {"session": "", "down": False}
            d = json.loads(_answer(json.dumps(state["hello"]).encode("utf-8"), state["hello"], url, tok, trial) or b"{}")
            if trial["down"] or not d.get("result"):
                continue
            state["session"], state["down"] = trial["session"], False
            with lock:
                stdout.write(b'{"jsonrpc":"2.0","method":"notifications/tools/list_changed"}\n')
                stdout.flush()
    threading.Thread(target=back, daemon=True).start()

    def write(line: bytes) -> None:
        with lock:
            stdout.write(line + b"\n")
            stdout.flush()

    def one(raw: bytes, msg) -> None:
        if body := _answer(raw, msg, url, tok, state, write):
            write(body)
    for raw in stdin:
        raw = raw.strip()
        if not raw:
            continue
        try:
            msg = json.loads(raw.decode("utf-8"))
        except ValueError:
            continue
        if isinstance(msg, dict) and msg.get("method") == "initialize":
            state["hello"] = msg
            name = str(((msg.get("params") or {}).get("clientInfo") or {}).get("name") or "")
            _who[0] = "".join(c for c in name.lower() if c.isascii() and c.isalnum())[:40]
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
