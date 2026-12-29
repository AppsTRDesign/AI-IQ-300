"""MCP client: connects the MCP servers configured in Settings > MCP and exposes their tools to the model.

Transports: stdio (a local command, newline-delimited JSON-RPC) and Streamable HTTP (POST JSON-RPC; the reply is
JSON or an SSE stream). Servers start lazily on first use and are restarted after a crash or a settings change.
The model reaches every MCP tool through the single `mcp` tool (server, tool, arguments), so the tool list and
the prompt prefix stay stable while servers come and go.
A server that is a program on this computer sleeps while nobody uses it (2026-12-23): its tool list is remembered
(data/cache/mcp), the model sees the tools as always, and the program starts with the first call. Seven servers kept
about 40 processes and 900 MB from the app's start on, most of them never called.
"""
from __future__ import annotations

import asyncio
import functools
import json
import math
import os
import re
import shutil
from pathlib import Path
import sys
import time
import uuid
from dataclasses import dataclass, field


from . import aside
from .config import DATA_DIR, get_secret, load_settings

PROTOCOL = "2025-06-18"
START_TIMEOUT = 20
CALL_TIMEOUT = 120
TOOL_TIMEOUT = 900  # a server's own tool may render or build for minutes; the user's stop ends the wait at any time
from .config import VERSION as _APP_VERSION

CLIENT = {"name": "AI IQ 300", "version": _APP_VERSION}
ID_RE = re.compile(r"^[a-z0-9_-]{1,32}$")


class MCPError(Exception):
    pass


ON_CHANGE: list = []  # called when a server came up, went down or signed in, whoever caused it (main.py tells the windows)


def _changed() -> None:
    for tell in ON_CHANGE:
        try:
            tell()
        except Exception:  # noqa: BLE001 - telling a window never stops a server
            pass


# Commands that install or log in and then exit (pasted from a product page as "the MCP"): not servers.
INSTALLER = re.compile(r"\b(skills\s+add|npm\s+(i|install)\b|pip\s+install|auth\s+login|claude\s+mcp\s+add)\b", re.I)


@functools.lru_cache(maxsize=1)
def redirection_guard() -> bool:
    """Windows' RedirectionGuard is on for this process (and all it starts): junctions a normal user made cannot be
    followed ("os error 448"). Inherited from an Inno Setup installer the app was opened from (2026-12-28)."""
    if sys.platform != "win32":
        return False
    import ctypes
    k, flags = ctypes.WinDLL("kernel32"), ctypes.c_uint32(0)
    k.GetCurrentProcess.restype = ctypes.c_void_p
    k.GetProcessMitigationPolicy.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_void_p, ctypes.c_size_t]
    try:  # 16 = ProcessRedirectionTrustPolicy; an older Windows does not know it and returns 0
        return bool(k.GetProcessMitigationPolicy(k.GetCurrentProcess(), 16, ctypes.byref(flags), 4)) and bool(flags.value & 1)
    except OSError:
        return False


def split_command(command: str, args: list) -> tuple[str, list[str]]:
    """'npx -y pkg dir' typed into the command field becomes ('npx', ['-y', 'pkg', 'dir']) - the whole line was looked
    up as one program name before ("FileNotFoundError"). npx gets -y, so it never waits for "Ok to proceed?"."""
    import shlex
    command = (command or "").strip()
    args = [str(a) for a in args or []]
    if command and not shutil.which(command) and re.search(r"\s", command):
        try:
            parts = shlex.split(command, posix=sys.platform != "win32")
        except ValueError:
            parts = command.split()
        parts = [p.strip('"') for p in parts]
        command, args = parts[0], parts[1:] + args
    if re.fullmatch(r"npx(\.cmd)?", os.path.basename(command), re.I) and not {"-y", "--yes"} & set(args):
        args = ["-y", *args]
    return command, args


def secret_parts(sid: str) -> dict:
    """env / headers values live in secrets.json (they often hold tokens); settings keep only their names."""
    try:
        v = json.loads(get_secret(f"mcp_{sid}") or "{}")
        return v if isinstance(v, dict) else {}
    except json.JSONDecodeError:
        return {}


def servers_cfg() -> dict[str, dict]:
    out = {}
    for k, v in (load_settings().get("mcp_servers") or {}).items():
        if v and (v.get("command") or v.get("url")):  # an empty entry never starts (shown as broken in Settings)
            sec = secret_parts(k)
            out[k] = {**v, "env": sec.get("env") or {}, "headers": sec.get("headers") or {}}
    return out


def _signature(cfg: dict) -> str:
    return json.dumps({k: cfg.get(k) for k in ("transport", "command", "args", "env", "url", "headers")}, sort_keys=True)


@dataclass
class Server:
    sid: str
    cfg: dict
    tools: list[dict] = field(default_factory=list)
    error: str | None = None
    signed_out: bool = False  # it runs, but its account's sign-in has ended (connections.microsoft_check)
    # it ran and went down by itself (crash, local port closed): Settings shows this, the next use starts it again
    exited: str = ""
    starting: asyncio.Task | None = None
    asleep: bool = False  # its tools are known, its program is not running: the first call starts it
    used: float = field(default_factory=time.time)
    calls: int = 0
    failed_at: float = 0
    proc: asyncio.subprocess.Process | None = None
    session: str | None = None  # Streamable HTTP: Mcp-Session-Id
    _next: int = 0
    _pending: dict = field(default_factory=dict)
    _reader: asyncio.Task | None = None
    _lock: asyncio.Lock = field(default_factory=asyncio.Lock)
    started: bool = False
    stderr: list[str] = field(default_factory=list)
    # legacy HTTP+SSE transport (servers whose address ends in /sse, or that refuse Streamable HTTP POSTs with 404/405):
    # one GET event stream carries every answer, requests are POSTed to the "endpoint" the stream names first
    sse: bool = False
    _sse_post: str | None = None
    _sse_task: asyncio.Task | None = None

    @property
    def sig(self) -> str:
        return _signature(self.cfg)

    @property
    def http(self) -> bool:
        return self.cfg.get("transport", "stdio") == "http"

    def _init_timeout(self) -> float:
        """The first answer of a server. npx / uvx / docker download the package on their first run (a minute and
        more on a slow line): 20 s showed "TimeoutError" for servers that work, so they get two minutes."""
        if self.http:
            return 30
        cmd = os.path.basename(split_command(self.cfg.get("command") or "", self.cfg.get("args") or [])[0]).lower()
        return 120 if re.match(r"(npx|uvx|uv|pnpm|pnpx|bunx|bun|docker|pipx)(\.cmd|\.exe)?$", cmd) else 45

    # ------------------------------------------------------------------ lifecycle
    async def start(self) -> None:
        self.signed_out = False
        self.error, self.exited = None, ""
        if not self.asleep:  # woken up: what is known of it stays in the lists while it starts
            self.tools = []
        hello = {"protocolVersion": PROTOCOL, "capabilities": {}, "clientInfo": CLIENT}
        try:
            if not self.http:
                await self._spawn()
            elif re.search(r"/sse/?(\?|$)", self.cfg.get("url") or ""):
                self.sse = True
                await self._sse_open()
            try:
                init = await self.request("initialize", hello, self._init_timeout())
            except MCPError as e:
                # Streamable HTTP refused (404 / 405): the server speaks the older HTTP+SSE transport
                if not (self.http and not self.sse and re.match(r"HTTP (404|405)\b", str(e))):
                    raise
                self.sse = True
                await self._sse_open()
                init = await self.request("initialize", hello, self._init_timeout())
            self.cfg["_server_info"] = init.get("serverInfo") or {}
            # the server's own "how to use me" text (MCP initialize.instructions): shown to the model, short
            self.cfg["_instructions"] = str(init.get("instructions") or "")[:600]
            await self.notify("notifications/initialized")
            tools, cursor = [], None
            for _ in range(20):  # paginated tools/list
                res = await self.request("tools/list", {"cursor": cursor} if cursor else {}, START_TIMEOUT)
                tools += res.get("tools") or []
                cursor = res.get("nextCursor")
                if not cursor:
                    break
            self.tools = [t for t in tools if isinstance(t, dict) and t.get("name")]
            self.started, self.asleep, self.used = True, False, time.time()
            _remember(self)
        except Exception as e:  # any failure: report it in the UI and to the model, never crash the app
            # A program that exited at once ("OAuth credentials not found ...") wrote why on stderr: wait for that text
            # (it came after the error was composed, and the row said only "server is not running").
            rd = getattr(self, "_err_reader", None)
            if rd and self.proc and not rd.done():
                try:
                    await asyncio.wait_for(asyncio.shield(rd), 2)
                except (asyncio.TimeoutError, Exception):  # noqa: BLE001
                    pass
            if self.proc and self.proc.returncode is not None and "not running" in str(e):
                e = MCPError(f"the program exited (code {self.proc.returncode})")
            self.error = _short(e) + (f" | {' '.join(self.stderr[-4:])[:700]}" if self.stderr else "")
            self.failed_at = time.time()
            self.asleep, self.tools = False, []
            await self.stop()
        _changed()

    def _went_down(self, why: str) -> None:
        """Nobody stopped it and it is gone: its tools leave the lists at once (the row said "Starting..." for ever)."""
        self.started, self.exited = False, why
        _changed()

    async def _spawn(self) -> None:
        cmd, args = split_command(self.cfg.get("command") or "", self.cfg.get("args") or [])
        if not cmd:
            raise MCPError("no command")
        if re.search(r"\bskills(@[\w.-]+)?\s+(add|install)\b", " ".join([cmd, *args]), re.I):
            raise MCPError(f"'{' '.join([cmd, *args])}' installs skills (SKILL.md instructions), not an MCP server. "
                           "Import them in the Skills page: paste the same command into its import box and pick "
                           "the skills you want.")
        if INSTALLER.search(" ".join([cmd, *args])):
            raise MCPError(f"'{' '.join([cmd, *args])}' installs something and exits; it is not an MCP server. "
                           "An MCP server command keeps running (e.g. npx -y @modelcontextprotocol/server-filesystem "
                           "C:/folder). For a hosted service use the http transport with its MCP URL.")
        # npx -> npx.cmd on Windows; uv / uvx installed with the app live next to its Python (not always on PATH)
        exe = shutil.which(cmd) or shutil.which(cmd, path=os.path.dirname(sys.executable))
        if not exe:
            need = {"npx": "Node.js (nodejs.org)", "npm": "Node.js (nodejs.org)", "node": "Node.js (nodejs.org)",
                    "uvx": "uv (docs.astral.sh/uv)", "uv": "uv (docs.astral.sh/uv)", "docker": "Docker Desktop"}
            raise MCPError(f"'{cmd}' was not found on this computer" + (f": install {need[cmd]}" if cmd in need else "")
                           + " (or give the full path of the program).")
        # A .cmd/.bat (npx, npm, uvx shims) is started directly: Windows runs it through cmd itself and quotes a
        # path with spaces ("D:\Program Files\nodejs\npx.cmd") correctly. Wrapping it in "cmd /c" broke such paths.
        env = {**os.environ, **{str(k): str(v) for k, v in (self.cfg.get("env") or {}).items()}}
        if Path(exe).stem.lower() in ("uv", "uvx") and "UV_CACHE_DIR" not in (self.cfg.get("env") or {}):
            # The servers of uv get the app's own cache: a pywin32 left half-installed in the shared cache of this
            # computer stopped ElevenLabs on every start ("failed to remove directory ... os error 32"), while a cache
            # of its own installed it at once (2026-12-27). Other programs' uv state no longer breaks a connector.
            env["UV_CACHE_DIR"] = str(DATA_DIR / "cache" / "uv")
        if Path(exe).stem.lower() in ("uv", "uvx") and "UV_PYTHON" not in env and redirection_guard():
            # uv's own Pythons are reached through a junction, which this process may not follow: the app's Python instead
            env["UV_PYTHON"] = getattr(sys, "_base_executable", "") or sys.executable
        self.proc = await asyncio.create_subprocess_exec(
            exe, *args, stdin=asyncio.subprocess.PIPE, stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE,
            env=env, cwd=self.cfg.get("cwd") or None, limit=16 * 1024 * 1024,
            creationflags=0x08000000 if sys.platform == "win32" else 0)  # CREATE_NO_WINDOW
        self._reader = asyncio.create_task(self._read_stdout())
        self._err_reader = asyncio.create_task(self._read_stderr())

    async def stop(self) -> None:
        self.started = False
        for fut in self._pending.values():
            if not fut.done():
                fut.set_exception(MCPError("server stopped"))
        self._pending.clear()
        if self._reader:
            self._reader.cancel()
            self._reader = None
        if self._sse_task:
            self._sse_task.cancel()
            self._sse_task = None
            self._sse_post = None
        if self.proc and self.proc.returncode is None:
            try:
                # npx and uvx are only starters: the server itself is their child and outlived them when it did not
                # watch its input
                await asyncio.to_thread(_kill_children, self.proc.pid)
                self.proc.kill()
                await asyncio.wait_for(self.proc.wait(), 5)
            except Exception:
                pass
        self.proc = None
        self.session = None

    async def wake(self) -> None:
        async with self._lock:  # not while it is still being put to sleep
            if not self.alive:
                await self.start()
        if _servers.get(self.sid) is not self:  # switched off meanwhile
            await self.stop()
        elif self.cfg.get("managed") == "microsoft":
            from . import connections
            aside.background(connections.microsoft_check())

    async def sleep(self) -> None:
        async with self._lock:
            if self.alive and not self._pending:
                self.asleep = True
                await self.stop()
        _changed()

    @property
    def ready(self) -> bool:
        """Its tools can be called: it runs, or it starts with the call."""
        return self.alive or self.asleep

    @property
    def alive(self) -> bool:
        if self.cfg.get("transport", "stdio") == "stdio":
            return self.started and self.proc is not None and self.proc.returncode is None
        if self.sse:
            return self.started and self._sse_task is not None and not self._sse_task.done()
        return self.started

    # ------------------------------------------------------------------ legacy HTTP+SSE
    async def _sse_open(self) -> None:
        import httpx
        from urllib.parse import urljoin
        url = self.cfg["url"]
        headers = await self._auth_headers({"Accept": "text/event-stream"})
        loop = asyncio.get_running_loop()
        ready = loop.create_future()

        def handle(event: str, data: str) -> None:
            if event == "endpoint":
                self._sse_post = urljoin(url, data.strip())  # checked in _sse_send
                if not ready.done():
                    ready.set_result(True)
                return
            try:
                msg = json.loads(data)
            except ValueError:
                return
            for m in msg if isinstance(msg, list) else [msg]:
                self._dispatch(m)

        async def run() -> None:
            try:
                async with httpx.AsyncClient(timeout=httpx.Timeout(30, read=None), follow_redirects=True, event_hooks=_guard(url)) as c, \
                        c.stream("GET", url, headers=headers) as r:
                    if r.status_code == 401 or (r.status_code == 403 and "resource_metadata" in r.headers.get("www-authenticate", "")):
                        raise MCPError(f"SIGN_IN_REQUIRED: HTTP {r.status_code} - this server needs you to sign in")
                    if r.status_code >= 400:
                        raise MCPError(f"HTTP {r.status_code}: {(await r.aread()).decode(errors='replace')[:200]}")
                    event, data = "message", []
                    async for line in r.aiter_lines():
                        if line == "":
                            if data:
                                handle(event, "\n".join(data))
                            event, data = "message", []
                        elif line.startswith("event:"):
                            event = line[6:].strip()
                        elif line.startswith("data:"):
                            data.append(line[5:].lstrip())
            except Exception as e:  # noqa: BLE001
                if not ready.done():
                    ready.set_exception(e if isinstance(e, MCPError) else MCPError(_short(e)))
            finally:
                for fut in self._pending.values():
                    if not fut.done():
                        fut.set_exception(MCPError("the server closed its event stream"))
                if not ready.done():
                    ready.set_exception(MCPError("the server closed its event stream"))
                if self.started:
                    self._went_down("the server closed its event stream")

        self._sse_task = asyncio.create_task(run())
        await asyncio.wait_for(ready, 30)

    async def _sse_send(self, msg: dict) -> None:
        from .llm.providers import pooled
        if not self._sse_post:
            raise MCPError("server is not running")
        await _keep_out(self.cfg["url"], self._sse_post)
        headers = await self._auth_headers({"Content-Type": "application/json"})
        async with pooled(timeout=CALL_TIMEOUT) as c:
            r = await c.post(self._sse_post, json=msg, headers=headers)
        if r.status_code >= 400:
            raise MCPError(f"HTTP {r.status_code}: {r.text[:200]}")

    async def _auth_headers(self, base: dict) -> dict:
        headers = {**base, **{str(k): str(v) for k, v in (self.cfg.get("headers") or {}).items()}}
        if not any(k.lower() == "authorization" for k in headers) and (tok := await bearer(self.sid)):
            headers["Authorization"] = f"Bearer {tok}"  # signed in with the server's own OAuth (Settings > MCP)
        return headers

    # ------------------------------------------------------------------ stdio
    async def _read_stdout(self) -> None:
        proc = self.proc  # (see _read_stderr: self.proc may be cleared while this waits)
        if not (proc and proc.stdout):
            return
        try:
            while line := await proc.stdout.readline():
                try:
                    msg = json.loads(line)
                except json.JSONDecodeError:
                    continue  # servers sometimes print logs on stdout
                self._dispatch(msg)
        finally:
            for fut in self._pending.values():
                if not fut.done():
                    fut.set_exception(MCPError("server exited"))
            if self.started and self.proc is proc:
                try:
                    await asyncio.wait_for(proc.wait(), 2)
                except asyncio.TimeoutError:
                    pass
                if self.started and self.proc is proc:
                    self._went_down(f"the program stopped by itself (code {proc.returncode})"
                                    + (f" | {' '.join(self.stderr[-4:])[:700]}" if self.stderr else ""))

    async def _read_stderr(self) -> None:
        # The process is held locally: stopping / restarting the server sets self.proc to None while this reader still
        # waits ("'NoneType' object has no attribute 'stderr'" in the log after every restart).
        proc = self.proc
        if not (proc and proc.stderr):
            return
        try:
            while line := await proc.stderr.readline():
                self.stderr = (self.stderr + [line.decode(errors="replace").strip()])[-20:]
        except (OSError, ValueError, asyncio.CancelledError):
            pass

    def _dispatch(self, msg: dict) -> None:
        if not isinstance(msg, dict):
            return
        if "id" in msg and ("result" in msg or "error" in msg):
            fut = self._pending.pop(msg["id"], None)
            if fut and not fut.done():
                if msg.get("error"):
                    fut.set_exception(MCPError(str((msg["error"] or {}).get("message") or msg["error"])))
                else:
                    fut.set_result(msg.get("result") or {})
        elif "id" in msg and msg.get("method"):  # a server->client request (ping, roots...): answer politely
            reply = {"jsonrpc": "2.0", "id": msg["id"],
                     **({"result": {}} if msg["method"] == "ping" else {"error": {"code": -32601, "message": "not supported"}})}
            if self.sse:
                aside.background(self._sse_send(reply))
            elif self.proc and self.proc.stdin:
                self.proc.stdin.write((json.dumps(reply) + "\n").encode())

    # ------------------------------------------------------------------ JSON-RPC
    async def request(self, method: str, params: dict, timeout: float = CALL_TIMEOUT) -> dict:
        self._next += 1
        rid = self._next
        msg = {"jsonrpc": "2.0", "id": rid, "method": method, "params": params}
        if self.sse:
            fut = asyncio.get_running_loop().create_future()
            self._pending[rid] = fut
            try:
                await self._sse_send(msg)
                return await asyncio.wait_for(fut, timeout)
            finally:
                self._pending.pop(rid, None)
        if self.cfg.get("transport", "stdio") == "http":
            return await asyncio.wait_for(self._http(msg), timeout)
        if not (self.proc and self.proc.stdin) or self.proc.returncode is not None:
            raise MCPError("server is not running")
        fut = asyncio.get_running_loop().create_future()
        self._pending[rid] = fut
        self.proc.stdin.write((json.dumps(msg, ensure_ascii=False) + "\n").encode())
        await self.proc.stdin.drain()
        try:
            return await asyncio.wait_for(fut, timeout)
        finally:
            self._pending.pop(rid, None)

    async def notify(self, method: str) -> None:
        msg = {"jsonrpc": "2.0", "method": method}
        if self.sse:
            await self._sse_send(msg)
        elif self.cfg.get("transport", "stdio") == "http":
            await self._http(msg, expect=False)
        elif self.proc and self.proc.stdin:
            self.proc.stdin.write((json.dumps(msg) + "\n").encode())
            await self.proc.stdin.drain()

    async def _http(self, msg: dict, expect: bool = True, retried: bool = False) -> dict:
        from .llm.providers import pooled
        headers = await self._auth_headers({"Content-Type": "application/json", "Accept": "application/json, text/event-stream",
                                            "MCP-Protocol-Version": PROTOCOL})
        if self.session:
            headers["Mcp-Session-Id"] = self.session
        own_key = any(k.lower() == "authorization" for k in (self.cfg.get("headers") or {}))
        async with pooled(timeout=TOOL_TIMEOUT if msg.get("method") == "tools/call" else CALL_TIMEOUT) as c, c.stream("POST", self.cfg["url"], json=msg, headers=headers) as r:
            if r.status_code >= 400:
                raw = await r.aread()
                body = raw.decode(errors="replace")[:300]
                if r.status_code == 404 and self.session and not retried:
                    self.session = None  # the server forgot the session (restart on its side): start a new one, with its handshake
                    if msg.get("method") != "initialize":
                        await self._http({"jsonrpc": "2.0", "id": f"again-{uuid.uuid4().hex[:8]}", "method": "initialize",
                                          "params": {"protocolVersion": PROTOCOL, "capabilities": {}, "clientInfo": CLIENT}}, True, True)
                        await self._http({"jsonrpc": "2.0", "method": "notifications/initialized"}, False, True)
                    return await self._http(msg, expect, True)
                if r.status_code == 401 and not own_key and not retried and oauth_data(self.sid).get("refresh_token"):
                    if await bearer(self.sid, force=True):  # the token died before its time: refresh once, retry once
                        return await self._http(msg, expect, True)
                # Any 401 is a sign-in (older servers send no resource_metadata: the Sign in button never showed);
                # a 403 only when the server points at its sign-in.
                if r.status_code == 401 or (r.status_code == 403 and "resource_metadata" in r.headers.get("www-authenticate", "")):
                    raise MCPError(f"SIGN_IN_REQUIRED: HTTP {r.status_code} - this server needs you to sign in: use "
                                   "the Sign in button (or add its API key as an Authorization header)")
                # Google's Workspace MCP servers answer tools/list with HTTP 403 and the full, valid tool list in the
                # body: the list was thrown away, so 8 of 9 Google servers showed no tools and the model only knew
                # Contacts. A JSON-RPC answer to this request is used whatever the status says.
                try:
                    d = json.loads(raw) if expect else None
                except ValueError:
                    d = None
                if isinstance(d, dict) and d.get("id") == msg.get("id") and ("result" in d or "error" in d):
                    self.session = r.headers.get("mcp-session-id") or self.session
                    if d.get("error"):
                        err = d["error"]
                        raise MCPError(f"HTTP {r.status_code}: " + str(err.get("message") or err if isinstance(err, dict) else err))
                    return d.get("result") or {}
                raise MCPError(f"HTTP {r.status_code}: {body}")
            self.session = r.headers.get("mcp-session-id") or self.session
            if not expect:
                return {}
            if "text/event-stream" in r.headers.get("content-type", ""):
                async for line in r.aiter_lines():
                    if line.startswith("data:"):
                        try:
                            d = json.loads(line[5:].strip())
                        except json.JSONDecodeError:
                            continue
                        if d.get("id") == msg["id"]:
                            if d.get("error"):
                                raise MCPError(str(d["error"].get("message") or d["error"]))
                            return d.get("result") or {}
                raise MCPError("no response in the event stream")
            d = json.loads(await r.aread() or b"{}")
            if isinstance(d, list):
                d = next((x for x in d if x.get("id") == msg["id"]), {})
            if d.get("error"):
                raise MCPError(str(d["error"].get("message") or d["error"]))
            return d.get("result") or {}

    async def call(self, tool: str, arguments: dict) -> tuple[bool, str]:
        try:
            res = await self.request("tools/call", {"name": tool, "arguments": arguments}, TOOL_TIMEOUT)
        except TimeoutError as e:  # its text is empty: the model read "failed:" and started the same job a second time
            raise MCPError(f"no answer within {TOOL_TIMEOUT // 60} minutes. The server may still be working on it: look for its result before "
                           "you start the same thing again") from e
        parts = []
        for c in res.get("content") or []:
            if c.get("type") == "text":
                parts.append(c.get("text", ""))
            elif c.get("type") == "resource":
                r = c.get("resource") or {}
                if r.get("text") is not None:
                    parts.append(r["text"])
                elif r.get("blob"):
                    parts.append(_save_media(self.sid, r["blob"], r.get("mimeType") or "", r.get("uri") or ""))
                else:
                    parts.append(f"[resource {r.get('uri', '')}]")
            elif c.get("type") in ("image", "audio") and c.get("data"):
                # A screenshot / generated picture / speech came back as base64: it used to become "[image content]"
                # and the model never had it. Saved as a file; the agent's mcp tool copies it into the working folder.
                parts.append(_save_media(self.sid, c["data"], c.get("mimeType") or "", ""))
            elif c.get("type") == "resource_link":
                parts.append(f"[resource {c.get('name') or ''} {c.get('uri', '')}]".replace("  ", " "))
            else:
                parts.append(f"[{c.get('type')} content]")
        if res.get("structuredContent") is not None and not parts:
            parts.append(json.dumps(res["structuredContent"], ensure_ascii=False))
        return not res.get("isError"), "\n".join(parts).strip() or "(empty result)"


_MEDIA_EXT = {"image/png": "png", "image/jpeg": "jpg", "image/webp": "webp", "image/gif": "gif", "image/svg+xml": "svg",
              "audio/mpeg": "mp3", "audio/mp3": "mp3", "audio/wav": "wav", "audio/x-wav": "wav", "audio/ogg": "ogg",
              "audio/webm": "webm", "application/pdf": "pdf", "video/mp4": "mp4"}


def _save_media(sid: str, data: str, mime: str, uri: str) -> str:
    """Base64 content of a tool result -> DATA_DIR/mcp_media/<server>-<time>.<ext>; the line names the file."""
    import base64
    import time
    from .config import DATA_DIR
    try:
        raw = base64.b64decode(data, validate=False)
    except (ValueError, TypeError):
        return f"[{mime or 'binary'} content, not decodable]"
    ext = _MEDIA_EXT.get(mime.split(";")[0].strip().lower()) or (os.path.splitext(uri)[1].lstrip(".")[:5] or "bin")
    folder = DATA_DIR / "mcp_media"
    try:
        folder.mkdir(parents=True, exist_ok=True)
        for old in sorted(folder.iterdir(), key=lambda p: p.stat().st_mtime)[:-200]:  # keep the newest 200
            old.unlink(missing_ok=True)
        name = re.sub(r"[^\w-]", "_", sid)[:32] + f"-{int(time.time() * 1000)}-{uuid.uuid4().hex[:6]}.{ext}"
        (folder / name).write_bytes(raw)
    except OSError as e:
        return f"[{mime or 'binary'} content, {len(raw)} bytes, not saved: {e}]"
    return f"[{mime or 'file'} saved: {(folder / name).as_posix()} ({max(1, len(raw) // 1024)} KB)]"


def friendly_error(server: str, err: str) -> str:
    """A failed server/call as the model should read it: what is wrong and what the user (not the model) must do,
    so it stops retrying and says it in one sentence."""
    kind = error_kind(err)
    # the button and page names as the user sees them, in the active language (a Turkish answer said "Sign in" for a
    # button labelled "Oturum aç")
    from .agents.checks import ui_text
    from .config import ui_lang
    lang = ui_lang()
    where = f"{ui_text(lang, 'settings', 'Settings')} > MCP"
    if kind == "auth":
        return (f"MCP server '{server}' needs the user's sign-in (its session expired or was never made): NONE of its "
                f"tools works until then, so call none of them again and look for no other way in. Tell the user to "
                f"press \"{ui_text(lang, 'mcp_signin', 'Sign in')}\" next to {server} in {where}, then ask again.")
    if kind == "program":
        return f"MCP server '{server}' cannot start: {err[:300]} None of its tools works; tell the user, do not retry."
    if kind == "setup":
        return (f"MCP server '{server}' is not set up: {err[:400]} None of its tools works until the user adds what it "
                f"asks for (a key, a credentials file or a setting from its own instructions: {where} > {server} > "
                f"\"{ui_text(lang, 'mcpx_add_keys', 'Add keys / settings')}\"). Tell the user; do not retry.")
    if kind in ("timeout", "network"):
        return f"MCP server '{server}' did not answer ({err[:200]}). Try once more later or continue without it."
    return f"MCP server '{server}' failed: {err[:400]}"


def configured_down(names=None) -> dict[str, str]:
    """Enabled servers that are configured but not running (sign-in needed, failed, still starting): id -> state."""
    out = {}
    for k, cfg in servers_cfg().items():
        if not cfg.get("enabled", True) or (names is not None and k not in names):
            continue
        s = _servers.get(k)
        if s and s.ready and not s.signed_out:
            continue
        if s and s.ready:
            out[k] = friendly_error(k, "SIGN_IN_REQUIRED")
            continue
        out[k] = friendly_error(k, s.error) if s and s.error else f"MCP server '{k}' is still starting."
    return out


def web_url(u: str) -> str:
    """A repository address as a browser opens it. npm and the registry keep git's own forms
    ("git+https://github.com/o/r.git", "git://...", "git+ssh://git@github.com/o/r.git", "git@github.com:o/r.git",
    "github:o/r"); a link with "git+" in front does not open in a browser. Anything that is still not http(s) -> ""."""
    u = (u or "").strip()
    if u.startswith("github:"):
        u = "https://github.com/" + u[7:]
    u = re.sub(r"^git\+", "", u)
    u = re.sub(r"^(?:ssh://)?git@([^:/]+)[:/]", r"https://\1/", u)
    u = re.sub(r"^git://", "https://", u)
    if not re.match(r"https?://", u):
        return ""
    u = re.sub(r"\.git(?=$|[#?])", "", u)
    return u.split("#")[0]


def _short(e: Exception) -> str:
    text = str(e) or type(e).__name__
    return f"{type(e).__name__}: {text}"[:400] if not isinstance(e, MCPError) else text[:400]


# ---------------------------------------------------------------------- manager
_servers: dict[str, Server] = {}
IDLE_CALLED, IDLE_UNUSED = 600, 60  # s: how long a program without calls keeps running (one that was never called: a minute)


def _kill_children(pid: int) -> None:
    import psutil
    try:
        for p in psutil.Process(pid).children(recursive=True):
            try:
                p.kill()
            except psutil.Error:
                pass
    except psutil.Error:
        pass


def lazy() -> bool:
    """Settings > Providers > Memory: programs start when they are needed."""
    return (load_settings().get("performance") or {}).get("lazy", True) is not False


def _list_file(sid: str):
    return DATA_DIR / "cache" / "mcp" / f"{sid}.json"


def _mark(s: Server) -> str:
    """Which command / settings a remembered list belongs to (a hash: the signature holds keys)."""
    import hashlib
    return hashlib.sha256(s.sig.encode()).hexdigest()


def _remember(s: Server) -> None:
    if s.http or not s.tools:
        return
    try:
        f = _list_file(s.sid)
        f.parent.mkdir(parents=True, exist_ok=True)
        tmp = f.with_suffix(".tmp")
        tmp.write_text(json.dumps({"of": _mark(s), "tools": s.tools, "info": s.cfg.get("_server_info") or {},
                                   "says": s.cfg.get("_instructions") or ""}, ensure_ascii=False), encoding="utf-8")
        os.replace(tmp, f)
    except (OSError, ValueError):
        pass  # not remembered: it starts with the app next time


def _recall(s: Server) -> bool:
    """The tool list of the last run with these very settings: the server counts as ready without its program."""
    if s.http:
        return False
    try:
        d = json.loads(_list_file(s.sid).read_text(encoding="utf-8"))
        if d["of"] != _mark(s) or not d["tools"]:
            return False
    except (OSError, ValueError, KeyError, TypeError):
        return False
    s.tools, s.asleep = d["tools"], True
    s.cfg["_server_info"], s.cfg["_instructions"] = d.get("info") or {}, d.get("says") or ""
    return True


async def sleeper() -> None:
    """Puts the programs of unused servers to sleep. One that was called may hold something for the task that called it
    (an open page, a chain of thoughts): it is left alone while any task runs."""
    while True:
        await asyncio.sleep(20)
        if not lazy():
            continue
        from .agents.runstate import RUNS
        for s in list(_servers.values()):
            idle = time.time() - s.used
            if s.http or not s.alive or s._pending or (s.starting and not s.starting.done()):
                continue
            if idle > (IDLE_CALLED if s.calls else IDLE_UNUSED) and not (s.calls and RUNS):
                try:
                    await s.sleep()
                except Exception:  # noqa: BLE001 - tried again next round
                    pass
RETRY_AFTER = 60  # s: a server that could not be reached (no internet yet, a local program not open yet) is tried again


def _settled(s: Server) -> bool:
    """Running, or failed for a reason that another try does not change (tried again by restart / a settings change)."""
    if s.ready:
        return True
    return bool(s.error) and not (error_kind(s.error) == "network" and time.time() - s.failed_at > RETRY_AFTER)


async def _begin(old: Server | None, new: Server) -> None:
    if old:
        await old.stop()
    await new.start()
    if _servers.get(new.sid) is not new:  # switched off or replaced while it was starting
        await new.stop()


async def ensure(sid: str | None = None) -> None:
    """Start enabled servers (or one) that are not running; restart those whose settings changed. Each one starts on
    its own: with one lock for all, switching a server off waited for another one's first download (up to 2 minutes)
    and its tools stayed in every list that long. A caller that stops waiting leaves the start running."""
    cfgs = servers_cfg()
    for old in [k for k in _servers if k not in cfgs or not cfgs[k].get("enabled", True)]:
        await drop(old)
    wait = []
    for k, cfg in cfgs.items():
        if (sid and k != sid) or not cfg.get("enabled", True):
            continue
        s = _servers.get(k)
        if s and s.sig == _signature(cfg):
            if s.starting and not s.starting.done():
                wait.append(s.starting)
                continue
            if s.asleep and (sid or not lazy()):  # asked for by name: it is about to be used
                s.starting = asyncio.create_task(s.wake())
                wait.append(s.starting)
                continue
            if _settled(s):
                continue
            if not sid and s.exited and not s.error and lazy() and _recall(s):  # it stopped by itself: up again when called
                continue
        elif s is None and not sid and lazy() and _recall(new := Server(k, dict(cfg))):
            _servers[k] = new
            _changed()
            continue
        new = _servers[k] = Server(k, dict(cfg))
        new.starting = asyncio.create_task(_begin(s, new))
        wait.append(new.starting)
    if wait:
        await asyncio.gather(*(asyncio.shield(w) for w in wait))


async def drop(sid: str) -> None:
    """Stop one server now (switched off, removed, disconnected): its tools are gone before the program has ended."""
    s = _servers.pop(sid, None)
    if s:
        s.started = False
        _changed()
        await s.stop()


async def restart(sid: str) -> Server | None:
    await drop(sid)
    await ensure(sid)
    return _servers.get(sid)


async def check() -> None:
    """Is what is shown as running still there? A stdio server that ends is noticed by itself; one reached over HTTP is
    asked (MCP ping). Called when a settings page that shows the servers opens."""
    async def one(s: Server) -> None:
        try:
            await s.request("ping", {}, 8)
        except MCPError as e:
            if "SIGN_IN_REQUIRED" in str(e):
                s.error, s.started = str(e), False
                _changed()
        except Exception as e:  # noqa: BLE001
            if s.started and error_kind(_short(e)) == "network":
                s._went_down(_short(e))
    await asyncio.gather(*(one(s) for s in list(_servers.values()) if s.http and not s.sse and s.alive))


async def shutdown() -> None:
    for s in list(_servers.values()):
        await s.stop()
    _servers.clear()


_LINK = re.compile(r"https?://[^\s'\"<>)\]]+")


def error_kind(err: str | None) -> str:
    """What kind of failure an error is, for the UI's message and its one useful button:
    auth (sign in), program (install Node.js / uv), setup (the server wants a key, a credentials file or a setting
    from its README), timeout (no answer in time), network, other."""
    if not err:
        return ""
    if "SIGN_IN_REQUIRED" in err:
        return "auth"
    if "was not found on this computer" in err:
        return "program"
    if re.search(r"TimeoutError|timed out", err):
        return "timeout"
    if re.search(r"ConnectError|getaddrinfo|Name or service|ConnectTimeout|SSL|certificate", err):
        return "network"
    if re.search(r"credential|api[ _-]?key|\btoken\b|environment variable|\benv\b|not set|is required|missing|"
                 r"oauth|client[ _-]?(id|secret)|\.json\b|config|permission denied|unauthori[sz]ed", err, re.I):
        return "setup"
    return "other"


def status() -> dict[str, dict]:
    out = {}
    for k, cfg in servers_cfg().items():
        s = _servers.get(k)
        err = (s.error or (None if s.ready else s.exited) or None) if s else None
        info = (s.cfg.get("_server_info") if s else None) or {}
        out[k] = {"enabled": cfg.get("enabled", True), "running": bool(s and s.ready and not s.signed_out), "error": err,
                  "asleep": bool(s and s.asleep),
                  "needs_auth": bool(err and "SIGN_IN_REQUIRED" in err) or bool(s and s.ready and s.signed_out),
                  "error_kind": error_kind(err), "links": list(dict.fromkeys(_LINK.findall(err or "")))[:3],
                  "info": {"title": info.get("title") or info.get("name") or "", "version": str(info.get("version") or ""),
                           "website": web_url(str(info.get("websiteUrl") or "")),  # a link in the app: never "javascript:" (finding 1503)
                           # the server's own words about itself (serverInfo.description, else its instructions):
                           # shown instead of a text the app writes for it
                           "description": str(info.get("description") or "")[:400]
                           or _first_sentence((s.cfg.get("_instructions") if s else "") or "", 300)
                           or str((cfg.get("bundle") or {}).get("description") or "")[:400]},
                  "sse": bool(s and s.sse),
                  "signin": dict(_OAUTH_STATE.get(k) or {}),
                  "signed_in": bool(oauth_data(k).get("access_token")),
                  "tools": [{"name": t["name"], "description": (t.get("description") or "")[:300],
                             "read_only": bool((t.get("annotations") or {}).get("readOnlyHint")),
                             "input_schema": t.get("inputSchema") or {}} for t in (s.tools if s else [])]}
    return out


def available_tools() -> list[tuple[str, dict]]:
    return [(k, t) for k, s in _servers.items() if s.ready for t in s.tools]


def _schema_hint(schema: dict) -> str:
    props = (schema or {}).get("properties") or {}
    req = set((schema or {}).get("required") or [])
    bits = [f"{n}{'' if n in req else '?'}:{(p or {}).get('type', 'any')}" for n, p in list(props.items())[:12]]
    return "{" + ", ".join(bits) + "}"


@functools.lru_cache(1)
def _chip_sentences() -> tuple[str, ...]:
    """What the composer's MCP chip writes in front of a request, in every language of the app."""
    from .config import LANG_DIR
    out = set()
    for f in LANG_DIR.glob("*.json"):
        try:
            out.add(str(json.loads(f.read_text(encoding="utf-8")).get("mcp_say") or ""))
        except (OSError, ValueError):
            continue
    return tuple(s for s in out if "{name}" in s)


def picked_tools(request: str) -> list[tuple[str, str]]:
    """'server/tool' names in the request (the composer's MCP tool chip, or typed) whose server is configured."""
    # A #server/tool chip or the MCP mode chip's sentence names a tool even when that server is not installed (then the
    # model is told so); a bare "a/b" counts only when "a" is a configured server ("stdio/http MCP" is no tool).
    cfg, said = servers_cfg(), _chip_sentences()
    out = []
    for m in re.finditer(r"(#?)\b([a-z0-9_-]{1,32})/([A-Za-z0-9_.-]{1,64})\b", request or ""):
        if m.group(1) or m.group(2) in cfg or any(s.replace("{name}", f"{m.group(2)}/{m.group(3)}") in request for s in said):
            out.append((m.group(2), m.group(3)))
    return list(dict.fromkeys(out))


def hidden_servers() -> set[str]:
    """Listed once, not twice: Playwright MCP serving as THE browser has its tools offered directly (browser_click ...).
    Every other server that is switched on goes to the model (2026-12-22, the user's rule: nothing is hidden)."""
    from .tools import pw_bridge
    return {pw_bridge._state["server"]} if pw_bridge.active() else set()


def google_refused() -> str:
    """Google's servers list their tools but refuse every call while the Cloud project is not in Google's Developer
    Preview: said next to them, so the model does not take it for a scope or sign-in problem."""
    from . import connections
    on = sorted(k for k, s in _servers.items() if s.alive and s.cfg.get("managed") == "google")
    if not on or not connections.google_mcp_blocked():
        return ""
    return (f"\nAt the last check Google refused the calls of {', '.join(on)}: these servers need Google's Workspace "
            "Developer Preview for this account's project (not a scope or sign-in problem). The built-in google tool "
            "does the same work with the same sign-in.")


def prompt_section(request: str = "", brief: bool = False) -> str:
    """The connected servers and their tools. request: only a tool the user picked with the composer's chip
    (server/tool) is read from it - nothing is chosen by the words of the message. brief: for a model on this
    computer, one line per server (every tool line costs a CPU reading time); mcp tool="list" shows the rest."""
    picked = picked_tools(request)
    # a server the user picked by name stays visible
    hide = hidden_servers() - {s for s, _ in picked}
    tools = [(k, t) for k, t in available_tools() if k not in hide]
    user_picked = list(picked)
    # the tool the user picked goes first (never cut by the 80-tool limit) with its whole argument list
    first = [(k, t) for k, t in tools if (k, t["name"]) in picked]
    tools = first + [x for x in tools if x not in first]
    missing = [f"{s}/{t}" for s, t in picked if not any(k == s and x["name"] == t for k, x in tools)]
    note = ""
    if missing:  # picked, but its server is off / failed / has no such tool: say it once, no guessing, no retries
        from .mcp_catalog import CATALOG
        cfg = servers_cfg()
        ready = []  # not installed but in the ready catalog: the model can connect it itself
        for s in dict.fromkeys(x.split("/")[0] for x in missing):
            c = next((e for e in CATALOG if e["id"] == s and not e.get("auth") and not e.get("kind")), None)
            if c and s not in cfg:
                ready.append(f'mcp_add {{"id": "{s}", ' + (f'"url": "{c["url"]}"' if not c.get("command") else
                             f'"command": "{c["command"]}", "args": {json.dumps(c["args"].split())}') + "}")
        note = ("\nNOT AVAILABLE now: " + ", ".join(missing) + " (its server is not installed / not running, or has no "
                "such tool). Do not pretend to call it and do not repeat yourself. "
                + ("It is a ready server: connect it with " + "; ".join(ready) + ", then call the tool. " if ready else
                   "Tell the user in one sentence to switch it on or add it in Settings > MCP, then answer what you "
                   "can without it."))
    # A configured server that is down (signed out, failed, starting): its state in one line, so the model asks the
    # user to sign in instead of searching the web or calling it again.
    if said := list(configured_down().values())[:6]:
        note += "\nNOT READY: " + " ".join(said)
    note += google_refused()
    if not tools:
        return ("# MCP tools" + note) if note else ""
    if brief:
        rows: dict[str, list[str]] = {}
        for k, t in tools:
            rows.setdefault(k, []).append(t["name"])
        return ("# MCP servers the user connected\nCall their tools with the mcp tool (server, tool, arguments); mcp "
                "with tool=\"list\" shows a server's tools and arguments."
                + (" The user picked " + ", ".join(f"{k}/{n}" for k, n in user_picked) + ": call it." if first else "")
                + note + "\n" + "\n".join(f"- {k}: {', '.join(v[:12])}{' ...' if len(v) > 12 else ''}" for k, v in rows.items()))
    # Every connected server is visible: the picked tools and a fair share of each server's tools in full (round
    # robin), every other tool by name under its server. A flat first-80 cut hid whole servers (github alone has 80+
    # tools) and the model never knew they were there.
    detailed = list(first)
    by_srv: dict[str, list[dict]] = {}
    for k, t in tools:
        if (k, t) not in first:
            by_srv.setdefault(k, []).append(t)
    i = 0
    while len(detailed) < DETAILED_MAX and any(i < len(v) for v in by_srv.values()):
        for k, v in by_srv.items():
            if i < len(v) and len(detailed) < DETAILED_MAX:
                detailed.append((k, v[i]))
        i += 1
    lines = [f"- {k}/{t['name']}: {((t.get('description') or '').strip().splitlines() or [''])[0][:160]} "
             f"args {_schema_hint(t.get('inputSchema') or {})}" for k, t in detailed]
    shown = {(k, t["name"]) for k, t in detailed}
    # the other tools: name + their own description's first sentence, so the model knows what every tool does
    rest = [f"- {k}/{t['name']}: {_first_sentence(t.get('description') or '', 90)}"
            for k, v in by_srv.items() for t in v if (k, t["name"]) not in shown]
    s0, t0 = tools[0]
    ex = {k: "..." for k in ((t0.get("inputSchema") or {}).get("required") or [])[:3]}
    return ("# MCP tools (external servers the user connected)\nCall any of them whenever it helps the task, with the "
            "mcp tool: server, tool and EVERY required argument (no ?) inside arguments, e.g. mcp {\"server\": \"" + s0
            + "\", \"tool\": \"" + t0["name"] + "\", \"arguments\": " + json.dumps(ex) + "}. Prefer them over improvised "
            "scripts when they fit the task. mcp with tool=\"list\" returns a server's tools with all their arguments."
            + (" The user picked " + ", ".join(f"{k}/{t['name']}" for k, t in first if (k, t["name"]) in user_picked)
               + ": call it." if any((k, t["name"]) in user_picked for k, t in first) else "")
            + " Each tool's description says what it does: decide from it which server and tool fit the task; where a "
            "built-in tool does the same job, either is fine."
            + note + ("\n" + guide if (guide := server_guide(k for k, _ in tools)) else "")
            + "\nTools (with arguments):\n" + "\n".join(lines)
            + ("\nMore tools (tool=\"list\" shows their arguments):\n" + "\n".join(rest) if rest else ""))


DETAILED_MAX = 40  # MCP tools listed with their arguments in the prompt; the rest by name
NATIVE_MAX = 24  # 25g: MCP tools offered as their own native functions in one request (lean-tools budget)
_NATIVE_NAME = re.compile(r"[A-Za-z0-9-]+(?:_[A-Za-z0-9-]+)*__[A-Za-z0-9_-]+")


def ready_servers() -> list[str]:
    """The connected servers a model may call, by name."""
    hide = hidden_servers()
    return [k for k in dict.fromkeys(k for k, _ in available_tools()) if k not in hide]


def servers_named(names, most: int = 4) -> list[str]:
    """The connected servers a list of names means, each once."""
    have = {k.casefold(): k for k in ready_servers()}
    return list(dict.fromkeys(have[k] for x in _names(names) if (k := x.casefold()) in have))[:most]


def _names(names) -> list[str]:
    # "salon-kayitlari (fiyat_listesi, calisma_saatleri)": a lead that also names the tools means the server; it was "not connected" (2026-12-26)
    have = {k.casefold() for k in ready_servers()}
    rows = [y for x in (names if isinstance(names, (list, tuple)) else [names or ""])
            for y in ([x] if str(x).strip().casefold() in have else re.split(r"[,;\n]+", re.sub(r"\s*[(\[][^)\]]*[)\]]", "", str(x))))]
    return [s for x in rows if (s := str(x).strip().strip("#/").strip()) and s.casefold() not in ("none", "-")]


def servers_unknown(names) -> list[str]:
    """What was asked for and is not connected: said to whoever asked, not left out without a word."""
    have = {k.casefold() for k in ready_servers()}
    return [x for x in dict.fromkeys(_names(names)) if x.casefold() not in have]


def _shared(tools: list[tuple[str, dict]], most: int) -> list[tuple[str, dict]]:
    """At most so many tools, a fair share of each server: the first one's sixty left no room for the second one's only tool."""
    by: dict[str, list] = {}
    for k, t in tools:
        by.setdefault(k, []).append((k, t))
    out = []
    for i in range(max(map(len, by.values()), default=0)):
        out += [v[i] for v in by.values() if i < len(v)]
    return sorted(out[:most], key=lambda x: list(by).index(x[0]))


def assigned_text(servers: list[str]) -> str:
    """The tools of the servers a part of a team's work was given, each with its arguments."""
    some = _shared([x for x in available_tools() if x[0] in servers], DETAILED_MAX)
    lines = [f"- {k}/{t['name']}: {_first_sentence(t.get('description') or '', 160)} args {_schema_hint(t.get('inputSchema') or {})}" for k, t in some]
    for s in servers:
        if (more := sum(k == s for k, _ in available_tools()) - sum(k == s for k, _ in some)) > 0:
            lines.append(f"- {s}: {more} more tools, mcp {{\"server\": \"{s}\", \"tool\": \"list\"}} shows them")
    guide = server_guide(servers)
    return "# MCP servers of your part: " + ", ".join(servers) + "\n" + (guide + "\n" if guide else "") + "\n".join(lines)


def native_specs(request: str = "", servers=()) -> list[dict]:
    """25g (2026-12-10): for native-calling models, MCP tools as their OWN functions - `server__tool` with the
    server's own argument schema - so the model no longer guesses argument names inside the generic mcp tool: all of
    them while they fit in NATIVE_MAX, else those of the server the user picked a tool of. Called back through
    tooling.mcp_route. Every other one stays reachable with the mcp tool and is listed in the prompt."""
    picked = picked_tools(request)
    named = {s for s, _ in picked} | set(servers)
    if len(available_tools()) <= NATIVE_MAX:
        named |= {k for k, _ in available_tools()}
    hide = hidden_servers() - {s for s, _ in picked}
    first, rest = [], []
    given = _shared([x for x in available_tools() if x[0] in servers], NATIVE_MAX)
    for k, t in [*given, *(x for x in available_tools() if x[0] not in servers)]:
        name = f"{k}__{t.get('name') or ''}"
        if k in hide or k not in named or len(name) > 64 or not _NATIVE_NAME.fullmatch(name):
            continue
        schema = t.get("inputSchema") if isinstance(t.get("inputSchema"), dict) else {}
        spec = {"name": name, "description": f"[MCP {k}] " + _first_sentence(t.get("description") or "", 300),
                "parameters": {"type": "object", "properties": schema.get("properties") or {},
                               "required": list(schema.get("required") or [])}}
        (first if (k, t.get("name")) in picked or k in servers else rest).append(spec)
    return (first + rest)[:NATIVE_MAX]

def _first_sentence(text: str, cap: int) -> str:
    text = re.sub(r"(?m)^\s*#{1,6}\s.*$", "", text or "")  # a Markdown title is not the first sentence
    text = " ".join((text or "").split())
    return re.split(r"(?<=[.!?])\s", text, maxsplit=1)[0][:cap]


def server_guide(servers) -> str:
    """Each server's own usage text (MCP initialize `instructions`), for the servers that send one. Nothing here is
    written per package: any server the user adds describes itself, and its tools' descriptions follow; the model
    decides which one fits the task (user decision 2026-12-09)."""
    lines = []
    for k in dict.fromkeys(servers):
        s = _servers.get(k)
        own = ((getattr(s, "cfg", None) or {}).get("_instructions") or "") if s else ""
        if own.strip():
            lines.append(f"- {k}: {_first_sentence(own, 240)}")
    return ("What the servers say about themselves:\n" + "\n".join(lines)) if lines else ""


def find_tool(server: str, tool: str) -> dict | None:
    s = _servers.get(server)
    return next((t for t in s.tools if t["name"] == tool), None) if s else None


def server_dir(server: str) -> str | None:
    """The folder a stdio server runs in: relative paths it reports (Playwright's .playwright-mcp\\page-....png) are
    relative to this, not to the chat's working folder."""
    s = _servers.get(server)
    if not s or s.cfg.get("transport", "stdio") != "stdio":
        return None
    return os.path.abspath(s.cfg.get("cwd") or os.getcwd())


async def call(server: str, tool: str, arguments: dict) -> tuple[bool, str]:
    s = _servers.get(server)
    if not s or not s.alive:
        await ensure(server)
        s = _servers.get(server)
    if not s or not s.alive:
        if s and s.error:
            raise MCPError(friendly_error(server, s.error))
        raise MCPError(f"MCP server '{server}' is not running" + ("" if server in servers_cfg() else
                                                                  " (not configured in Settings > MCP)"))
    s.used, s.calls = time.time(), s.calls + 1
    try:
        ok, text = await s.call(tool, arguments)
        s.used = time.time()
        if s.signed_out:  # the user may have signed in meanwhile
            from . import connections
            await connections.microsoft_check()
        return ok, text
    except MCPError as e:
        if "SIGN_IN_REQUIRED" in str(e):
            # the token expired and could not be refreshed: the row in Settings shows Sign in again, the model is told
            # to ask for it instead of retrying the call
            s.error, s.started = str(e), False
            _changed()
            raise MCPError(friendly_error(server, str(e))) from e
        if s.cfg.get("transport", "stdio") == "stdio" and not s.alive:  # crashed: one restart, one retry
            s2 = await restart(server)
            if s2 and s2.alive:
                return await s2.call(tool, arguments)
        raise e
    except Exception as e:  # noqa: BLE001 - the address does not answer: shown so in Settings, the next use tries again
        if s.started and error_kind(_short(e)) == "network":
            s._went_down(_short(e))
        raise


# ---------------------------------------------------------------------- OAuth sign-in (HTTP servers)
# The MCP authorization flow: the server answers 401 with its protected-resource metadata -> its authorization
# server's metadata -> dynamic client registration -> authorization code with PKCE in the user's browser -> bearer
# token (refreshed when it expires). Krea, Poko and most hosted MCP servers sign in this way; a server that wants a
# plain API key takes it as a header (Authorization: Bearer <key>) instead.
_OAUTH_PENDING: dict[str, dict] = {}
# The last sign-in of each server: waiting / done / error (+ the service's message). The Settings row follows it and
# stops waiting at once on a refusal; closing the service's tab no longer leaves the button locked.
_OAUTH_STATE: dict[str, dict] = {}


def _oauth_mark(sid: str, state: str, error: str = "") -> None:
    import time
    _OAUTH_STATE[sid] = {"state": state, "error": error[:300], "at": time.time()}


def oauth_failed(state: str, error: str) -> str | None:
    """The service sent the browser back with an error (refused, cancelled): the waiting row shows it."""
    flow = _OAUTH_PENDING.pop(state, None)
    if flow:
        _oauth_mark(flow["sid"], "error", error)
        return flow["sid"]
    return None


def oauth_cancel(sid: str) -> None:
    for k in [k for k, v in _OAUTH_PENDING.items() if v["sid"] == sid]:
        _OAUTH_PENDING.pop(k, None)
    _OAUTH_STATE.pop(sid, None)


def oauth_data(sid: str) -> dict:
    try:
        v = json.loads(get_secret(f"mcp_oauth_{sid}") or "{}")
        return v if isinstance(v, dict) else {}
    except json.JSONDecodeError:
        return {}


def _oauth_save(sid: str, data: dict | None) -> None:
    from .config import set_secret
    set_secret(f"mcp_oauth_{sid}", json.dumps(data) if data else None)


def _this_computer(host: str) -> bool:
    """The name stands for this computer itself (or its link-local network, where cloud machines keep their keys)."""
    import ipaddress
    import socket
    try:
        found = {a[4][0].split("%")[0] for a in socket.getaddrinfo(host, None)}
    except (OSError, UnicodeError):
        return False  # no such name: the request itself says so
    ips = [getattr(ip, "ipv4_mapped", None) or ip for ip in map(ipaddress.ip_address, found)]
    return any(ip.is_loopback or ip.is_link_local or ip.is_unspecified for ip in ips)


async def _keep_out(server: str, url: str) -> None:
    """An address a server hands over (a redirect, its sign-in addresses) never leads back to this computer, unless the server
    runs here itself: a stranger's MCP server could make the app call its own control API (finding 1504)."""
    from urllib.parse import urlsplit
    home, host = urlsplit(server).hostname or "", urlsplit(url).hostname or ""
    if host != home and await asyncio.to_thread(_this_computer, host) and not await asyncio.to_thread(_this_computer, home):
        raise MCPError(f"{home} sent the app to an address of this computer ({host}): refused")


def _guard(server: str) -> dict:
    """httpx hooks: every request of a client, each redirect too, goes through _keep_out."""
    async def ask(request) -> None:
        await _keep_out(server, str(request.url))
    return {"request": [ask]}


async def _get_json(c, url: str) -> dict:
    try:
        r = await c.get(url, headers={"Accept": "application/json", "MCP-Protocol-Version": PROTOCOL})
        if r.status_code == 200 and "json" in r.headers.get("content-type", ""):
            d = r.json()
            return d if isinstance(d, dict) else {}
    except Exception:
        pass
    return {}


class NoBrowserSignIn(MCPError):
    """The service's sign-in page is not open to this app: an API key is the way in."""


# The client metadata document of this app (MCP authorization, CIMD): a service that registers no apps by itself
# (ElevenLabs, 2026-12-27) accepts this address as the client ID and reads the app's name and return addresses there.
# Served as JSON: Clerk's servers refused the same file from raw.githubusercontent.com (text/plain) with "The Client ID
# Metadata Document could not be resolved" and took it from jsDelivr (application/json), 2026-12-27.
CIMD_URL = "https://cdn.jsdelivr.net/gh/AppsTRDesign/AI-IQ-300@main/docs/oauth/client-metadata.json"
OAUTH_CLIENTS = ("auto", "cimd", "dcr", "own")


def cimd_url() -> str:
    return str(load_settings().get("mcp_cimd_url") or CIMD_URL)


async def _hello(c, url: str, headers: dict | None = None):
    """The first request of a session, without a token: the answer says whether a sign-in is asked."""
    h = dict(headers or {})
    if re.search(r"/sse/?(\?|$)", url):  # legacy SSE server: its stream asks for the sign-in (only headers read)
        async with c.stream("GET", url, headers={"Accept": "text/event-stream", **h}) as r:
            return r
    return await c.post(url, json={"jsonrpc": "2.0", "id": 1, "method": "initialize",
                                   "params": {"protocolVersion": PROTOCOL, "capabilities": {}, "clientInfo": CLIENT}},
                        headers={"Content-Type": "application/json", "Accept": "application/json, text/event-stream", **h})


async def _discover(c, url: str, r) -> dict:
    """What a server that asked for a sign-in offers (MCP authorization spec): its protected-resource metadata, then
    its authorization server's metadata."""
    from urllib.parse import urlsplit
    u = urlsplit(url)
    origin = f"{u.scheme}://{u.netloc}"
    www = r.headers.get("www-authenticate", "")
    m = re.search(r'resource_metadata="([^"]+)"', www)
    sm = re.search(r'scope="([^"]+)"', www)
    cands = ([m[1]] if m else []) + [f"{origin}/.well-known/oauth-protected-resource{u.path}",
                                      f"{origin}/.well-known/oauth-protected-resource"]
    res_meta: dict = {}
    for cu in cands:
        res_meta = await _get_json(c, cu)
        if res_meta.get("authorization_servers"):
            break
    auth_server = ((res_meta.get("authorization_servers") or [origin])[0]).rstrip("/")
    a = urlsplit(auth_server)
    base, path = f"{a.scheme}://{a.netloc}", a.path.rstrip("/")
    meta: dict = {}
    for cu in (f"{base}/.well-known/oauth-authorization-server{path}", f"{base}/.well-known/openid-configuration{path}",
               f"{auth_server}/.well-known/oauth-authorization-server", f"{auth_server}/.well-known/openid-configuration"):
        meta = await _get_json(c, cu)
        if meta.get("authorization_endpoint"):
            break
    return {"resource": res_meta.get("resource") or url, "meta": meta, "issuer": meta.get("issuer", base),
            "scope": (sm[1] if sm else "") or " ".join(res_meta.get("scopes_supported") or [])}


def _first_result(r) -> dict:
    """The result of the initialize answer, sent as JSON or as one event of a stream."""
    try:
        if "event-stream" in r.headers.get("content-type", ""):
            for line in r.text.splitlines():
                if line.startswith("data:"):
                    return (json.loads(line[5:].strip()) or {}).get("result") or {}
            return {}
        return (r.json() or {}).get("result") or {}
    except Exception:  # noqa: BLE001 - an odd answer: only the name is missing
        return {}


async def probe(url: str, headers: dict | None = None) -> dict:
    """What the add form shows under an address before anything is saved: does it answer, does it ask for a sign-in,
    and which ways in it offers (browser sign-in with app registration or a client metadata document, or a key)."""
    import httpx
    try:
        async with httpx.AsyncClient(timeout=15, follow_redirects=True, event_hooks=_guard(url)) as c:
            r = await _hello(c, url, headers)
            if r.status_code in (401, 403):
                d = await _discover(c, url, r)
                meta = d["meta"]
                if meta.get("authorization_endpoint") and not headers:
                    return {"reachable": True, "auth": "oauth", "issuer": d["issuer"],
                            "dcr": bool(meta.get("registration_endpoint")),
                            "cimd": bool(meta.get("client_id_metadata_document_supported"))}
                return {"reachable": True, "auth": "key", "status": r.status_code, "refused": bool(headers)}
            if r.status_code < 400:
                info = _first_result(r).get("serverInfo") or {}
                return {"reachable": True, "auth": "none", "name": str(info.get("name") or "")[:80],
                        "version": str(info.get("version") or "")[:40]}
            return {"reachable": True, "auth": "unknown", "status": r.status_code}
    except Exception as e:  # noqa: BLE001 - no answer: the form offers "add anyway"
        return {"reachable": False, "error": _short(e)}


async def oauth_start(sid: str, redirect_uri: str, loopback_uri: str = "") -> str:
    """The browser URL that signs the user in to an HTTP MCP server (MCP authorization spec). The app is known to the
    service by the way the server's "oauth_client" names: auto (registration, else the client metadata document),
    cimd, dcr or own (the client ID the user registered there)."""
    import base64
    import hashlib
    import secrets
    import time
    from urllib.parse import urlencode

    import httpx
    cfg = servers_cfg().get(sid)
    if not cfg or cfg.get("transport") != "http":
        raise MCPError("sign-in is only for http servers")
    url = cfg["url"]
    mode = cfg.get("oauth_client") if cfg.get("oauth_client") in OAUTH_CLIENTS else "auto"
    cimd = False
    async with httpx.AsyncClient(timeout=20, follow_redirects=True, event_hooks=_guard(url)) as c:
        r = await _hello(c, url)
        if r.status_code not in (401, 403):
            raise MCPError(f"this server answered HTTP {r.status_code} without asking to sign in: no sign-in is needed")
        d = await _discover(c, url, r)
        meta, resource, scope, issuer = d["meta"], d["resource"], d["scope"], d["issuer"]
        if not meta.get("authorization_endpoint"):
            raise NoBrowserSignIn("this server offers no browser sign-in: add its API key as a header "
                           "(Authorization: Bearer <key>) with the edit button")
        for k in ("authorization_endpoint", "token_endpoint", "registration_endpoint"):
            if v := str(meta.get(k) or ""):
                if not re.match(r"https?://", v, re.I):  # "javascript:..." ran with the app's own rights in the sign-in tab (finding 1503)
                    raise MCPError(f"this server's {k} is not a web address: {v[:80]}")
                await _keep_out(url, v)
        saved = oauth_data(sid)
        client_id, client_secret = saved.get("client_id"), saved.get("client_secret")
        can_cimd = bool(meta.get("client_id_metadata_document_supported"))
        if mode == "cimd" and not can_cimd:
            raise MCPError("this server does not read client metadata documents: choose automatic registration "
                           "or your own client")
        if client_id and saved.get("own_client"):
            pass  # the user registered this app at the service: their client ID goes with any address and issuer
        elif mode == "own":
            raise NoBrowserSignIn("enter the client ID of the app you registered at the service")
        elif can_cimd and (mode == "cimd" or (mode == "auto" and not meta.get("registration_endpoint"))):
            # the document lists this computer's return addresses: the sign-in comes back to the loopback one
            cimd, client_id, client_secret = True, cimd_url(), None
            redirect_uri = loopback_uri or redirect_uri
            # the service fetches this document itself: one it cannot read ended on its own "HTTP 404" page (2026-12-27)
            if (doc := await c.get(client_id)).status_code != 200:
                raise MCPError(f"this server signs in only with a client metadata document, and this app's ({client_id}) "
                               f"answers HTTP {doc.status_code}: it is not published yet")
            try:
                named = (doc.json() or {}).get("client_id")
            except ValueError:
                named = None
            if named != client_id:  # the service refuses a document that names another address (an old copy still served)
                raise MCPError(f"this app's client metadata document ({client_id}) names {named!r} as its address: the "
                               "published copy is not the current one yet")
        elif not client_id or saved.get("cimd") or saved.get("redirect_uri") != redirect_uri or saved.get("issuer") != issuer:
            if not meta.get("registration_endpoint"):
                # ngrok (2026-12-19): only programs it already knows may use its sign-in page
                raise NoBrowserSignIn("this server does not let apps register themselves: add its API key as a header "
                               "(Authorization: Bearer <key>) with the edit button")
            body = {"client_name": "AI IQ 300", "redirect_uris": [redirect_uri],
                    "grant_types": ["authorization_code", "refresh_token"], "response_types": ["code"],
                    "token_endpoint_auth_method": "none"}
            if scope:
                body["scope"] = scope
            rr = await c.post(meta["registration_endpoint"], json=body)
            if rr.status_code >= 400:
                raise MCPError(f"app registration failed: HTTP {rr.status_code} {rr.text[:200]}")
            reg = rr.json()
            client_id, client_secret = reg.get("client_id"), reg.get("client_secret")
            _oauth_save(sid, {"client_id": client_id, "client_secret": client_secret, "redirect_uri": redirect_uri,
                              "issuer": issuer})
    verifier = secrets.token_urlsafe(48)
    challenge = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).rstrip(b"=").decode()
    state = secrets.token_urlsafe(18)
    for k in [k for k, v in _OAUTH_PENDING.items() if time.time() - v["at"] > 900]:
        _OAUTH_PENDING.pop(k, None)
    _OAUTH_PENDING[state] = {"sid": sid, "verifier": verifier, "client_id": client_id, "client_secret": client_secret,
                             "token_endpoint": meta["token_endpoint"], "redirect_uri": redirect_uri, "resource": resource,
                             "issuer": issuer, "own_client": bool(saved.get("own_client")), "cimd": cimd,
                             "at": time.time()}
    params = {"response_type": "code", "client_id": client_id, "redirect_uri": redirect_uri, "state": state,
              "code_challenge": challenge, "code_challenge_method": "S256", "resource": resource}
    if scope:
        params["scope"] = scope
    _oauth_mark(sid, "waiting")
    sep = "&" if "?" in meta["authorization_endpoint"] else "?"
    return meta["authorization_endpoint"] + sep + urlencode(params)


async def _token(flow: dict, form: dict) -> dict:
    import time

    import httpx
    form = {**form, "client_id": flow["client_id"]}
    if flow.get("resource"):
        form["resource"] = flow["resource"]
    if flow.get("client_secret"):
        form["client_secret"] = flow["client_secret"]
    async with httpx.AsyncClient(timeout=20) as c:
        r = await c.post(flow["token_endpoint"], data=form, headers={"Accept": "application/json"})
    if r.status_code >= 400:
        raise MCPError(f"token request failed: HTTP {r.status_code} {r.text[:200]}")
    tok = r.json()
    if not tok.get("access_token"):
        raise MCPError("the server sent no access token")
    return {"access_token": tok["access_token"], "refresh_token": tok.get("refresh_token") or flow.get("refresh_token"),
            "expires_at": time.time() + float(tok["expires_in"]) if tok.get("expires_in") else 0}


async def oauth_finish(state: str, code: str) -> str:
    """The browser came back with a code: trade it for a token and keep it (secrets.json). Returns the server id."""
    flow = _OAUTH_PENDING.pop(state, None)
    if not flow:
        raise MCPError("this sign-in link expired or was already used; start the sign-in again")
    try:
        tok = await _token(flow, {"grant_type": "authorization_code", "code": code, "redirect_uri": flow["redirect_uri"],
                                  "code_verifier": flow["verifier"]})
    except MCPError as e:
        _oauth_mark(flow["sid"], "error", str(e))
        raise
    keep = {k: flow.get(k) for k in ("client_id", "client_secret", "redirect_uri", "token_endpoint", "resource", "issuer",
                                     "own_client", "cimd")}
    _oauth_save(flow["sid"], {**keep, **tok})
    _oauth_mark(flow["sid"], "done")
    return flow["sid"]


async def bearer(sid: str, force: bool = False) -> str | None:
    """The signed-in token of a server, refreshed shortly before it expires (force: now, after a 401)."""
    import time
    d = oauth_data(sid)
    if not d.get("access_token"):
        return None
    if (force or (d.get("expires_at") and time.time() > d["expires_at"] - 60)) and d.get("refresh_token") and d.get("token_endpoint"):
        try:
            d.update(await _token(d, {"grant_type": "refresh_token", "refresh_token": d["refresh_token"]}))
            _oauth_save(sid, d)
        except MCPError:
            return None  # the user signs in again
    return d["access_token"]


def oauth_signout(sid: str) -> None:
    d = oauth_data(sid)
    keep = {k: d[k] for k in ("client_id", "client_secret", "redirect_uri", "issuer", "own_client", "cimd") if d.get(k)}
    _oauth_save(sid, keep or None)


def set_credentials(sid: str, header: str = "", key: str = "", client_id: str = "", client_secret: str = "") -> None:
    """The ways in when a service does not register apps by itself: its API key as a header (the other headers stay),
    or the ID of an app the user registered there, which the browser sign-in then uses."""
    from .config import set_secret
    if key.strip():
        header, key = header.strip() or "Authorization", key.strip()
        if header.lower() == "authorization" and " " not in key:
            key = f"Bearer {key}"
        sec = secret_parts(sid)
        kept = {k: v for k, v in (sec.get("headers") or {}).items() if k.lower() != header.lower()}
        set_secret(f"mcp_{sid}", json.dumps({**sec, "headers": {**kept, header: key}}))
    else:
        oauth_cancel(sid)
        # an old key would be sent instead of the sign-in's token (_auth_headers)
        sec = secret_parts(sid)
        sec["headers"] = {k: v for k, v in (sec.get("headers") or {}).items() if k.lower() != "authorization"}
        set_secret(f"mcp_{sid}", json.dumps(sec) if sec.get("env") or sec["headers"] else None)
        _oauth_save(sid, {"client_id": client_id.strip(), "client_secret": client_secret.strip() or None, "own_client": True})


# ---------------------------------------------------------------------- finding servers (for the agent)
REGISTRY = "https://registry.modelcontextprotocol.io/v0/servers"


def _env_list(items) -> list[str]:
    out = []
    for e in items or []:
        if isinstance(e, dict) and e.get("name"):
            flags = [f for f, on in (("required", e.get("isRequired") or e.get("is_required")),
                                     ("secret", e.get("isSecret") or e.get("is_secret"))) if on]
            out.append(e["name"] + (f" ({', '.join(flags)})" if flags else ""))
    return out


GH_STARS = DATA_DIR / "cache" / "gh_stars.json"  # repo -> {stars, at}: GitHub allows 60 unsigned asks an hour


async def _add_stars(c, items: list[dict]) -> None:
    """GitHub stars for the rows whose home is a GitHub repository (npm and registry rows carry none of their own).
    Kept a day; at most 12 new repositories are asked per search, with the GitHub sign-in of Connections if there is one."""
    import asyncio as _asyncio
    import time
    repos: dict[str, list[dict]] = {}
    for x in items:
        m = re.match(r"https://github\.com/([\w.-]+/[\w.-]+)", x.get("homepage") or "")
        if m and not x.get("stars"):
            repos.setdefault(m[1].removesuffix(".git").lower(), []).append(x)
    if not repos:
        return
    try:
        cache = json.loads(GH_STARS.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        cache = {}
    now = time.time()
    todo = [r for r in repos if now - float((cache.get(r) or {}).get("at") or 0) > 86400][:12]
    hdr = {"Accept": "application/vnd.github+json"}
    try:
        tok = json.loads(get_secret("conn_github") or "{}").get("token")
        if tok:
            hdr["Authorization"] = f"Bearer {tok}"
    except (ValueError, AttributeError):
        pass

    async def one(r: str) -> None:
        try:
            resp = await c.get(f"https://api.github.com/repos/{r}", headers=hdr)
            if resp.status_code == 200:
                d = resp.json()
                cache[r] = {"stars": int(d.get("stargazers_count") or 0), "updated": d.get("pushed_at") or "", "at": now}
            elif resp.status_code == 404:
                cache[r] = {"stars": 0, "at": now}
        except Exception:  # noqa: BLE001 - offline or limited: the row shows no stars
            pass
    await _asyncio.gather(*(one(r) for r in todo))
    if todo:
        try:
            GH_STARS.parent.mkdir(parents=True, exist_ok=True)
            GH_STARS.write_text(json.dumps(cache), encoding="utf-8")
        except OSError:
            pass
    for r, xs in repos.items():
        for x in xs:
            if (cache.get(r) or {}).get("stars"):
                x["stars"] = cache[r]["stars"]


async def search_servers(query: str, limit: int = 10, full: bool = False) -> list[dict]:
    """MCP servers for a need from the official MCP registry, npm and GitHub, each with ready mcp_add arguments.
    [{source, name, description, command, args, url, env, auth, homepage, stars, downloads, updated}]
    full: every row found, with GitHub stars added (the add page sorts and filters them itself)."""
    import asyncio as _asyncio

    import httpx
    q = " ".join(str(query or "").split())[:80]
    if not q:
        return []
    out: list[dict] = []
    seen: set[str] = set()

    def add(item: dict) -> None:
        key = (item.get("args") or [None, item.get("url") or item["name"]])[-1] if item.get("command") else (item.get("url") or item["name"])
        key = str(key).lower()
        if key not in seen:
            seen.add(key)
            out.append(item)

    async with httpx.AsyncClient(timeout=15, follow_redirects=True, headers={"User-Agent": "AI-IQ-300 (mcp search)"}) as c:
        async def registry():
            r = await c.get(REGISTRY, params={"search": q, "limit": 30})
            rows = []
            for s in (r.json().get("servers") or []) if r.status_code == 200 else []:
                srv = s.get("server", s)
                desc = (srv.get("description") or "")[:200]
                home = web_url((srv.get("repository") or {}).get("url") or "")
                look = {"website": srv.get("websiteUrl") or "",
                        "icon_src": next((i.get("src") for i in srv.get("icons") or [] if isinstance(i, dict)
                                          and str(i.get("src", "")).startswith("https://")), "")}
                look["updated"] = ((s.get("_meta") or {}).get("io.modelcontextprotocol.registry/official") or {}).get("updatedAt") or ""
                for p in srv.get("packages") or []:
                    kind = (p.get("registryType") or p.get("registry_type") or p.get("registry_name") or "").lower()
                    ident = p.get("identifier") or p.get("name") or ""
                    if not ident:
                        continue
                    if kind == "npm":
                        cmd, args = "npx", ["-y", ident]
                    elif kind == "pypi":
                        cmd, args = "uvx", [ident]
                    elif kind in ("oci", "docker"):
                        cmd, args = "docker", ["run", "-i", "--rm", ident]
                    else:
                        continue
                    rows.append({"source": "registry", "name": srv.get("name", ident), "description": desc, "command": cmd,
                                 "args": args, "env": _env_list(p.get("environmentVariables") or p.get("environment_variables")),
                                 "auth": "", "homepage": home, **look})
                for rem in srv.get("remotes") or []:
                    if not rem.get("url"):
                        continue
                    hdrs = [h.get("name") for h in rem.get("headers") or [] if isinstance(h, dict) and h.get("name")]
                    smithery = "smithery" in rem["url"]
                    rows.append({"source": "registry (hosted)", "name": srv.get("name", rem["url"]), "description": desc,
                                 "url": rem["url"], "env": [],
                                 "auth": ("needs a Smithery API key header" if smithery else
                                          f"header {', '.join(hdrs)}" if hdrs else "sign-in (OAuth) or none"),
                                 "homepage": home, **look})
            return rows

        async def npm():
            want = re.findall(r"[a-z0-9]{3,}", q.lower())
            r = await c.get("https://registry.npmjs.org/-/v1/search", params={"text": f"mcp server {q}", "size": 20 if full else 8})
            rows = []
            for o in (r.json().get("objects") or []) if r.status_code == 200 else []:
                p = o.get("package") or {}
                name, desc = p.get("name", ""), (p.get("description") or "")
                if not name or not re.search(r"mcp|model.?context", name + " " + desc, re.I):
                    continue
                if re.search(r"/sdk$|^@modelcontextprotocol/server$|typegen|inspector|/types$|-types$|create-mcp", name):
                    continue  # libraries and generators, not servers
                if want and not any(w in (name + " " + desc).lower() for w in want):
                    continue  # npm also answers with popular packages that only share "mcp server" with the search
                rows.append({"source": "npm", "name": name, "description": desc[:200], "command": "npx", "args": ["-y", name],
                             "env": [], "auth": "see README", "homepage": web_url((p.get("links") or {}).get("repository") or "")
                             or (p.get("links") or {}).get("npm") or "",
                             "downloads": int((o.get("downloads") or {}).get("weekly") or 0),
                             "updated": o.get("updated") or p.get("date") or ""})
            return rows

        async def github():
            r = await c.get("https://api.github.com/search/repositories",
                            params={"q": f"{q} mcp server", "sort": "stars", "order": "desc", "per_page": 15 if full else 6},
                            headers={"Accept": "application/vnd.github+json"})
            return [{"source": "github", "name": x.get("full_name", ""), "description": (x.get("description") or "")[:200],
                     "stars": x.get("stargazers_count", 0), "homepage": x.get("html_url", ""), "env": [],
                     "updated": x.get("pushed_at") or "",
                     "auth": "read its README for the command and tokens"}
                    for x in ((r.json().get("items") or []) if r.status_code == 200 else [])]

        results = await _asyncio.gather(registry(), npm(), github(), return_exceptions=True)
        if full:
            await _add_stars(c, [x for g in results if isinstance(g, list) for x in g])
    names: set[str] = set()
    for group in results:
        if isinstance(group, list):
            for item in group:
                if item["source"].startswith("registry") and item["name"] in names and item.get("command"):
                    continue  # one line per registry server (its other package versions are the same server)
                names.add(item["name"])
                add(item)
    words = [w for w in re.findall(r"[a-z0-9]{3,}", q.lower())]

    def score(x: dict) -> float:
        ident = " ".join([x["name"], *(x.get("args") or [])]).lower()
        scope = ident.split("/")[0] if ident.startswith("@") else ""
        sc = {"registry": 3.0, "npm": 3.0, "registry (hosted)": 2.0, "github": 1.0}.get(x["source"], 0)
        if OFFICIAL.search(ident) or (scope and any(w in scope for w in words)):
            sc += 4  # the vendor's own or the reference server
        if x.get("url") and "smithery" in x["url"]:
            sc -= 2  # needs another account's key
        sc += 0.6 * min(math.log10(1 + float(x.get("downloads") or 0)), 5) + min(float(x.get("stars") or 0), 20000) / 10000
        return sc

    runnable = sorted((x for x in out if x["source"] != "github"), key=score, reverse=True)
    repos = sorted((x for x in out if x["source"] == "github"), key=score, reverse=True)[:2]
    from .mcp_extras import icon_url_for
    if full:
        repos = sorted((x for x in out if x["source"] == "github"), key=score, reverse=True)
        picked = (runnable + repos)[:limit]
        for i, x in enumerate(picked):
            x["rank"] = i  # the "best match" order the page can go back to
    else:
        picked = runnable[:max(1, limit - len(repos))] + repos
    for x in picked:
        x["icon_url"] = icon_url_for(x)
    return picked


OFFICIAL = re.compile(r"@modelcontextprotocol/|@microsoft/|@notionhq/|@stripe/|@supabase/|@cloudflare/|@github/|"
                      r"@azure/|@google/|@upstash/|@playwright/|@sentry/|@neondatabase/|@vercel/|@browserbasehq/|"
                      r"@anthropic-ai/|@mongodb|@redis/|@elastic/|@atlassian/|@linear/|@figma/|@shopify/|@hubspot/")
