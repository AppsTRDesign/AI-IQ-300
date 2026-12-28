"""Codex CLI (OpenAI): `codex exec --json`, resumed with `codex exec resume <thread>`.

Models and the default model come from Codex's own files (~/.codex/models_cache.json, config.toml; sign-in files are
never read). Its turn.completed usage is the running total of the session (measured 2026-12-15). The plan windows are
read from its own server (codex_ask), and from its session logs (rollout-*.jsonl token_count) where that does not answer.
"""
from __future__ import annotations

import asyncio
import glob
import json
import os
import re
import shutil
import time
import tomllib
import uuid
from pathlib import Path

from .base import CliAgent, _remove, quiet_exit


_SHELL = re.compile(r"""^"?[^"']*?\b(?:powershell|pwsh|bash|zsh|sh)(?:\.exe)?"?\s+(?:-\w+\s+)*?-(?:Command|c|lc)\s+(.+)$""", re.I | re.S)


def plain_command(cmd: str) -> str:
    """The command itself, without the shell Codex starts it with: "C:\\...\\powershell.exe" -Command 'npm test' -> npm test
    (2026-12-24, finding 471: the shell's path filled the line on the card and in the office)."""
    if not (m := _SHELL.match(cmd.strip())):
        return cmd
    inner = m.group(1).strip()
    if len(inner) > 1 and inner[0] == inner[-1] and inner[0] in "'\"":
        inner = inner[1:-1].replace("''", "'") if inner[0] == "'" else inner[1:-1].replace('\\"', '"')
    return inner or cmd


def _live(path: str) -> list[str]:
    """`codex exec` through codex_live.py, which hands over every piece of text as it is written."""
    from ..agent_bridge import _python
    return [_python(), "-X", "utf8", str(Path(__file__).with_name("codex_live.py")), path]


def _told(args) -> str:
    """What a tool call works on: the file, address, search or command of its arguments."""
    if isinstance(args, str):
        try:
            args = json.loads(args)
        except ValueError:
            return ""
    args = args if isinstance(args, dict) else {}
    return " ".join(str(next((args[k] for k in ("path", "file_path", "url", "query", "command", "pattern") if args.get(k)), "")).split())


def _not_ourselves() -> list[str]:
    """AI IQ 300 added to the user's Codex (Settings > MCP > AI IQ 300 MCP) is switched off when this app starts Codex:
    the app's own tools reach it through the task's bridge, and a second copy would call back into the app."""
    from ..mcp_clients import TOML_NAME, codex_has_us
    return ["-c", f"mcp_servers.{TOML_NAME}.enabled=false"] if codex_has_us() else []


def codex_home() -> Path:
    return Path(os.environ.get("CODEX_HOME") or Path.home() / ".codex")


def codex_models() -> tuple[list[dict], str, str]:
    """(models, default model, default effort) from Codex's own model cache and config. Sign-in files are not read."""
    home = codex_home()
    models: list[dict] = []
    try:
        data = json.loads((home / "models_cache.json").read_text(encoding="utf-8"))
        rows = data.get("models") if isinstance(data, dict) else data
        for m in sorted(rows or [], key=lambda m: m.get("priority", 99)):
            if not isinstance(m, dict) or not m.get("slug"):
                continue
            efforts = [e.get("effort") if isinstance(e, dict) else e for e in m.get("supported_reasoning_levels") or []]
            models.append({"id": m["slug"], "name": m.get("display_name") or m["slug"],
                           "context": m.get("context_window") or m.get("max_context_window"),
                           "efforts": [e for e in efforts if e], "default_effort": m.get("default_reasoning_level"),
                           "description": (m.get("description") or "")[:200]})
    except (OSError, ValueError):
        pass
    model = effort = ""
    try:
        conf = tomllib.loads((home / "config.toml").read_text(encoding="utf-8"))
        model, effort = str(conf.get("model") or ""), str(conf.get("model_reasoning_effort") or "")
    except (OSError, ValueError):
        pass
    return models, model, effort


async def codex_ask(path: str, *methods: str, wait: float = 25) -> dict:
    """{method: result} from Codex's own server (`codex app-server`, JSON lines over stdin): the account and the plan's windows as the
    service has them now, without a model request. The session logs hold only the numbers of the last run: after a sign-in with another
    account, or a plan that began anew, they went on saying 28 % however often the user pressed Sync (2026-12-28)."""
    from .. import external_agents as ext
    from ..process_manager import kill_tree
    try:
        proc = await asyncio.create_subprocess_exec(path, "app-server", stdin=asyncio.subprocess.PIPE, stdout=asyncio.subprocess.PIPE,
                                                    stderr=asyncio.subprocess.DEVNULL, env=ext.child_env("codex"), cwd=str(Path.home()),
                                                    limit=2 ** 24, creationflags=0x08000000 if os.name == "nt" else 0)
    except OSError:
        return {}
    out: dict = {}

    def say(**msg) -> None:
        proc.stdin.write((json.dumps(msg) + "\n").encode())

    async def talk() -> None:
        say(id=0, method="initialize", params={"clientInfo": {"name": "aiiq300", "title": "AI IQ 300", "version": "1"}})
        left = dict(enumerate(methods, 1))
        async for raw in proc.stdout:
            try:
                msg = json.loads(raw)
            except ValueError:
                continue
            if msg.get("id") == 0 and "method" not in msg:
                say(method="initialized")
                for n, m in left.items():
                    say(id=n, method=m, **({"params": {}} if m == "account/read" else {}))
            elif "method" not in msg and (m := left.pop(msg.get("id"), None)):
                if isinstance(msg.get("result"), dict):
                    out[m] = msg["result"]
                if not left:
                    return
    try:
        await asyncio.wait_for(talk(), wait)
    except (TimeoutError, OSError, ValueError):
        pass
    finally:
        if proc.returncode is None:
            await asyncio.shield(asyncio.to_thread(kill_tree, proc.pid))
    return out


def server_quota(res: dict) -> dict:
    """The plan's windows of an account/rateLimits/read answer: by their length, a plan may have only one."""
    lim = (res.get("rateLimitsByLimitId") or {}).get("codex") or res.get("rateLimits") or {}
    out: dict = {}
    for key, usual in (("primary", 300), ("secondary", 10080)):
        w = lim.get(key) or {}
        if w.get("usedPercent") is not None:
            name = "5h" if (w.get("windowDurationMins") or usual) <= 1440 else "week"
            out[f"quota_{name}"], out[f"reset_{name}"] = float(w["usedPercent"]), w.get("resetsAt")
    return out


def codex_quota() -> dict:
    """Codex's plan windows from the newest `token_count` in its own session logs: every Codex use counts there
    (this app, the Codex app, a terminal), so the quota screen follows the real plan without asking the server."""
    home = codex_home() / "sessions"
    files = sorted(glob.glob(str(home / "**" / "rollout-*.jsonl"), recursive=True), key=os.path.getmtime,
                   reverse=True)[:5]
    for f in files:
        last = ""
        try:
            with open(f, encoding="utf-8", errors="replace") as fh:
                for line in fh:
                    if '"rate_limits"' in line and '"used_percent"' in line:
                        last = line
        except OSError:
            continue
        if not last:
            continue
        try:
            lim = ((json.loads(last).get("payload") or {}).get("rate_limits")) or {}
        except ValueError:
            continue
        out, now = {}, time.time()
        for key, name in (("primary", "5h"), ("secondary", "week")):
            w = lim.get(key) or {}
            if w.get("used_percent") is None:
                continue
            reset = w.get("resets_at")
            # a window whose reset time has passed starts again from zero
            out[f"quota_{name}"] = 0.0 if reset and reset < now else float(w["used_percent"])
            out[f"reset_{name}"] = reset if reset and reset >= now else None
        return out
    return {}


def _who(res: dict) -> dict:
    a = res.get("account") or {}
    return {"account": a.get("email") or ("API key" if a.get("type") == "apiKey" else ""), "tier": str(a.get("planType") or "")} if a else {}


class Codex(CliAgent):
    hears_steps = True

    async def prepare(self, path, bridge, env):
        if bridge.news:
            env["AIIQ_STEER"] = f"{bridge.port} {bridge.token}"  # codex_live.py asks there between two steps

    def forget_session(self, sid: str) -> int:
        return _remove([p for d in ("sessions", "archived_sessions") for p in (codex_home() / d).rglob(f"rollout-*{sid}.jsonl")])

    id, name, pid = "codex", "Codex CLI", "codex-cli"
    aliases = ("openai", "codex-cli")
    named = r"codex"
    system_in_prompt = True  # no system-prompt flag in exec mode
    default_window = 272_000
    login_code = re.compile(r"\b[A-Z0-9]{4}-[A-Z0-9]{4,5}\b")

    def candidates(self, home, local, roaming):
        return sorted(glob.glob(os.path.join(local, "OpenAI", "Codex", "bin", "*", "codex.exe")),
                      key=os.path.getmtime, reverse=True) + [shutil.which("codex") or ""]

    async def probe(self, path, row, run_short):
        code, st = await run_short([path, "login", "status"])
        row["login"] = st.splitlines()[-1][:120] if st else ""
        row["signed_in"] = code == 0 and "not logged" not in st.lower()
        if row["signed_in"]:
            row.update(await self.account(path, run_short))
        row["models"], row["default_model"], row["default_effort"] = codex_models()
        order = ["minimal", "low", "medium", "high", "xhigh", "max", "ultra", "persistent"]
        row["efforts"] = sorted({e for m in row["models"] for e in m["efforts"]},
                                key=lambda e: order.index(e) if e in order else 99)

    def sub_argv(self, path, prompt, cwd, write, model, effort, out_file, structured=False, bridge=None):
        from .. import agent_bridge
        argv = [*(_live(path) if structured else [path]), "exec"] + (["--json"] if structured else []) + ["--skip-git-repo-check", "--ephemeral", "--color", "never",
                "-s", "workspace-write" if write else "read-only", "-C", cwd]
        if out_file:
            argv += ["-o", out_file]
        if model:
            argv += ["-m", model]
        if effort:
            argv += ["-c", f'model_reasoning_effort="{effort}"']
        if structured:  # its thoughts for the live card, where the model writes a summary of them
            argv += ["-c", 'model_reasoning_summary="auto"']
        return argv + _not_ourselves() + (agent_bridge.codex_config(bridge) if bridge else []) + [prompt]

    def sub_line(self, line, acc):
        # exec --json: thread.started, item.started / item.completed (agent_message, command_execution, file_change,
        # web_search, mcp_tool_call, reasoning), turn.completed (usage), turn.failed / error (measured 2026-12-15)
        ev = self._json(line)
        if ev is None:
            return line
        typ, item = ev.get("type"), ev.get("item") or {}
        kind = item.get("type")
        if typ == "thread.started":
            acc["session"] = ev.get("thread_id") or ""
        elif typ == "turn.completed":
            acc["usage"] = ev.get("usage") or {}
        elif typ in ("turn.failed", "error"):
            acc["error"] = str(ev.get("message") or (ev.get("error") or {}).get("message") or "error")
            return "[error] " + acc["error"]
        elif typ == "item.started" and kind == "command_execution":
            return "$ " + plain_command(str(item.get("command") or ""))[:400]
        elif typ == "item.delta":
            acc.setdefault("told", set()).add(item.get("id"))
            self.muse(acc, item.get("text"), "")
        elif typ == "item.completed" and kind == "agent_message":
            acc["text"] = item.get("text") or acc.get("text", "")
            self.muse(acc, "\n" if item.get("id") in acc.get("told", ()) else item.get("text"), "")
            return acc["text"]
        elif typ == "item.completed" and kind == "reasoning":
            self.muse(acc, "\n" if item.get("id") in acc.get("told", ()) else item.get("text"), "")
        elif typ == "item.completed" and kind == "file_change":
            return "~ " + ", ".join(f"{c.get('kind', '')} {c.get('path', '')}".strip()
                                    for c in item.get("changes") or [] if isinstance(c, dict))[:400]
        elif typ == "item.completed" and kind == "web_search":
            return "search: " + str(item.get("query") or "")[:200]
        elif typ == "item.completed" and kind == "mcp_tool_call":
            return f"tool: {item.get('server', '')}/{item.get('tool', '')} {_told(item.get('arguments'))}"[:400].rstrip()
        elif kind == "tool_call" and item.get("tool") in ("exec", None):
            # 2026-12-24 (finding 470): the wrapper newer versions put around a command or a file change. What is in it comes
            # as an item of its own; the wrapper's end took that step's place on the card and counted as a second one.
            return ""
        elif typ == "item.completed" and kind == "tool_call":
            return f"tool: {item['tool']} {_told(item.get('arguments'))}"[:400].rstrip()
        elif typ == "item.completed" and kind and kind not in ("reasoning", "agent_message", "command_execution",
                                                               "todo_list", "error"):
            return f"tool: {kind}"  # a newer item kind (code mode, patches): still one step of the member
        return ""

    def sub_result(self, info, out_file, acc=None):
        if acc and acc.get("text"):
            return acc["text"].strip()
        if out_file:  # Codex writes its final answer to the -o file
            try:
                if text := Path(out_file).read_text(encoding="utf-8", errors="replace").strip():
                    return text
            except OSError:
                pass
        return "\n".join(info.tail).strip()

    def no_shell(self, argv):  # before the prompt, which is the last argument
        return [*argv[:-1], "-c", "features.shell_tool=false", "-c", "features.unified_exec=false", argv[-1]]

    def attach_images(self, argv, pics):
        for x in pics:
            argv[-1:-1] = ["-i", x]  # before the final "-" (the prompt on stdin)
        return True

    def main_argv(self, path, model, effort, mode, cwd, bridge, resume, system):
        from .. import agent_bridge
        sandbox = "danger-full-access" if mode == "full" else "workspace-write"
        argv = [*_live(path), "exec"] + (["resume", resume] if resume else []) + [
            "--json", "--skip-git-repo-check", "-c", 'model_reasoning_summary="auto"', "-c", f'sandbox_mode="{sandbox}"', "-c", 'approval_policy="never"']
        if mode == "auto":
            argv += ["-c", "sandbox_workspace_write.network_access=true"]
        if not resume:
            argv += ["-C", cwd]
        if model:
            argv += ["-m", model]
        if effort and effort not in ("off", "on"):
            argv += ["-c", f'model_reasoning_effort="{effort}"']
        return argv + _not_ourselves() + agent_bridge.codex_config(bridge) + ["-"]

    def parse(self, turn, ev):
        from .. import agent_bridge
        from ..agents.runstate import TOOL_TITLES, _emit, _step  # noqa: F401
        t = ev.get("type")
        if t == "thread.started":
            turn.session_id = ev.get("thread_id") or ""
        elif t == "item.delta":  # a piece of text as the model writes it (codex_live.py)
            it = ev.get("item") or {}
            key, piece = str(it.get("id")), it.get("text") or ""
            turn.began()
            turn.wrote(len(piece))
            if it.get("type") == "agent_message" and turn.phases.get(key) in (None, "final_answer"):
                if key not in turn.said:
                    turn.text(piece)  # its own paragraph
                else:
                    _emit(turn.run, "delta", text=piece)
                turn.said[key] = piece
                return
            whole = turn.said[key] = turn.said.get(key, "") + piece
            now = time.monotonic()
            if whole.strip() and now - turn.shown_at >= 0.25:  # four times a second is live enough
                turn.shown_at = now
                turn.step(key, *(("note", "agent") if it.get("type") == "agent_message" else ("thinking", "thinking")), "running", whole)
        elif t in ("item.started", "item.updated", "item.completed"):
            it = ev.get("item") or {}
            done = t == "item.completed"
            kind, key = it.get("type"), str(it.get("id") or uuid.uuid4().hex)
            if kind == "agent_message" and not done:
                turn.phases[key] = it.get("phase")
            elif kind == "agent_message":
                turn.end_message()
                if it.get("phase") in (None, "final_answer"):
                    turn.answer = (turn.answer + "\n\n" if turn.answer else "") + (it.get("text") or "")
                    if key not in turn.said:
                        turn.text(it.get("text") or "")
                else:
                    turn.step(key, "note", "agent", "done", it.get("text") or "")
            elif kind == "reasoning" and (it.get("text") or "").strip():
                turn.step(key, "thinking", "thinking", "done" if done else "running", it.get("text") or "")
            elif kind == "command_execution":
                cmd = str(it.get("command") or "")
                status = "running" if not done else ("done" if (it.get("exit_code") in (0, None)
                                                                 and it.get("status") != "failed") else "error")
                if status == "error" and quiet_exit(it.get("exit_code"), str(it.get("aggregated_output") or "")):
                    status = "done"  # PowerShell's $? after a silenced "not found": the output is the answer
                turn.step(key, TOOL_TITLES["run"], plain_command(cmd), status, str(it.get("aggregated_output") or ""),
                          {"tool": "run", "args": {"command": cmd[:2000]}, "command": cmd,
                           "output": str(it.get("aggregated_output") or "")[:4000],
                           "exit_code": it.get("exit_code")})
                if done:
                    turn.ctx.commands.append(cmd[:300])
            elif kind == "file_change":
                for i, ch in enumerate(it.get("changes") or []):
                    path = str(ch.get("path") or "")
                    try:
                        rel = str(Path(path).relative_to(turn.ctx.root)) if Path(path).is_absolute() else path
                    except ValueError:
                        rel = path
                    k = ch.get("kind") or "update"
                    extra = {}
                    if done and k == "add":  # a new file: "A" and its lines on the live card, not "M +0 −0" (2026-12-16)
                        try:
                            full = Path(path) if Path(path).is_absolute() else turn.ctx.root / path
                            text = full.read_text(encoding="utf-8", errors="replace") if full.stat().st_size < 4_000_000 else ""
                            extra = {"created": True, "added": text.count("\n") + (1 if text and not text.endswith("\n") else 0),
                                     "removed": 0}
                        except OSError:
                            extra = {"created": True}
                    turn.step(f"{key}:{i}", TOOL_TITLES["write_file" if k == "add" else "delete_file" if k == "delete"
                                                    else "edit_file"], rel, "done" if done else "running", "",
                              {"tool": "write_file" if k == "add" else "delete_file" if k == "delete" else "edit_file",
                               "path": rel, "args": {"path": rel}, "native": "file_change", **extra})
                    if done and rel not in turn.ctx.files_changed:
                        turn.ctx.files_changed.append(rel)
            elif kind == "mcp_tool_call":
                if it.get("server") != agent_bridge.SERVER:  # the app's own tools are steps already
                    res = it.get("result") or it.get("error") or ""
                    turn.step(key, "mcp", f"{it.get('server')}/{it.get('tool')}", "running" if not done else
                              "error" if it.get("status") == "failed" else "done", json.dumps(res)[:4000]
                              if not isinstance(res, str) else res, {"tool": "mcp"})
            elif kind == "web_search":
                turn.step(key, "search", str(it.get("query") or "web"), "done" if done else "running", "",
                          {"tool": "web_search"})
            elif kind == "todo_list" and done and not turn.run.factory:  # the factory's stages stay the list
                turn.run.todos = [{"content": str(x.get("text") or ""), "status": "completed" if x.get("completed")
                                   else "pending"} for x in it.get("items") or []]
                _emit(turn.run, "todos", todos=turn.run.todos)
            elif kind == "error":
                _step(turn.run, "note", "agent", "done", str(it.get("message") or ""))
        elif t == "turn.completed":
            turn.usage = ev.get("usage") or {}
            turn.error = ""  # a lost connection it got over
        elif t in ("turn.failed", "error"):
            turn.error = str((ev.get("error") or {}).get("message") if isinstance(ev.get("error"), dict)
                             else ev.get("message") or ev.get("error") or "error")

    def turn_usage(self, raw, prev):
        # turn.completed: the session's running totals; input_tokens includes the cached part, reasoning is inside
        # output_tokens (not added again)
        if not raw:
            return {}, None
        keys = {"in": "input_tokens", "cached": "cached_input_tokens", "cw": "cache_write_input_tokens",
                "out": "output_tokens", "rs": "reasoning_output_tokens"}
        cum = {k: int(raw.get(v) or 0) for k, v in keys.items()}
        prev = prev if prev and all(cum[k] >= int(prev.get(k) or 0) for k in cum) else {}
        d = {k: cum[k] - int(prev.get(k) or 0) for k in cum}
        return {"input": d["in"], "fresh": max(0, d["in"] - d["cached"]), "cached": d["cached"],
                "cache_write": d["cw"] or None, "output": d["out"], "reasoning": d["rs"] or None}, cum

    def request_meter(self, session_id):
        """The last request's size, the model's window and the plan's quota, from Codex's own log of this session."""
        files = glob.glob(str(codex_home() / "sessions" / "**" / f"rollout-*{session_id}.jsonl"), recursive=True)
        if not files:
            return {}
        last: dict = {}
        calls = 0  # one token_count with usage per model response
        first = 0  # the session's first request: its fixed part (system, tools) plus the first prompt
        try:
            with open(files[0], encoding="utf-8", errors="replace") as f:
                for line in f:
                    if '"token_count"' in line:
                        try:
                            last = json.loads(line)
                        except ValueError:
                            continue
                        if ((last.get("payload") or last).get("info") or {}).get("last_token_usage"):
                            calls += 1
                        if not first:
                            lu0 = ((last.get("payload") or last).get("info") or {}).get("last_token_usage") or {}
                            first = int(lu0.get("input_tokens") or 0)
        except OSError:
            return {}
        p = last.get("payload") or last
        info, limits = p.get("info") or {}, p.get("rate_limits") or {}
        lu = info.get("last_token_usage") or {}
        out = {"used": lu.get("input_tokens"), "window": info.get("model_context_window"), "first": first,
               "calls": calls}
        if (prim := limits.get("primary") or {}).get("used_percent") is not None:
            out["quota_5h"], out["reset_5h"] = prim["used_percent"], prim.get("resets_at")
        if (sec := limits.get("secondary") or {}).get("used_percent") is not None:
            out["quota_week"], out["reset_week"] = sec["used_percent"], sec.get("resets_at")
        return out

    def requests(self, session_id, since: float = 0.0) -> list[dict]:
        """This turn's model requests from Codex's own log of the session (exec --json streams no timing): read = the
        request out (the prompt or a tool result) -> the response's token record, with the response's own tokens.
        Measured 2026-12-17: items are written complete, the first one often a moment before the record, so a split at
        the first item gave 0.06 s of writing for 147 tokens."""
        files = glob.glob(str(codex_home() / "sessions" / "**" / f"rollout-*{session_id}.jsonl"), recursive=True)
        if not files:
            return []
        from datetime import datetime

        def ts(row):
            try:
                return datetime.fromisoformat(str(row.get("timestamp") or "").replace("Z", "+00:00")).timestamp()
            except ValueError:
                return None

        out: list[dict] = []
        sent = first = None
        try:
            with open(files[0], encoding="utf-8", errors="replace") as f:
                for line in f:
                    if not any(k in line for k in ('"response_item"', '"token_usage_record"', '"task_started"')):
                        continue
                    try:
                        row = json.loads(line)
                    except ValueError:
                        continue
                    p = row.get("payload") or {}
                    kind, at = p.get("type"), ts(row)
                    if at is None:
                        continue
                    if (kind in ("custom_tool_call_output", "function_call_output", "task_started")
                            or (kind == "message" and p.get("role") == "user")):
                        sent, first = at, None  # a request goes out with this input
                    elif row.get("type") == "response_item" and kind in (
                            "reasoning", "message", "custom_tool_call", "function_call", "web_search_call",
                            "local_shell_call"):
                        if first is None and sent is not None:
                            first = at
                    elif row.get("type") == "token_usage_record" and sent is not None:
                        u = p.get("usage") or {}
                        if at >= since and (u.get("output_tokens") or 0):
                            # the whole request is model time: Codex writes an item only when it is complete, so
                            # the first item says nothing about the first token (reading and writing: Turn.fit)
                            out.append({"id": str(p.get("response_id") or f"{at}"), "read": 0.0,
                                        "write": max(0.0, at - sent), "out": int(u.get("output_tokens") or 0),
                                        "fresh": max(0, int(u.get("input_tokens") or 0)
                                                     - int(u.get("cached_input_tokens") or 0)),
                                        "cached": int(u.get("cached_input_tokens") or 0)})
                        sent, first = at, None  # the next response of the same input starts here
        except OSError:
            return []
        return out

    def compress_argv(self, path, session_id, model, ask):
        # no compaction in exec mode ("/compact" went in as text): the program writes a summary in its session
        return [path, "exec", "resume", session_id, "--json", "--skip-git-repo-check"] + \
            (["-m", model] if model else []) + ["-"], ask.encode("utf-8")

    def compress_event(self, ev, acc):
        if ev.get("type") == "item.completed" and (ev.get("item") or {}).get("type") == "agent_message":
            acc["text"] = ev["item"].get("text") or acc.get("text", "")
        elif ev.get("type") in ("error", "turn.failed"):
            acc["error"] = str(ev.get("message") or (ev.get("error") or {}).get("message") or "error")

    def login_argv(self, path, remote):
        return [path, "login"] + (["--device-auth"] if remote else [])

    def logout_argv(self, path):
        return [path, "logout"]

    async def quota(self, run_short, find):
        path = find("codex")
        got = await codex_ask(path, "account/rateLimits/read", "account/read") if path else {}
        if out := server_quota(got.get("account/rateLimits/read") or {}):
            return {**out, **_who(got.get("account/read") or {})}
        return await asyncio.to_thread(codex_quota)  # an older Codex, or no connection: its last run's numbers

    async def account(self, path, run_short):
        return _who((await codex_ask(path, "account/read", wait=12)).get("account/read") or {})


_ = uuid  # used by the parser (item ids)
