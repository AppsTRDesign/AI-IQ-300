"""Standalone local MCP smoke test. No Claude account or live app needed."""

import json
import os
import secrets
import socket
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path
from unittest.mock import patch

import uvicorn
from fastapi import FastAPI


def main():
    backend = Path(__file__).resolve().parents[1] / "backend"
    sys.path.insert(0, str(backend))
    from app import mcp_server as mcp
    from app.main import mcp_endpoint

    app = FastAPI()
    app.post("/mcp")(mcp_endpoint)
    key = secrets.token_hex(32)
    marker = secrets.token_hex(8)
    with (
        tempfile.TemporaryDirectory() as root,
        socket.socket() as sock,
        patch.object(
            mcp, "cfg", return_value={"enabled": True, "access": "read", "root": root}
        ),
        patch.object(mcp, "token", return_value=key),
    ):
        Path(root, "probe.txt").write_text(marker, encoding="utf8")
        sock.bind(("127.0.0.1", 0))
        url = f"http://127.0.0.1:{sock.getsockname()[1]}/mcp"
        server = uvicorn.Server(uvicorn.Config(app, log_level="error", lifespan="off"))
        worker = threading.Thread(
            target=server.run, kwargs={"sockets": [sock]}, daemon=True
        )
        worker.start()

        def proxy(token, calls):
            env = dict(os.environ, AIIQ_MCP_TOKEN=token, NO_PROXY="127.0.0.1")
            env.pop("AIIQ_BRIDGE_PORT", None)
            data = "".join(
                json.dumps(
                    {"jsonrpc": "2.0", "id": i, "method": method, "params": params}
                )
                + "\n"
                for i, (method, params) in enumerate(calls, 1)
            )
            out = subprocess.check_output(
                [sys.executable, str(backend / "app/mcp_stdio_proxy.py"), url],
                input=data.encode(),
                env=env,
                timeout=25,
            )
            return [json.loads(line) for line in out.splitlines()]

        try:
            deadline = time.monotonic() + 10
            while not server.started:
                if not worker.is_alive() or time.monotonic() > deadline:
                    raise RuntimeError("MCP server failed to start")
                time.sleep(0.05)
            (denied,) = proxy("invalid", [("ping", {})])
            assert "401" in denied["error"]["message"], denied
            assert mcp.allowed_request(
                {"authorization": "Bearer " + key}, "127.0.0.1", True
            )
            hello, listing, result = proxy(
                key,
                [
                    (
                        "initialize",
                        {
                            "protocolVersion": "2025-06-18",
                            "capabilities": {},
                            "clientInfo": {"name": "local-probe", "version": "1"},
                        },
                    ),
                    ("tools/list", {}),
                    (
                        "tools/call",
                        {"name": "read_file", "arguments": {"path": "probe.txt"}},
                    ),
                ],
            )
            assert hello["result"]["serverInfo"]["name"] == "AI IQ 300"
            names = {t["name"] for t in listing["result"]["tools"]}
            assert "read_file" in names and "write_file" not in names
            assert not result["result"].get("isError") and marker in str(
                result["result"]["content"]
            ), result
            print(
                f"PASS local MCP: initialize, {len(names)} tools, read_file, invalid token and remote rejected"
            )
        finally:
            server.should_exit = True
            worker.join(5)


if __name__ == "__main__":
    main()
