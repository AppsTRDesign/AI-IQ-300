"""Antigravity CLI (Google): `agy -p PROMPT --output-format stream-json`, resumed with `--conversation <id>`.

The prompt is the argument right after -p (stdin is not read in text mode). Its MCP servers come only from its own
list (~/.gemini/config/mcp_config.json): the app's bridge is registered there once, the port and token reach it through
the environment of each turn. Print mode cannot ask for a permission: outside Full access the app's MCP tools are
allowed by a settings rule and its own commands go through the app's run tool. Its result usage is the session's
running total (measured 2026-12-15); `agy usage` reports only the weekly window.
"""
from __future__ import annotations

import asyncio
import glob
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

from .base import NO_WINDOW, CliAgent, _brief, _remove

_OWN_MCP = re.compile(r"/\.gemini/antigravity-cli/mcp/", re.I)

AGY_EFFORTS = ["low", "medium", "high", "xhigh", "max"]
_LEVELED = re.compile(rf"(.+)-({'|'.join(AGY_EFFORTS)})")


def with_level(model: str, effort: str) -> tuple[str, str]:
    """The model and the effort of one run. Most ids carry their level ("gemini-4-hydrogen-medium"), and agy refuses to start when
    --effort says another one: two of six members fell at 0 steps in a real team run (2026-12-26). The same model of the wanted
    level is taken when the account has it; else the chosen model stays as it is."""
    if not (m := _LEVELED.fullmatch(model or "")) or not effort:
        return model, effort
    from .. import external_agents
    have = {x.get("id") for x in (external_agents.cached().get("agy") or {}).get("models") or []}
    other = f"{m[1]}-{effort}"
    return (other if other in have else model), ""


def agy_models(text: str) -> list[dict]:
    """Model ids from `agy models` (one per line; headers and blank lines skipped)."""
    out = []
    for ln in text.splitlines():
        ln = ln.strip().lstrip("-*• ").strip()
        if not ln or ln.endswith(":") or ln.lower().startswith(("fetching", "available", "error", "usage")):
            continue
        mid, _, label = ln.partition("\t") if "\t" in ln else (ln.split()[0], "", "")
        mid, label = mid.strip().strip("`"), label.strip()
        if re.fullmatch(r"[\w.:/-]{3,80}", mid):  # "gemini-4-hydrogen-high<TAB>Gemini 4 Hydrogen (High)"
            out.append({"id": mid, "name": (label or mid)[:80], "efforts": AGY_EFFORTS})
    ids = {m["id"] for m in out}
    for m in out:  # a leveled id takes the levels its model has in the list
        if hit := _LEVELED.fullmatch(m["id"]):
            m["efforts"] = [e for e in AGY_EFFORTS if f"{hit[1]}-{e}" in ids]
    return out


# Read mode (print mode cannot ask, so every ask is refused). Measured 2026-12-15 on agy 1.5.31: `read_file(<folder>)`
# lets its own file tools read, but `command(Get-ChildItem)` matched only the bare word - "Get-ChildItem -Force" was
# refused under `command(Get-ChildItem)`, `command(Get-ChildItem *)`, `command(Get-ChildItem:*)` and
# `command(Get-ChildItem*)`, and after one refused command agy ended the turn with an EMPTY answer. `--sandbox` let a
# command write into the folder. A rule naming the WHOLE command does match: `command(Get-ChildItem -Recurse -File
# -Name)` ran it without asking. Its own tools have read_file but no directory listing, so read mode grants a few
# exact read-only commands (listing, git state) and tells the model exactly which (READ_NOTE); anything else is
# refused as before. Writes stay refused (`write_file` deny, no skip-permissions).
READ_COMMANDS = ("Get-ChildItem -Recurse -File -Name", "Get-ChildItem -Recurse -Name", "Get-ChildItem -Name",
                 "git status", "git status --short", "git log --oneline -20", "git diff", "git diff --stat",
                 "git ls-files")


READ_NOTE = ("[Read-only run] Only these exact shell commands run here, character for character: "
             + "; ".join(f"`{c}`" for c in READ_COMMANDS)
             + ". Any other command is refused and ends the run without an answer. List files with one of them, read "
             "files with your read_file tool, and do not change anything.\n\n")


def read_rules(cwd: str) -> dict:
    folder = str(Path(cwd).resolve()).replace("\\", "/")
    return {"allow": [f"read_file({folder})", *(f"command({c})" for c in READ_COMMANDS)],
            "deny": [f"write_file({folder})"]}


def _win_build() -> int:
    try:
        return sys.getwindowsversion().build  # type: ignore[attr-defined]
    except AttributeError:
        return 0


class Agy(CliAgent):
    def forget_session(self, sid: str) -> int:
        home = Path.home() / ".gemini" / "antigravity-cli"
        return _remove([*(home / "conversations").glob(f"{sid}.*"), *(home / "implicit").glob(f"{sid}.*"),
                        *(p for p in [home / "brain" / sid] if p.exists())])

    id, name, pid = "agy", "Antigravity CLI", "antigravity-cli"
    aliases = ("antigravity", "antigravity-cli")
    named = r"antigravity|agy"
    efforts = AGY_EFFORTS
    prompt_via = "arg"
    system_in_prompt = True
    needs_run_tool = True

    def candidates(self, home, local, roaming):
        # Google's own installer puts it in ~/.local/bin; winget keeps it in its package folder
        return [str(home / ".local" / "bin" / "agy.exe"), str(home / ".local" / "bin" / "agy"),
                *glob.glob(os.path.join(local, "Microsoft", "WinGet", "Packages", "Google.AntigravityCLI*", "agy.exe")),
                *glob.glob(os.path.join(local, "Microsoft", "WinGet", "Links", "agy.exe")), shutil.which("agy") or ""]

    async def probe(self, path, row, run_short):
        row["efforts"], row["default_model"] = AGY_EFFORTS, ""
        (code, st), (ucode, us) = await asyncio.gather(run_short([path, "models"], 40), run_short([path, "usage"], 40))
        row["signed_in"] = code == 0 and "sign in" not in st.lower()
        row["login"] = "" if row["signed_in"] else st.splitlines()[-1][:160] if st else ""
        row["models"] = agy_models(st) if row["signed_in"] else []
        if row["signed_in"]:
            row.update(await self.account(path, run_short))
            row["usage"] = us[-1500:] if ucode == 0 else ""

    def sub_argv(self, path, prompt, cwd, write, model, effort, out_file, structured=False, bridge=None):
        from .. import agent_bridge
        # structured: stream-json (2026-12-17), so a team card counts its tool steps live (json: only the end)
        model, effort = with_level(model, effort)
        argv = [path, "-p", prompt if write else READ_NOTE + prompt, "--output-format", "stream-json" if structured else "text"]
        if write:
            argv += ["--dangerously-skip-permissions"]
        else:  # read: the default mode, where print mode refuses every ask - so read-only commands are granted up front
            rules = read_rules(cwd)
            if bridge:
                rules = {**rules, "allow": [*(rules.get("allow") or []), f"mcp({agent_bridge.SERVER}/*)"]}
            argv += ["--settings", json.dumps({"permissions": rules})]
        if model:
            argv += ["--model", model]
        if effort:
            argv += ["--effort", effort]
        return argv

    def sub_line(self, line, acc):
        # stream-json: init, step_update (tool steps, agent_response with usage), result {status, response, usage};
        # --output-format json printed {"conversation_id", "status", "response", "usage"} alone (both are read)
        ev = self._json(line)
        if ev is not None and ev.get("event") in ("init", "step_update", "result"):
            if ev["event"] == "init":
                acc["session"] = ev.get("conversation_id") or ""
                return ""
            if ev["event"] == "step_update":
                su = ev.get("step_update") or {}
                if su.get("step_type") == "agent_response":
                    self.muse(acc, su.get("text_delta"), "")
                if su.get("state") != "DONE":
                    return ""
                if su.get("step_type") == "agent_response" and (u := su.get("usage")):
                    acc["live_ctx"] = int(u.get("input_tokens") or 0) + int(u.get("cache_read_tokens") or 0) + \
                        int(u.get("output_tokens") or 0)
                if su.get("step_type") == "tool":
                    if _OWN_MCP.search(json.dumps((su.get("tool_info") or {}).get("parameters") or {}).replace("\\\\", "/")):
                        return ""
                    if su.get("tool_name") == "call_mcp_tool" and not (su.get("tool_info") or {}).get("parameters"):
                        return ""  # it says no more than that: the app's bridge shows the call with its name (agent_tools)
                    return "tool: " + _brief(su.get("tool_name"), (su.get("tool_info") or {}).get("parameters"))
                return ""
            ev = {**(ev.get("result") or {}), "conversation_id": acc.get("session") or ""}
        if ev is None or "response" not in ev and "status" not in ev:
            return line if ev is None else ""
        acc["usage"], acc["session"] = ev.get("usage") or {}, ev.get("conversation_id") or ""
        text = str(ev.get("response") or "")
        if str(ev.get("status") or "SUCCESS").upper() != "SUCCESS":
            acc["error"] = text or str(ev.get("error") or ev.get("status"))  # its reason stands in "error": the team only heard "ERROR"
            return "[error] " + acc["error"]
        acc["text"] = text
        return text

    def main_argv(self, path, model, effort, mode, cwd, bridge, resume, system):
        from .. import agent_bridge
        model, effort = with_level(model, effort)
        argv = [path, "-p", "--output-format", "stream-json"]  # the prompt is inserted right after -p
        if mode == "full":
            argv += ["--dangerously-skip-permissions"]
        else:
            # Print mode cannot ask: a tool needing a permission is refused ("auto-denied", empty answer). The app's
            # MCP tools are allowed - each one passes this app's own approvals in the bridge (measured 2026-12-15:
            # only the rule "mcp(aiiq/*)" works, not "mcp(aiiq)" or "mcp"). Its own commands go through aiiq run.
            # --mode auto needs Windows 11 24H2 sandboxing; elsewhere on Windows it fell back to the default mode,
            # where even file edits were refused.
            auto_ok = mode == "auto" and not (os.name == "nt" and _win_build() < 26100)
            argv += ["--mode", "auto" if auto_ok else "accept-edits",
                     "--settings", json.dumps({"permissions": {"allow": [f"mcp({agent_bridge.SERVER}/*)"]}})]
        if resume:
            argv += ["--conversation", resume]
        if model:
            argv += ["--model", model]
        if effort and effort not in ("off", "on", "minimal"):
            argv += ["--effort", effort]
        return argv

    async def prepare(self, path, bridge, env):
        from .. import agent_bridge
        await agent_bridge.agy_register(path)
        env.update(agent_bridge.agy_env(bridge))

    # {"event": "init", "conversation_id"}, {"event": "step_update", "step_update": {step_index, state ACTIVE|DONE,
    # step_type agent_response|tool|user_input, text_delta, tool_name, tool_info.parameters, usage}},
    # {"event": "result", "result": {status, response, usage}} (read live 2026-12-14)
    def parse(self, turn, ev):
        from .. import agent_bridge
        from ..agents.runstate import TOOL_TITLES, _emit, _step  # noqa: F401
        e = ev.get("event")
        if e == "init":
            turn.session_id = ev.get("conversation_id") or turn.session_id
        elif e == "step_update":
            su = ev.get("step_update") or {}
            done = su.get("state") == "DONE"
            if su.get("step_type") == "agent_response":
                if hasattr(turn, "began"):
                    turn.began()
                if text := su.get("text_delta"):
                    if hasattr(turn, "wrote"):
                        turn.wrote(len(text))
                    _emit(turn.run, "delta", text=text)
                    turn.streamed = True
                if done:
                    turn.calls += 1
                    if hasattr(turn, "end_message"):
                        turn.end_message()
                if done and (u := su.get("usage")):
                    turn.size(int(u.get("input_tokens") or 0) + int(u.get("cache_read_tokens") or 0))
                    if hasattr(turn, "answered"):  # its text comes in bursts: the whole request is model time
                        turn.answered(int(u.get("output_tokens") or 0) + int(u.get("thinking_tokens") or 0),
                                      int(u.get("input_tokens") or 0), int(u.get("cache_read_tokens") or 0), split=False)
            elif su.get("step_type") == "tool":
                if done and hasattr(turn, "sent"):
                    turn.sent()  # its result goes back to the model: the next request starts now
                name = str(su.get("tool_name") or "tool")
                params = (su.get("tool_info") or {}).get("parameters") or {}
                if name == "call_mcp_tool" and agent_bridge.SERVER in json.dumps(params):
                    return  # the app's own tool: its step is made where it runs
                path = str(params.get("Path") or params.get("path") or params.get("AbsolutePath") or params.get("TargetFile") or "")
                if _OWN_MCP.search(path.replace("\\", "/")):
                    # Antigravity reading its own copy of an MCP server's tool schemas (~/.gemini/antigravity-cli/mcp/
                    # aiiq/team.json): its housekeeping, not a step of the task - these got no DONE event and kept
                    # spinning after the task (2026-12-17)
                    return
                try:
                    path = str(Path(path).relative_to(turn.ctx.root)) if path and Path(path).is_absolute() else path
                except ValueError:
                    pass
                label = path or str(params.get("CommandLine") or params.get("command") or params.get("Url") or
                                    params.get("Query") or " · ".join(str(params[k]) for k in ("ServerName", "ToolName") if params.get(k)) or name)
                kind = "file" if "write" in name or "edit" in name or "replace" in name else \
                    "read" if "view" in name or "read" in name else \
                    TOOL_TITLES["run"] if "command" in name else "browser" if name.startswith("browser") else "mcp"
                canon = ("write_file" if "write" in name else "edit_file") if kind == "file" else \
                    "run" if kind == TOOL_TITLES["run"] else "read_file" if kind == "read" else name
                turn.step(f"agy{su.get('step_index')}", kind, label, "done" if done else "running", "",
                          {"tool": canon, "native": name, **({"path": path} if path and kind in ("file", "read") else {}),
                           "args": {k: v for k, v in params.items() if isinstance(v, (str, int)) and
                                    k not in ("CodeContent", "ReplacementContent", "Content", "content")}})
                if done and kind == "file" and path and not Path(path).is_absolute() and \
                        path not in turn.ctx.files_changed:
                    turn.ctx.files_changed.append(path)
        elif e == "result":
            r = ev.get("result") or {}
            turn.answer = str(r.get("response") or "")
            if not turn.streamed and turn.answer:
                _emit(turn.run, "delta", text=turn.answer)
            turn.usage = dict(r.get("usage") or {})  # the session's running totals (see _turn_usage)
            ok = str(r.get("status") or "SUCCESS") == "SUCCESS"
            turn.error = "" if ok else turn.answer or str(r.get("status"))
        elif e == "error" or "error" in ev:
            turn.error = str(ev.get("message") or ev.get("error") or "error")

    def turn_usage(self, raw, prev):
        # result: the session's running totals; input_tokens is the fresh part only, thinking_tokens is reported
        # beside output_tokens (added to the output once)
        if not raw:
            return {}, None
        keys = {"in": "input_tokens", "cached": "cache_read_tokens", "out": "output_tokens", "rs": "thinking_tokens"}
        cum = {k: int(raw.get(v) or 0) for k, v in keys.items()}
        prev = prev if prev and all(cum[k] >= int(prev.get(k) or 0) for k in cum) else {}
        d = {k: cum[k] - int(prev.get(k) or 0) for k in cum}
        return {"input": d["in"] + d["cached"], "fresh": d["in"], "cached": d["cached"], "cache_write": None,
                "output": d["out"] + d["rs"], "reasoning": d["rs"] or None}, cum

    def compress_argv(self, path, session_id, model, ask):
        return [path, "-p", ask, "--output-format", "stream-json", "--conversation", session_id] + \
            (["--model", model] if model else []), b""

    def compress_event(self, ev, acc):
        if ev.get("event") == "result":
            acc["text"] = str((ev.get("result") or {}).get("response") or "")

    def login_argv(self, path, remote):
        # agy's own `login`: on this computer it opens the browser and finishes by itself (no code to copy); from a
        # phone / another computer `--no-browser` prints the link and waits for the code
        return [path, "login"] + (["--no-browser"] if remote else [])

    def login_paste(self, remote):
        return remote

    def login_fallback(self, path, env):
        # an older agy without `login` (or one that wants a terminal): its own screen, as before
        subprocess.Popen(["cmd", "/c", "start", "Antigravity CLI", path], env=env, creationflags=NO_WINDOW)
        return True

    def logout_argv(self, path):
        return [path, "logout"]

    async def account(self, path, run_short):
        """agy has no command that names the account; each start writes it into its log ("applyAuthResult: email=...")."""
        home = Path.home() / ".gemini" / "antigravity-cli"

        def read() -> str:
            logs = sorted((home / "log").glob("cli-*.log"), key=lambda f: f.stat().st_mtime, reverse=True)[:6]
            for f in [home / "cli.log", *logs]:
                try:
                    if hits := re.findall(r"applyAuthResult: email=([^,\s]+@[^,\s]+)", f.read_text(encoding="utf-8", errors="replace")[-400_000:]):
                        return hits[-1]
                except OSError:
                    continue
            return ""
        try:
            who = await asyncio.to_thread(read)
        except OSError:
            who = ""
        return {"account": who, "tier": ""} if who else {}

    async def quota(self, run_short, find):
        """The Google plan's weekly use from `agy usage` ("Gemini Models<TAB>Weekly Limit Remaining<TAB>97%<TAB>...")."""
        path = find("agy")
        if not path:
            return {}
        code, out = await run_short([path, "usage"], 40)
        m = re.search(r"Weekly[^\n]*?(\d+(?:\.\d+)?)%\s*(\S+)?", out or "") if code == 0 else None
        if not m:
            return {}
        res = {"quota_week": 100 - float(m.group(1))}
        try:  # the reset time follows the percentage ("2026-12-21T10:17:58Z")
            from datetime import datetime
            res["reset_week"] = datetime.fromisoformat((m.group(2) or "").replace("Z", "+00:00")).timestamp()
        except ValueError:
            pass
        return res


_ = Path
