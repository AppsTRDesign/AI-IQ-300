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
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import types
from pathlib import Path

from .cli_agents import EFFORT_LEVELS, REGISTRY  # one adapter per program: cli_agents/<program>.py
from .cli_agents.agy import AGY_EFFORTS, agy_models  # noqa: F401 - kept names
from .cli_agents.claude import CLAUDE_EFFORTS, CLAUDE_MODELS, READ_TOOLS, WRITE_TOOLS, claude_default  # noqa: F401
from .cli_agents.codex import codex_home as _codex_home, codex_models, codex_quota  # noqa: F401

AGENTS = tuple(REGISTRY)
NAMES = {a: ad.name for a, ad in REGISTRY.items()}
MAX_PROMPT = 24000  # Windows command lines end at 32K characters
_CACHE: dict = {"at": 0.0, "data": None}


def _cfg() -> dict:
    from .config import load_settings
    return load_settings().get("external_agents") or {}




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
    """The program's path: the one set in Settings, else the usual install places of its adapter (best first)."""
    own = ((_cfg().get(agent) or {}).get("path") or "").strip()
    if own and Path(own).is_file():
        return own
    home = Path.home()
    local = os.environ.get("LOCALAPPDATA", str(home / "AppData" / "Local"))
    roaming = os.environ.get("APPDATA", str(home / "AppData" / "Roaming"))
    found = next((c for c in REGISTRY[agent].candidates(home, local, roaming) if c and Path(c).is_file()), "")
    return _unshim(found)


_SHIM_EXE = re.compile(r'"%~?dp0%?\\?([^"%]+?\.exe)"', re.I)


def _unshim(path: str) -> str:
    """An npm .cmd shim that only starts the program's own .exe ("%dp0%\\node_modules\\...\\claude.exe" %*): the
    .exe itself. Started through the shim, cmd.exe reads the command line: an argument with a line break ends it there
    (measured 2026-12-15: a sub-agent prompt with a blank line dropped --output-format, --tools and --permission-mode
    after it), and %, ^, & in a prompt are cmd syntax. A shim that runs node or anything else stays as it is."""
    if not path.lower().endswith(".cmd"):
        return path
    try:
        m = _SHIM_EXE.search(Path(path).read_text(encoding="utf-8", errors="replace")[:4000])
    except OSError:
        return path
    exe = Path(path).parent / m.group(1).lstrip("\\") if m else None
    return str(exe) if exe and exe.is_file() else path


AGY_NO_AUTO_UPDATE = "AGY_CLI_DISABLE_AUTO_UPDATE"


async def agy_self_update() -> None:
    """agy's own updater is off in every agy this app starts (child_env); this keeps agy current instead: `agy update`
    without a window, at most once a day, and never while an agy task is running (its program file is in use)."""
    if not (path := find("agy")):
        return
    from .config import DATA_DIR
    stamp = DATA_DIR / "agy_update.json"
    try:
        last = float(json.loads(stamp.read_text(encoding="utf-8")).get("at") or 0)
    except (OSError, ValueError, AttributeError):
        last = 0.0
    if time.time() - last < 86400:
        return
    try:
        import psutil
        if any((p.info.get("name") or "").lower() == "agy.exe" for p in psutil.process_iter(["name"])):
            return
    except Exception:  # noqa: BLE001 - no psutil: go on
        pass
    code, out = await _run_short([path, "update"], 300, "agy")
    try:
        stamp.write_text(json.dumps({"at": time.time(), "code": code, "out": out[-300:]}), encoding="utf-8")
    except OSError:
        pass


def child_env(agent: str = "") -> dict:
    """The environment for the agent: without this app's or a parent Claude session's variables, so the program uses
    its own sign-in and settings (ANTHROPIC_BASE_URL of a parent session sent Claude Code to the wrong server)."""
    env = {k: v for k, v in os.environ.items()
           if not (k.startswith(("CLAUDE", "ANTHROPIC_", "AIIQ_")) or k in ("CLAUDECODE",))}
    env["NO_COLOR"] = "1"
    # the same Python and toolchain as this app's own commands (policy.minimal_env + the mobile toolchain): before,
    # a coding agent got the bare system Python while the app's own models got the app's environment, so the agent
    # spent requests installing pytest / fastapi the app already had (B11, 2026-12-15)
    from . import policy
    if policy.VENV_BIN:
        parts = [p for p in env.get("PATH", "").split(os.pathsep) if p and p.rstrip("\\/") != policy.VENV_BIN]
        env["PATH"] = os.pathsep.join([policy.VENV_BIN, *parts])
        env["VIRTUAL_ENV"] = sys.prefix
    try:
        from .tools import mobile
        mobile.add_to_run_env(env)
    except Exception:  # noqa: BLE001 - optional
        pass
    env.setdefault("PYTHONUTF8", "1")
    env.setdefault("PYTHONIOENCODING", "utf-8")
    # the app's tools on the MCP bridge (a team or a long browser check) may run for many minutes
    env.setdefault("MCP_TOOL_TIMEOUT", "3600000")
    # Antigravity CLI starts its own background updater (a new agy.exe with a console of its own) every 15 minutes of
    # use: that was the console window flashing on screen (auto_updater.go "Spawned background update process",
    # caught 2026-12-17). Only the lowercase "true" turns it off; the app updates agy itself, hidden (agy_self_update).
    env.setdefault(AGY_NO_AUTO_UPDATE, "true")
    if agent in REGISTRY:
        REGISTRY[agent].child_env(env, _cfg().get(agent) or {})
    return env








async def _run_short(argv: list[str], timeout: float = 15, agent: str = "") -> tuple[int, str]:
    try:
        p = await asyncio.create_subprocess_exec(*argv, stdin=asyncio.subprocess.DEVNULL, stdout=asyncio.subprocess.PIPE,
                                                 stderr=asyncio.subprocess.STDOUT, env=child_env(agent),
                                                 creationflags=0x08000000 if os.name == "nt" else 0)
        out, _ = await asyncio.wait_for(p.communicate(), timeout)
        return p.returncode or 0, out.decode("utf-8", "replace").strip()
    except (OSError, asyncio.TimeoutError) as e:
        return -1, str(e) or "timeout"


_INFLIGHT: dict = {}


async def info(force: bool = False) -> dict:
    """All agents: found or not, path, version, sign-in state (as the program reports it), models."""
    if not force and _CACHE["data"] and time.time() - _CACHE["at"] < 60:
        return _CACHE["data"]
    # The picker refreshes each agent's list on its own (three requests at once): they share one check
    if (task := _INFLIGHT.get("task")) and not task.done():
        return await asyncio.shield(task)
    task = asyncio.ensure_future(_info())
    _INFLIGHT["task"] = task
    return await asyncio.shield(task)


async def _info() -> dict:
    cfg = _cfg()

    async def one(agent: str) -> dict:
        # 2026-12-15: the three programs are asked at the same time (one after another took ~17 s at start)
        path = find(agent)
        row: dict = {"id": agent, "name": NAMES[agent], "found": bool(path), "path": path,
                     **{k: (cfg.get(agent) or {}).get(k, d) for k, d in (("enabled", False), ("model", ""),
                                                                          ("effort", ""))}}
        if path:
            code, ver = await _run_short([path, "--version"])
            row["version"] = ver.splitlines()[-1][:80] if code == 0 and ver else ""
            await REGISTRY[agent].probe(path, row, _run_short)
        return row

    rows = await asyncio.gather(*(one(a) for a in AGENTS))
    out: dict = dict(zip(AGENTS, rows))
    _CACHE.update(at=time.time(), data=out)
    _disk_save(out)
    return out


def _disk_file() -> Path:
    from .config import DATA_DIR
    return DATA_DIR / "external_agents_cache.json"


def _disk_save(data: dict) -> None:
    """The last check on disk: the next start lists the agents at once (2026-12-15: the picker showed no
    subscription agent for the first seconds after start, until the three programs had answered)."""
    try:
        _disk_file().write_text(json.dumps({"at": time.time(), "data": data}), encoding="utf-8")
    except OSError:
        pass


def _disk_load() -> None:
    """Once per process, before the first live check: the last check of the previous run. Its time is kept at 0,
    so the next info() asks the programs again (the background check at start does)."""
    if _CACHE.get("disk_tried"):
        return
    _CACHE["disk_tried"] = True
    try:
        data = json.loads(_disk_file().read_text(encoding="utf-8")).get("data")
        if isinstance(data, dict) and not _CACHE["data"]:
            _CACHE.update(data={a: r for a, r in data.items() if a in AGENTS and isinstance(r, dict)}, at=0.0)
    except (OSError, ValueError, AttributeError):
        pass


def _invalidate() -> None:
    """A sign-in or sign-out changed the state: the memory and the disk copy are dropped, asked again."""
    _CACHE["data"] = None
    _CACHE["disk_tried"] = True
    try:
        _disk_file().unlink(missing_ok=True)
    except OSError:
        pass


def enabled() -> list[str]:
    cfg = _cfg()
    return [a for a in AGENTS if (cfg.get(a) or {}).get("enabled") and find(a)]


_NAMED = re.compile(r"\b(" + "|".join(ad.named for ad in REGISTRY.values() if ad.named) + r")\b", re.I)


def named_in(text: str) -> bool:
    """The request names one of the subscription agents (the external group opens without a need_tools round)."""
    return bool(_NAMED.search(text or ""))


def prompt_section() -> str:
    """What every app model (local or cloud) is told about the subscription agents the user switched on: which ones,
    where the program is, its model, and how to reach it. Empty when none is on. Built from the settings and the
    last check only (no program is started here), so the text stays the same between requests."""
    on = enabled()
    if not on:
        return ""
    cfg, seen = _cfg(), cached()
    lines = []
    for a in on:
        row, c = seen.get(a) or {}, cfg.get(a) or {}
        bits = [f"path {find(a)}"]
        if row.get("version"):
            bits.append(f"version {row['version']}")
        bits.append(f"model {c.get('model') or row.get('default_model') or 'its default'}")
        if row.get("signed_in") is False:
            bits.append("NOT signed in (the user signs in under Settings > Providers > Subscription agents)")
        lines.append(f"- {a} = {NAMES[a]}: " + ", ".join(bits))
    return ("# Subscription agents on this computer (switched on by the user)\n" + "\n".join(lines) + "\n"
            "Reach them with the external_agent tool (agent=codex|claude|agy, mode=read or write, wait=false for "
            "background work): it runs the program in the task folder on the user's own subscription and returns its "
            "answer. Use one when the user asks for it by name, for a second opinion / review, or for a part of the "
            "work you hand off. Do not start these programs with run yourself (no login, no interactive screen) - "
            "external_agent sets the right flags, approvals and output capture.")


def build(agent: str, prompt: str, cwd: str, write: bool, model: str = "", effort: str = "",
          out_file: str = "", structured: bool = False, bridge=None) -> list[str]:
    """The command line for one non-interactive run. Read-only by default; write lets it edit files in cwd only.
    structured: JSON output with the answer and the token usage (read by the adapter's sub_line).
    bridge: an agent_bridge.Bridge whose tools the run gets as well."""
    cfg = _cfg().get(agent) or {}
    return REGISTRY[agent].sub_argv(find(agent), prompt[:MAX_PROMPT], cwd, write,
                                    (model or cfg.get("model") or "").strip(), (effort or cfg.get("effort") or "").strip(),
                                    out_file, structured, **({"bridge": bridge} if bridge else {}))


def result_text(agent: str, info, out_file: str = "", acc: dict | None = None) -> str:
    """The agent's final answer (what its JSON said, its output tail, or the answer file Codex writes)."""
    return REGISTRY[agent].sub_result(info, out_file, acc)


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
    try:  # a program that writes its answer to a file (Codex -o), else its output
        reply = Path(out_file).read_text(encoding="utf-8", errors="replace").strip()
    except OSError:
        reply = ""
    reply = reply or out.strip()
    shutil.rmtree(tmp, ignore_errors=True)
    ok = code == 0 and "OK" in reply.upper()[:40]
    return {"ok": ok, "ms": ms, "reply": reply[:200], "error": "" if ok else (out[-600:] or f"exit {code}")}


def flatten(messages: list[dict]) -> str:
    """A chat request as one prompt for a program that takes a single prompt (no roles of its own)."""
    parts = []
    for m in messages:
        c = m.get("content")
        if isinstance(c, list):  # content blocks: their text only
            c = "\n".join(str(b.get("text") or "") for b in c if isinstance(b, dict))
        c = str(c or "").strip()
        if not c:
            continue
        role = m.get("role")
        parts.append(c if role == "user" and len(messages) <= 2 else
                     {"system": "[Instructions]", "assistant": "[Your earlier answer]", "tool": "[Tool result]"}
                     .get(role, "[User]") + "\n" + c)
    return "\n\n".join(parts)


async def ask(agent: str, model: str, messages: list[dict], cancel: asyncio.Event | None = None,
              timeout: float = 900) -> dict:
    """One read-only, one-shot answer from Codex CLI / Claude Code / Antigravity CLI for the app's side calls that
    are no chat turn of their own: a workflow drafted from a sentence, a workflow's model step, titles, summaries,
    a helper model, a planner. Before (2026-12-16) these went to the API router, which has no such provider:
    "Unknown provider: claude-code". Runs in an empty temporary folder; returns {"text", "usage"}; raises
    RuntimeError with the program's own message when it fails."""
    path = find(agent)
    if not path:
        raise RuntimeError(f"{NAMES.get(agent, agent)} was not found on this computer")
    ad = REGISTRY[agent]
    tmp = Path(tempfile.mkdtemp(prefix=f"aiiq_ask_{agent}_"))
    out_file = str(tmp / "answer.txt")
    prompt = flatten(messages)
    if len(prompt) > MAX_PROMPT:  # Windows command lines end at 32K characters: the start (instructions) and the end
        prompt = prompt[:MAX_PROMPT // 3] + "\n[...]\n" + prompt[-(MAX_PROMPT * 2 // 3 - 10):]
    argv = build(agent, prompt, str(tmp), False, model, "", out_file, structured=True)
    async with _ASK_SLOTS.setdefault(agent, asyncio.Semaphore(2)):  # a workflow fan-out does not burn the quota at once
        return await _ask_run(agent, ad, argv, tmp, out_file, cancel, timeout)


_ASK_SLOTS: dict[str, asyncio.Semaphore] = {}


async def _ask_run(agent, ad, argv, tmp, out_file, cancel, timeout) -> dict:
    proc = await asyncio.create_subprocess_exec(*argv, stdin=asyncio.subprocess.DEVNULL, stdout=asyncio.subprocess.PIPE,
                                                stderr=asyncio.subprocess.PIPE, cwd=str(tmp), env=child_env(agent),
                                                limit=2 ** 24, creationflags=0x08000000 if os.name == "nt" else 0)
    comm = asyncio.ensure_future(proc.communicate())
    try:
        t_end = time.monotonic() + timeout
        while not comm.done():
            if cancel and cancel.is_set():
                raise asyncio.CancelledError
            if time.monotonic() > t_end:
                raise asyncio.TimeoutError
            await asyncio.wait({comm}, timeout=0.5)
        out, err = comm.result()
    except (asyncio.TimeoutError, asyncio.CancelledError) as e:
        if proc.returncode is None:
            if os.name == "nt":
                subprocess.run(["taskkill", "/PID", str(proc.pid), "/T", "/F"], capture_output=True, creationflags=0x08000000)
            else:
                proc.kill()
        comm.cancel()
        shutil.rmtree(tmp, ignore_errors=True)
        if isinstance(e, asyncio.CancelledError):
            raise
        raise RuntimeError(f"{NAMES[agent]} gave no answer within {int(timeout)} s") from None
    acc: dict = {"text": "", "error": ""}
    lines = []
    for line in out.decode("utf-8", "replace").splitlines():
        lines.append(line)
        ad.sub_line(line.strip(), acc)
    text = ad.sub_result(types.SimpleNamespace(tail=[ln for ln in lines if not ln.startswith("{")]), out_file, acc)
    shutil.rmtree(tmp, ignore_errors=True)
    if acc.get("error") or (proc.returncode and not acc.get("text")):
        why = acc.get("error") or err.decode("utf-8", "replace").strip()[-400:] or f"exit {proc.returncode}"
        raise RuntimeError(f"{NAMES[agent]}: {why}"[:600])
    return {"text": text, "usage": acc.get("usage") or {}}


# ---- As the chat's main model (agents/external_main.py) -------------------------------------------------------------
MAIN_PIDS = {ad.pid: a for a, ad in REGISTRY.items()}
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
    if not _CACHE["data"]:
        _disk_load()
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
        known = REGISTRY[agent].models_known_window(m["id"])
        models.append({"id": m["id"], "name": m.get("name") or m["id"],
                       "context": m.get("context") or seen.get(m["id"]) or known,
                       "tools": True, "vision": True, "thinking": True, "can_think": False, "agent": agent,
                       "efforts": efforts, "effort_via": "api" if efforts else None})
    return {"name": NAMES.get(agent, pid), "local": False, "subscription": True, "models": models, "agent": agent,
            "error": None if models else "not signed in", "code": None if models else "unavailable"}






def main_argv(agent: str, model: str, effort: str, mode: str, cwd: str, bridge, resume: str, system: str) -> list[str]:
    """The command line of one main-model turn (the adapter's; prompt on stdin or after -p, see prompt_via)."""
    return REGISTRY[agent].main_argv(find(agent), model, effort, mode, cwd, bridge, resume, system)


# ---- Sign in / out from the app (Settings > Providers > Subscription agents) ----------------------------------------
# The program's own login runs; the app only shows what it prints (a link, a one-time code) and, for Claude Code, hands
# it the code the user pastes. Passwords are typed on OpenAI's / Anthropic's own page, never in this app.
LOGINS: dict[str, dict] = {}
_URL = re.compile(r"https://\S+")
_ANSI = re.compile(r"\x1b\[[0-9;]*[A-Za-z]")


async def login_start(agent: str, remote: bool, manual: bool = False) -> dict:
    """Starts the program's sign-in. On this computer the browser opens by itself; from a phone or another computer
    (remote control, tunnel, local network) Codex uses a device code and Claude Code a code to paste back.
    manual (2026-12-16): the same code flow on this computer. The programs open their own browser tab through Windows
    (Antigravity: rundll32 url.dll, the BROWSER variable is not read), the app cannot move that tab, and it ended on
    the program's English "Sign-in complete" page; with a code the app opens the link itself and the tab ends on the
    app's own page."""
    remote = remote or manual
    path = find(agent)
    if not path:
        return {"ok": False, "error": "not found"}
    for old in [k for k, v in LOGINS.items() if v["agent"] == agent and v["state"] == "running"]:
        await login_cancel(old)
    ad = REGISTRY[agent]
    argv = ad.login_argv(path, remote)
    env = child_env("")
    if remote:
        env["BROWSER"] = "none"  # the page opens on the user's device, not on this computer
    proc = await asyncio.create_subprocess_exec(*argv, stdin=asyncio.subprocess.PIPE, stdout=asyncio.subprocess.PIPE,
                                                stderr=asyncio.subprocess.STDOUT, env=env,
                                                creationflags=0x08000000 if os.name == "nt" else 0)
    lid = os.urandom(6).hex()
    item = {"id": lid, "agent": agent, "state": "running", "url": "", "code": "",
            "paste": ad.login_paste(remote),
            "remote": remote, "manual": manual, "out": "", "proc": proc, "started": time.time()}
    LOGINS[lid] = item

    async def pump():
        buf = ""
        while chunk := await proc.stdout.read(512):
            buf += _ANSI.sub("", chunk.decode("utf-8", "replace"))
            item["out"] = buf[-4000:]
            if not item["url"] and (m := _URL.search(buf)):
                item["url"] = m.group(0).rstrip(".,)")
            if ad.login_code and not item["code"] and (m := ad.login_code.search(buf)):
                item["code"] = m.group(0)
        code = await proc.wait()
        item["state"] = "done" if code == 0 else ("cancelled" if item["state"] == "cancelling" else "failed")
        _invalidate()  # the sign-in state changed: asked again
        _FOUND.clear()

    item["task"] = asyncio.create_task(pump())
    for _ in range(40):  # the link (and code) usually come within a second or two
        if item["url"] or item["state"] != "running":
            break
        await asyncio.sleep(0.25)
    if item["state"] == "failed" and not remote and not item["url"] and ad.login_fallback(path, child_env("")):
        item["state"] = "console"  # an older program without a sign-in command: its own screen opened
    return {"ok": True, **login_view(lid)}


def login_view(lid: str) -> dict:
    item = LOGINS.get(lid) or {}
    return {k: item.get(k) for k in ("id", "agent", "state", "url", "code", "paste", "remote", "manual")} | (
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
    code, out = await _run_short(REGISTRY[agent].logout_argv(path), 30)
    _invalidate()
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




async def agy_quota() -> dict:
    return await REGISTRY["agy"].quota(_run_short, find)




async def claude_quota() -> dict:
    return await REGISTRY["claude"].quota(_run_short, find)


_SYNCED = {"at": 0.0}


async def sync_quota(claude: bool = False) -> dict:
    """Reads the plans' windows from the programs themselves (Codex logs, `agy usage`; a program whose quota costs a
    request - Claude Code - only when asked) and keeps them in the plan file. At most once a minute without `claude`."""
    if not claude and time.time() - _SYNCED["at"] < 60:
        return plan_load()
    _SYNCED["at"] = time.time()
    # only the agents switched on in Settings (a switched-off one is not shown, so it is not asked either)
    for a, ad in REGISTRY.items():
        if not (claude or not ad.quota_costs_request) or not listed(a):
            continue
        q = await ad.quota(_run_short, find)
        if not q and claude and hasattr(ad, "quota_probe"):  # the Sync button on a program without a free reading
            q = await ad.quota_probe(_run_short, find)
        if q:
            plan_note(a, **q)
    return plan_load()
