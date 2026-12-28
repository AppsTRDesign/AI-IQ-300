"""The bridge that lends this app's tools to Codex CLI and Claude Code while one of them is the chat's main model
(2026-12-14).

Both programs take MCP servers. For one task the app opens a socket on 127.0.0.1 (a random port, a random token) and
gives the program a tiny stdio MCP server (agent_mcp.py) that forwards tools/list and tools/call to it. The tools then
run here, in the chat's own context: the same steps in the chat, the same approvals, the same browser, documents and
MCP servers the user connected. The programs keep their own file and shell tools, so the ones they already have are
not offered twice.

Claude Code also sends its permission questions here (--permission-prompt-tool): the answer follows the chat's access
mode and, where it asks, the approval card of this app.
"""
from __future__ import annotations

import asyncio
import json
import re
import secrets
import sys
from pathlib import Path

from . import approvals, policy

SERVER = "aiiq"  # the MCP server's name in the programs: its tools are mcp__aiiq__<name> in Claude Code
APPROVE = "approve"  # Claude Code's permission prompt tool
# Every tool of this app is offered (user decision 2026-12-14: "tüm araçlarımızı ve sistem özelliklerimizin hepsini"):
# the app's file tools keep their guards (partial writes, verification), run / start show in the Processes panel,
# todo fills the chat's task list, use_skill loads a skill, team / ask_model / external_agent reach the pool models
# and the other installed agents. need_tools only opens tool groups of this app's own model loop.
SKIP = {"need_tools"}
SCRIPT = Path(__file__).with_name("agent_mcp.py")


def offered() -> list[str]:
    from .tools.registry import TOOLS
    return [n for n in TOOLS if n not in SKIP]


_CUT = re.compile(r"[\s,;:]*\(?\b(?:e\.g|i\.e)\.?$|[\s,;:]+$")


def _lean(node):
    """The schemas sent to a CLI without words the schema already says (FINDINGS5 E11: 64 schemas ≈ 10.9K tokens in
    every request): a description that only repeats its enum ("left or right", "list | inspect") or names the type
    ("Item state"), the "Optional: " prefix (required says it), and an "e.g." left dangling by the compact cut."""
    if isinstance(node, list):
        return [_lean(x) for x in node]
    if not isinstance(node, dict):
        return node
    out = {k: _lean(v) for k, v in node.items()}
    d = out.get("description")
    if isinstance(d, str) and "properties" not in out:
        d = _CUT.sub("", d.removeprefix("Optional: ")).strip()
        words = set(re.findall(r"[a-z0-9_]+", d.lower()))
        enum = {str(x).lower() for x in out.get("enum") or []}
        if not d or (enum and words <= enum | {"or", "true", "false", "only"}) or d.lower() in {"item state", "finish"}:
            out.pop("description", None)
        else:
            out["description"] = d
    return out


class Bridge:
    """One task's bridge. call(name, args) runs a tool with the task's ToolContext through `runner`."""

    def __init__(self, runner, approve, names: list[str], extra: tuple | None = None):
        self.token = secrets.token_hex(16)
        self.port = 0
        self.runner = runner  # async (name, arguments) -> (ok, text)
        self.approve = approve  # async (tool_name, input) -> (allowed, message)
        self.names = names
        self.extra, self.extra_fn = extra or ([], None)  # tools of this run alone (a team member's team_message)
        self.news = None  # the main model's: () -> what the user wrote meanwhile
        self._server: asyncio.base_events.Server | None = None

    async def start(self) -> "Bridge":
        self._server = await asyncio.start_server(self._client, "127.0.0.1", 0, limit=2 ** 24)
        self.port = self._server.sockets[0].getsockname()[1]
        return self

    async def stop(self) -> None:
        if self._server:
            self._server.close()
            try:
                await asyncio.wait_for(self._server.wait_closed(), 3)
            except (asyncio.TimeoutError, OSError):
                pass
            self._server = None

    def schemas(self) -> list[dict]:
        from .tools.registry import tool_schemas
        out = [{"name": s["name"], "description": s["description"],
                "inputSchema": _lean({"type": "object", **{k: v for k, v in s["parameters"].items() if k != "type"}})}
               for s in [*(tool_schemas(set(self.names), compact=True) if self.names else []), *self.extra]]
        out.append({"name": APPROVE, "description": "Permission check of this app (used by Claude Code itself).",
                    "inputSchema": {"type": "object", "properties": {"tool_name": {"type": "string"},
                                                                     "input": {"type": "object"}}}})
        return out

    async def _client(self, reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> None:
        try:
            while line := await reader.readline():
                try:
                    req = json.loads(line)
                except ValueError:
                    break
                if req.get("token") != self.token:
                    break  # another program on this computer: no answer
                reply = await self._handle(req)
                writer.write((json.dumps(reply, ensure_ascii=False) + "\n").encode())
                await writer.drain()
        except (ConnectionError, asyncio.IncompleteReadError, asyncio.LimitOverrunError):
            pass
        finally:
            writer.close()

    async def _handle(self, req: dict) -> dict:
        if req.get("method") == "list":
            return {"tools": self.schemas()}
        name, args = str(req.get("name") or ""), req.get("arguments") or {}
        if name == APPROVE:
            allowed, msg = await self.approve(str(args.get("tool_name") or ""), args.get("input") or {})
            decision = ({"behavior": "allow", "updatedInput": args.get("input") or {}} if allowed
                        else {"behavior": "deny", "message": msg or "The user did not allow this."})
            return {"ok": True, "text": json.dumps(decision)}
        if name == "team_news" and self.news:
            return {"ok": True, "text": self.news()}
        own = any(s["name"] == name for s in self.extra) or bool(self.extra) and name == "team_news"  # asked by the hook, not offered
        if not own and name not in self.names:
            return {"ok": False, "text": f"Unknown tool: {name}"}
        try:
            ok, text = await (self.extra_fn if own else self.runner)(name, args if isinstance(args, dict) else {})
        except Exception as e:  # noqa: BLE001 - a tool bug goes back to the agent as its result
            ok, text = False, f"{type(e).__name__}: {e}"
        return {"ok": ok, "text": text}


def _python() -> str:
    """The app's Python without a console on Windows: python.exe started by a program that has no window of its own
    (Antigravity, Codex) opened a console that flashed on screen at each task (2026-12-15). pythonw.exe talks over the
    same stdio pipes."""
    exe = Path(sys.executable)
    if sys.platform == "win32" and (w := exe.with_name("pythonw.exe")).is_file():
        return str(w)
    return str(exe)


def server_argv(bridge: Bridge) -> list[str]:
    """The command the program starts as its MCP server (the app's own Python, no other packages)."""
    return [_python(), str(SCRIPT), str(bridge.port), bridge.token]


def claude_hooks(bridge: Bridge) -> dict:
    """Settings of one Claude Code run: a team member hears its teammates after each of its steps, not only when it calls a
    team tool itself; the main model hears the user the same way. Nothing for a run without either."""
    if not bridge.extra and not bridge.news:
        return {}
    line = " ".join(f'"{a}"' for a in [*server_argv(bridge), "--news"])
    if sys.platform == "win32":
        line = line.replace("\\", "/")  # it runs the line in Git Bash, where a backslash is no part of a path
    hook = [{"hooks": [{"type": "command", "command": line, "timeout": 10}]}]
    return {"hooks": {"PostToolUse": hook, "PostToolUseFailure": hook, **({"Stop": hook} if bridge.extra else {})}}  # what comes in the main model's last moment starts its next turn


def claude_mcp_config(bridge: Bridge) -> str:
    argv = server_argv(bridge)
    return json.dumps({"mcpServers": {SERVER: {"type": "stdio", "command": argv[0], "args": argv[1:]}}})


def codex_config(bridge: Bridge) -> list[str]:
    """-c overrides for codex: TOML literal strings, so Windows backslashes stay as they are."""
    argv = server_argv(bridge)
    lit = lambda s: "'" + s.replace("'", "") + "'"  # noqa: E731
    return ["-c", f"mcp_servers.{SERVER}.command={lit(argv[0])}",
            "-c", f"mcp_servers.{SERVER}.args=[{', '.join(lit(a) for a in argv[1:])}]",
            "-c", f"mcp_servers.{SERVER}.startup_timeout_sec=30",
            "-c", f"mcp_servers.{SERVER}.tool_timeout_sec=3600",
            # codex exec runs with approval_policy="never": every MCP call was refused ("MCP tool call requires
            # approval, but approval policy is never", measured 2026-12-15), so Codex never reached this app's tools.
            # Approving them here is safe: each call passes this app's own approvals in the bridge.
            "-c", f'mcp_servers.{SERVER}.default_tools_approval_mode="approve"']


async def decide(run_id: str, mode: str, root: Path, tool: str, data: dict) -> tuple[bool, str]:
    """Claude Code asks before a tool: the chat's access mode decides, as for this app's own tools."""
    if tool in ("Read", "Grep", "Glob", "LS", "TodoWrite", "WebSearch", "WebFetch", "NotebookRead") \
            or tool.startswith(f"mcp__{SERVER}__"):
        return True, ""  # reading; this app's own tools ask on their own where they must
    if tool in ("Edit", "Write", "MultiEdit", "NotebookEdit"):
        path = str(data.get("file_path") or data.get("notebook_path") or "")
        try:
            target = Path(path) if Path(path).is_absolute() else root / path
            d = policy.decide_file_write(target, root, mode)
        except Exception:  # noqa: BLE001
            d = policy.Decision("ask", "write", [])
        op = {"tool": f"Claude Code · {tool}", "path": path}
    elif tool == "Bash" or tool == "PowerShell":
        d = policy.decide_command(str(data.get("command") or ""), mode)
        op = {"tool": f"Claude Code · {tool}", "command": str(data.get("command") or "")[:4000]}
    else:
        d = policy.Decision("allow" if mode == "full" else "ask", "other", [])
        op = {"tool": f"Claude Code · {tool}", **{k: v for k, v in data.items() if isinstance(v, (str, int))}}
    if d.action == "allow":
        return True, ""
    if d.action == "deny":
        return False, f"Not allowed by this app ({d.category})."
    ok = await approvals.request(run_id, op, d.category, d.reasons)
    return bool(ok), "" if ok else approvals.not_answered() if getattr(ok, "expired", False) else "The user declined this step."


def agy_env(bridge: Bridge) -> dict:
    """What Antigravity CLI passes on to the "aiiq" MCP server it starts (see agy_register)."""
    return {"AIIQ_BRIDGE_PORT": str(bridge.port), "AIIQ_BRIDGE_TOKEN": bridge.token}


async def agy_register(path: str) -> None:
    """Antigravity CLI takes MCP servers only from its own list (`agy mcp add`; `--settings` has no mcpServers): the
    app's server is added there once, without a port or token - those come from agy_env on each task."""
    import asyncio as _a
    cfg = Path.home() / ".gemini" / "config" / "mcp_config.json"
    want = [_python(), str(SCRIPT)]
    try:
        if cfg.is_file() and SERVER in (data := json.loads(cfg.read_text(encoding="utf-8") or "{}")).get(
                "mcpServers", {}) and [data["mcpServers"][SERVER].get("command"),
                                       *data["mcpServers"][SERVER].get("args", [])] == want:
            return
        if cfg.is_file() and SERVER in data.get("mcpServers", {}):
            # registered before with another command (python.exe before pythonw.exe): updated in place
            data["mcpServers"][SERVER].update({"command": want[0], "args": want[1:]})
            cfg.write_text(json.dumps(data, indent=2), encoding="utf-8")
            return
    except (OSError, ValueError):
        pass
    proc = await _a.create_subprocess_exec(path, "mcp", "add", SERVER, *want, stdin=_a.subprocess.DEVNULL,
                                           stdout=_a.subprocess.DEVNULL, stderr=_a.subprocess.DEVNULL,
                                           creationflags=0x08000000 if sys.platform == "win32" else 0)
    try:
        await _a.wait_for(proc.wait(), 30)
    except _a.TimeoutError:
        proc.kill()
