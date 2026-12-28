"""Claude Code (Anthropic): `claude -p --output-format stream-json`, resumed with `--resume <session>`.

Claude Code has no model cache file: its aliases (fable, opus, sonnet, haiku) and full names are offered. It reports
each run's own usage (not session totals) and its plan windows only inside a request (rate_limit_event). Its permission
questions come to the app (--permission-prompt-tool) and follow the chat's access mode.
"""
from __future__ import annotations

import asyncio
import glob
import json
import os
import re
import shutil
from collections import Counter
from pathlib import Path

from ..process_manager import kill_tree
from .base import NO_WINDOW, CliAgent, _brief, _remove

# Claude Code's own aliases for the latest model of each family, then full names it also takes.
CLAUDE_MODELS = [
    {"id": "fable", "name": "Fable (alias)"}, {"id": "opus", "name": "Opus (alias)"},
    {"id": "sonnet", "name": "Sonnet (alias)"}, {"id": "haiku", "name": "Haiku (alias)"},
    {"id": "claude-fable-5-2", "name": "Claude Fable 5.2"}, {"id": "claude-opus-5-5", "name": "Claude Opus 5.5"},
    {"id": "claude-sonnet-5-5", "name": "Claude Sonnet 5.5"}, {"id": "claude-haiku-5-5", "name": "Claude Haiku 5.5"},
]
CLAUDE_EFFORTS = ["low", "medium", "high", "xhigh", "max"]
# WebSearch / WebFetch (2026-12-17): a research part of a team had no web access ("I could not read their pages");
# they only read, so they are allowed up front (print mode refuses every ask)
WEB_TOOLS = "WebSearch,WebFetch"
READ_TOOLS = "Read,Grep,Glob," + WEB_TOOLS
WRITE_TOOLS = "Read,Grep,Glob,Edit,Write," + WEB_TOOLS


def _lines(text: str) -> int:
    return text.count("\n") + (1 if text and not text.endswith("\n") else 0)


def claude_default() -> str:
    try:
        return str(json.loads((Path.home() / ".claude" / "settings.json").read_text(encoding="utf-8")).get("model") or "")
    except (OSError, ValueError):
        return ""


_KNOWN: dict[tuple, list] = {}
# In the program file the names stand one after another without a gap ("claude-sonnet-5-6tier_8_40"): only a digit
# may not follow. A name may have no second number ("claude-opus-6").
_MODEL_ID = re.compile(rb"claude-([a-z]{3,12})-(\d{1,2})(?:-(\d{1,2}))?(?!\d)")
# A family is one the program can also ask a cloud for ("us.anthropic.claude-sonnet-5-6"); Mythos is not open to accounts
_CLOUD_FAMILY = re.compile(rb"anthropic\.claude-([a-z]{3,12})-\d")
_NOT_OFFERED = {"mythos", "instant"}


def known_models(path: str) -> list[dict]:
    """The models the installed Claude Code itself knows, read from its program file (cached per file and change
    time, ~0.3 s for 300 MB): a new model (Opus 5.6, 2026-12-22) shows up with the program's update, no app release.
    The newest version of each family (as the desktop picker shows them); older ones come from the fixed list."""
    try:
        key = (path, os.path.getmtime(path))
    except OSError:
        return []
    if key not in _KNOWN:
        seen: Counter = Counter()
        fams: set[str] = {"opus", "sonnet", "haiku", "fable"}
        try:
            with open(path, "rb") as fh:
                while chunk := fh.read(64 << 20):
                    seen.update((m[1].decode(), int(m[2]), int(m[3] or 0)) for m in _MODEL_ID.finditer(chunk))
                    fams.update(m[1].decode() for m in _CLOUD_FAMILY.finditer(chunk))
        except OSError:
            seen = Counter()
        # a two-digit number seen once may be the start of the next text
        found = {k for k, n in seen.items() if k[0] in fams - _NOT_OFFERED and (max(k[1:]) < 10 or n > 1)}
        top = max((major for _, major, _ in found), default=0)
        newest: dict[str, tuple] = {}
        for fam, a, b in found:
            if a >= top and (fam not in newest or (a, b) > newest[fam][1:]):
                newest[fam] = (fam, a, b)
        keep = sorted(newest.values(), key=lambda x: (-x[1], -x[2], x[0]))
        _KNOWN[key] = [{"id": f"claude-{fam}-{a}" + (f"-{b}" if b else ""),
                         "name": f"Claude {fam.capitalize()} {a}" + (f".{b}" if b else "")} for fam, a, b in keep]
    return _KNOWN[key]


def models_for(path: str) -> list[dict]:
    """The aliases, then what the program knows (newest first), then the fixed list for anything it did not name."""
    aliases = [m for m in CLAUDE_MODELS if "-" not in m["id"]]
    seen = {m["id"] for m in aliases}
    out = list(aliases)
    for m in known_models(path) + [m for m in CLAUDE_MODELS if "-" in m["id"]]:
        if m["id"] not in seen:
            seen.add(m["id"]); out.append(m)
    return out


def _ver_key(p: str) -> tuple:
    parts = [int(x) for x in re.findall(r"\d+", Path(p).parent.parent.name if "claude-code" in p else p)]
    return tuple(parts) + (os.path.getmtime(p),)



def _epoch(v):
    """An ISO time (/usage's resets_at) as epoch seconds, the form the other readings keep; a number stays."""
    if isinstance(v, (int, float)) or v is None:
        return v
    from datetime import datetime
    try:
        return datetime.fromisoformat(str(v).replace("Z", "+00:00")).timestamp()
    except ValueError:
        return None


def _who(status: dict, auth: str) -> dict:
    """The account of `claude auth status`; with the saved API key the plan of a sign-in is not the one that pays."""
    if auth == "api_key":
        return {"account": "API key", "tier": ""}
    return {"account": status.get("email") or status.get("orgName") or "", "tier": status.get("subscriptionType") or ""}


class Claude(CliAgent):
    def forget_session(self, sid: str) -> int:
        home = Path(os.environ.get("CLAUDE_CONFIG_DIR") or Path.home() / ".claude")
        return _remove([*(home / "projects").glob(f"*/{sid}.jsonl"), *(home / "projects").glob(f"*/{sid}"),
                        *(p for d in ("file-history", "session-env") if (p := home / d / sid).exists())])

    id, name, pid = "claude", "Claude Code", "claude-code"
    aliases = ("claude-code", "claude_code")
    named = r"claude[ -]?code|claude cli"
    efforts = CLAUDE_EFFORTS
    default_window = 1_000_000
    compacts_itself = True
    streams_tokens = True
    hears_steps = True
    # `claude -p /usage` is a local command (model "<synthetic>", 0 tokens, ~2.7 s, measured 2026-12-15 on 2.1.346)
    # whose result carries usage_report.rate_limits: the plan windows are read like Codex's, with no request
    quota_costs_request = False

    def candidates(self, home, local, roaming):
        cands = [str(home / ".local" / "bin" / "claude.exe"), str(home / ".local" / "bin" / "claude")]
        packaged = glob.glob(os.path.join(local, "Packages", "AnthropicPBC.Claude_*", "LocalCache", "Roaming",
                                          "Claude", "claude-code", "*", "*", "claude.exe"))
        packaged += glob.glob(os.path.join(roaming, "Claude", "claude-code", "*", "*", "claude.exe"))
        # Claude desktop (Store build, 2026-12): its own Claude Code, kept up to date by the desktop app, lives in
        # %LOCALAPPDATA%\Claude-Data\claude_<id>\claude-code\<version>\<hash>\claude.exe
        packaged += glob.glob(os.path.join(local, "Claude-Data", "claude_*", "claude-code", "*", "*", "claude.exe"))
        cands += sorted(packaged, key=_ver_key, reverse=True)
        # a .bat wrapper may point Claude Code somewhere else (a local model server): only the npm shim is taken
        found = shutil.which("claude") or ""
        return cands + [found if not found.lower().endswith(".bat") else ""]

    async def probe(self, path, row, run_short):
        from .. import external_agents as ext
        row["models"], row["default_model"], row["efforts"] = models_for(path), claude_default(), CLAUDE_EFFORTS
        row["auth"] = (ext._cfg().get("claude") or {}).get("auth") or "login"
        code, st = await run_short([path, "auth", "status"], agent="claude")
        try:
            a = json.loads(st[st.index("{"):])
            row["signed_in"] = bool(a.get("loggedIn"))
            row["login"] = a.get("authMethod") or ""
            if row["signed_in"]:
                row.update(_who(a, row["auth"]))
        except ValueError:
            row["signed_in"], row["login"] = None, st[-120:]

    def models_known_window(self, model_id):
        # measured from Claude Code's own modelUsage.contextWindow (2026-12-14): haiku / sonnet / opus resolve to the
        # 5.5 models with a 1M window; others (Fable) show the window only after a run here records it
        return 1_000_000 if re.fullmatch(r"(?:claude-)?(?:opus|sonnet|haiku)(?:-5-5)?", model_id) else None

    sub_shell = False  # WRITE_TOOLS has no Bash on purpose

    def no_shell(self, argv):
        return [*argv, "--disallowedTools", "Bash,PowerShell,Monitor"]

    def child_env(self, env, cfg):
        if cfg.get("auth") == "api_key":
            # Claude Code on the Anthropic API key saved in Settings > Providers (billed by the API), for a computer
            # where Claude Code is not signed in with a subscription. The key goes only into the child's environment.
            from ..config import get_secret
            if key := get_secret("anthropic_api_key"):
                env["ANTHROPIC_API_KEY"] = key

    def sub_argv(self, path, prompt, cwd, write, model, effort, out_file, structured=False, bridge=None):
        from .. import agent_bridge
        # structured: stream-json (2026-12-17) - one event per message, so a team card counts the member's tool calls
        # while it works (json printed only the result at the end: "0 steps" on a finished member)
        argv = [path, "-p", prompt, "--output-format", *(["stream-json", "--verbose", "--include-partial-messages"] if structured else ["text"]),
                "--no-session-persistence",
                *(["--settings", json.dumps({"showThinkingSummaries": True, **(agent_bridge.claude_hooks(bridge) if bridge else {})})] if structured else []),
                "--tools", WRITE_TOOLS if write else READ_TOOLS]
        argv += ["--allowedTools", WEB_TOOLS + (f",mcp__{agent_bridge.SERVER}" if bridge else "")]
        argv += ["--permission-mode", "acceptEdits"] if write else []
        if bridge:
            argv += ["--mcp-config", agent_bridge.claude_mcp_config(bridge), "--strict-mcp-config"]
        if model:
            argv += ["--model", model]
        if effort:
            argv += ["--effort", effort]
        return argv

    def sub_line(self, line, acc):
        # stream-json: assistant messages (tool_use blocks, usage) and one result object at the end (result, usage,
        # total_cost_usd, modelUsage, is_error) - the same object --output-format json printed alone
        ev = self._json(line)
        if ev is not None and ev.get("type") == "stream_event":  # its words on the card as it writes them, not message by message
            d = (ev.get("event") or {}).get("delta") or {}
            if piece := d.get("text") or d.get("thinking"):
                acc["told"] = True
                self.muse(acc, piece, "")
            return ""
        if ev is not None and ev.get("type") == "assistant":
            msg = ev.get("message") or {}
            if u := msg.get("usage"):
                acc["live_ctx"] = int(u.get("input_tokens") or 0) + int(u.get("cache_read_input_tokens") or 0) + \
                    int(u.get("cache_creation_input_tokens") or 0) + int(u.get("output_tokens") or 0)
            for b in msg.get("content") or []:
                if isinstance(b, dict) and b.get("type") in ("thinking", "text"):
                    self.muse(acc, "\n" if acc.get("told") else b.get(b["type"]), "" if acc.get("told") else "\n")
            tools = [b for b in msg.get("content") or [] if isinstance(b, dict) and b.get("type") == "tool_use"]
            return "\n".join("tool: " + _brief(b.get("name"), b.get("input")) for b in tools)
        if ev is None or ev.get("type") != "result":
            return line if ev is None else ""
        acc["usage"], acc["session"] = ev.get("usage") or {}, ev.get("session_id") or ""
        acc["cost"] = ev.get("total_cost_usd")
        acc["model"] = next(iter(ev.get("modelUsage") or {}), "")
        text = str(ev.get("result") or "")
        if ev.get("is_error"):
            acc["error"] = text or str(ev.get("subtype") or "error")
            return "[error] " + acc["error"]
        acc["text"] = text
        return text

    def main_argv(self, path, model, effort, mode, cwd, bridge, resume, system):
        from .. import agent_bridge
        perm = {"full": "bypassPermissions", "auto": "acceptEdits"}.get(mode, "default")
        argv = [path, "-p", "--output-format", "stream-json", "--verbose", "--include-partial-messages",
                "--settings", json.dumps({"showThinkingSummaries": True, **agent_bridge.claude_hooks(bridge)}),
                "--mcp-config", agent_bridge.claude_mcp_config(bridge), "--strict-mcp-config",
                "--permission-mode", perm,
                "--permission-prompt-tool", f"mcp__{agent_bridge.SERVER}__{agent_bridge.APPROVE}",
                "--allowedTools", f"mcp__{agent_bridge.SERVER}", "--append-system-prompt", system]
        if resume:
            argv += ["--resume", resume]
        if model:
            argv += ["--model", model]
        if effort and effort not in ("off", "on", "minimal"):
            argv += ["--effort", effort]
        return argv

    def parse(self, turn, ev):
        from .. import agent_bridge
        from ..agents.runstate import TOOL_TITLES, _emit, _step  # noqa: F401
        t = ev.get("type")
        if t == "system" and ev.get("subtype") == "init":
            turn.session_id = ev.get("session_id") or turn.session_id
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
                    turn.quota["quota_5h"] = pct
                    if isinstance(reset, (int, float)):
                        turn.quota["reset_5h"] = reset
                elif ("seven" in kind or "week" in kind) and not ("opus" in kind or "sonnet" in kind):
                    turn.quota["quota_week"] = pct  # the general weekly window, not a per-model one
                    if isinstance(reset, (int, float)):
                        turn.quota["reset_week"] = reset
        elif t == "stream_event":
            e = ev.get("event") or {}
            if e.get("type") == "message_start":
                turn.streamed = False
                # the first byte of an answer: the wait since the request went out was its prompt reading (only the
                # tokens not served from the cache are read)
                mu = (e.get("message") or {}).get("usage") or {}
                turn.req_in = (int(mu.get("input_tokens") or 0) + int(mu.get("cache_creation_input_tokens") or 0),
                               int(mu.get("cache_read_input_tokens") or 0))
                if hasattr(turn, "read"):
                    turn.read(turn.req_in[0])
            elif e.get("type") == "message_delta" and hasattr(turn, "answered"):
                # the request's end with its real output tokens (thinking and tool input included): reading and
                # writing time of this request, the live speed and Read / 1K
                if (out := int((e.get("usage") or {}).get("output_tokens") or 0)):
                    fresh, cached = getattr(turn, "req_in", (0, 0))
                    turn.answered(out, fresh, cached)
            elif e.get("type") == "message_stop" and hasattr(turn, "end_message"):
                turn.end_message()
            elif e.get("type") == "content_block_delta":
                d = e.get("delta") or {}
                if hasattr(turn, "wrote"):  # text, thinking and tool input are all written output
                    turn.wrote(len(d.get("text") or d.get("thinking") or d.get("partial_json") or ""))
                if d.get("type") == "text_delta" and d.get("text"):
                    if not turn.streamed and turn.run.text and not turn.run.text.endswith("\n"):
                        _emit(turn.run, "delta", text="\n\n")
                    turn.streamed = True
                    _emit(turn.run, "delta", text=d["text"])
                elif d.get("type") == "thinking_delta" and d.get("thinking"):
                    turn.thinking += d["thinking"]
                    turn.think_step = _step(turn.run, "thinking", "thinking", "running", turn.thinking, {},
                                            turn.think_step or None)
        elif t == "assistant":
            msg = ev.get("message") or {}
            if u := msg.get("usage"):
                # the size of this request = what the window holds now
                turn.size(int(u.get("input_tokens") or 0) + int(u.get("cache_read_input_tokens") or 0)
                          + int(u.get("cache_creation_input_tokens") or 0))
            for b in msg.get("content") or []:
                if b.get("type") == "text" and not turn.streamed:
                    turn.text(b.get("text") or "")
                elif b.get("type") == "thinking" and turn.think_step:
                    _step(turn.run, "thinking", "thinking", "done", turn.thinking, {}, turn.think_step)
                    turn.think_step, turn.thinking = "", ""
                elif b.get("type") == "tool_use":
                    name, inp = str(b.get("name") or ""), b.get("input") or {}
                    if name.startswith(f"mcp__{agent_bridge.SERVER}__") or name in ("ToolSearch",):
                        continue  # the app's own tool: its step is made where it runs (ToolSearch: the program's own)
                    path = str(inp.get("file_path") or inp.get("path") or inp.get("notebook_path") or "")
                    try:
                        path = str(Path(path).relative_to(turn.ctx.root)) if path and Path(path).is_absolute() else path
                    except ValueError:
                        pass
                    label = path or str(inp.get("command") or inp.get("pattern") or inp.get("url") or
                                        inp.get("query") or inp.get("description") or name)
                    kind = {"Bash": TOOL_TITLES["run"], "PowerShell": TOOL_TITLES["run"], "Read": "read",
                            "Write": "file", "Edit": "edit", "MultiEdit": "edit", "Grep": "grep", "Glob": "list",
                            "WebSearch": "search", "WebFetch": "fetch", "TodoWrite": "note"}.get(name, "mcp")
                    if name == "TodoWrite":
                        if not turn.run.factory:  # in a factory the eight stages stay the list
                            turn.run.todos = [{"content": str(x.get("content") or ""), "status": x.get("status") or
                                               "pending"} for x in inp.get("todos") or []]
                            _emit(turn.run, "todos", todos=turn.run.todos)
                        continue
                    canon = {"Bash": "run", "PowerShell": "run", "Read": "read_file", "Write": "write_file",
                             "Edit": "edit_file", "MultiEdit": "edit_file", "NotebookEdit": "edit_file",
                             "Grep": "grep", "Glob": "list_files", "WebSearch": "web_search",
                             "WebFetch": "fetch_url"}.get(name, name)
                    counts = {}  # live card: "A +N" / "M +a −r" while the task runs (it showed "M +0 −0", 2026-12-16)
                    if name == "Write" and isinstance(inp.get("content"), str):
                        try:
                            existed = (Path(path) if Path(path).is_absolute() else turn.ctx.root / path).exists()
                        except (OSError, ValueError):
                            existed = True
                        counts = {"added": _lines(inp["content"]), "removed": 0, "created": not existed}
                    elif name == "Edit" and isinstance(inp.get("new_string"), str):
                        counts = {"added": _lines(inp["new_string"]), "removed": _lines(inp.get("old_string") or "")}
                    turn.step(str(b.get("id")), kind, label, "running", "",
                              {"tool": canon, "native": name, **({"path": path} if path else {}), **counts,
                               "args": {k: v for k, v in inp.items() if isinstance(v, (str, int))
                                        and k not in ("content", "new_string", "old_string")},
                               **({"command": str(inp.get("command"))[:6000]} if inp.get("command") else {})})
                    if name in ("Write", "Edit", "MultiEdit", "NotebookEdit") and path:
                        turn.steps[f"file:{b.get('id')}"] = path
                    if name in ("Bash", "PowerShell") and inp.get("command"):
                        turn.ctx.commands.append(str(inp["command"])[:300])
        elif t == "user":
            if hasattr(turn, "sent"):  # tool results went back: the next request starts now
                turn.sent()
            for b in (ev.get("message") or {}).get("content") or []:
                if isinstance(b, dict) and b.get("type") == "tool_result" and (tid := str(b.get("tool_use_id"))) \
                        in turn.steps:
                    out = b.get("content")
                    out = "\n".join(x.get("text", "") for x in out if isinstance(x, dict)) if isinstance(out, list) \
                        else str(out or "")
                    sid = turn.steps[tid]
                    cur = next((s for s in turn.run.steps if s["id"] == sid), None)
                    if cur:
                        turn.step(tid, cur["kind"], cur["title"], "error" if b.get("is_error") else "done", out[:8000],
                                  {**cur.get("data", {}), "output": out[:4000]})
                    if not b.get("is_error") and (rel := turn.steps.get(f"file:{tid}")) \
                            and rel not in turn.ctx.files_changed:
                        turn.ctx.files_changed.append(rel)
        elif t == "result":
            turn.session_id = ev.get("session_id") or turn.session_id
            turn.answer = str(ev.get("result") or "")
            turn.usage = ev.get("usage") or {}
            turn.calls = int(ev.get("num_turns") or 0)
            turn.cost = ev.get("total_cost_usd")
            for m in (ev.get("modelUsage") or {}).values():
                turn.window = max(turn.window, int(m.get("contextWindow") or 0))
            if ev.get("is_error"):
                turn.error = turn.answer or str(ev.get("subtype") or "error")

    def turn_usage(self, raw, prev):
        if not raw:
            return {}, None
        fresh, cached = int(raw.get("input_tokens") or 0), int(raw.get("cache_read_input_tokens") or 0)
        cw = int(raw.get("cache_creation_input_tokens") or 0)
        return {"input": fresh + cached + cw, "fresh": fresh, "cached": cached, "cache_write": cw,
                "output": int(raw.get("output_tokens") or 0), "reasoning": None}, None

    def compress_argv(self, path, session_id, model, ask):
        # its own /compact (measured 2026-12-14: the next request 25.7K -> 12.3K tokens, same session, facts kept)
        return [path, "-p", "/compact", "--resume", session_id, "--output-format", "json"], b""

    def compress_event(self, ev, acc):
        if ev.get("type") == "result":
            acc["error"] = str(ev.get("result") or "error") if ev.get("is_error") else ""
            acc["text"] = "ok"

    def login_argv(self, path, remote):
        return [path, "auth", "login", "--claudeai"]

    def login_paste(self, remote):
        return True

    def logout_argv(self, path):
        return [path, "auth", "logout"]

    async def account(self, path, run_short):
        from .. import external_agents as ext
        _, st = await run_short([path, "auth", "status"], agent="claude")
        try:
            a = json.loads(st[st.index("{"):])
        except ValueError:
            return {}
        return _who(a, (ext._cfg().get("claude") or {}).get("auth") or "login") if a.get("loggedIn") else {}

    async def quota(self, run_short, find):
        """The plan windows from Claude Code's own /usage command (no model request): usage_report.rate_limits.limits,
        kind "session" = the 5-hour window, "weekly_all" = the week. {} on an older Claude Code without it."""
        from .. import external_agents as ext
        path = find("claude")
        if not path or (ext._cfg().get("claude") or {}).get("auth") == "api_key":
            return {}
        argv = [path, "-p", "/usage", "--output-format", "stream-json", "--verbose", "--no-session-persistence",
                "--strict-mcp-config", "--tools", ""]
        try:
            proc = await asyncio.create_subprocess_exec(*argv, stdin=asyncio.subprocess.DEVNULL,
                                                        stdout=asyncio.subprocess.PIPE,
                                                        stderr=asyncio.subprocess.DEVNULL, env=ext.child_env("claude"),
                                                        cwd=str(Path.home()), creationflags=NO_WINDOW)
        except OSError:
            return {}
        out: dict = {}
        try:
            async def read():
                async for raw in proc.stdout:
                    try:
                        ev = json.loads(raw)
                    except ValueError:
                        continue
                    if ev.get("type") == "assistant" and isinstance(ev.get("usage_report"), dict):
                        if (ev.get("message") or {}).get("model") not in (None, "<synthetic>"):
                            return  # a real model answered (an old version without the command): no reading
                        for lim in ((ev["usage_report"].get("rate_limits") or {}).get("limits") or []):
                            name = {"session": "5h", "weekly_all": "week"}.get(lim.get("kind"))
                            if name and isinstance(lim.get("percent"), (int, float)):
                                out[f"quota_{name}"] = float(lim["percent"])
                                out[f"reset_{name}"] = _epoch(lim.get("resets_at"))
                        return
                    if ev.get("type") == "result":
                        return
            await asyncio.wait_for(read(), 30)
        except (TimeoutError, OSError):
            pass
        finally:
            if proc.returncode is None:
                await asyncio.to_thread(kill_tree, proc.pid)
            try:
                await asyncio.wait_for(proc.wait(), 5)
            except (TimeoutError, OSError):
                pass
        return out

    async def quota_probe(self, run_short, find):
        """Fallback for a Claude Code without /usage in print mode: its plan windows come only inside a request
        (rate_limit_event), so a one-word request with its smallest model is started and stopped as soon as that event
        arrives - only on the user's Sync button."""
        from .. import external_agents as ext
        path = find("claude")
        if not path or (ext._cfg().get("claude") or {}).get("auth") == "api_key":
            return {}
        argv = [path, "-p", ".", "--output-format", "stream-json", "--verbose", "--model", "haiku",
                "--tools", "", "--no-session-persistence", "--strict-mcp-config"]
        try:
            proc = await asyncio.create_subprocess_exec(*argv, stdin=asyncio.subprocess.DEVNULL,
                                                        stdout=asyncio.subprocess.PIPE,
                                                        stderr=asyncio.subprocess.DEVNULL, env=ext.child_env("claude"),
                                                        cwd=str(Path.home()), creationflags=NO_WINDOW)
        except OSError:
            return {}
        out: dict = {}
        try:
            async def read():
                async for raw in proc.stdout:
                    try:
                        ev = json.loads(raw)
                    except ValueError:
                        continue
                    if ev.get("type") == "rate_limit_event":
                        info_ = ev.get("rate_limit_info") or {}
                        for k, w in (info_.get("unifiedWindows") or {}).items():
                            if not isinstance(w, dict) or not isinstance(w.get("utilization"), (int, float)):
                                continue
                            name = "5h" if "five" in k else "week" if "seven" in k and "opus" not in k \
                                and "sonnet" not in k else ""
                            if name:
                                u = w["utilization"]
                                out[f"quota_{name}"] = u * 100 if u <= 1 else u
                                out[f"reset_{name}"] = w.get("resetsAt")
                        return
                    if ev.get("type") == "result":
                        return
            await asyncio.wait_for(read(), 60)
        except (TimeoutError, OSError):
            pass
        finally:
            if proc.returncode is None:
                await asyncio.to_thread(kill_tree, proc.pid)
        return out
