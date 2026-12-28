"""An MCP server tried outside the app before it is connected: does it start, what does it offer, does a tool answer; with the real error when it does not.
Usage: <command> [args ...]   |   <https://address/mcp> [--header "Authorization=Bearer NAME_OF_ENV"]   then: [--call tool {"arg": 1}] [--full]

Sends initialize, tools/list (resources, prompts) and, with --call, one tool. "--" before the command keeps its own options. Values in env are not printed; a header
value written as $NAME is taken from the environment. Weighs what its tool texts cost in every request.
"""
from __future__ import annotations

import json
import os
import queue
import re
import shutil
import subprocess
import sys
import threading
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "_lib"))
import webkit as wk  # noqa: E402

INIT = {"protocolVersion": "2025-06-18", "capabilities": {}, "clientInfo": {"name": "mcp-probe", "version": "1.0"}}


class Stdio:
    def __init__(self, cmd: list[str]):
        exe = shutil.which(cmd[0])
        if not exe:
            raise SystemExit(f"{cmd[0]} is not on this computer")
        self.p = subprocess.Popen([exe, *cmd[1:]], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, shell=False)
        self.q: queue.Queue = queue.Queue()
        self.err: list[str] = []
        threading.Thread(target=lambda: [self.q.put(x) for x in self.p.stdout] + [self.q.put(None)], daemon=True).start()
        threading.Thread(target=lambda: [self.err.append(x.decode("utf-8", "replace").rstrip()) for x in self.p.stderr], daemon=True).start()
        self.n, self.noise = 0, 0

    def send(self, m: dict) -> None:
        try:
            self.p.stdin.write((json.dumps(m) + "\n").encode())
            self.p.stdin.flush()
        except OSError:
            pass

    def ask(self, method: str, params: dict, wait: float) -> dict:
        self.n += 1
        self.send({"jsonrpc": "2.0", "id": self.n, "method": method, "params": params})
        end = time.time() + wait
        while time.time() < end:
            try:
                x = self.q.get(timeout=max(0.1, end - time.time()))
            except queue.Empty:
                break
            if x is None:
                time.sleep(0.3)
                raise SystemExit(f"it ended by itself (exit {self.p.poll()}):\n" + "\n".join(self.err[-15:]))
            try:
                m = json.loads(x)
            except ValueError:
                self.noise += 1
                continue
            if m.get("id") == self.n and "method" not in m:
                return m
        raise SystemExit(f"no answer to {method} in {wait:.0f} s\n" + "\n".join(self.err[-15:]))

    def tell(self, method: str) -> None:
        self.send({"jsonrpc": "2.0", "method": method})

    def close(self) -> None:
        self.p.stdin.close()
        try:
            self.p.wait(4)
        except subprocess.TimeoutExpired:
            if sys.platform == "win32":
                subprocess.run(["taskkill", "/T", "/F", "/PID", str(self.p.pid)], capture_output=True)
            else:
                self.p.kill()


class Web:
    def __init__(self, url: str, header: str):
        import httpx
        k, _, v = header.partition("=")
        self.c = httpx.Client(timeout=60, follow_redirects=True, headers={"Accept": "application/json, text/event-stream", **({k: re.sub(r"\$(\w+)", lambda m: os.environ.get(m[1], ""), v)} if v else {})})
        self.url, self.n, self.noise, self.err = url, 0, 0, []

    def ask(self, method: str, params: dict, wait: float) -> dict:
        self.n += 1
        r = self.c.post(self.url, json={"jsonrpc": "2.0", "id": self.n, "method": method, "params": params}, timeout=wait)
        if s := r.headers.get("mcp-session-id"):
            self.c.headers["Mcp-Session-Id"] = s
        if r.status_code == 401:
            raise SystemExit("it wants a sign-in (401): connect it with mcp_add, the user presses Sign in under Settings > MCP; or it takes a token with --header")
        if r.status_code >= 400:
            raise SystemExit(f"{r.status_code}: {r.text[:300]}")
        for d in re.findall(r"(?m)^data: ?(.*)$", r.text) if "event-stream" in r.headers.get("content-type", "") else [r.text]:
            try:
                if (m := json.loads(d)).get("id") == self.n:
                    return m
            except ValueError:
                pass
        raise SystemExit(f"no MCP answer at this address ({r.headers.get('content-type')}): {r.text[:200]}")

    def tell(self, method: str) -> None:
        self.c.post(self.url, json={"jsonrpc": "2.0", "method": method})

    def close(self) -> None:
        self.c.close()


def main(argv: list[str]) -> None:
    call, args, header, full = "", {}, "", False
    if "--call" in argv:
        i = argv.index("--call")
        call = argv[i + 1]
        if len(argv) > i + 2 and argv[i + 2].startswith("{"):
            args = json.loads(argv[i + 2])
            del argv[i + 2]
        del argv[i:i + 2]
    if "--header" in argv:
        i = argv.index("--header")
        header = argv[i + 1]
        del argv[i:i + 2]
    if argv[-1:] == ["--full"]:
        full, argv = True, argv[:-1]
    cmd = argv[1:] if argv[:1] == ["--"] else argv
    if not cmd:
        print(__doc__)
        raise SystemExit(2)
    t0 = time.time()
    s = Web(cmd[0], header) if cmd[0].startswith("http") else Stdio(cmd)
    try:
        r = s.ask("initialize", INIT, 120)
        if "error" in r:
            raise SystemExit(f"refused: {r['error']}")
        r = r["result"]
        print(f"{r.get('serverInfo', {}).get('name')} {r.get('serverInfo', {}).get('version', '')}, protocol {r['protocolVersion']}, ready in {time.time() - t0:.1f} s; offers {', '.join(r.get('capabilities', {})) or 'nothing'}")
        s.tell("notifications/initialized")
        tools = s.ask("tools/list", {}, 30).get("result", {}).get("tools", []) if "tools" in r.get("capabilities", {}) else []
        weight = sum(len(json.dumps(t)) for t in tools) // 4
        print(f"{len(tools)} tools, about {weight} tokens" + (" in every request: heavy" if weight > 8000 else ""))
        for t in tools:
            p = t.get("inputSchema", {})
            need = p.get("required", [])
            print(f"- {t['name']}({', '.join(k if k in need else k + '?' for k in p.get('properties', {}))}): " + (t.get("description") or "NO DESCRIPTION: a model will not know when to use it").strip().split("\n")[0][:9999 if full else 110])
        for k, m in (("resources", "resources/list"), ("prompts", "prompts/list")):
            if k in r.get("capabilities", {}) and (x := s.ask(m, {}, 30).get("result", {}).get(k)):
                print(f"{len(x)} {k}: " + ", ".join(i.get("name", "?") for i in x[:10]))
        if call:
            t1 = time.time()
            a = s.ask("tools/call", {"name": call, "arguments": args}, 120)
            x = a.get("result", a.get("error"))
            text = "\n".join(c.get("text", f"<{c['type']}>") for c in x.get("content", [])) if isinstance(x, dict) and "content" in x else json.dumps(x, ensure_ascii=False)
            print(f"\n{call} answered in {time.time() - t1:.1f} s" + (" WITH AN ERROR" if "error" in a or x.get("isError") else "") + f":\n{text[:3000]}")
        if s.noise:
            print(f"\n{s.noise} lines on stdout were no MCP: a server must log to stderr")
    finally:
        s.close()


if __name__ == "__main__":
    wk.utf8()
    main(sys.argv[1:])
