"""AI IQ 300 as one MCP command (stdio), without its window: for a container or a directory such as Glama that starts a
server itself. On your own computer you do not need it: Settings > MCP > Other programs connects them to the open app.

    python backend/mcp_start.py

It starts the app on a free port of this computer only, switches its MCP server on and passes stdin / stdout to it. It
has a data folder of its own (AIIQ_DATA, or .aiiq-mcp in the home folder), so it never touches the settings, chats or
keys of an installed AI IQ 300. AIIQ_MCP_ACCESS is read, auto (standard, the default) or full. AIIQ_LANG is the language
of a new data folder (en by default).
"""
from __future__ import annotations

import os
import socket
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
WAIT = 120  # seconds for the first start


def main() -> int:
    os.environ.setdefault("AIIQ_DATA", str(Path.home() / ".aiiq-mcp"))
    Path(os.environ["AIIQ_DATA"]).mkdir(parents=True, exist_ok=True)
    os.chdir(HERE)
    sys.path.insert(0, str(HERE))
    out, sys.stdout = sys.stdout, sys.stderr  # stdout carries the protocol only
    from app import config, mcp_server
    if not config.SETTINGS_FILE.exists():  # a new data folder: English, AIIQ_LANG picks another of the app's languages
        config.save_settings({"language": os.environ.get("AIIQ_LANG") or "en"})
    mcp_server.set_config(enabled=True, access=os.environ.get("AIIQ_MCP_ACCESS") or "auto")
    os.environ["AIIQ_MCP_TOKEN"] = mcp_server.token()
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
    env = {k: v for k, v in os.environ.items() if k != "AIIQ_MCP_TOKEN"}
    app = subprocess.Popen([sys.executable, "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", str(port),
                            "--log-level", "warning"], cwd=HERE, env=env, stdin=subprocess.DEVNULL, stdout=sys.stderr)
    try:
        end = time.monotonic() + WAIT
        while True:
            try:
                urllib.request.urlopen(f"http://127.0.0.1:{port}/api/health", timeout=2).close()
                break
            except OSError:
                if app.poll() is not None or time.monotonic() > end:
                    print("AI IQ 300 did not start.", file=sys.stderr)
                    return 1
                time.sleep(0.2)
        sys.stdout, sys.argv = out, [sys.argv[0], f"http://127.0.0.1:{port}/mcp"]
        from app import mcp_stdio_proxy
        mcp_stdio_proxy.main()
        return 0
    except KeyboardInterrupt:
        return 0
    finally:
        app.terminate()
        try:
            app.wait(10)
        except subprocess.TimeoutExpired:
            app.kill()


if __name__ == "__main__":
    sys.exit(main())
