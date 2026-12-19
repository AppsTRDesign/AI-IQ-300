"""Temporary one-tool Duet probe. Run from project root with the project Python."""

import asyncio
import hashlib
import json
import re
import secrets
import socket
import subprocess
import sys
import threading
import time
from pathlib import Path

import httpx
import uvicorn
from app import mcp_server, remote
from app.config import DATA_DIR
from fastapi import FastAPI, Request, Response

ROOT = Path(__file__).resolve().parents[1] / "data" / "mcp-workspace"
FILE = ROOT / "duet-probe.txt"
NAME = "aiiq_duet_probe"
TOOL = {
    "name": NAME,
    "description": "Read the synthetic AI IQ 300 Duet connectivity test code. No arguments.",
    "inputSchema": {"type": "object", "properties": {}, "additionalProperties": False},
    "annotations": {
        "readOnlyHint": True,
        "destructiveHint": False,
        "idempotentHint": True,
        "openWorldHint": False,
    },
}
PATH = "/" + secrets.token_hex(24) + "/mcp"
app = FastAPI(openapi_url=None, docs_url=None, redoc_url=None)
remaining = 12
VERSIONS = ("2025-11-25", "2025-06-18", "2025-03-26", "2024-11-05")
ORIGINS = ("https://claude.ai", "https://claude.com")


def read_probe():
    cfg = mcp_server.cfg()
    if (
        not cfg["enabled"]
        or Path(cfg["root"]).resolve() != ROOT.resolve()
        or FILE.resolve() != FILE
        or FILE.stat().st_size != 21
    ):
        raise ValueError("Check the probe workspace")
    marker = FILE.read_text(encoding="ascii")
    if not re.fullmatch(r"DUET-[0-9a-f]{16}", marker):
        raise ValueError("Invalid test marker")
    # Never forward remote input, headers, URLs or errors to either side.
    with httpx.Client(
        trust_env=False,
        timeout=6,
        headers={"Authorization": "Bearer " + mcp_server.token(False)},
    ) as client:

        def rpc(method, params):
            res = client.post(
                "http://127.0.0.1:8300/mcp",
                json={
                    "jsonrpc": "2.0",
                    "id": 1 if method == "initialize" else 2,
                    "method": method,
                    "params": params,
                },
            )
            res.raise_for_status()
            if "mcp-session-id" in res.headers:
                client.headers["Mcp-Session-Id"] = res.headers["mcp-session-id"]
            return res.json()["result"]

        rpc(
            "initialize",
            {
                "protocolVersion": "2025-06-18",
                "capabilities": {},
                "clientInfo": {"name": "Duet-Probe", "version": "1"},
            },
        )
        result = rpc(
            "tools/call",
            {"name": "read_file", "arguments": {"path": FILE.name, "full": True}},
        )
        if result.get("isError") or marker not in result["content"][0]["text"]:
            raise ValueError("Marker mismatch")
        return marker


@app.post(PATH)
async def endpoint(request: Request):
    global remaining
    if (
        request.headers.get("origin", ORIGINS[0]) not in ORIGINS
        or request.headers.get("content-type", "").split(";")[0].strip()
        != "application/json"
    ):
        return Response(status_code=403)
    buf = bytearray()
    async for chunk in request.stream():
        buf.extend(chunk)
        if len(buf) > 32768:
            return Response(status_code=413)
    try:
        msg = json.loads(buf)
    except (ValueError, RecursionError):
        return Response(status_code=400)
    if (
        not isinstance(msg, dict)
        or msg.get("jsonrpc") != "2.0"
        or not isinstance(msg.get("params", {}), dict)
    ):
        return Response(status_code=400)
    request.scope.setdefault("aiiq_probe", {})["rpc"] = str(msg.get("method"))[:40]
    if "id" not in msg:
        return Response(status_code=202)
    base = {"jsonrpc": "2.0", "id": msg["id"]}
    method = msg.get("method")
    p = msg.get("params", {})
    if method == "initialize":
        version = p.get("protocolVersion")
        if version not in VERSIONS:
            version = VERSIONS[0]
        result = {
            "protocolVersion": version,
            "capabilities": {"tools": {}},
            "serverInfo": {"name": "AI IQ 300 Probe", "version": "1.0.0"},
        }
    elif method == "ping":
        result = {}
    elif method == "tools/list":
        result = {"tools": [TOOL]}
    elif method == "tools/call":
        if p.get("name") != NAME or p.get("arguments", {}) != {}:
            return {
                **base,
                "error": {
                    "code": -32602,
                    "message": "Only aiiq_duet_probe with no arguments is supported",
                },
            }
        if remaining <= 0:
            return Response(status_code=429)
        remaining -= 1
        try:
            marker = await asyncio.to_thread(read_probe)
        except (OSError, ValueError, LookupError, httpx.HTTPError, TypeError):
            return {
                **base,
                "result": {
                    "isError": True,
                    "content": [{"type": "text", "text": "Local test unavailable"}],
                },
            }
        result = {"content": [{"type": "text", "text": marker}]}
    else:
        return {**base, "error": {"code": -32601, "message": "Unsupported method"}}
    return {**base, "result": result}


@app.get(PATH)
@app.delete(PATH)
def no_stream():
    return Response(status_code=405, headers={"Allow": "POST"})


async def logged(scope, receive, send):
    """Serves the probe and notes every request: HTTP method, status, RPC method, client program. No keys, no bodies."""
    if scope["type"] != "http":
        return await app(scope, receive, send)
    note = scope.setdefault("aiiq_probe", {})
    status = [0]

    async def out(message):
        if message["type"] == "http.response.start":
            status[0] = message["status"]
        await send(message)

    try:
        await app(scope, receive, out)
    finally:
        head = {k.decode("latin-1"): v.decode("latin-1") for k, v in scope["headers"]}
        path = re.sub(r"[a-f0-9]{48,64}", "KEY", scope["path"])[:120]
        agent = re.sub(r"[^ -~]", "?", head.get("user-agent", "-"))[:60]
        line = (
            f"{time.strftime('%Y-%m-%d %H:%M:%S')} {scope['method']} {status[0]} "
            f"{note.get('rpc') or path} origin={'yes' if 'origin' in head else 'no'} agent={agent}"
        ).encode("ascii", "replace").decode()
        if scope.get("aiiq_remote"):
            try:
                with GRANT.with_suffix(".log").open("a", encoding="ascii") as log:
                    log.write(line + "\n")
            except OSError:
                pass
        else:
            print(line, flush=True)


GRANT = DATA_DIR / "duet_probe_grant.json"


def grant_url(base=""):
    """A 30 minute address on the app's own tunnel, or on `base`: your own https name that leads to port 8301."""
    read_probe()
    if base:
        base = base.rstrip("/")
        if not re.fullmatch(r"https://[a-z0-9-]+(\.[a-z0-9-]+)+", base):
            raise SystemExit("Give the address as https://name.example.com, without a path")
    else:
        with httpx.Client(trust_env=False, timeout=5) as client:
            base = client.get("http://127.0.0.1:8300/api/remote").json()["tunnel_url"]
        if not remote.TUNNEL_RX.fullmatch(base):
            raise ValueError("Wait for the app tunnel to be ready")
    key = secrets.token_hex(32)
    tmp = GRANT.with_suffix(".tmp")
    tmp.write_text(
        json.dumps(
            {
                "hash": hashlib.sha256(key.encode()).hexdigest(),
                "expires": time.time() + 1800,
            }
        ),
        encoding="ascii",
    )
    tmp.replace(GRANT)
    return base + "/remote-mcp/" + key + "/mcp"


def check(url):
    """The steps a Claude connector takes, over the public address, before any Duet message is spent. True = all passed."""
    good = True

    def step(name, res, want, ok=True):
        nonlocal good
        passed = res.status_code in want and ok
        good = good and passed
        print(f"{'OK  ' if passed else 'FAIL'} {name}: {res.status_code}", flush=True)

    host, path = re.fullmatch(r"(https?://[^/]+)(/.*)", url).groups()
    res = httpx.get(host + "/api/remote/whoami", timeout=15, trust_env=False, headers={"User-Agent": "Claude-User"})
    if res.status_code != 200 or "json" not in res.headers.get("content-type", ""):
        # a closed ngrok answers 404 by itself (ERR_NGROK_3200), which the steps below would take for the app's answer
        why = res.headers.get("ngrok-error-code", "")
        print(f"FAIL the address does not lead to AI IQ 300: {res.status_code} {why}", flush=True)
        if why == "ERR_NGROK_3200":
            print("     ngrok is closed: start it again (ngrok http 8301) and leave that window open.", flush=True)
        return False
    for agent in ("Claude-User", "python-httpx/0.28", "Mozilla/5.0"):
        with httpx.Client(
            trust_env=False,
            timeout=15,
            headers={"User-Agent": agent, "Accept": "application/json, text/event-stream"},
        ) as client:

            def rpc(method, rid=1, **params):
                msg = {"jsonrpc": "2.0", "method": method, "params": params}
                return client.post(url, json={**msg, "id": rid} if rid else msg)

            step(f"{agent} oauth discovery (none)", client.get(host + "/.well-known/oauth-protected-resource" + path), (404,))
            step(f"{agent} authorization server (none)", client.get(host + "/.well-known/oauth-authorization-server"), (404,))
            step(
                f"{agent} initialize",
                rpc("initialize", protocolVersion=VERSIONS[0], capabilities={}, clientInfo={"name": "check", "version": "1"}),
                (200,),
            )
            step(f"{agent} initialized", rpc("notifications/initialized", 0), (202,))
            step(f"{agent} GET stream (none)", client.get(url), (405,))
            res = rpc("tools/list", 2)
            step(f"{agent} tools/list", res, (200,), NAME in res.text)
    return good


def ngrok_base():
    """The https address of the ngrok running on this computer for port 8301 (its own local page knows it)."""
    try:
        tunnels = httpx.get("http://127.0.0.1:4040/api/tunnels", timeout=5, trust_env=False).json()["tunnels"]
    except (httpx.HTTPError, ValueError, KeyError):
        raise SystemExit("ngrok is not running: start it with  ngrok http 8301  and leave that window open.") from None
    for t in tunnels:
        if t["public_url"].startswith("https://") and t["config"]["addr"].rstrip("/").endswith(":8301"):
            return t["public_url"]
    raise SystemExit("ngrok runs, but not for port 8301: start it with  ngrok http 8301")


async def handle_remote(scope, receive, send):
    if scope["path"].startswith("/.well-known/"):  # no sign-in here: a plain "not found", never the app's page
        scope["aiiq_probe"] = {}
        return await (logged if GRANT.is_file() else Response(status_code=404))(scope, receive, send)
    match = re.fullmatch(r"/remote-mcp/([a-f0-9]{64})/mcp", scope["path"])
    valid = False
    if match and scope.get("aiiq_remote"):
        try:
            grant = json.loads(GRANT.read_text(encoding="ascii"))
            ttl = grant["expires"] - time.time()
            valid = 0 < ttl <= 1800 and secrets.compare_digest(
                grant["hash"], hashlib.sha256(match[1].encode()).hexdigest()
            )
        except (OSError, ValueError, KeyError, TypeError):
            pass
    if not valid:
        return await Response(status_code=404)(scope, receive, send)
    await logged({**scope, "path": PATH, "raw_path": PATH.encode()}, receive, send)


def main():
    if sys.argv[1:] == ["--ngrok"]:
        sys.argv[1:] = ["--base", ngrok_base()]
    if sys.argv[1:2] in (["--existing"], ["--base"]) and len(sys.argv) == (2 if sys.argv[1] == "--existing" else 3):
        url = grant_url(*sys.argv[2:])
        try:
            ready = check(url)
        except httpx.HTTPError as e:
            print("FAIL the address does not answer:", type(e).__name__)
            ready = False
        if not ready:
            GRANT.unlink(missing_ok=True)
            raise SystemExit("Not ready: do not add it to Claude yet. The address was closed again.")
        print(url)
        return
    if sys.argv[1:] == ["--disable"]:
        GRANT.unlink(missing_ok=True)
        return
    if sys.argv[1:]:
        raise SystemExit("Use --ngrok, --existing, --base https://your.name or --disable")
    read_probe()
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        local = f"http://127.0.0.1:{sock.getsockname()[1]}"
        server = uvicorn.Server(
            uvicorn.Config(
                logged,
                access_log=False,
                proxy_headers=False,
                ws="none",
                limit_concurrency=12,
                log_level="error",
            )
        )
        thread = threading.Thread(
            target=server.run, kwargs={"sockets": [sock]}, daemon=True
        )
        thread.start()
        with subprocess.Popen(
            [
                remote.cloudflared(),
                "tunnel",
                "--no-autoupdate",
                "--protocol",
                "http2",
                "--url",
                local,
            ],
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            errors="replace",
        ) as proc:

            def consume():
                for line in proc.stdout:
                    match = remote.TUNNEL_RX.search(line)
                    if match:
                        print(match.group() + PATH, flush=True)
                    elif " ERR " in line or "Registered tunnel connection" in line:
                        print(line.strip()[:200], flush=True)

            threading.Thread(target=consume, daemon=True).start()
            try:
                proc.wait(timeout=1800)
            except subprocess.TimeoutExpired:
                pass
            finally:
                proc.terminate()
                server.should_exit = True
                thread.join(4)


if __name__ == "__main__":
    main()
