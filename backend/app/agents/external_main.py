"""Codex CLI or Claude Code as the chat's main model (2026-12-14).

A model id "codex-cli:<model>" or "claude-code:<model>" sends the whole task to that program: it plans, edits files
and runs commands with its own tools, in the chat's folder, on the user's own subscription. This app's own tools
(browser, documents, images, web research, connected services) reach it through agent_bridge, and run here as steps
of the chat, with this app's approvals. The program's events become the chat's live text and steps; the conversation
goes on in the program's own session (codex exec resume / claude --resume), so earlier messages are not resent.

The normal model loop (orchestrator.execute) is never entered for these ids, and other ids never come here.
"""
from __future__ import annotations

import asyncio
import glob
import json
import os
import subprocess
import time
import uuid
from pathlib import Path

from .. import agent_bridge, db, external_agents, sessions, workspace
from ..config import load_settings
from ..tools.registry import ToolContext, split_args
from .checks import LANG_NAMES, ui_text
from .runstate import RUNS, Run, TOOL_TITLES, _emit, _step, _timing

STATE_FILE = "main_agent.json"
HISTORY_CARRY = 8  # messages of the chat (before this program took over) given to it once, shortened


def _state(sdir: Path) -> dict:
    try:
        return json.loads((sdir / STATE_FILE).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def _save_state(sdir: Path, data: dict) -> None:
    try:
        sdir.mkdir(parents=True, exist_ok=True)
        (sdir / STATE_FILE).write_text(json.dumps(data), encoding="utf-8")
    except OSError:
        pass


def _earlier(session_id: str, before_id: int) -> str:
    """The chat so far, for a program that joins it now (it has no session of its own yet)."""
    rows = db.query("SELECT role, content FROM messages WHERE session_id=? AND id<? AND role IN ('user','assistant') "
                    "ORDER BY id DESC LIMIT ?", (session_id, before_id or 2 ** 62, HISTORY_CARRY))
    parts = [f"{r['role'].upper()}: {(r['content'] or '').strip()[:1500]}" for r in reversed(rows) if r["content"]]
    return "\n\n".join(parts)


def _system(lang: str, root: Path, agent: str) -> str:
    return (f"You run inside the AI IQ 300 app as the chat's main agent. Work in {root}. Reply in "
            f"{LANG_NAMES.get(lang, lang)}. Besides your own tools you have the app's tools on the MCP server "
            f"'{agent_bridge.SERVER}': a real browser (browser_navigate, browser_snapshot, browser_click ...), "
            "browser_check to test a web page, make_doc for PDF / Word / Excel / PowerPoint, images (generate_image, "
            "stock_photo), web_search / fetch_url / research, maps (places), speech, the user's connected MCP "
            "services (mcp) and memory (remember / recall). Use them when they fit the task; the user sees each call.")


def _kill(proc: asyncio.subprocess.Process) -> None:
    if proc.returncode is not None:
        return
    try:
        if os.name == "nt":
            subprocess.run(["taskkill", "/PID", str(proc.pid), "/T", "/F"], capture_output=True, timeout=10,
                           creationflags=0x08000000)
        else:
            proc.kill()
    except (OSError, subprocess.SubprocessError):
        pass


def _codex_usage(thread_id: str) -> dict:
    """The last request's size, the model's window and the plan's quota, from Codex's own log of this session."""
    home = Path(os.environ.get("CODEX_HOME") or Path.home() / ".codex")
    files = glob.glob(str(home / "sessions" / "**" / f"rollout-*{thread_id}.jsonl"), recursive=True)
    if not files:
        return {}
    last: dict = {}
    try:
        with open(files[0], encoding="utf-8", errors="replace") as f:
            for line in f:
                if '"token_count"' in line:
                    try:
                        last = json.loads(line)
                    except ValueError:
                        pass
    except OSError:
        return {}
    p = last.get("payload") or last
    info, limits = p.get("info") or {}, p.get("rate_limits") or {}
    lu = info.get("last_token_usage") or {}
    out = {"used": lu.get("input_tokens"), "window": info.get("model_context_window")}
    if (prim := limits.get("primary") or {}).get("used_percent") is not None:
        out["quota_5h"] = prim["used_percent"]
    if (sec := limits.get("secondary") or {}).get("used_percent") is not None:
        out["quota_week"] = sec["used_percent"]
    return out


class _Turn:
    """What one program run said: live text, steps of its own tools, the final answer and the token counts."""

    def __init__(self, run: Run, ctx: ToolContext, agent: str, lang: str):
        self.run, self.ctx, self.agent, self.lang = run, ctx, agent, lang
        self.answer = ""
        self.session_id = ""
        self.usage: dict = {}
        self.cost = None
        self.window = 0
        self.used = 0
        self.error = ""
        self.steps: dict[str, str] = {}  # the program's item / tool_use id -> step id
        self.streamed = False
        self.thinking = ""
        self.think_step = ""
        self.quota: dict = {}  # Claude Code on a subscription: the plan's 5-hour / weekly use it reports
        self.first_at: float | None = None  # first event of the program after the prompt was sent

    def text(self, t: str) -> None:
        if t:
            if self.run.text and not self.run.text.endswith("\n") and not self.streamed:
                t = "\n\n" + t
            _emit(self.run, "delta", text=t)

    def step(self, key: str, kind: str, title: str, status: str, detail: str = "", data: dict | None = None) -> None:
        sid = self.steps.get(key)
        self.steps[key] = _step(self.run, kind, title[:200], status, detail[:8000], data or {}, sid)

    # ---- Codex (`codex exec --json`)
    def codex(self, ev: dict) -> None:
        t = ev.get("type")
        if t == "thread.started":
            self.session_id = ev.get("thread_id") or ""
        elif t in ("item.started", "item.updated", "item.completed"):
            it = ev.get("item") or {}
            done = t == "item.completed"
            kind, key = it.get("type"), str(it.get("id") or uuid.uuid4().hex)
            if kind == "agent_message" and done:
                if it.get("phase") in (None, "final_answer"):
                    self.answer = (self.answer + "\n\n" if self.answer else "") + (it.get("text") or "")
                    self.text(it.get("text") or "")
                else:
                    _step(self.run, "note", "agent", "done", it.get("text") or "")
            elif kind == "reasoning" and (it.get("text") or "").strip():
                self.step(key, "thinking", "thinking", "done" if done else "running", it.get("text") or "")
            elif kind == "command_execution":
                cmd = str(it.get("command") or "")
                status = "running" if not done else ("done" if (it.get("exit_code") in (0, None)
                                                                 and it.get("status") != "failed") else "error")
                self.step(key, TOOL_TITLES["run"], cmd, status, str(it.get("aggregated_output") or ""),
                          {"tool": "run", "command": cmd, "output": str(it.get("aggregated_output") or "")[:4000],
                           "exit_code": it.get("exit_code")})
                if done:
                    self.ctx.commands.append(cmd[:300])
            elif kind == "file_change":
                for i, ch in enumerate(it.get("changes") or []):
                    path = str(ch.get("path") or "")
                    try:
                        rel = str(Path(path).relative_to(self.ctx.root)) if Path(path).is_absolute() else path
                    except ValueError:
                        rel = path
                    k = ch.get("kind") or "update"
                    self.step(f"{key}:{i}", TOOL_TITLES["write_file" if k == "add" else "delete_file" if k == "delete"
                                                    else "edit_file"], rel, "done" if done else "running", "",
                              {"tool": "edit_file", "args": {"path": rel}})
                    if done and rel not in self.ctx.files_changed:
                        self.ctx.files_changed.append(rel)
            elif kind == "mcp_tool_call":
                if it.get("server") != agent_bridge.SERVER:  # the app's own tools are steps already
                    res = it.get("result") or it.get("error") or ""
                    self.step(key, "mcp", f"{it.get('server')}/{it.get('tool')}", "running" if not done else
                              "error" if it.get("status") == "failed" else "done", json.dumps(res)[:4000]
                              if not isinstance(res, str) else res, {"tool": "mcp"})
            elif kind == "web_search":
                self.step(key, "search", str(it.get("query") or "web"), "done" if done else "running", "",
                          {"tool": "web_search"})
            elif kind == "todo_list" and done:
                self.run.todos = [{"content": str(x.get("text") or ""), "status": "completed" if x.get("completed")
                                   else "pending"} for x in it.get("items") or []]
                _emit(self.run, "todos", todos=self.run.todos)
            elif kind == "error":
                _step(self.run, "note", "agent", "done", str(it.get("message") or ""))
        elif t == "turn.completed":
            self.usage = ev.get("usage") or {}
        elif t in ("turn.failed", "error"):
            self.error = str((ev.get("error") or {}).get("message") if isinstance(ev.get("error"), dict)
                             else ev.get("message") or ev.get("error") or "error")

    # ---- Claude Code (`claude -p --output-format stream-json --verbose --include-partial-messages`)
    def claude(self, ev: dict) -> None:
        t = ev.get("type")
        if t == "system" and ev.get("subtype") == "init":
            self.session_id = ev.get("session_id") or self.session_id
        elif t and "rate_limit" in t:
            # a subscription sign-in reports the plan's windows: {"rateLimitType": "five_hour" | "seven_day...",
            # "utilization": 0..1 or a percent}
            info = ev.get("rate_limit_info") or ev.get("rate_limit") or ev
            kind = str(info.get("rateLimitType") or info.get("type") or "")
            val = info.get("utilization", info.get("used_percent", info.get("usedPercent")))
            if isinstance(val, (int, float)):
                pct = val * 100 if val <= 1 else val
                if "five" in kind or "5h" in kind or "session" in kind:
                    self.quota["quota_5h"] = pct
                elif "seven" in kind or "week" in kind:
                    self.quota["quota_week"] = pct
        elif t == "stream_event":
            e = ev.get("event") or {}
            if e.get("type") == "message_start":
                self.streamed = False
            elif e.get("type") == "content_block_delta":
                d = e.get("delta") or {}
                if d.get("type") == "text_delta" and d.get("text"):
                    if not self.streamed and self.run.text and not self.run.text.endswith("\n"):
                        _emit(self.run, "delta", text="\n\n")
                    self.streamed = True
                    _emit(self.run, "delta", text=d["text"])
                elif d.get("type") == "thinking_delta" and d.get("thinking"):
                    self.thinking += d["thinking"]
                    self.think_step = _step(self.run, "thinking", "thinking", "running", self.thinking, {},
                                            self.think_step or None)
        elif t == "assistant":
            msg = ev.get("message") or {}
            if u := msg.get("usage"):
                # the size of this request = what the window holds now
                self.used = int(u.get("input_tokens") or 0) + int(u.get("cache_read_input_tokens") or 0) \
                    + int(u.get("cache_creation_input_tokens") or 0)
            for b in msg.get("content") or []:
                if b.get("type") == "text" and not self.streamed:
                    self.text(b.get("text") or "")
                elif b.get("type") == "thinking" and self.think_step:
                    _step(self.run, "thinking", "thinking", "done", self.thinking, {}, self.think_step)
                    self.think_step, self.thinking = "", ""
                elif b.get("type") == "tool_use":
                    name, inp = str(b.get("name") or ""), b.get("input") or {}
                    if name.startswith(f"mcp__{agent_bridge.SERVER}__") or name in ("ToolSearch",):
                        continue  # the app's own tool: its step is made where it runs (ToolSearch: the program's own)
                    path = str(inp.get("file_path") or inp.get("path") or inp.get("notebook_path") or "")
                    try:
                        path = str(Path(path).relative_to(self.ctx.root)) if path and Path(path).is_absolute() else path
                    except ValueError:
                        pass
                    label = path or str(inp.get("command") or inp.get("pattern") or inp.get("url") or
                                        inp.get("query") or inp.get("description") or name)
                    kind = {"Bash": TOOL_TITLES["run"], "PowerShell": TOOL_TITLES["run"], "Read": "read",
                            "Write": "file", "Edit": "edit", "MultiEdit": "edit", "Grep": "grep", "Glob": "list",
                            "WebSearch": "search", "WebFetch": "fetch", "TodoWrite": "note"}.get(name, "mcp")
                    if name == "TodoWrite":
                        self.run.todos = [{"content": str(x.get("content") or ""), "status": x.get("status") or
                                           "pending"} for x in inp.get("todos") or []]
                        _emit(self.run, "todos", todos=self.run.todos)
                        continue
                    self.step(str(b.get("id")), kind, label, "running", "",
                              {"tool": name, "args": {k: v for k, v in inp.items() if isinstance(v, (str, int))
                                                      and k not in ("content", "new_string", "old_string")},
                               **({"command": str(inp.get("command"))[:6000]} if inp.get("command") else {})})
                    if name in ("Write", "Edit", "MultiEdit", "NotebookEdit") and path:
                        self.steps[f"file:{b.get('id')}"] = path
                    if name in ("Bash", "PowerShell") and inp.get("command"):
                        self.ctx.commands.append(str(inp["command"])[:300])
        elif t == "user":
            for b in (ev.get("message") or {}).get("content") or []:
                if isinstance(b, dict) and b.get("type") == "tool_result" and (tid := str(b.get("tool_use_id"))) \
                        in self.steps:
                    out = b.get("content")
                    out = "\n".join(x.get("text", "") for x in out if isinstance(x, dict)) if isinstance(out, list) \
                        else str(out or "")
                    sid = self.steps[tid]
                    cur = next((s for s in self.run.steps if s["id"] == sid), None)
                    if cur:
                        _step(self.run, cur["kind"], cur["title"], "error" if b.get("is_error") else "done", out[:8000],
                              {**cur.get("data", {}), "output": out[:4000]}, sid)
                    if not b.get("is_error") and (rel := self.steps.get(f"file:{tid}")) \
                            and rel not in self.ctx.files_changed:
                        self.ctx.files_changed.append(rel)
        elif t == "result":
            self.session_id = ev.get("session_id") or self.session_id
            self.answer = str(ev.get("result") or "")
            self.usage = ev.get("usage") or {}
            self.cost = ev.get("total_cost_usd")
            for m in (ev.get("modelUsage") or {}).values():
                self.window = max(self.window, int(m.get("contextWindow") or 0))
            if ev.get("is_error"):
                self.error = self.answer or str(ev.get("subtype") or "error")


async def execute(run: Run, user_text: str, opts: dict) -> None:
    settings = load_settings()
    session = run.session
    sdir = sessions.path(session["id"])
    root = workspace.session_root(session)
    model_id = opts.get("model") or settings["active_model"]
    agent, model = external_agents.main_agent(model_id)
    mode = opts.get("permission_mode") or settings["permission_mode"]
    lang = opts.get("ui_lang") or settings.get("language") or "en"
    run.model = model_id
    ctx = ToolContext(run.id, root, mode, run.cancel, session_dir=sdir, owner=f"{session['id']}:{run.id}",
                      project=workspace.get_project(session.get("project_id")),
                      step=lambda kind, data: _step(run, kind, kind, "done", "", data),
                      live=lambda kind, title, status, data, step_id=None: _step(run, kind, title, status, "", data,
                                                                                step_id))
    ctx.model, ctx.lang, ctx.goal = model_id, lang, user_text[:4000]
    run.live_ctx = ctx
    status, answer, proc, bridge = "ok", "", None, None
    turn = _Turn(run, ctx, agent, lang)
    _emit(run, "started", model=model_id, mode=mode, app_event=bool(opts.get("app_event")))
    try:
        if not external_agents.find(agent):
            raise RuntimeError(ui_text(lang, "ai_ext_main_missing", "{name} was not found on this computer.",
                                       name=external_agents.NAMES[agent]))
        from .tooling import _run_tool_once

        async def runner(name: str, arguments: dict) -> tuple[bool, str]:
            args, body = split_args(name, arguments)
            res = await _run_tool_once(run, ctx, name, args, body, None)
            return res.ok, res.output

        async def approver(tool: str, data: dict) -> tuple[bool, str]:
            return await agent_bridge.decide(run.id, mode, root, tool, data)

        bridge = await agent_bridge.Bridge(runner, approver, agent_bridge.offered()).start()
        state = _state(sdir)
        resume = state.get("id") if state.get("agent") == agent else ""
        prompt = user_text
        if not resume:
            if earlier := _earlier(session["id"], run.user_msg_id):
                prompt = f"[The conversation so far in this chat]\n{earlier}\n\n[The user's new message]\n{user_text}"
            if agent == "codex":
                prompt = f"[{_system(lang, root, agent)}]\n\n{prompt}"
        effort = ((settings.get("model_profiles") or {}).get(model_id) or {}).get("effort") or ""
        argv = external_agents.main_argv(agent, model, effort, mode, str(root), bridge, resume,
                                         _system(lang, root, agent))
        root.mkdir(parents=True, exist_ok=True)
        proc = await asyncio.create_subprocess_exec(
            *argv, stdin=asyncio.subprocess.PIPE, stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE,
            cwd=str(root), env=external_agents.child_env(agent), limit=2 ** 24,
            creationflags=0x08000000 if os.name == "nt" else 0)
        proc.stdin.write(prompt.encode("utf-8"))
        await proc.stdin.drain()
        proc.stdin.close()
        err_tail: list[str] = []

        async def read_err():
            async for line in proc.stderr:
                err_tail.append(line.decode("utf-8", "replace").rstrip())
                del err_tail[:-40]

        async def watch_cancel():
            await run.cancel.wait()
            _kill(proc)

        errs = asyncio.create_task(read_err())
        stopper = asyncio.create_task(watch_cancel())
        try:
            sent_at = time.monotonic()
            async for raw in proc.stdout:
                try:
                    ev = json.loads(raw)
                except ValueError:
                    continue
                if turn.first_at is None and ev.get("type") not in ("thread.started", "turn.started", "system"):
                    turn.first_at = time.monotonic() - sent_at
                (turn.codex if agent == "codex" else turn.claude)(ev)
            await proc.wait()
        finally:
            stopper.cancel()
            try:
                await asyncio.wait_for(errs, 3)
            except (asyncio.TimeoutError, asyncio.CancelledError):
                errs.cancel()
        if run.cancel.is_set():
            status = "cancelled"
        elif proc.returncode and not turn.answer:
            status = "error"
            turn.error = turn.error or "\n".join(err_tail[-8:]) or f"exit {proc.returncode}"
        elif turn.error and not turn.answer:
            status = "error"
        if turn.session_id:
            _save_state(sdir, {"agent": agent, "id": turn.session_id, "model": model})
        answer = turn.answer.strip() or run.text.strip()
    except asyncio.CancelledError:
        status = "cancelled"
        answer = run.text.strip()
    except Exception as e:  # noqa: BLE001 - the chat is never left busy
        status, turn.error = "error", str(e) or type(e).__name__
        answer = run.text.strip()
    finally:
        if proc:
            _kill(proc)
        if bridge:
            await bridge.stop()
    # tokens: the window this program reports and what the last request held
    meter = {}
    if agent == "codex" and turn.session_id:
        meter = await asyncio.to_thread(_codex_usage, turn.session_id)
    elif turn.quota:
        meter = dict(turn.quota)
    used = int(meter.get("used") or turn.used or 0)
    window = int(meter.get("window") or turn.window or 0)
    u = turn.usage
    if u or used:
        inp = int(u.get("input_tokens") or 0) + (int(u.get("cache_read_input_tokens") or 0)
                                                  + int(u.get("cache_creation_input_tokens") or 0) if agent == "claude" else 0)
        cached = int(u.get("cached_input_tokens") or u.get("cache_read_input_tokens") or 0)
        line = ui_text(lang, "ai_ext_main_usage", "{name} · {model}: {inp} input tokens ({cached} from cache), {out} "
                       "output.", name=external_agents.NAMES[agent], model=model or "default", inp=f"{inp:,}",
                       cached=f"{cached:,}", out=f"{int(u.get('output_tokens') or 0):,}")
        if used and window:
            line += " " + ui_text(lang, "ai_ext_main_window", "Context: {used} / {window} ({pct}%).",
                                  used=f"{used:,}", window=f"{window:,}", pct=round(100 * used / window))
        if turn.cost:
            line += " " + ui_text(lang, "ai_ext_main_cost", "Cost reported: ${cost}.", cost=f"{turn.cost:.4f}")
        if meter.get("quota_5h") is not None:
            line += " " + ui_text(lang, "ai_ext_main_quota", "Plan quota used: {h5}% (5 h), {week}% (week).",
                                  h5=round(meter["quota_5h"]), week=round(meter.get("quota_week") or 0))
        elif agent == "claude" and turn.cost is not None and not meter:
            # on the API key there is no plan quota: the cost above is what this run used
            line += " " + ui_text(lang, "ai_ext_main_api_billing", "Billed by the API key (no plan quota).")
        _step(run, "note", "context", "done", line, {"usage": u, "used": used, "window": window, **meter})
    try:  # the quota screen (5 h / week windows) and the model performance record count these runs too
        from ..llm import modelstats, usage
        out_tok = int(u.get("output_tokens") or 0)
        if u:
            usage.record(model_id, int(u.get("input_tokens") or 0) + int(u.get("cache_read_input_tokens") or 0)
                         + int(u.get("cache_creation_input_tokens") or 0), out_tok)
        total_s = time.monotonic() - run.t0
        gen_s = max(0.5, total_s - (turn.first_at or 0))
        modelstats.record(model_id, status if status in ("ok", "error") else "partial",
                          (turn.first_at or 0) * 1000 if turn.first_at is not None else None, total_s * 1000,
                          turn.error[:160] if status == "error" else "", tps=out_tok / gen_s if out_tok else None)
        external_agents.plan_note(agent, quota_5h=meter.get("quota_5h"), quota_week=meter.get("quota_week"),
                                  cost=turn.cost, window=window or None, model=model)
    except Exception:  # noqa: BLE001 - statistics never break a task
        pass
    if used:
        _emit(run, "context", used=used, model=model_id, current=window or used, threshold=100, stats={})
        db.execute("UPDATE sessions SET context_used=? WHERE id=?", (used, session["id"]))
    if status == "error" and not answer:
        answer = ui_text(lang, "ai_ext_main_failed", "{name} stopped with an error: {error}",
                         name=external_agents.NAMES[agent], error=turn.error[:1500])
    timing = _timing(run)
    try:
        db.add_message(session["id"], "assistant", answer,
                       {"steps": run.steps, "status": status, "model": model_id, "todos": run.todos, "outputs": [],
                        "resumable": False, "timing": timing,
                        **({"error": turn.error[:2000]} if status == "error" else {})})
        db.execute("UPDATE sessions SET unread=1 WHERE id=?", (session["id"],))
        sessions.write_meta(session, model=model_id, last_status=status)
    except Exception:  # noqa: BLE001
        pass
    _emit(run, "done", status=status, text=answer, steps=run.steps, context_used=used, todos=run.todos,
          factory=False, outputs=[], timing=timing, changes=None, resumable=False)
    RUNS.pop(run.id, None)
    try:
        from .. import notifier
        notifier.chat_turn_finished(session, status, answer)
    except Exception:  # noqa: BLE001
        pass
    if status == "ok" and answer:
        from ..llm import router
        if side := router.side_model():
            from .orchestrator import _BACKGROUND, _make_title
            task = asyncio.create_task(_make_title(session["id"], side, user_text, answer, lang))
            _BACKGROUND.add(task)
            task.add_done_callback(_BACKGROUND.discard)
