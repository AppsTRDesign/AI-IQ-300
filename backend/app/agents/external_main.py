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
import re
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
    """The chat so far, for a program that joins it now (it has no session of its own yet): the chat's summary (a
    compression wrote it) and the messages after it."""
    sess = db.query("SELECT summary, summary_upto FROM sessions WHERE id=?", (session_id,))
    summary, upto = (sess[0]["summary"], sess[0]["summary_upto"] or 0) if sess else ("", 0)
    rows = db.query("SELECT role, content FROM messages WHERE session_id=? AND id<? AND id>? "
                    "AND role IN ('user','assistant') ORDER BY id DESC LIMIT ?",
                    (session_id, before_id or 2 ** 62, upto if summary else 0, HISTORY_CARRY))
    parts = [f"{r['role'].upper()}: {(r['content'] or '').strip()[:1500]}" for r in reversed(rows) if r["content"]]
    if summary:
        parts.insert(0, f"[Summary of the earlier conversation]\n{summary}")
    return "\n\n".join(parts)


SUMMARY_ASK = ("Summarize our whole conversation so far for your own future reference: it will replace the "
               "conversation. Keep everything needed to go on: the user's goals and constraints, decisions, files "
               "created or changed (paths), commands run and their results, errors and fixes, open tasks, exact "
               "names and values. Concise bullets in the conversation's language. Only facts from the conversation; "
               "mark unfinished or failed work as such. Do not use any tool. Output only the summary.")


async def compress(session: dict, model_id: str) -> dict:
    """The chat's "Compress" when its main model is one of these programs: the conversation lives in the program's
    own session, so the app's summary alone would shrink nothing. Claude Code compacts that session with its own
    /compact (measured 2026-12-14: the next request 25.7K -> 12.3K tokens, same session, facts kept). Codex and
    Antigravity have no compaction in print mode (/compact went in as text, measured): the program writes the summary
    in its session, it becomes the chat's summary, and the next message starts a new session from that summary and
    the messages after it."""
    agent, model = external_agents.main_agent(model_id)
    sdir, root = sessions.path(session["id"]), workspace.session_root(session)
    state = _state(sdir)
    path = external_agents.find(agent)
    if not path or state.get("agent") != agent or not state.get("id"):
        return {"compressed": 0}  # no session of its own yet: the next message carries the summary / last messages
    sid = state["id"]
    if agent == "claude":
        argv, stdin = [path, "-p", "/compact", "--resume", sid, "--output-format", "json"], b""
    elif agent == "codex":
        argv, stdin = [path, "exec", "resume", sid, "--json", "--skip-git-repo-check"] + \
            (["-m", model] if model else []) + ["-"], SUMMARY_ASK.encode("utf-8")
    else:
        argv, stdin = [path, "-p", SUMMARY_ASK, "--output-format", "stream-json", "--conversation", sid] + \
            (["--model", model] if model else []), b""
    root.mkdir(parents=True, exist_ok=True)
    proc = await asyncio.create_subprocess_exec(
        *argv, stdin=asyncio.subprocess.PIPE, stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE,
        cwd=str(root), env=external_agents.child_env(agent), limit=2 ** 24,
        creationflags=0x08000000 if os.name == "nt" else 0)
    try:
        out, err = await asyncio.wait_for(proc.communicate(stdin), 600)
    except asyncio.TimeoutError:
        _kill(proc)
        raise RuntimeError(f"{external_agents.NAMES[agent]}: compression took longer than 10 minutes")
    text, error = "", ""
    for line in out.decode("utf-8", "replace").splitlines():
        try:
            ev = json.loads(line)
        except ValueError:
            continue
        if agent == "claude" and ev.get("type") == "result":
            error = str(ev.get("result") or "error") if ev.get("is_error") else ""
            text = "ok"
        elif agent == "codex" and ev.get("type") == "item.completed" and (ev.get("item") or {}).get("type") == "agent_message":
            text = ev["item"].get("text") or text
        elif agent == "codex" and ev.get("type") in ("error", "turn.failed"):
            error = str(ev.get("message") or (ev.get("error") or {}).get("message") or "error")
        elif agent == "agy" and ev.get("event") == "result":
            text = str((ev.get("result") or {}).get("response") or "")
    if error or not text.strip():
        why = error or err.decode("utf-8", "replace")[-300:] or "no summary"
        raise RuntimeError(f"{external_agents.NAMES[agent]}: {why}"[:600])
    last = db.query("SELECT MAX(id) AS m, COUNT(*) AS n FROM messages WHERE session_id=? AND role IN ('user','assistant')",
                    (session["id"],))[0]
    before = int(session.get("context_used") or 0)
    res = {"compressed": int(last["n"] or 0), "before": before, "after": None, "mode": "agent", "agent": agent}
    if agent != "claude":  # the program's summary is the chat's summary; the next message opens a new session
        summary = text.strip()
        res["after"] = len(summary) // 4  # the next request starts from this (plus the app's fixed part)
        db.execute("UPDATE sessions SET summary=?, summary_upto=? WHERE id=?", (summary, last["m"], session["id"]))
        sessions.append_summary(session["id"], summary, res)
        _save_state(sdir, {"agent": agent, "id": "", "model": model, "compacted": time.time()})
        db.execute("UPDATE sessions SET context_used=? WHERE id=?", (res["after"], session["id"]))
    return res


def _system(lang: str, root: Path, agent: str) -> str:
    return (f"You run inside the AI IQ 300 app as the chat's main agent. Work in {root}. Reply in "
            f"{LANG_NAMES.get(lang, lang)}. Besides your own tools you have the app's tools on the MCP server "
            f"'{agent_bridge.SERVER}': a real browser (browser_navigate, browser_snapshot, browser_click ...), "
            "browser_check to test a web page, make_doc for PDF / Word / Excel / PowerPoint, images (generate_image, "
            "stock_photo), web_search / fetch_url / research, maps (places), speech, the user's connected MCP "
            "services (mcp), memory (remember / recall), the chat's task list (todo: the user follows your plan there), "
            "skills (use_skill name=...), processes shown in the app's Processes panel (run / start / process), the "
            "app's guarded file tools (write_file / edit_file keep partial-write and verification checks), project "
            "maps (symbols / impact), the model pool and agent teams (team, ask_model) and the other installed coding "
            "agents (external_agent: codex, claude, agy). Use them when they fit the task; the user sees each call.")


def _context(session: dict, project: dict | None, root: Path, user_text: str, first: bool) -> str:
    """What this app's own model gets besides the tools: the user's rules (Settings + AIIQ.md), the memory notes of
    this project / chat, the skills that can be loaded (use_skill) and the skills / agents named in the message
    (/skill, @agent). On a resumed session only the named skills and agents are sent again."""
    from .. import memory as _memory
    from . import catalog
    from .prompting import _parse_mentions
    parts: list[str] = []
    _role, skill_names, _clean = _parse_mentions(user_text)
    skills, agents = catalog.skills(), catalog.agents()
    for name in skill_names:
        if name in skills:
            parts.append(f"[Skill /{name}: {skills[name]['title']} - apply it to this request]\n{skills[name]['prompt']}")
    if _role and _role in agents:
        parts.append(f"[Agent role @{_role}: {agents[_role]['title']}]\n{agents[_role]['prompt']}")
    if first:
        rules = (load_settings().get("rules") or "").strip()
        folder = (workspace.read_rules(project) if project else workspace.read_folder_rules(root)).strip()
        if rules or folder:
            parts.append("[The user's rules - always follow them]\n" + (rules[:4000] + "\n" if rules else "")
                         + (f"({workspace.RULES_FILE})\n{folder[:6000]}" if folder else ""))
        try:
            if mem := _memory.prompt_block(project["id"] if project else None, False,
                                           None if project else session["id"]):
                parts.append(mem[:6000])
        except Exception:  # noqa: BLE001 - memory is a help, never a failure
            pass
        parts.append("[Skills of this app: load one with the aiiq tool use_skill name=NAME when it fits the task]\n"
                     + "\n".join(f"- {k}: {v.get('title') or ''}" for k, v in sorted(skills.items())))
    return "\n\n".join(parts)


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
        out["quota_5h"], out["reset_5h"] = prim["used_percent"], prim.get("resets_at")
    if (sec := limits.get("secondary") or {}).get("used_percent") is not None:
        out["quota_week"], out["reset_week"] = sec["used_percent"], sec.get("resets_at")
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

    # ---- Antigravity CLI (`agy -p --output-format stream-json`, read live 2026-12-14): {"event": "init",
    # "conversation_id"}, {"event": "step_update", "step_update": {step_index, state ACTIVE|DONE, step_type
    # agent_response|tool|user_input, text_delta, tool_name, tool_info.parameters, usage}}, {"event": "result",
    # "result": {status, response, usage}}
    def agy(self, ev: dict) -> None:
        e = ev.get("event")
        if e == "init":
            self.session_id = ev.get("conversation_id") or self.session_id
        elif e == "step_update":
            su = ev.get("step_update") or {}
            done = su.get("state") == "DONE"
            if su.get("step_type") == "agent_response":
                if text := su.get("text_delta"):
                    _emit(self.run, "delta", text=text)
                    self.streamed = True
                if done and (u := su.get("usage")):
                    self.used = int(u.get("input_tokens") or 0) + int(u.get("cache_read_tokens") or 0)
            elif su.get("step_type") == "tool":
                name = str(su.get("tool_name") or "tool")
                params = (su.get("tool_info") or {}).get("parameters") or {}
                if name == "call_mcp_tool" and agent_bridge.SERVER in json.dumps(params):
                    return  # the app's own tool: its step is made where it runs
                path = str(params.get("Path") or params.get("path") or params.get("TargetFile") or "")
                try:
                    path = str(Path(path).relative_to(self.ctx.root)) if path and Path(path).is_absolute() else path
                except ValueError:
                    pass
                label = path or str(params.get("CommandLine") or params.get("command") or params.get("Url") or
                                    params.get("Query") or name)
                kind = "file" if "write" in name or "edit" in name or "replace" in name else \
                    "read" if "view" in name or "read" in name else \
                    TOOL_TITLES["run"] if "command" in name else "browser" if name.startswith("browser") else "mcp"
                self.step(f"agy{su.get('step_index')}", kind, label, "done" if done else "running", "",
                          {"tool": name})
                if done and kind == "file" and path and not Path(path).is_absolute() and \
                        path not in self.ctx.files_changed:
                    self.ctx.files_changed.append(path)
        elif e == "result":
            r = ev.get("result") or {}
            self.answer = str(r.get("response") or "")
            if not self.streamed and self.answer:
                _emit(self.run, "delta", text=self.answer)
            u = r.get("usage") or {}
            self.usage = {"input_tokens": int(u.get("input_tokens") or 0) + int(u.get("cache_read_tokens") or 0),
                          "cache_read_input_tokens": int(u.get("cache_read_tokens") or 0),
                          "output_tokens": int(u.get("output_tokens") or 0)}
            if str(r.get("status") or "SUCCESS") != "SUCCESS":
                self.error = self.answer or str(r.get("status"))
        elif e == "error" or "error" in ev:
            self.error = str(ev.get("message") or ev.get("error") or "error")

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
            # the event names one window; unifiedWindows (Claude Code 2.1, live 2026-12-14) carries both
            windows = [(kind, val, info.get("resetsAt"))] + [
                (k, w.get("utilization"), w.get("resetsAt"))
                for k, w in (info.get("unifiedWindows") or {}).items() if isinstance(w, dict)]
            for kind, val, reset in windows:
                if not isinstance(val, (int, float)):
                    continue
                pct = val * 100 if val <= 1 else val
                if "five" in kind or "5h" in kind or "session" in kind:
                    self.quota["quota_5h"] = pct
                    if isinstance(reset, (int, float)):
                        self.quota["reset_5h"] = reset
                elif ("seven" in kind or "week" in kind) and not ("opus" in kind or "sonnet" in kind):
                    self.quota["quota_week"] = pct  # the general weekly window, not a per-model one
                    if isinstance(reset, (int, float)):
                        self.quota["reset_week"] = reset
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
        if extra := _context(session, ctx.project, root, user_text, not resume):
            prompt = f"{extra}\n\n[The user's message]\n{user_text}"
        if not resume:
            if earlier := _earlier(session["id"], run.user_msg_id):
                prompt = f"[The conversation so far in this chat]\n{earlier}\n\n{prompt}"
            if agent == "codex":
                prompt = f"[{_system(lang, root, agent)}]\n\n{prompt}"
        effort = ((settings.get("model_profiles") or {}).get(model_id) or {}).get("effort") or ""
        argv = external_agents.main_argv(agent, model, effort, mode, str(root), bridge, resume,
                                         _system(lang, root, agent))
        # pictures the user attached (saved in the chat folder by the chat endpoint): Codex takes them with -i,
        # Claude Code and Antigravity open the copy with their own file tool
        pics = [str(root / f.strip()) for line in re.findall(r"\[Attached files, saved in the working folder: ([^\]]+)\]",
                                                            user_text)
                for f in line.split(",") if f.strip().lower().endswith((".png", ".jpg", ".jpeg", ".gif", ".webp"))]
        pics = [x for x in pics if Path(x).is_file()]
        if pics and agent == "codex":
            for x in pics:
                argv[-1:-1] = ["-i", x]  # before the final "-" (the prompt on stdin)
        elif pics:
            prompt += "\n\n[Attached pictures - look at them with your file reading tool: " + ", ".join(pics) + "]"
        if agent == "agy":  # the prompt goes as the argument of -p (stdin is not read in text mode)
            if not resume:
                prompt = f"[{_system(lang, root, agent)}]\n\n{prompt}"
            cap = external_agents.MAX_PROMPT  # a command line: keep the head (system) and the tail (the user's message)
            # right after -p: agy takes the next argument as the prompt
            argv.insert(argv.index("-p") + 1,
                        prompt if len(prompt) <= cap else prompt[:5000] + "\n[...]\n" + prompt[-(cap - 5100):])
        root.mkdir(parents=True, exist_ok=True)
        env = external_agents.child_env(agent)
        if agent == "agy":  # its MCP list is its own file: the app's server is registered once, the bridge via env
            await agent_bridge.agy_register(external_agents.find(agent))
            env.update(agent_bridge.agy_env(bridge))
        proc = await asyncio.create_subprocess_exec(
            *argv, stdin=asyncio.subprocess.PIPE, stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE,
            cwd=str(root), env=env, limit=2 ** 24,
            creationflags=0x08000000 if os.name == "nt" else 0)
        if agent != "agy":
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
                (turn.codex if agent == "codex" else turn.agy if agent == "agy" else turn.claude)(ev)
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
    elif agent == "agy" and status == "ok":
        meter = await external_agents.agy_quota()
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
        elif meter.get("quota_week") is not None:  # Antigravity reports only the weekly window
            line += " " + ui_text(lang, "ai_ext_main_quota_week", "Plan quota used: {week}% (week).",
                                  week=round(meter["quota_week"]))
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
                                  reset_5h=meter.get("reset_5h"), reset_week=meter.get("reset_week"),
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
