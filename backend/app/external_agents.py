"""External coding agents: the Codex CLI and Claude Code installed on this computer (2026-12-14).

The user's own subscription programs are run as they are (`codex exec`, `claude -p`), the way a person runs them in a
terminal: the app never reads their sign-in files and never calls their APIs itself. Codex keeps the list of models its
account may use in ~/.codex/models_cache.json and its default model in ~/.codex/config.toml: both are read for the
model picker. Claude Code has no such file: its aliases (fable, opus, sonnet, haiku) and full model names are offered,
and the Test button shows whether a model really answers.

An agent run is a background process of the chat (Environment > Processes): it can be waited for, stopped, or left to
wake the chat when it ends (agents.jobs), so the main agent hands work over and goes on with its own.
"""
from __future__ import annotations

import asyncio
import glob
import json
import os
import re
import shutil
import subprocess
import time
import tomllib
from pathlib import Path

AGENTS = ("codex", "claude", "agy")
NAMES = {"codex": "Codex CLI", "claude": "Claude Code", "agy": "Antigravity CLI"}
AGY_EFFORTS = ["low", "medium", "high", "xhigh", "max"]
EFFORT_LEVELS = ("minimal", "low", "medium", "high", "xhigh", "max", "ultra")  # the ones the effort menu names
# Claude Code's own aliases for the latest model of each family, then full names it also takes.
CLAUDE_MODELS = [
    {"id": "fable", "name": "Fable (alias)"}, {"id": "opus", "name": "Opus (alias)"},
    {"id": "sonnet", "name": "Sonnet (alias)"}, {"id": "haiku", "name": "Haiku (alias)"},
    {"id": "claude-fable-5-2", "name": "Claude Fable 5.2"}, {"id": "claude-opus-5-5", "name": "Claude Opus 5.5"},
    {"id": "claude-sonnet-5-5", "name": "Claude Sonnet 5.5"}, {"id": "claude-haiku-5-5", "name": "Claude Haiku 5.5"},
]
CLAUDE_EFFORTS = ["low", "medium", "high", "xhigh", "max"]
READ_TOOLS = "Read,Grep,Glob"
WRITE_TOOLS = "Read,Grep,Glob,Edit,Write"
MAX_PROMPT = 24000  # Windows command lines end at 32K characters
_CACHE: dict = {"at": 0.0, "data": None}


def _cfg() -> dict:
    from .config import load_settings
    return load_settings().get("external_agents") or {}


def _ver_key(p: str) -> tuple:
    parts = [int(x) for x in re.findall(r"\d+", Path(p).parent.parent.name if "claude-code" in p else p)]
    return tuple(parts) + (os.path.getmtime(p),)


_FOUND: dict[str, tuple[float, str]] = {}


def find(agent: str) -> str:
    """The program's path (looked up again after a minute)."""
    own = ((_cfg().get(agent) or {}).get("path") or "").strip()
    hit = _FOUND.get(agent + own)
    if hit and time.time() - hit[0] < 60:
        return hit[1]
    path = _find(agent)
    _FOUND[agent + own] = (time.time(), path)
    return path


def _find(agent: str) -> str:
    """The program's path: the one set in Settings, else the usual install places (newest version first)."""
    own = ((_cfg().get(agent) or {}).get("path") or "").strip()
    if own and Path(own).is_file():
        return own
    home = Path.home()
    local = os.environ.get("LOCALAPPDATA", str(home / "AppData" / "Local"))
    roaming = os.environ.get("APPDATA", str(home / "AppData" / "Roaming"))
    cands: list[str] = []
    if agent == "codex":
        cands += sorted(glob.glob(os.path.join(local, "OpenAI", "Codex", "bin", "*", "codex.exe")),
                        key=os.path.getmtime, reverse=True)
        cands += [shutil.which("codex") or ""]
    elif agent == "agy":
        # Google's own installer puts it in ~/.local/bin; winget keeps it in its package folder
        cands += [str(home / ".local" / "bin" / "agy.exe"), str(home / ".local" / "bin" / "agy")]
        cands += glob.glob(os.path.join(local, "Microsoft", "WinGet", "Packages", "Google.AntigravityCLI*", "agy.exe"))
        cands += glob.glob(os.path.join(local, "Microsoft", "WinGet", "Links", "agy.exe"))
        cands += [shutil.which("agy") or ""]
    else:
        cands += [str(home / ".local" / "bin" / "claude.exe"), str(home / ".local" / "bin" / "claude")]
        packaged = glob.glob(os.path.join(local, "Packages", "AnthropicPBC.Claude_*", "LocalCache", "Roaming",
                                          "Claude", "claude-code", "*", "*", "claude.exe"))
        packaged += glob.glob(os.path.join(roaming, "Claude", "claude-code", "*", "*", "claude.exe"))
        cands += sorted(packaged, key=_ver_key, reverse=True)
        # a .bat wrapper may point Claude Code somewhere else (a local model server): only the npm shim is taken
        found = shutil.which("claude") or ""
        cands += [found if not found.lower().endswith(".bat") else ""]
    return next((c for c in cands if c and Path(c).is_file()), "")


def child_env(agent: str = "") -> dict:
    """The environment for the agent: without this app's or a parent Claude session's variables, so the program uses
    its own sign-in and settings (ANTHROPIC_BASE_URL of a parent session sent Claude Code to the wrong server)."""
    env = {k: v for k, v in os.environ.items()
           if not (k.startswith(("CLAUDE", "ANTHROPIC_", "AIIQ_")) or k in ("CLAUDECODE",))}
    env["NO_COLOR"] = "1"
    # the app's tools on the MCP bridge (a team or a long browser check) may run for many minutes
    env.setdefault("MCP_TOOL_TIMEOUT", "3600000")
    if agent == "claude" and (_cfg().get("claude") or {}).get("auth") == "api_key":
        # Claude Code on the Anthropic API key saved in Settings > Providers (billed by the API), for a computer
        # where Claude Code is not signed in with a subscription. The key goes only into the child's environment.
        from .config import get_secret
        if key := get_secret("anthropic_api_key"):
            env["ANTHROPIC_API_KEY"] = key
    return env


def _codex_home() -> Path:
    return Path(os.environ.get("CODEX_HOME") or Path.home() / ".codex")


def codex_models() -> tuple[list[dict], str, str]:
    """(models, default model, default effort) from Codex's own model cache and config. Sign-in files are not read."""
    home = _codex_home()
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


def claude_default() -> str:
    try:
        return str(json.loads((Path.home() / ".claude" / "settings.json").read_text(encoding="utf-8")).get("model") or "")
    except (OSError, ValueError):
        return ""


async def _run_short(argv: list[str], timeout: float = 15, agent: str = "") -> tuple[int, str]:
    try:
        p = await asyncio.create_subprocess_exec(*argv, stdin=asyncio.subprocess.DEVNULL, stdout=asyncio.subprocess.PIPE,
                                                 stderr=asyncio.subprocess.STDOUT, env=child_env(agent),
                                                 creationflags=0x08000000 if os.name == "nt" else 0)
        out, _ = await asyncio.wait_for(p.communicate(), timeout)
        return p.returncode or 0, out.decode("utf-8", "replace").strip()
    except (OSError, asyncio.TimeoutError) as e:
        return -1, str(e) or "timeout"


async def info(force: bool = False) -> dict:
    """Both agents: found or not, path, version, sign-in state (as the program reports it), models."""
    if not force and _CACHE["data"] and time.time() - _CACHE["at"] < 60:
        return _CACHE["data"]
    cfg = _cfg()
    out: dict = {}
    for agent in AGENTS:
        path = find(agent)
        row: dict = {"id": agent, "name": NAMES[agent], "found": bool(path), "path": path,
                     **{k: (cfg.get(agent) or {}).get(k, d) for k, d in (("enabled", False), ("model", ""),
                                                                          ("effort", ""))}}
        if path:
            code, ver = await _run_short([path, "--version"])
            row["version"] = ver.splitlines()[-1][:80] if code == 0 and ver else ""
            if agent == "codex":
                code, st = await _run_short([path, "login", "status"])
                row["login"] = st.splitlines()[-1][:120] if st else ""
                row["signed_in"] = code == 0 and "not logged" not in st.lower()
                row["models"], row["default_model"], row["default_effort"] = codex_models()
                order = ["minimal", "low", "medium", "high", "xhigh", "max", "ultra", "persistent"]
                row["efforts"] = sorted({e for m in row["models"] for e in m["efforts"]},
                                        key=lambda e: order.index(e) if e in order else 99)
            elif agent == "agy":
                row["efforts"], row["default_model"] = AGY_EFFORTS, ""
                code, st = await _run_short([path, "models"], 40)
                row["signed_in"] = code == 0 and "sign in" not in st.lower()
                row["login"] = "" if row["signed_in"] else st.splitlines()[-1][:160] if st else ""
                row["models"] = agy_models(st) if row["signed_in"] else []
                if row["signed_in"]:
                    code, us = await _run_short([path, "usage"], 40)
                    row["usage"] = us[-1500:] if code == 0 else ""
            else:
                row["models"], row["default_model"], row["efforts"] = CLAUDE_MODELS, claude_default(), CLAUDE_EFFORTS
                row["auth"] = (cfg.get("claude") or {}).get("auth") or "login"
                code, st = await _run_short([path, "auth", "status"], agent="claude")
                try:
                    a = json.loads(st[st.index("{"):])
                    row["signed_in"] = bool(a.get("loggedIn"))
                    row["login"] = a.get("authMethod") or ""
                except ValueError:
                    row["signed_in"], row["login"] = None, st[-120:]
        out[agent] = row
    _CACHE.update(at=time.time(), data=out)
    return out


def enabled() -> list[str]:
    cfg = _cfg()
    return [a for a in AGENTS if (cfg.get(a) or {}).get("enabled") and find(a)]


def build(agent: str, prompt: str, cwd: str, write: bool, model: str = "", effort: str = "",
          out_file: str = "") -> list[str]:
    """The command line for one non-interactive run. Read-only by default; write lets it edit files in cwd only."""
    path = find(agent)
    cfg = _cfg().get(agent) or {}
    model = (model or cfg.get("model") or "").strip()
    effort = (effort or cfg.get("effort") or "").strip()
    prompt = prompt[:MAX_PROMPT]
    if agent == "codex":
        argv = [path, "exec", "--skip-git-repo-check", "--ephemeral", "--color", "never",
                "-s", "workspace-write" if write else "read-only", "-C", cwd]
        if out_file:
            argv += ["-o", out_file]
        if model:
            argv += ["-m", model]
        if effort:
            argv += ["-c", f'model_reasoning_effort="{effort}"']
        return argv + [prompt]
    if agent == "agy":
        argv = [path, "-p", prompt, "--output-format", "text"]
        if write:  # read: the default mode (in print mode a permission ask is refused); plan mode only writes a plan
            argv += ["--dangerously-skip-permissions"]
        if model:
            argv += ["--model", model]
        if effort:
            argv += ["--effort", effort]
        return argv
    argv = [path, "-p", prompt, "--output-format", "text", "--no-session-persistence",
            "--tools", WRITE_TOOLS if write else READ_TOOLS]
    argv += ["--permission-mode", "acceptEdits"] if write else []
    if model:
        argv += ["--model", model]
    if effort:
        argv += ["--effort", effort]
    return argv


def result_text(agent: str, info, out_file: str = "") -> str:
    """The agent's final answer: Codex writes it to a file; Claude Code prints it (its stdout lines)."""
    if agent == "codex" and out_file:
        try:
            text = Path(out_file).read_text(encoding="utf-8", errors="replace").strip()
            if text:
                return text
        except OSError:
            pass
    lines = [ln for ln in info.tail if not ln.startswith("[stderr]")] if agent in ("claude", "agy") else list(info.tail)
    return "\n".join(lines).strip()


async def test(agent: str, model: str = "", effort: str = "") -> dict:
    """One tiny read-only prompt: does the program start, is it signed in, does the model answer."""
    path = find(agent)
    if not path:
        return {"ok": False, "error": "not found"}
    tmp = Path(os.environ.get("TEMP") or "/tmp") / f"aiiq_ext_{agent}_{os.getpid()}"
    tmp.mkdir(parents=True, exist_ok=True)
    out_file = str(tmp / "last.txt")
    argv = build(agent, "Reply with exactly the word OK and nothing else.", str(tmp), False, model, effort, out_file)
    t0 = time.monotonic()
    code, out = await _run_short(argv, 180, agent)
    ms = int((time.monotonic() - t0) * 1000)
    reply = ""
    if agent == "codex":
        try:
            reply = Path(out_file).read_text(encoding="utf-8", errors="replace").strip()
        except OSError:
            pass
    else:
        reply = out.strip()
    shutil.rmtree(tmp, ignore_errors=True)
    ok = code == 0 and "OK" in reply.upper()[:40]
    return {"ok": ok, "ms": ms, "reply": reply[:200], "error": "" if ok else (out[-600:] or f"exit {code}")}


# ---- As the chat's main model (agents/external_main.py) -------------------------------------------------------------
MAIN_PIDS = {"codex-cli": "codex", "claude-code": "claude", "antigravity-cli": "agy"}
PID_OF = {v: k for k, v in MAIN_PIDS.items()}


def main_agent(model_id: str) -> tuple[str, str] | None:
    """("codex" | "claude", model) for a main-model id of these programs, else None (every other model)."""
    pid, _, model = (model_id or "").partition(":")
    agent = MAIN_PIDS.get(pid)
    return (agent, model) if agent else None


def ready(row: dict) -> bool:
    """Found and able to answer: signed in, or Claude Code on the saved API key."""
    return bool(row.get("found")) and (row.get("signed_in") is True
                                      or (row.get("id") == "claude" and row.get("auth") == "api_key"))


def cached() -> dict:
    return _CACHE["data"] or {}


def listed(agent: str, row: dict | None = None) -> bool:
    """Shown in the model picker and the quota screen: switched on in Settings > Providers > Subscription agents
    (read live, so switching it off hides it at once) and found + signed in (from the last check)."""
    return bool((_cfg().get(agent) or {}).get("enabled")) and ready(row if row is not None else cached().get(agent) or {})


def picker_providers() -> dict:
    """The model picker's extra groups: a program that is switched on, found and signed in."""
    return {PID_OF[a]: {"name": NAMES[a], "local": False, "subscription": True,
                        "agent": a} for a, row in cached().items() if listed(a, row)}


def picker_models(pid: str) -> dict:
    agent = MAIN_PIDS.get(pid)
    row = cached().get(agent) or {}
    if not listed(agent, row):  # switched off in Settings: no models (the group is not offered either)
        return {"name": NAMES.get(agent, pid), "local": False, "subscription": True, "models": [], "agent": agent,
                "error": "switched off", "code": "unavailable"}
    models = []
    seen = (plan_load().get(agent) or {}).get("windows") or {}  # windows the program reported in earlier runs
    for m in row.get("models") or []:
        # every level the program offers for this model (the effort menu shows them all; the run passes it on)
        efforts = [e for e in (m.get("efforts") or row.get("efforts") or []) if e in EFFORT_LEVELS]
        # these agents all reason (the amount follows the effort: no on / off switch of their own in print mode)
        # and see pictures (Codex gets them with -i, Claude Code / Antigravity open the copy in the folder)
        # measured from Claude Code's own modelUsage.contextWindow (2026-12-14): haiku / sonnet / opus resolve to the
        # 5.5 models with a 1M window; others (Fable) show the window only after a run here records it
        known = 1_000_000 if agent == "claude" and re.fullmatch(r"(?:claude-)?(?:opus|sonnet|haiku)(?:-5-5)?", m["id"]) else None
        models.append({"id": m["id"], "name": m.get("name") or m["id"],
                       "context": m.get("context") or seen.get(m["id"]) or known,
                       "tools": True, "vision": True, "thinking": True, "can_think": False, "agent": agent,
                       "efforts": efforts, "effort_via": "api" if efforts else None})
    return {"name": NAMES.get(agent, pid), "local": False, "subscription": True, "models": models, "agent": agent,
            "error": None if models else "not signed in", "code": None if models else "unavailable"}


def main_argv(agent: str, model: str, effort: str, mode: str, cwd: str, bridge, resume: str, system: str) -> list[str]:
    """The command line of one main-model turn; the prompt goes to stdin (no command line length limit)."""
    from . import agent_bridge
    path = find(agent)
    if agent == "codex":
        sandbox = "danger-full-access" if mode == "full" else "workspace-write"
        argv = [path, "exec"] + (["resume", resume] if resume else []) + [
            "--json", "--skip-git-repo-check", "-c", f'sandbox_mode="{sandbox}"', "-c", 'approval_policy="never"']
        if mode == "auto":
            argv += ["-c", "sandbox_workspace_write.network_access=true"]
        if not resume:
            argv += ["-C", cwd]
        if model:
            argv += ["-m", model]
        if effort and effort not in ("off", "on"):
            argv += ["-c", f'model_reasoning_effort="{effort}"']
        return argv + agent_bridge.codex_config(bridge) + ["-"]
    if agent == "agy":
        argv = [path, "-p", "--output-format", "stream-json"]  # MCP: agent_bridge.agy_register + agy_env
        argv += ["--dangerously-skip-permissions"] if mode == "full" else ["--mode", "auto" if mode == "auto" else "accept-edits"]
        if resume:
            argv += ["--conversation", resume]
        if model:
            argv += ["--model", model]
        if effort and effort not in ("off", "on", "minimal"):
            argv += ["--effort", effort]
        return argv
    perm = {"full": "bypassPermissions", "auto": "acceptEdits"}.get(mode, "default")
    argv = [path, "-p", "--output-format", "stream-json", "--verbose", "--include-partial-messages",
            "--mcp-config", agent_bridge.claude_mcp_config(bridge), "--strict-mcp-config",
            "--permission-mode", perm, "--permission-prompt-tool", f"mcp__{agent_bridge.SERVER}__{agent_bridge.APPROVE}",
            "--allowedTools", f"mcp__{agent_bridge.SERVER}", "--append-system-prompt", system]
    if resume:
        argv += ["--resume", resume]
    if model:
        argv += ["--model", model]
    if effort and effort not in ("off", "on", "minimal"):
        argv += ["--effort", effort]
    return argv


# ---- Sign in / out from the app (Settings > Providers > Subscription agents) ----------------------------------------
# The program's own login runs; the app only shows what it prints (a link, a one-time code) and, for Claude Code, hands
# it the code the user pastes. Passwords are typed on OpenAI's / Anthropic's own page, never in this app.
LOGINS: dict[str, dict] = {}
_URL = re.compile(r"https://\S+")
_CODE = re.compile(r"\b[A-Z0-9]{4}-[A-Z0-9]{4,5}\b")
_ANSI = re.compile(r"\x1b\[[0-9;]*[A-Za-z]")


async def login_start(agent: str, remote: bool) -> dict:
    """Starts the program's sign-in. On this computer the browser opens by itself; from a phone or another computer
    (remote control, tunnel, local network) Codex uses a device code and Claude Code a code to paste back."""
    path = find(agent)
    if not path:
        return {"ok": False, "error": "not found"}
    for old in [k for k, v in LOGINS.items() if v["agent"] == agent and v["state"] == "running"]:
        await login_cancel(old)
    if agent == "agy":
        if remote:
            return {"ok": False, "error": "remote", "agent": agent}
        # Antigravity signs in only in its own terminal screen: a console window opens on this computer
        subprocess.Popen(["cmd", "/c", "start", "Antigravity CLI", path], env=child_env(""),
                         creationflags=0x08000000 if os.name == "nt" else 0)
        lid = os.urandom(6).hex()
        LOGINS[lid] = {"id": lid, "agent": agent, "state": "console", "url": "", "code": "", "paste": False,
                       "remote": False, "out": "", "proc": None, "started": time.time()}
        _CACHE["data"] = None
        return {"ok": True, **login_view(lid)}
    if agent == "codex":
        argv = [path, "login"] + (["--device-auth"] if remote else [])
    else:
        argv = [path, "auth", "login", "--claudeai"]
    env = child_env("")
    if remote:
        env["BROWSER"] = "none"  # the page opens on the user's device, not on this computer
    proc = await asyncio.create_subprocess_exec(*argv, stdin=asyncio.subprocess.PIPE, stdout=asyncio.subprocess.PIPE,
                                                stderr=asyncio.subprocess.STDOUT, env=env,
                                                creationflags=0x08000000 if os.name == "nt" else 0)
    lid = os.urandom(6).hex()
    item = {"id": lid, "agent": agent, "state": "running", "url": "", "code": "", "paste": agent == "claude",
            "remote": remote, "out": "", "proc": proc, "started": time.time()}
    LOGINS[lid] = item

    async def pump():
        buf = ""
        while chunk := await proc.stdout.read(512):
            buf += _ANSI.sub("", chunk.decode("utf-8", "replace"))
            item["out"] = buf[-4000:]
            if not item["url"] and (m := _URL.search(buf)):
                item["url"] = m.group(0).rstrip(".,)")
            if agent == "codex" and not item["code"] and (m := _CODE.search(buf)):
                item["code"] = m.group(0)
        code = await proc.wait()
        item["state"] = "done" if code == 0 else ("cancelled" if item["state"] == "cancelling" else "failed")
        _CACHE["data"] = None  # the sign-in state changed: asked again
        _FOUND.clear()

    item["task"] = asyncio.create_task(pump())
    for _ in range(40):  # the link (and code) usually come within a second or two
        if item["url"] or item["state"] != "running":
            break
        await asyncio.sleep(0.25)
    return {"ok": True, **login_view(lid)}


def login_view(lid: str) -> dict:
    item = LOGINS.get(lid) or {}
    return {k: item.get(k) for k in ("id", "agent", "state", "url", "code", "paste", "remote")} | (
        {"output": item.get("out", "")[-600:]} if item.get("state") == "failed" else {})


async def login_code(lid: str, code: str) -> dict:
    """Claude Code: the code from Anthropic's page, typed into the waiting program."""
    item = LOGINS.get(lid)
    if not item or item["state"] != "running":
        return {"ok": False, "error": "no login waiting"}
    proc = item["proc"]
    proc.stdin.write((code.strip() + "\n").encode())
    await proc.stdin.drain()
    for _ in range(60):
        if item["state"] != "running":
            break
        await asyncio.sleep(0.5)
    return {"ok": item["state"] == "done", **login_view(lid)}


async def login_cancel(lid: str) -> dict:
    item = LOGINS.get(lid)
    if item and item["state"] == "running":
        item["state"] = "cancelling"
        p = item["proc"]
        if p.returncode is None:
            try:
                if os.name == "nt":
                    await asyncio.to_thread(subprocess.run, ["taskkill", "/PID", str(p.pid), "/T", "/F"],
                                            capture_output=True, creationflags=0x08000000)
                else:
                    p.kill()
            except OSError:
                pass
    return {"ok": True}


async def logout(agent: str) -> dict:
    path = find(agent)
    if not path:
        return {"ok": False, "error": "not found"}
    if agent == "agy":
        # Antigravity has no sign-out command: its own screen opens on this computer, where /logout signs out
        subprocess.Popen(["cmd", "/c", "start", "Antigravity CLI", path], env=child_env(""),
                         creationflags=0x08000000 if os.name == "nt" else 0)
        _CACHE["data"] = None
        return {"ok": True, "console": True}
    code, out = await _run_short([path, "logout"] if agent == "codex" else [path, "auth", "logout"], 30)
    _CACHE["data"] = None
    return {"ok": code == 0, "output": out[-400:]}


# ---- Plan quota and cost as the programs report them (shown under Settings > Multi-model > Quotas) ------------------
def _plan_file() -> Path:
    from .config import DATA_DIR
    return DATA_DIR / "external_usage.json"


def plan_load() -> dict:
    try:
        return json.loads(_plan_file().read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def plan_note(agent: str, **values) -> None:
    """After a main-model turn: the plan quota Codex reported, the cost Claude Code reported (added up)."""
    data = plan_load()
    row = data.setdefault(agent, {})
    if values.get("cost") is not None:
        row["cost_total"] = round(float(row.get("cost_total") or 0) + float(values.pop("cost")), 6)
    for name in ("5h", "week"):  # a window read without a reset time keeps none (not an old one)
        if values.get(f"quota_{name}") is not None and f"reset_{name}" in values and values[f"reset_{name}"] is None:
            row.pop(f"reset_{name}", None)
    if values.get("window") and values.get("model"):  # per model, for the picker's window badge
        row.setdefault("windows", {})[values["model"]] = values["window"]
    row.update({k: v for k, v in values.items() if v is not None}, at=time.time())
    try:
        _plan_file().parent.mkdir(parents=True, exist_ok=True)
        _plan_file().write_text(json.dumps(data), encoding="utf-8")
    except OSError:
        pass


def agy_models(text: str) -> list[dict]:
    """Model ids from `agy models` (one per line; headers and blank lines skipped)."""
    out = []
    for ln in text.splitlines():
        ln = ln.strip().lstrip("-*• ").strip()
        if not ln or ln.endswith(":") or ln.lower().startswith(("fetching", "available", "error", "usage")):
            continue
        mid = ln.split()[0].strip("`")
        if re.fullmatch(r"[\w.:/-]{3,80}", mid):
            out.append({"id": mid, "name": ln[:80], "efforts": AGY_EFFORTS})
    return out


async def agy_quota() -> dict:
    """The Google plan's weekly use from `agy usage` ("Gemini Models<TAB>Weekly Limit Remaining<TAB>97%<TAB>..."):
    Antigravity reports only the weekly window."""
    path = find("agy")
    if not path:
        return {}
    code, out = await _run_short([path, "usage"], 40)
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


def codex_quota() -> dict:
    """Codex's plan windows from the newest `token_count` in its own session logs: every Codex use counts there
    (this app, the Codex app, a terminal), so the quota screen follows the real plan without asking the server."""
    home = Path(os.environ.get("CODEX_HOME") or Path.home() / ".codex") / "sessions"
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


async def claude_quota() -> dict:
    """Claude Code reports its plan windows (rate_limit_event) only inside a request: a one-word request with its
    smallest model is started and stopped as soon as that event arrives (the button "Sync" on the quota screen)."""
    path = find("claude")
    if not path or (_cfg().get("claude") or {}).get("auth") == "api_key":
        return {}
    argv = [path, "-p", ".", "--output-format", "stream-json", "--verbose", "--model", "haiku",
            "--tools", "", "--no-session-persistence", "--strict-mcp-config"]
    try:
        proc = await asyncio.create_subprocess_exec(*argv, stdin=asyncio.subprocess.DEVNULL,
                                                    stdout=asyncio.subprocess.PIPE,
                                                    stderr=asyncio.subprocess.DEVNULL, env=child_env("claude"),
                                                    cwd=str(Path.home()),
                                                    creationflags=0x08000000 if os.name == "nt" else 0)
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
    except (asyncio.TimeoutError, OSError):
        pass
    finally:
        if proc.returncode is None:
            proc.kill()
    return out


_SYNCED = {"at": 0.0}


async def sync_quota(claude: bool = False) -> dict:
    """Reads the plans' windows from the programs themselves (Codex logs, `agy usage`; Claude Code only when asked,
    it costs a tiny request) and keeps them in the plan file. At most once a minute without `claude`."""
    if not claude and time.time() - _SYNCED["at"] < 60:
        return plan_load()
    _SYNCED["at"] = time.time()
    # only the agents switched on in Settings (a switched-off one is not shown, so it is not asked either)
    if listed("codex") and (q := await asyncio.to_thread(codex_quota)):
        plan_note("codex", **q)
    if listed("agy") and (q := await agy_quota()):
        plan_note("agy", **q)
    if claude and listed("claude") and (q := await claude_quota()):
        plan_note("claude", **q)
    return plan_load()
