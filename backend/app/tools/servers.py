"""The local servers of a chat: is the one a call wants to reach up?

The app stops a task's temporary servers when the task ends. The model's own words two messages earlier say "the server
runs on 8000", so the next task requested ten pages from a closed port (21 s of silence, a debugging turn, then start)
- at every stage of a ten-page site (120B, 2026-12-24). A server the app itself stopped is started again before the call;
one that crashed, or that the model or the user stopped, is said before the call is wasted on it."""
from __future__ import annotations

import asyncio
import json
import re
from pathlib import Path

from .. import places
from ..process_manager import manager
from . import ports
from .registry import TOOLS, ToolResult, clip

REACH = {"run", "fetch_url", "web_screenshot", "mcp", "inspect_media"}


def of_chat(owner: str) -> list:
    """The chat's servers, oldest first, one per port (its newest)."""
    chat = (owner or "").split(":")[0]
    last = {}
    for p in manager.procs.values():
        if chat and p.background and p.kind == "server" and p.port and p.owner.split(":")[0] == chat:
            last.pop(p.port, None)
            last[p.port] = p
    return list(last.values())


def _learn_ports(owner: str, asked: set[int]) -> None:
    """A program that opened its port only after `start` had answered is one of the chat's servers too."""
    from .shell_tools import _listen_ports
    chat = (owner or "").split(":")[0]
    if not asked - {p.port for p in of_chat(owner)}:
        return
    for p in manager.procs.values():
        if chat and p.background and not p.port and not p.__dict__.get("coding_agent") and p.state == "running" and p.pid and p.owner.split(":")[0] == chat:
            if hit := asked & set(_listen_ports(p.pid)):
                p.kind, p.port = "server", min(hit)


def state(p) -> str:
    if p.state in ("running", "cancelling", "queued"):
        return "running"
    by = p.__dict__.get("stopped_by")
    return {"app": "stopped when its task ended (the app starts it again when a call needs it)",
            "model": "stopped by you", "user": "stopped by the user"}.get(
        by if p.state == "cancelled" else "", f"ENDED by itself (exit code {p.exit_code})")


def line(owner: str) -> str:
    """For the working memory: which of the chat's servers are up right now ('' when it has none)."""
    rows = [f"`{(p.label or ' '.join(p.argv))[:80]}` (port {p.port}) {state(p)}" for p in of_chat(owner)]
    return "Servers of this chat, now: " + "; ".join(rows[-4:]) if rows else ""


def php_log_dir():
    """An extra folder of PHP settings for the servers the app starts: errors go to the server's own output. PHP's
    default keeps them out of it: a page answered "[500]" and nothing anywhere said why."""
    from ..config import DATA_DIR
    d = DATA_DIR / "bin" / "php-server.d"
    f = d / "zz-aiiq-log.ini"
    if not f.is_file():
        d.mkdir(parents=True, exist_ok=True)
        f.write_text("log_errors=On\nhtml_errors=Off\n", encoding="utf-8")
    return d


# What a server prints when a page of it fails: PHP, Python, Node, Java, and an access line with a 5xx status.
_WRONG = re.compile(r"PHP (?:Warning|Fatal error|Parse error|Deprecated|Notice):|\b\w*(?:Error|Exception)\b: |^\s*Traceback |"
                    r"\[5\d\d\]: |\" 5\d\d (?:\d|-)|\bUncaught\b")


def _caller(root, at: str, stack: list[str]) -> str:
    """The error is in a helper every page uses (a query function): the page that called it with what it could not take."""
    from .shell_tools import error_spot
    for x in stack:
        if not (m := re.match(r"\s*#\d+ (?:(.+?)\((\d+)\): |\{main\})", x)):
            if re.match(r"\s*#|\s*Stack trace", x):
                continue
            break
        if m[1] and Path(m[1]).name != Path(at).name and (spot := error_spot(root, f"{m[1]}:{m[2]}")):
            return ", called from" + spot[3:]
    return ""


def errors_in(new: list[str], root) -> list[str]:
    """The errors in lines a server printed, each with its place in the project and that line's code."""
    from .shell_tools import error_spot
    new = [re.sub(r"^\[stderr\] ?|\[\w{3} \w{3} +\d+ [\d:]+ \d{4}\]\s*|127\.0\.0\.1:\d+ ", "", x) for x in new]
    rows = []
    for i, x in enumerate(new):
        if not _WRONG.search(x) or x.startswith("Traceback"):
            continue
        if " line " not in x and "[5" not in x[:3]:  # its stack: below it (Node, Java) or above it (Python)
            up = next((k for k in range(i, max(-1, i - 60), -1) if new[k].startswith("Traceback")), None)
            x += error_spot(root, "\n".join(new[up:i + 1] if up is not None else new[i:i + 30]))
            if m := re.search(r" in ((?:[A-Za-z]:)?[^:]+\.\w+):\d+\s*$", new[i]):
                x += _caller(root, m[1], new[i + 1:i + 30])
        elif m := re.search(r" in (.+?) on line (\d+)", x):
            x += error_spot(root, f"{m[1]}:{m[2]}")
        if x.strip() not in rows:
            rows.append(x.strip())
    return [x for x in rows if not re.match(r"\[5\d\d\]|.*\" 5\d\d ", x)] or rows


async def _said(before: list, root) -> str:
    """The errors these servers printed since `before` ([(process, its line count then)])."""
    await asyncio.sleep(0.15)  # its last lines are on their way
    rows = []
    for p, n in before:
        new = list(p.tail)[-min(p.lines - n, 200):] if p.lines > n else []
        rows += [x[:500] for x in errors_in(new, root) if x[:500] not in rows]
    if not rows:
        return ""
    more = f"\n- ... {len(rows) - 6} more" if len(rows) > 6 else ""
    return ("\n[App note: during this call the project's own server reported (a page can answer 200 and still be wrong):\n"
            + "\n".join(f"- {x}" for x in rows[:6]) + more + "]")


async def _ready(ctx, name: str, args: dict, body: str) -> tuple[str, ToolResult | None]:
    """(a note for the result, the result instead of the call)."""
    if not (name in REACH or name.startswith("browser")) or places.for_ctx(ctx):
        return "", None
    from .shell_tools import SERVER_CMD, _port_busy, command_line, start
    text = json.dumps(args, ensure_ascii=False, default=str) + "\n" + (body or "")
    wanted = {int(p) for p in ports._ADDR.findall(text)}
    if not wanted or name == "run" and SERVER_CMD.search(command_line(body or str(args.get("command") or ""))):
        return "", None
    told = ctx.__dict__.setdefault("servers_told", set())
    note = ""
    for p in of_chat(ctx.owner):
        if p.port not in wanted or state(p) == "running" or p.id in told or await asyncio.to_thread(_port_busy, p.port):
            continue
        told.add(p.id)
        cmd = p.label or " ".join(p.argv)
        again = p.__dict__.get("start_args")
        if p.state == "cancelled" and p.__dict__.get("stopped_by") == "app" and again:
            res = await start(ctx, dict(again[0]), again[1])
            if not res.ok:
                return "", ToolResult(False, f"Skipped: nothing listens on port {p.port}. The app tried to start this "
                                             f"chat's server `{cmd[:120]}` again:\n{res.output}")
            note += (f"\n[App note: `{cmd[:120]}` had been stopped at the end of the last task; the app started it again "
                     f"before this call (process_id={(res.data or {}).get('process_id')}). It is running now.]")
            continue
        out = clip("\n".join(list(p.tail)[-12:]), 1200)
        return "", ToolResult(False, f"Skipped: nothing listens on port {p.port} - this chat's server `{cmd[:120]}` is "
                                     f"{state(p)}. Start it with start, then make this call."
                                     + (f"\nIts last output:\n{out}" if out and "ENDED" in state(p) else ""))
    return note, None


def reaching(name: str):
    """The tool's own function, with this chat's stopped server brought back (or said) first."""
    fn = TOOLS[name].fn
    if name in ("run", "mobile_env"):
        from .devices import around
        own = fn

        async def fn(ctx, args, body):
            return await around(ctx, name, args, body, own)
    if not (name in REACH or name.startswith("browser")):
        return fn

    async def call(ctx, args, body):
        note, instead = await _ready(ctx, name, args, body)
        if instead is not None:
            return instead
        text = json.dumps(args, ensure_ascii=False, default=str) + "\n" + (body or "")
        ask = {int(p) for p in ports._ADDR.findall(text)}
        await asyncio.to_thread(_learn_ports, ctx.owner, ask)
        # a click or a submit names no address: any of the chat's servers may answer it
        before = [(p, p.lines) for p in of_chat(ctx.owner) if state(p) == "running" and (p.port in ask or name != "run" and not ask)]
        res = await fn(ctx, args, body)
        if before:
            note += await _said(before, ctx.root)
        return ToolResult(res.ok, (res.output or "") + note, res.data) if note else res
    return call
