"""B11 (2026-12-15): a subscription CLI on its own (native) against AI IQ 300 running the same CLI as its main model.

    agbpy.exe benchmark_runner.py --agents native,aiiq --sequential on --label b11-cli \
        --models codex-cli:gpt-6.3-astra,claude-code:claude-haiku-5-5,antigravity-cli:gemini-4-hydrogen-low

Same CLI program and version (the path AI IQ 300 itself resolves), same model id, the same effort on both sides
(--effort: the CLI's own flag here, the app's model profile there; none given: each CLI's default), the same full-access permission level AI IQ's "full" mode gives it (Codex danger-full-access +
approval never, Claude Code bypassPermissions, Antigravity --dangerously-skip-permissions), the same prompt and seed.
The native side runs with the CLI's own configuration as the user has it (its own MCP servers and skills): that is the
native default experience. Neither side goes through the measuring proxy (a subscription CLI talks to its own
service): tokens come from each CLI's own usage report - native from its JSON stream, AI IQ from the usage note the
app writes at the end of each CLI turn (plus its sub-agents).
"""
from __future__ import annotations

import json
import subprocess
import sys
import threading
import time
from pathlib import Path

br = None  # benchmark_runner, set by the factory (also when it runs as __main__)

CLI_PIDS = {"codex-cli": "codex", "claude-code": "claude", "antigravity-cli": "agy"}
BACKEND = Path(__file__).resolve().parents[2] / "backend"


def _ext():
    if str(BACKEND) not in sys.path:
        sys.path.insert(0, str(BACKEND))
    from app import external_agents
    from app.cli_agents import REGISTRY
    return external_agents, REGISTRY


def norm_usage(agent: str, raw: dict | None) -> dict:
    """input (fresh + cached + cache writes), cached, output, reasoning - the app's own normalisation."""
    if not raw:
        return {}
    _, reg = _ext()
    try:
        return dict(reg[agent].turn_usage(raw, None)[0] or {})
    except Exception:  # noqa: BLE001
        return {}


def add_usage(a: dict, b: dict) -> dict:
    out = dict(a)
    for k, v in (b or {}).items():
        if isinstance(v, (int, float)):
            out[k] = (out.get(k) or 0) + v
    return out


class NativeCLI:
    name = "native-cli"

    def __init__(self, proxy, providers, ctx):
        ext, _ = _ext()
        self.proxy = proxy
        self.paths, vers = {}, []
        for pid in sorted(providers):
            agent = CLI_PIDS.get(pid)
            if not agent:
                raise SystemExit(f"native-cli runs subscription CLIs only ({', '.join(CLI_PIDS)}), not {pid}")
            path = ext._find(agent)
            if not path:
                raise SystemExit(f"{agent} not found")
            self.paths[agent] = path
            out = subprocess.run([path, "--version"], capture_output=True, text=True, timeout=30,
                                 encoding="utf-8", errors="replace")
            vers.append(f"{agent} {(out.stdout or out.stderr).strip().splitlines()[0][:40]}")
        self.version = " / ".join(vers)

    def proxy_id(self, model: str) -> str:
        return f"native-{model.partition(':')[0]}"

    # one CLI process = one turn ------------------------------------------------------------------------------
    def _argv(self, agent: str, model: str, prompt: str, ws: Path, resume: str) -> tuple[list[str], str | None]:
        exe = self.paths[agent]
        eff = getattr(br, "EFFORT", "") or ""  # the same flags the app's adapters give (cli_agents/*.main_argv)
        if agent == "codex":
            argv = [exe, "exec"] + (["resume", resume] if resume else []) + [
                "--json", "--skip-git-repo-check", "-c", 'sandbox_mode="danger-full-access"',
                "-c", 'approval_policy="never"'] + (["-c", f'model_reasoning_effort="{eff}"'] if eff else []) \
                + ([] if resume else ["-C", str(ws)]) + ["-m", model, "-"]
            return argv, prompt
        if agent == "claude":
            argv = [exe, "-p", "--output-format", "stream-json", "--verbose", "--permission-mode", "bypassPermissions",
                    "--model", model] + (["--effort", eff] if eff else []) + (["--resume", resume] if resume else [])
            return argv, prompt
        argv = [exe, "-p", prompt, "--output-format", "stream-json", "--dangerously-skip-permissions",
                "--model", model] + (["--effort", eff] if eff else []) + (["--conversation", resume] if resume else [])
        return argv, None

    def _turn(self, agent, model, prompt, ws, resume, deadline) -> tuple[list[dict], bool, int | None]:
        ext, _ = _ext()
        argv, stdin = self._argv(agent, model, prompt, ws, resume)
        env = {**ext.child_env(agent), "PYTHONIOENCODING": "utf-8"}  # the app's Python first, as for AI IQ 300
        p = subprocess.Popen(argv, cwd=str(ws), env=env, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                             stderr=subprocess.STDOUT, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        if stdin is not None:
            p.stdin.write(stdin.encode("utf-8"))
        p.stdin.close()
        events: list[dict] = []

        def read():
            for raw in p.stdout:
                line = raw.decode("utf-8", "replace").strip()
                if not line:
                    continue
                try:
                    ev = json.loads(line)
                    events.append(ev if isinstance(ev, dict) else {"_text": line})
                except ValueError:
                    events.append({"_text": line[:2000]})
        th = threading.Thread(target=read, daemon=True)
        th.start()
        timed_out = False
        while p.poll() is None:
            if time.time() > deadline:
                timed_out = True
                br.kill_tree(p.pid)
                break
            time.sleep(0.5)
        th.join(10)
        return events, timed_out, p.returncode

    # parsing ------------------------------------------------------------------------------------------------
    @staticmethod
    def parse(agent: str, events: list[dict]) -> dict:
        """session id, steps (tool, args, ok, web), answer, error, usage of this turn (raw), model calls."""
        out = {"session": "", "steps": [], "answer": "", "error": "", "raw": None, "calls": 0, "cost": 0.0}
        tool_ids: dict[str, dict] = {}
        for ev in events:
            t = ev.get("type")
            if agent == "codex":
                if t == "thread.started":
                    out["session"] = ev.get("thread_id") or out["session"]
                elif t == "item.completed":
                    it = ev.get("item") or {}
                    k = it.get("type")
                    if k == "agent_message":
                        out["answer"] = it.get("text") or out["answer"]
                    elif k == "command_execution":
                        out["steps"].append({"tool": "run", "args": {"command": it.get("command")},
                                             "ok": it.get("exit_code") in (0, None), "web": False,
                                             "out_tail": str(it.get("aggregated_output") or "")[-300:]})
                    elif k == "file_change":
                        out["steps"].append({"tool": "edit_file", "args": {"changes": it.get("changes")},
                                             "ok": it.get("status") != "failed", "web": False})
                    elif k == "mcp_tool_call":
                        out["steps"].append({"tool": f"{it.get('server')}/{it.get('tool')}", "args": {},
                                             "ok": not it.get("error"), "web": False})
                    elif k == "web_search":
                        out["steps"].append({"tool": "web_search", "args": {"query": it.get("query")}, "ok": True,
                                             "web": True})
                elif t == "turn.completed":
                    out["raw"] = ev.get("usage") or out["raw"]  # the session's running total
                    out["calls"] += 1  # replaced by the session log's count in run() (one per model response)
                elif t in ("turn.failed", "error"):
                    out["error"] = str((ev.get("error") or {}).get("message") if isinstance(ev.get("error"), dict)
                                       else ev.get("message") or ev.get("error") or t)[:400]
            elif agent == "claude":
                if t == "system" and ev.get("subtype") == "init":
                    out["session"] = ev.get("session_id") or out["session"]
                elif t == "assistant":
                    for b in (ev.get("message") or {}).get("content") or []:
                        if b.get("type") == "tool_use":
                            st = {"tool": b.get("name"), "args": b.get("input") or {}, "ok": True,
                                  "web": b.get("name") in ("WebSearch", "WebFetch")}
                            tool_ids[b.get("id")] = st
                            out["steps"].append(st)
                elif t == "user":
                    for b in (ev.get("message") or {}).get("content") or []:
                        if isinstance(b, dict) and b.get("type") == "tool_result" and b.get("is_error"):
                            if st := tool_ids.get(b.get("tool_use_id")):
                                st["ok"] = False
                elif t == "result":
                    out["raw"] = ev.get("usage") or {}
                    out["answer"] = ev.get("result") or out["answer"]
                    out["cost"] = float(ev.get("total_cost_usd") or 0)
                    out["calls"] = int(ev.get("num_turns") or 0)
                    if ev.get("is_error"):
                        out["error"] = str(ev.get("result") or ev.get("subtype"))[:400]
            else:
                e = ev.get("event")
                if e == "init":
                    out["session"] = ev.get("conversation_id") or out["session"]
                elif e == "step_update":
                    su = ev.get("step_update") or {}
                    if su.get("state") != "DONE":
                        continue
                    if su.get("step_type") == "tool":
                        name = str(su.get("tool_name") or "tool")
                        out["steps"].append({"tool": name, "args": (su.get("tool_info") or {}).get("parameters") or {},
                                             "ok": not su.get("error"), "web": "search" in name or "url" in name})
                    elif su.get("step_type") == "agent_response":
                        out["calls"] += 1
                elif e == "result":
                    r = ev.get("result") or {}
                    out["raw"] = r.get("usage") or out["raw"]  # the conversation's running total
                    out["answer"] = r.get("response") or out["answer"]
                    if str(r.get("status") or "SUCCESS").upper() != "SUCCESS":
                        out["error"] = str(r.get("response") or r.get("status"))[:400]
        return out

    def run(self, task, model: str, lang: str):
        pid, _, mid = model.partition(":")
        agent = CLI_PIDS[pid]
        ws = br.make_ws(task)
        t0 = time.time()
        deadline = t0 + task.timeout * br.TIMEOUT_SCALE
        steps, answer, errors, usage, calls, cost, raw_events = [], "", [], {}, 0, 0.0, []
        with br.Watcher(ws, task.net_drop) as w:
            prompts = [task.prompt[lang]] + ([task.followup[lang]] if task.followup else [])
            session, timed_out, turns, code = "", False, 0, None
            for text in prompts:
                if timed_out:
                    break
                events, timed_out, code = self._turn(agent, mid, text, ws, session, deadline)
                turns += 1
                raw_events += events[-400:]
                got = self.parse(agent, events)
                session = got["session"] or session
                steps += got["steps"]
                answer = got["answer"] or answer
                calls += got["calls"]
                cost += got["cost"]
                if got["error"]:
                    errors.append(got["error"])
                u = norm_usage(agent, got["raw"])
                # Claude Code reports each process on its own; Codex and Antigravity the session's running total
                usage = add_usage(usage, u) if agent == "claude" else (u or usage)
                if not session and turns == 1 and task.followup:
                    errors.append("no session id: the follow-up could not resume")
                    break
            wall = time.time() - t0
        if agent == "codex" and session:  # exec --json says one turn.completed per turn: its log has every response
            try:
                from app.cli_agents import REGISTRY
                calls = int(REGISTRY["codex"].request_meter(session).get("calls") or calls)
            except Exception:  # noqa: BLE001 - the turn count stays
                pass
        status = "timeout" if timed_out else ("error" if errors and not answer else "ok" if code == 0 else
                                              f"exit {code}")
        return ws, {"status": status, "wall_s": round(wall, 1), "turns_sent": turns, "steps": steps,
                    "answer": (answer or "")[-1500:], "error": "; ".join(errors)[:500],
                    "questions": int(br.ends_with_question(answer or "")), "file_versions": w.versions,
                    "net_cut": None, "agent_notes": [], "proxy_id": None, "t0": t0,
                    "usage": {**usage, "cost": round(cost, 4), "model_calls": calls},
                    "_trace": {"events": raw_events[-1500:]}}

    def stop(self):
        pass


def aiiq_usage(messages: list[dict]) -> dict:
    """AI IQ 300's own record of its CLI turns (the assistant messages' steps): the 'context' note of each turn holds
    that turn's usage; sub-agent runs (timing.agents) are added on top, as the app's quota counter adds them."""
    total: dict = {}
    calls = 0
    for m in messages:
        meta = m.get("meta") or {}
        if m.get("role") != "assistant":
            continue
        for s in meta.get("steps") or []:
            d = s.get("data") or {}
            if s.get("kind") == "note" and s.get("title") == "context" and isinstance(d.get("usage"), dict):
                total = add_usage(total, {k: v for k, v in d["usage"].items()
                                          if isinstance(v, (int, float)) and k != "model_calls"})
                calls += int(d["usage"].get("model_calls") or 1)  # the program's own count; older notes: 1 a turn
        ag = (meta.get("timing") or {}).get("agents") or {}
        if ag.get("n"):
            total = add_usage(total, {"input": ag.get("input") or 0, "cached": ag.get("cached") or 0,
                                      "output": ag.get("output") or 0})
            total["sub_agents"] = (total.get("sub_agents") or 0) + int(ag["n"])
    return {**total, "model_calls": calls}
