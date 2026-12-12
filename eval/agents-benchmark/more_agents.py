r"""More agents for the benchmark: OpenCode, Roo Code and Continue, each through its own command-line program.

Every agent here follows the runner's interface (name, version, proxy_id, run, cleanup, stop) and the same rules as
Cline (METHODOLOGY.md): its own defaults, all actions approved (each program's own "auto" switch), the model under
test reached through the measuring proxy as an OpenAI-compatible server, a placeholder key, its own temporary home
folder (nothing read from or written to the user's own settings), the repo's .venv first on PATH.

Where each program comes from (setup_agents.py installs the ones that are missing):
- OpenCode: the CLI shipped with the OpenCode desktop app (resources/opencode-cli.exe), or `opencode` on PATH.
- Roo Code: the official Roo Code CLI (GitHub RooCodeInc/Roo-Code, cli-v*). It ships for macOS / Linux only; the CLI
  is JavaScript and runs on Windows' Node with a Windows ripgrep and a launcher (bin/roo-win.mjs). It has no flag for
  an OpenAI-compatible server's address, so setup_agents.py adds one line that reads the provider settings from
  ROO_PROVIDER_SETTINGS; nothing else in the program is changed.
- Continue: the Continue CLI `cn` (npm @continuedev/cli).
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import threading
import time
from pathlib import Path

import benchmark_runner as br

LOCAL = Path(os.environ.get("LOCALAPPDATA", ""))
OPENCODE_EXE = next((str(p) for p in (LOCAL / "Programs" / "ai.opencode.desktop" / "resources" / "opencode-cli.exe",)
                     if p.is_file()), shutil.which("opencode") or "")
ROO_DIR = Path(os.environ.get("AGB_ROO_DIR") or LOCAL / "Programs" / "roo-cli")
ROO_JS = ROO_DIR / "bin" / "roo-win.mjs"
NODE = shutil.which("node") or "node"
# Continue: its JavaScript entry run by Node directly (the npm .cmd wrapper breaks on a user folder with a space)
CN_JS = Path(os.environ.get("APPDATA", "")) / "npm" / "node_modules" / "@continuedev" / "cli" / "dist" / "cn.js"


def _version(cmd: list[str]) -> str:
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=60, encoding="utf-8", errors="replace")
        out = (r.stdout or r.stderr).strip().splitlines()
        return out[-1].strip() if out else "?"
    except (OSError, subprocess.TimeoutExpired):
        return "?"


def _run_cli(cmd: list[str], ws: Path, env: dict, deadline: float, drop) -> tuple[list[str], bool, int | None]:
    """Runs one headless turn; returns its output lines, whether the time limit stopped it, and its exit code."""
    lines: list[str] = []
    p = subprocess.Popen(cmd, cwd=ws, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL,
                         env=env, text=True, encoding="utf-8", errors="replace")
    th = threading.Thread(target=lambda: [lines.append(x) for x in p.stdout], daemon=True)
    th.start()
    timed_out = False
    while p.poll() is None:
        time.sleep(0.5)
        if drop:
            drop.tick()
        if time.time() > deadline:
            timed_out = True
            br.kill_tree(p.pid)
            break
    th.join(10)
    return lines, timed_out, p.returncode


def _jsonl(lines: list[str]):
    for ln in lines:
        ln = ln.strip()
        if ln.startswith("{"):
            try:
                yield json.loads(ln)
            except ValueError:
                continue


def opencode_exit(state: dict) -> int | None:
    """The exit code of an OpenCode shell call (state.metadata.exit, or one level deeper), None when not given."""
    md = state.get("metadata") if isinstance(state, dict) else None
    for d in (md, (md or {}).get("metadata") if isinstance(md, dict) else None):
        if isinstance(d, dict) and isinstance(d.get("exit"), int):
            return d["exit"]
    return None


def _out(s: dict, o) -> None:
    """F13: what a call returned, head / tail - the same record as the other agents' steps."""
    o = o if isinstance(o, str) else json.dumps(o, ensure_ascii=False, default=str) if o else ""
    if o:
        s["out_head"] = o[:300]
        if len(o) > 300:
            s["out_tail"] = o[-300:]


class _CliAgent:
    """Shared parts: base URL through the proxy per provider, the context window, a home folder per run."""
    name = "?"

    def __init__(self, proxy, providers: set[str], ctx: dict[str, int]):
        self.proxy, self.ctx = proxy, ctx
        self.settings = br.app_settings()
        self.base = {}
        for pid in providers:
            cfg = self.settings["providers"].get(pid) or {}
            base = (cfg.get("base_url") or "").rstrip("/")
            if cfg.get("kind") == "ollama" and not base.endswith("/v1"):
                base += "/v1"  # the OpenAI protocol; Ollama serves it under /v1
            self.base[pid] = proxy.route(f"{self.name}-{pid}", base)

    def proxy_id(self, model: str) -> str:
        return f"{self.name}-{model.partition(':')[0]}"

    def _env(self, home: Path) -> dict:
        env = {k: v for k, v in os.environ.items() if not k.startswith(("OPENCODE", "ROO_", "CONTINUE", "AGB_KEY"))}
        env["PATH"] = br.VENV_SCRIPTS + os.pathsep + env.get("PATH", "")
        env["PYTHONIOENCODING"] = "utf-8"
        env["USERPROFILE"] = env["HOME"] = str(home)  # its own settings, sessions and caches: never the user's
        return env

    def _start(self, task) -> tuple[Path, Path, float]:
        if task.followup:
            raise RuntimeError(f"{self.name}: two-turn tasks are not supported")
        ws = br.make_ws(task)
        home = ws.parent / f"{self.name}-home"
        home.mkdir(parents=True, exist_ok=True)
        return ws, home, time.time()

    def _result(self, status, wall, steps, answer, errors, w, drop, t0, **extra) -> dict:
        return {"status": status, "wall_s": round(wall, 1), "turns_sent": 1, "steps": steps, "answer": answer[-1500:],
                "error": "; ".join(e for e in errors if e)[:500],
                "questions": int(br.ends_with_question(answer)), "file_versions": w.versions,
                "net_cut": drop.info() if drop else None, "agent_notes": [], "t0": t0, **extra}

    def cleanup(self, ws: Path):
        shutil.rmtree(ws.parent / f"{self.name}-home", ignore_errors=True)

    def stop(self):
        pass


# -------------------------------------------------------------------------------------------------------- OpenCode
class OpenCode(_CliAgent):
    name = "opencode"

    def __init__(self, proxy, providers, ctx):
        if not OPENCODE_EXE:
            raise SystemExit("OpenCode CLI not found (setup_agents.py)")
        super().__init__(proxy, providers, ctx)
        self.version = _version([OPENCODE_EXE, "--version"]).removeprefix("opencode").strip().lstrip("v")

    def run(self, task, model: str, lang: str):
        ws, home, t0 = self._start(task)
        pid, _, mid = model.partition(":")
        limit = {"context": self.ctx[model], "output": 8192} if model in self.ctx else {}
        cfg = {"$schema": "https://opencode.ai/config.json", "autoupdate": False, "share": "disabled",
               "provider": {"agb": {"npm": "@ai-sdk/openai-compatible", "name": "agb",
                                    "options": {"baseURL": self.base[pid], "apiKey": br.PLACEHOLDER_KEY},
                                    "models": {mid: {"name": mid, "tool_call": True, **({"limit": limit} if limit else {})}}}},
               "model": f"agb/{mid}"}
        (home / "opencode.json").write_text(json.dumps(cfg), encoding="utf-8")
        env = self._env(home)
        env.update({"OPENCODE_CONFIG": str(home / "opencode.json"), "XDG_CONFIG_HOME": str(home / "config"),
                    "XDG_DATA_HOME": str(home / "data"), "XDG_STATE_HOME": str(home / "state"),
                    "XDG_CACHE_HOME": str(home / "cache"), "OPENCODE_DISABLE_AUTOUPDATE": "1"})
        deadline = t0 + task.timeout * br.TIMEOUT_SCALE
        drop = br.NetDrop(self.proxy, ws, t0) if task.net_drop else None
        # --auto: approve every action (as Cline's --auto-approve); --standalone: its own server, not the desktop
        # app's background service (which reads the user's settings)
        cmd = [OPENCODE_EXE, "run", "--standalone", "--auto", "--format", "json", task.prompt[lang]]
        with br.Watcher(ws, task.net_drop) as w:
            lines, timed_out, rc = _run_cli(cmd, ws, env, deadline, drop)
            wall = time.time() - t0
        steps, texts, errors, last_reason, usage = [], [], [], None, {"input": 0, "output": 0}
        for d in _jsonl(lines):
            part = d.get("part") or {}
            t = d.get("type")
            if t == "tool_use":
                st = part.get("state") or {}
                s = {"tool": part.get("tool"), "args": st.get("input") if isinstance(st.get("input"), dict) else {},
                     "ok": st.get("status") == "completed", "web": (part.get("tool") or "") in br.WEB_TOOLS | {"webfetch", "websearch"}}
                _out(s, st.get("output"))
                if st.get("status") == "error":
                    s["error"] = str(st.get("error") or "")[:160]
                if isinstance(s["args"], dict) and s["tool"] in ("bash", "shell") and s["args"].get("command"):
                    s["command"] = s["args"]["command"]
                if s["tool"] in ("bash", "shell"):
                    # X3: a shell call "completed" even when its command failed; the exit code is in the metadata
                    code = opencode_exit(st)
                    if code is None:
                        s["status_unknown"] = True
                    else:
                        s["exit_code"] = code
                        s["ok"] = s["ok"] and code == 0
                steps.append(s)
            elif t == "text" and part.get("text"):
                texts.append(part["text"])
            elif t == "step_finish":
                last_reason = part.get("reason")
                tok = part.get("tokens") or {}
                usage["input"] += int(tok.get("input") or 0) + int((tok.get("cache") or {}).get("read") or 0)
                usage["output"] += int(tok.get("output") or 0)
            elif t == "error":
                e = d.get("error")
                errors.append(json.dumps(e, ensure_ascii=False)[:200] if not isinstance(e, str) else e[:200])
        status = "timeout" if timed_out else ("ok" if last_reason == "stop" and not errors else
                                             ("error" if errors or rc else (last_reason or "error")))
        return ws, self._result(status, wall, steps, texts[-1] if texts else "", errors, w, drop, t0,
                                agent_usage=usage, raw_tool_events=[x[:1200] for x in lines if '"tool_use"' in x][:400])


# -------------------------------------------------------------------------------------------------------- Roo Code
def roo_exit_codes(steps: list[dict], recs: list[dict]) -> None:
    """X3 (FINDINGS3): the exit codes Roo sent to the model (read by the benchmark proxy, bench_proxy._exit_codes) put
    on its execute_command steps, in the order the commands ran. Each result is counted once (the next request repeats
    it in the history; only the newest results of a request are read). A command with no code (still running, or a
    request the proxy did not see) stays "not measured"; if the counts do not line up, every command stays so."""
    codes, seen = [], set()
    for r in sorted(recs, key=lambda r: r.get("start") or 0):
        for tid, code in r.get("exit_codes") or []:
            if tid and tid in seen:
                continue
            seen.add(tid)
            codes.append(code)
    cmds = [s for s in steps if s.get("tool") == "execute_command"]
    if len(codes) != len(cmds):
        return
    for s, code in zip(cmds, codes):
        if code is None:
            continue
        s.pop("status_unknown", None)
        s["exit_code"] = code
        s["ok"] = bool(s.get("ok")) and code == 0


class Roo(_CliAgent):
    name = "roo"

    def __init__(self, proxy, providers, ctx):
        if not ROO_JS.is_file():
            raise SystemExit(f"Roo Code CLI not found at {ROO_DIR} (setup_agents.py)")
        super().__init__(proxy, providers, ctx)
        self.version = _version([NODE, str(ROO_JS), "--version"])

    def run(self, task, model: str, lang: str):
        ws, home, t0 = self._start(task)
        pid, _, mid = model.partition(":")
        prov = {"apiProvider": "openai", "openAiBaseUrl": self.base[pid], "openAiApiKey": br.PLACEHOLDER_KEY,
                "openAiModelId": mid}
        if model in self.ctx:
            prov["openAiCustomModelInfo"] = {"contextWindow": self.ctx[model], "maxTokens": 8192,
                                             "supportsImages": False, "supportsPromptCache": False}
        env = self._env(home)
        env["ROO_PROVIDER_SETTINGS"] = json.dumps(prov)
        deadline = t0 + task.timeout * br.TIMEOUT_SCALE
        drop = br.NetDrop(self.proxy, ws, t0) if task.net_drop else None
        # -p: headless, which approves every action; --provider/-k only pass the CLI's own check - the provider comes
        # from ROO_PROVIDER_SETTINGS; --ephemeral: no state kept after the run
        cmd = [NODE, str(ROO_JS), "-p", "--output-format", "stream-json", "--ephemeral", "--provider", "anthropic",
               "-k", br.PLACEHOLDER_KEY, "-w", str(ws), task.prompt[lang]]
        with br.Watcher(ws, task.net_drop) as w:
            lines, timed_out, rc = _run_cli(cmd, ws, env, deadline, drop)
            wall = time.time() - t0
        steps, by_id, errors, answer, result, parts = [], {}, [], "", None, []
        for d in _jsonl(lines):
            t = d.get("type")
            if t == "tool_use" and d.get("done"):
                tu = d.get("tool_use") or {}
                inp = tu.get("input") if isinstance(tu.get("input"), dict) else {}
                name = tu.get("name") or inp.get("tool")
                s = {"tool": name, "args": {k: v for k, v in inp.items() if k != "content"} | (
                    {"content": str(inp.get("content"))[:400]} if "content" in inp else {}),
                     "ok": True, "web": (name or "") in br.WEB_TOOLS | {"browser_action", "web_search"}}
                if name == "execute_command" and inp.get("command"):
                    s["command"] = inp["command"]
                if name == "execute_command":
                    s["status_unknown"] = True  # X3: Roo's CLI reports a command's output, never its exit code
                by_id[d.get("id")] = s
                steps.append(s)
            elif t == "tool_result":
                s = by_id.get(d.get("id"))
                tr = d.get("tool_result") or {}
                if s is not None:
                    _out(s, tr.get("output"))
                    if tr.get("error") or tr.get("success") is False:
                        s["ok"] = False
                        s["error"] = str(tr.get("error") or "")[:160]
            elif t == "assistant" and isinstance(d.get("content"), str):
                parts.append(d["content"])
            elif t == "result":
                result = d
                answer = d.get("content") or ""
            elif t == "error":
                errors.append(str(d.get("content") or d.get("error"))[:200])
        answer = answer or "".join(parts)
        roo_exit_codes(steps, self.proxy.records(t0 - 1, pid))
        ok = bool(result and result.get("success"))
        status = "timeout" if timed_out else ("ok" if ok else "error")
        return ws, self._result(status, wall, steps, answer, errors, w, drop, t0,
                                raw_tool_events=[x[:1200] for x in lines if '"tool_' in x][:400])


# -------------------------------------------------------------------------------------------------------- Continue
class Continue(_CliAgent):
    name = "continue"

    def __init__(self, proxy, providers, ctx):
        if not CN_JS.is_file():
            raise SystemExit("Continue CLI not found (npm install -g @continuedev/cli)")
        super().__init__(proxy, providers, ctx)
        self.version = _version([NODE, str(CN_JS), "--version"])

    def run(self, task, model: str, lang: str):
        ws, home, t0 = self._start(task)
        pid, _, mid = model.partition(":")
        opts = f"\n    defaultCompletionOptions:\n      contextLength: {self.ctx[model]}\n      maxTokens: 8192" \
            if model in self.ctx else ""
        (home / "config.yaml").write_text(
            "name: agb\nversion: 1.0.0\nschema: v1\nmodels:\n"
            f"  - name: {json.dumps(mid)}\n    provider: openai\n    model: {json.dumps(mid)}\n"
            f"    apiBase: {json.dumps(self.base[pid])}\n    apiKey: {br.PLACEHOLDER_KEY}\n"
            f"    roles: [chat, edit, apply]\n    capabilities: [tool_use]{opts}\n", encoding="utf-8")
        env = self._env(home)
        env["CONTINUE_GLOBAL_DIR"] = str(home / ".continue")
        deadline = t0 + task.timeout * br.TIMEOUT_SCALE
        drop = br.NetDrop(self.proxy, ws, t0) if task.net_drop else None
        # -p: headless; --auto: every tool allowed (as Cline's --auto-approve)
        cmd = [NODE, str(CN_JS), "-p", "--auto", "--config", str(home / "config.yaml"), task.prompt[lang]]
        with br.Watcher(ws, task.net_drop) as w:
            lines, timed_out, rc = _run_cli(cmd, ws, env, deadline, drop)
            wall = time.time() - t0
        steps, answer, errors, usage = [], "", [], {"input": 0, "output": 0}
        sess = sorted((home / ".continue" / "sessions").glob("*-*.json"), key=lambda p: p.stat().st_mtime)
        hist = []
        if sess:
            try:
                hist = json.loads(sess[-1].read_text(encoding="utf-8")).get("history") or []
            except (OSError, ValueError):
                errors.append("session file unreadable")
        for item in hist:
            m = item.get("message") or {}
            u = m.get("usage") or {}
            usage["input"] += int(u.get("prompt_tokens") or 0)
            usage["output"] += int(u.get("completion_tokens") or 0)
            for tc in item.get("toolCallStates") or []:
                fn = (tc.get("toolCall") or {}).get("function") or {}
                args = tc.get("parsedArgs") if isinstance(tc.get("parsedArgs"), dict) else {}
                s = {"tool": fn.get("name"), "args": {k: (str(v)[:400] if k == "content" else v) for k, v in args.items()},
                     "ok": tc.get("status") == "done", "web": (fn.get("name") or "").lower() in {"fetch", "search_web", "fetch_url_content", "web_search"}}
                if args.get("command"):
                    s["command"] = args["command"]
                _out(s, "\n".join(str(o.get("content") or "") for o in tc.get("output") or [] if isinstance(o, dict)))
                if tc.get("status") not in ("done", None):
                    s["error"] = str(tc.get("status"))
                steps.append(s)
            if m.get("role") == "assistant" and isinstance(m.get("content"), str) and m["content"].strip():
                answer = m["content"]
        text = "".join(lines).strip()
        answer = answer or text
        if rc and not timed_out:
            errors.append(f"exit {rc}: {text[-200:]}")
        status = "timeout" if timed_out else ("ok" if rc == 0 else "error")
        return ws, self._result(status, wall, steps, answer, errors, w, drop, t0, agent_usage=usage)
