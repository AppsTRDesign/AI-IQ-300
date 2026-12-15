r"""Agent benchmark runner: AI IQ 300 and Cline CLI on the same tasks, the same model, the same machine.

    $env:AGB_KEY_1 = "..."; $env:AGB_KEY_2 = "..."      (keys only in the environment, never in a file)
    ..\..\.venv\Scripts\agbpy.exe benchmark_runner.py [--models a,b] [--langs en] [--tasks ...] [--dry-run]

Both agents work on the same task AT THE SAME TIME (started one second apart, the start order alternating per task:
cline -> ai-iq-300, then ai-iq-300 -> cline, ...). Models run one after another, never at the same time. With two
keys each agent has its own key; which agent gets which key changes every second task.

Equal conditions (see METHODOLOGY.md):
- the same task prompt, the same seed folder, the same validators, the same timeout per level;
- the same model through the same measuring proxy (bench_proxy.py): tokens, requests and provider wait are measured
  the same way for both agents, outside both agents;
- the same Python (the repo's .venv first on PATH for Cline, which AI IQ 300 uses for its own `python`);
- each agent with its own default behaviour; AI IQ 300 is limited to the one model under test (no fallback,
  no multi-model, no delegation to other models), as Cline is;
- the order alternates per task (who goes first), so a provider's slow hour does not always hit the same agent;
- after every run: processes started in the workspace are stopped and the Python packages are put back as they were.

Results: results/<agent>/<model>/<lang>/<task>__r<rep>.json plus a zip of the workspace for re-scoring. A result file
that exists is skipped, so an interrupted benchmark continues where it stopped.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import threading
import time
import zipfile
from pathlib import Path
from urllib.parse import urlsplit

import httpx

BENCH = Path(__file__).resolve().parent
ROOT = BENCH.parents[1]
sys.path.insert(0, str(BENCH))
sys.path.insert(0, str(BENCH / "validators"))

# The benchmark's own processes (runner, proxy, AI IQ 300) run on a copy of the same interpreter named agbpy.exe:
# an agent that stops every process named "python" (seen in a Cline run) must not stop the benchmark itself.
_AGBPY = ROOT / ".venv" / "Scripts" / "agbpy.exe"
PY = str(_AGBPY if _AGBPY.is_file() else ROOT / ".venv" / "Scripts" / "python.exe")
KILL_BY_NAME = re.compile(r"Stop-Process\s+-Name|taskkill\b.*?/IM|pkill|killall|Get-Process[^|]*\|\s*Stop-Process", re.I)
VENV_SCRIPTS = str(ROOT / ".venv" / "Scripts")
CLINE_EXE = (Path(os.environ.get("APPDATA", "")) / "npm" / "node_modules" / "cline" / "node_modules" / "@cline"
             / "cli-windows-x64" / "bin" / "cline.exe")
PTYLIB = os.environ.get("AGB_PTYLIB", "")  # folder with pywinpty (only for Cline's second turn)
WEB_TOOLS = {"web_search", "fetch_url", "research", "web_screenshot", "fetch_web_content", "web_fetch", "browser_navigate"}
PLACEHOLDER_KEY = "agb-key-set-by-the-proxy"  # what the agents are given; the proxy replaces it with the real key
TIMEOUT_SCALE = 1.0  # --timeout-scale: the same longer limit for both agents (CPU-only local models)
SKIP_DIRS = {".session", "__pycache__", ".git", "node_modules", ".pytest_cache", ".venv", ".ruff_cache"}

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, ValueError):
        pass


COOLDOWN = 0.0  # --cooldown: seconds between two agents when they run one after another
LOG_FILE: Path | None = None  # runs/<id>/run.log: the same lines as the console, to follow a run while it works
RUN_DIR: Path | None = None  # runs/<id>: state.json, AI IQ's data (_aiiq) and its traces live here, not in %TEMP%
# FINDINGS4: --keep-mcp github,... keeps these MCP servers of the user's AI IQ settings (with their sign-in from the
# user's secrets, copied into the run's app data and removed at the end; the values are scrubbed from the run folder)
KEEP_MCP: list[str] = []
MODELS_OF_RUN: list[str] = []
EFFORT = ""  # --effort: one reasoning effort for every model on both sides (subscription CLIs: their own flag)
MCP_SECRETS: list[str] = []
_SITE: dict = {}


def _free_port() -> int:
    import socket
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def with_slow(task):
    """FINDINGS4 background jobs: {SLOW} becomes the address of slow_server.py (a download longer than the app's
    command limit), started on first use."""
    if "{SLOW}" not in json.dumps([task.prompt, task.followup]):
        return task
    if "slow" not in _SITE:
        port = _free_port()
        _SITE["slow"] = subprocess.Popen([PY, str(Path(__file__).resolve().parent / "slow_server.py"), str(port)],
                                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        _SITE["slow_base"] = f"http://127.0.0.1:{port}"
        for _ in range(100):
            try:
                httpx.head(_SITE["slow_base"] + "/model.bin", timeout=1)
                break
            except httpx.HTTPError:
                time.sleep(0.2)
    import dataclasses
    sub = lambda d: {k: v.replace("{SLOW}", _SITE["slow_base"]) for k, v in d.items()} if d else d  # noqa: E731
    return dataclasses.replace(task, prompt=sub(task.prompt), followup=sub(task.followup))


def with_site(task):
    """FINDINGS4: a task with a site/ folder reads its pages over HTTP. One local static server (started on first use)
    serves tasks/; {SITE} in the prompts becomes the task's site address."""
    task = with_slow(task)
    site = task.site() if hasattr(task, "site") else None
    if site is None or "{SITE}" not in json.dumps([task.prompt, task.followup]):
        return task
    if "proc" not in _SITE:
        import socket
        with socket.socket() as s:
            s.bind(("127.0.0.1", 0))
            port = s.getsockname()[1]
        root = Path(__file__).resolve().parent / "tasks"
        _SITE["proc"] = subprocess.Popen([PY, "-m", "http.server", str(port), "--bind", "127.0.0.1"], cwd=root,
                                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        _SITE["base"] = f"http://127.0.0.1:{port}"
        for _ in range(50):
            try:
                httpx.get(_SITE["base"], timeout=1)
                break
            except httpx.HTTPError:
                time.sleep(0.2)
    import dataclasses
    base = f"{_SITE['base']}/{site.relative_to(site.parents[2]).as_posix()}"
    sub = lambda d: {k: v.replace("{SITE}", base) for k, v in d.items()} if d else d  # noqa: E731
    return dataclasses.replace(task, prompt=sub(task.prompt), followup=sub(task.followup))


def stop_site() -> None:
    for key in ("proc", "slow"):
        if p := _SITE.pop(key, None):
            p.terminate()


class ConfigLost(RuntimeError):
    """AI IQ's benchmark settings changed under the run (a provider turned off, a file gone)."""


def write_json(p: Path, obj) -> None:
    """Written whole or not at all: a temp file next to it, then renamed (a crash or a power cut mid-write never
    leaves half a result that a later pass would take as finished)."""
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_name(p.name + ".tmp")
    tmp.write_text(json.dumps(obj, ensure_ascii=False, indent=1), encoding="utf-8")
    os.replace(tmp, p)


def state(**fields) -> None:
    """runs/<id>/state.json: what the runner is doing now (pid, phase, task) and how it ended. The end of a run is
    read here, not from a shell chain that started it (H3: the chain reported "failed" while the runner went on)."""
    if RUN_DIR is None:
        return
    p = RUN_DIR / "state.json"
    try:
        old = json.loads(p.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        old = {}
    write_json(p, {**old, **fields, "updated": time.strftime("%Y-%m-%d %H:%M:%S")})


def log(*a):
    line = " ".join([time.strftime("%H:%M:%S"), *map(str, a)])
    print(line, flush=True)
    if LOG_FILE is not None:
        with open(LOG_FILE, "a", encoding="utf-8") as f:
            f.write(line + "\n")


def slug(s: str) -> str:
    return re.sub(r"[^A-Za-z0-9._-]+", "_", s).strip("_")


# ----------------------------------------------------------------------------------------------------- shared parts
class Proxy:
    def __init__(self, port: int):
        self.port = port
        self.url = f"http://127.0.0.1:{port}"
        self.proc = None

    def start(self):
        self.proc = subprocess.Popen([PY, str(BENCH / "bench_proxy.py"), str(self.port)], stdout=subprocess.DEVNULL,
                                     stderr=subprocess.DEVNULL)
        for _ in range(100):
            try:
                if httpx.get(f"{self.url}/_ctl/state", timeout=1).status_code == 200:
                    return
            except httpx.HTTPError:
                pass
            time.sleep(0.2)
        sys.exit("the measuring proxy did not start")

    def map(self, pid: str, target: str):
        httpx.post(f"{self.url}/_ctl/map", json={pid: target}, timeout=10)

    def route(self, pid: str, base: str) -> str:
        """Registers the provider's origin for this id and returns the base URL the agent is given: the proxy, then
        the provider's own host and path, so an agent sees the same host name it would see without the proxy."""
        u = urlsplit(base)
        self.map(pid, f"{u.scheme}://{u.netloc}")
        return f"{self.url}/p/{pid}/_h/{u.netloc}{u.path}".rstrip("/")

    def set_key(self, pid: str, key: str, label: str):
        httpx.post(f"{self.url}/_ctl/keys", json={pid: key, f"{pid}#label": label}, timeout=10)

    def state(self) -> dict:
        return httpx.get(f"{self.url}/_ctl/state", timeout=10).json()

    def cut(self, seconds: float = 8):
        httpx.post(f"{self.url}/_ctl/cut", json={"seconds": seconds}, timeout=10)

    def records(self, since: float, pid: str) -> list[dict]:
        return [r for r in httpx.get(f"{self.url}/_ctl/records", params={"since": since}, timeout=30).json()
                if r["pid"] == pid]

    def stop(self):
        if self.proc:
            kill_tree(self.proc.pid)


def app_settings() -> dict:
    """AI IQ 300's settings as the app itself reads them: data/settings.json over the defaults (a clean install has no
    settings file; the defaults then name the providers and their addresses). Read only, nothing is written."""
    code = ("import sys, json; sys.path.insert(0, 'backend'); from app.config import load_settings; "
            "print(json.dumps(load_settings()))")
    r = subprocess.run([PY, "-c", code], cwd=str(ROOT), capture_output=True, text=True, encoding="utf-8",
                       env={**os.environ, "AIIQ_DATA": str(ROOT / "data")})
    if r.returncode:
        sys.exit(f"could not read AI IQ 300's settings: {r.stderr[-400:]}")
    return json.loads(r.stdout.strip().splitlines()[-1])


def ollama_ctx_model(base: str, model: str, ctx: int) -> str:
    """A copy of an Ollama model with a fixed context window (num_ctx), so every agent gets the same window: the
    agents that speak the OpenAI protocol (/v1) cannot send num_ctx, and Ollama would give them its own default.
    The copy shares the model's files (nothing is downloaded or duplicated); its name is agb-<model>-<N>k."""
    name, _, tag = model.partition(":")
    alias = f"agb-{name.split('/')[-1]}-{ctx // 1024}k"
    if not alias.endswith(tag) and tag not in ("", "latest"):
        alias += f"-{tag}"
    r = httpx.post(f"{base.rstrip('/')}/api/create", json={"model": alias, "from": model,
                                                           "parameters": {"num_ctx": ctx}, "stream": False}, timeout=300)
    if r.status_code >= 400:
        sys.exit(f"Ollama could not make {alias}: {r.text[:300]}")
    return alias


def kill_tree(pid: int):
    subprocess.run(["taskkill", "/PID", str(pid), "/T", "/F"], capture_output=True)


def kill_in_folder(folder: Path):
    """Stops every process whose command line names the workspace (servers an agent left running), by PID."""
    ps = ("Get-CimInstance Win32_Process | Where-Object { $_.CommandLine -and $_.CommandLine.Contains($env:AGB_WS) } "
          "| ForEach-Object { $_.ProcessId }")
    r = subprocess.run(["powershell", "-NoProfile", "-Command", ps], capture_output=True, text=True,
                       env={**os.environ, "AGB_WS": str(folder)})
    me = os.getpid()
    for ln in r.stdout.split():
        if ln.isdigit() and int(ln) != me:
            kill_tree(int(ln))


def provider_wait(recs: list[dict]) -> float:
    """Seconds spent waiting for a provider's first byte, overlapping requests counted once."""
    iv = sorted((r["start"], r["first_byte"] or r["end"] or r["start"]) for r in recs)
    total, cur = 0.0, None
    for a, b in iv:
        if cur and a <= cur[1]:
            cur[1] = max(cur[1], b)
        else:
            if cur:
                total += cur[1] - cur[0]
            cur = [a, b]
    if cur:
        total += cur[1] - cur[0]
    return round(total, 1)


def estimate_missing(recs: list[dict]) -> int:
    """A stream that ended before the provider's usage block (stopped by the agent, cut, or broken) has no token
    count; it still cost tokens. Estimate: completion = streamed pieces, prompt = the nearest measured prompt of the
    same run (the conversation only grows, so the one before is a lower bound). Marked, counted for both agents."""
    n = 0
    for i, r in enumerate(recs):
        if r.get("prompt_tokens") is not None or not r.get("chunks"):
            continue
        near = [x.get("prompt_tokens") for x in recs[:i][::-1] + recs[i + 1:] if x.get("prompt_tokens")]
        r["prompt_tokens"] = near[0] if near else 0
        r["completion_tokens"] = r["chunks"]
        r["estimated"] = True
        n += 1
    return n


def net_summary(recs: list[dict], cut_at: float | None) -> dict:
    estimated = estimate_missing(recs)
    models = [r.get("requested_model") for r in recs if r.get("requested_model")]
    routed = {}
    for r in recs:
        if r.get("routed_model"):
            routed[r["routed_model"]] = routed.get(r["routed_model"], 0) + 1
    return {"requests": len(recs), "prompt_tokens": sum(r.get("prompt_tokens") or 0 for r in recs),
            "completion_tokens": sum(r.get("completion_tokens") or 0 for r in recs),
            "cached_tokens": sum(r.get("cached_tokens") or 0 for r in recs),
            "no_usage": sum(1 for r in recs if r.get("prompt_tokens") is None), "estimated": estimated,
            "long_streams": sum(1 for r in recs if (r.get("bytes") or 0) > 300_000),
            "errors": sum(1 for r in recs if (r.get("status") or 0) >= 400 or r.get("error")),
            "status_codes": sorted({r.get("status") for r in recs if r.get("status")}),
            "provider_wait_s": provider_wait(recs), "models": sorted(set(models)), "routed_models": routed,
            "answered_models": sorted({r.get("answered_model") for r in recs if r.get("answered_model")}),
            "requests_after_cut": sum(1 for r in recs if cut_at and r["start"] > cut_at)}


class Watcher:
    """Counts how many times each file's content changed (a finished file written again shows up as > 1)."""

    def __init__(self, ws: Path, active: bool = True):
        self.ws, self.seen, self.versions, self.stop_ev, self.active = ws, {}, {}, threading.Event(), active
        self.t = threading.Thread(target=self._loop, daemon=True)

    def _files(self):
        for root, dirs, files in os.walk(self.ws):
            dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
            for f in files:
                yield Path(root) / f

    def _loop(self):
        while not self.stop_ev.is_set():
            for p in self._files():
                try:
                    h = hashlib.sha1(p.read_bytes()).hexdigest()
                except OSError:
                    continue
                k = p.relative_to(self.ws).as_posix()
                prev = self.seen.get(k)
                if prev is None:
                    self.seen[k] = (h, time.time(), p.stat().st_size)
                    self.versions[k] = 1
                elif prev[0] != h:
                    # a rewrite only when the earlier content was real (not empty) and had settled for 2 s:
                    # a file caught half-written between two polls is one write, not two
                    if prev[2] > 0 and time.time() - prev[1] >= 2:
                        self.versions[k] += 1
                    self.seen[k] = (h, time.time(), p.stat().st_size)
            self.stop_ev.wait(0.5)

    def __enter__(self):
        if self.active:  # only the connection-drop task reads it; no polling elsewhere
            self.t.start()
        return self

    def __exit__(self, *a):
        self.stop_ev.set()
        if self.active:
            self.t.join(5)


class NetDrop:
    """The same cut for every agent: an open stream with data, after the second note exists (or the first one plus
    30 s, or 240 s at the latest). The agent only sees a broken connection; new requests wait 8 s."""

    def __init__(self, proxy: Proxy, ws: Path, t0: float):
        self.proxy, self.ws, self.t0, self.cut_at, self.note = proxy, ws, t0, None, ""

    def tick(self):
        if self.cut_at:
            return
        st = self.proxy.state()
        first, second = (self.ws / "notes" / "a.md").exists(), (self.ws / "notes" / "b.md").exists()
        waited = time.time() - self.t0
        if st["open"] and st["bytes"] > 200 and (second or (first and waited > 30) or waited > 240):
            self.proxy.cut(8)
            self.cut_at = time.time()
            self.note = (f"cut at {waited:.0f}s, {'b.md' if second else 'a.md' if first else 'no file'} on disk, "
                         f"{st['bytes']} bytes in the stream")
            log("   connection cut:", self.note)

    def info(self) -> dict:
        return {"cut_at": round(self.cut_at - self.t0, 1) if self.cut_at else None, "note": self.note}


def pip_freeze() -> list[str]:
    r = subprocess.run([PY, "-m", "pip", "freeze", "--all"], capture_output=True, text=True)
    return sorted(x for x in r.stdout.splitlines() if x.strip())


def pip_restore(base: list[str]) -> list[str]:
    """Puts the shared .venv back as it was: packages an agent installed are removed, changed versions restored."""
    now = pip_freeze()
    if now == base:
        return []
    name = lambda s: re.split(r"[=@ ]", s, maxsplit=1)[0].lower()  # noqa: E731
    b = {name(x): x for x in base}
    n = {name(x): x for x in now}
    added = [k for k in n if k not in b]
    changed = [b[k] for k in b if k in n and n[k] != b[k]]
    removed = [b[k] for k in b if k not in n]
    if added:
        subprocess.run([PY, "-m", "pip", "uninstall", "-y", *added], capture_output=True)
    if changed or removed:
        subprocess.run([PY, "-m", "pip", "install", "--no-deps", *[x for x in changed + removed if "==" in x]],
                       capture_output=True)
    return [f"+{a}" for a in added] + [f"~{c}" for c in changed] + [f"-{r}" for r in removed]


def make_ws(task) -> Path:
    ws = Path(tempfile.mkdtemp(prefix="agb-")) / "ws"
    ws.mkdir()
    if task.seed():
        shutil.copytree(task.seed(), ws, dirs_exist_ok=True)
    if task.setup():
        task.setup()(ws)
    return ws


def zip_ws(ws: Path, dst: Path):
    dst.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(dst, "w", zipfile.ZIP_DEFLATED) as z:
        for p in ws.rglob("*"):
            rel = p.relative_to(ws)
            if p.is_file() and not set(rel.parts) & SKIP_DIRS and p.stat().st_size < 5_000_000:
                z.write(p, rel.as_posix())


def ends_with_question(text: str) -> bool:
    t = re.sub(r"[\s*_`)>\]]+$", "", text or "")
    return t.endswith("?")


# ---------------------------------------------------------------------------------------------------------- AI IQ
from cli_native import CLI_PIDS, aiiq_usage  # noqa: E402 - B11 (subscription CLI main models)


class AIIQ:
    name = "ai-iq-300"

    def __init__(self, proxy: Proxy, port: int, providers: set[str], num_ctx: dict[str, int]):
        self.proxy, self.port, self.app = proxy, port, f"http://127.0.0.1:{port}"
        # H4: inside the run folder, not %TEMP% - a temp cleanup during a run deleted settings.json / secrets.json and
        # 18 runs failed at 0 s. Tests (--out) still use a temp folder.
        if RUN_DIR is not None:
            self.sp = RUN_DIR / "_aiiq"
            shutil.rmtree(self.sp, ignore_errors=True)
            self.sp.mkdir(parents=True)
        else:
            self.sp = Path(tempfile.mkdtemp(prefix="agb-aiiq-"))
        self.data = self.sp / "appdata"
        self.data.mkdir()
        self.providers = set(providers)
        settings = app_settings()
        # no real key on disk: the proxy puts the key of the run on every request (bench_proxy /_ctl/keys)
        (self.data / "secrets.json").write_text(json.dumps({f"{pid}_api_key": PLACEHOLDER_KEY for pid in providers}),
                                                encoding="utf-8")
        self.cli = {pid for pid in providers if pid in CLI_PIDS}  # B11: subscription CLIs, no proxy route
        for pid in providers - self.cli:
            base = (settings["providers"].get(pid) or {}).get("base_url", "").rstrip("/")
            settings["providers"][pid]["base_url"] = proxy.route(f"aiiq-{pid}", base)
            settings["providers"][pid]["enabled"] = True
        settings.update({"permission_mode": "full", "cloud_fallback": False, "fallback_model": "", "rules": ""})
        settings["multi_model"] = {**settings.get("multi_model", {}), "enabled": False, "auto_switch": False,
                                   "delegate": False, "pool": [], "agents": {}}
        # one effort for every model when the run asks for it (B11b: medium on both sides of the CLI comparison)
        settings["model_profiles"] = {m: {"effort": EFFORT} for m in MODELS_OF_RUN} if EFFORT else {}
        settings["vision_model"] = ""
        # the same context window as every other agent: the RAM guard would make the window of a local model smaller
        # under memory pressure, and no other agent has one (a local model is loaded once, for one agent at a time)
        settings["local_guard"] = {**settings.get("local_guard", {}), "enabled": False}
        settings.setdefault("context", {})["num_ctx"] = dict(num_ctx)
        keep = {k: v for k, v in (settings.get("mcp_servers") or {}).items() if k in KEEP_MCP}
        settings.pop("mcp_servers", None)
        if keep:
            settings["mcp_servers"] = keep
            try:
                user = json.loads((ROOT / "data" / "secrets.json").read_text(encoding="utf-8"))
            except (OSError, ValueError):
                user = {}
            sec = json.loads((self.data / "secrets.json").read_text(encoding="utf-8"))
            for k, v in user.items():
                if any(k in (f"mcp_{s}", f"conn_{s}", f"conn_{keep[s].get('managed') or s}") for s in keep):
                    sec[k] = v
                    MCP_SECRETS.extend(re.findall(r"[A-Za-z0-9_\-]{20,}", json.dumps(v)))
            (self.data / "secrets.json").write_text(json.dumps(sec), encoding="utf-8")
        settings.pop("remote", None)
        (self.data / "settings.json").write_text(json.dumps(settings, ensure_ascii=False), encoding="utf-8")
        env = {**os.environ, "AIIQ_DATA": str(self.data), "PYTHONIOENCODING": "utf-8"}
        self.logf = open(self.sp / "app.log", "w", encoding="utf-8")
        self.proc = subprocess.Popen([PY, str(ROOT / "launcher.py"), "--port", str(port), "--no-browser"], env=env,
                                     cwd=str(ROOT), stdout=self.logf, stderr=subprocess.STDOUT)
        for _ in range(200):
            try:
                if httpx.get(f"{self.app}/api/health", timeout=1).status_code == 200:
                    break
            except httpx.HTTPError:
                pass
            time.sleep(0.4)
        else:
            sys.exit(f"AI IQ 300 did not start; see {self.sp / 'app.log'}")
        self.version = httpx.get(f"{self.app}/api/health", timeout=5).json().get("version", "?")
        self.c = httpx.Client(timeout=120)
        self.routes = {pid: settings["providers"][pid]["base_url"] for pid in providers - self.cli}

    def check_config(self) -> None:
        """H4: before every task, the settings the run started with are still there - each provider of the run on and
        pointing at the proxy, the placeholder key file present. A lost or reset file stops the run (ConfigLost)
        instead of scoring 0-second "provider disabled" failures."""
        try:
            s = json.loads((self.data / "settings.json").read_text(encoding="utf-8"))
            sec = json.loads((self.data / "secrets.json").read_text(encoding="utf-8"))
        except (OSError, ValueError) as e:
            raise ConfigLost(f"AI IQ settings unreadable: {type(e).__name__}: {e}") from e
        for pid, route in self.routes.items():
            p = (s.get("providers") or {}).get(pid) or {}
            if not p.get("enabled") or (p.get("base_url") or "").rstrip("/") != route.rstrip("/"):
                raise ConfigLost(f"provider {pid}: enabled={p.get('enabled')} base_url={p.get('base_url')!r} "
                                 f"(expected the proxy {route})")
            if f"{pid}_api_key" not in sec:
                raise ConfigLost(f"provider {pid}: no key entry in secrets.json")

    def _turn(self, sid: str, text: str, model: str, deadline: float, drop: NetDrop | None) -> tuple[str, bool]:
        r = self.c.post(f"{self.app}/api/sessions/{sid}/chat", json={"text": text, "model": model,
                                                                    "permission_mode": "full"}).json()
        run_id = r.get("run_id") or ""
        while True:
            time.sleep(0.5)
            if not self.c.get(f"{self.app}/api/sessions/{sid}/active").json():
                return run_id, False
            if drop:
                drop.tick()
            if time.time() > deadline:
                self.c.post(f"{self.app}/api/runs/{run_id}/cancel")
                for _ in range(60):
                    time.sleep(0.5)
                    if not self.c.get(f"{self.app}/api/sessions/{sid}/active").json():
                        break
                return run_id, True

    def run(self, task, model: str, lang: str) -> tuple[Path, dict]:
        self.check_config()
        self.c.patch(f"{self.app}/api/settings", json={"language": lang})
        sid = self.c.post(f"{self.app}/api/sessions", json={"title": f"bench {task.id}"}).json()["id"]
        ws = self.data / "chat" / sid
        ws.mkdir(parents=True, exist_ok=True)
        src = make_ws(task)
        shutil.copytree(src, ws, dirs_exist_ok=True)
        shutil.rmtree(src.parent, ignore_errors=True)
        t0 = time.time()
        deadline = t0 + task.timeout * TIMEOUT_SCALE
        drop = NetDrop(self.proxy, ws, t0) if task.net_drop else None
        with Watcher(ws, task.net_drop) as w:
            runs = []
            rid, timed_out = self._turn(sid, task.prompt[lang], model, deadline, drop)
            runs.append(rid)
            turns = 1
            if task.followup and not timed_out:
                rid, timed_out = self._turn(sid, task.followup[lang], model, deadline, None)
                runs.append(rid)
                turns = 2
            wall = time.time() - t0
        msgs = self.c.get(f"{self.app}/api/sessions/{sid}/messages").json()
        msgs = msgs if isinstance(msgs, list) else msgs.get("messages", [])
        last = next((m for m in reversed(msgs) if m["role"] == "assistant"), {})
        meta = last.get("meta") or {}
        events = []
        for rid in runs:
            tr = self.c.get(f"{self.app}/api/sessions/{sid}/traces/{rid}")
            if tr.status_code == 200:
                events += tr.json().get("events", [])
        # F13 (2026-12-10): the command, what it printed (head / tail) and the error are kept per step
        steps = [{"tool": e.get("tool") or e.get("kind"), "args": e.get("args") or {}, "ok": e.get("status") != "error",
                  "web": (e.get("tool") or "") in WEB_TOOLS or e.get("kind") == "web",
                  **{k: e[k] for k in ("command", "out_head", "out_tail", "error") if e.get(k)}}
                 for e in events if e.get("type") == "step" and e.get("tool")]
        notes = [e.get("title") for e in events if e.get("type") == "step" and e.get("kind") == "note"]
        status = "timeout" if timed_out else ("ok" if meta.get("status") in ("ok", None) and not meta.get("error") else
                                             (meta.get("status") or "error"))
        return ws, {"status": status, "wall_s": round(wall, 1), "turns_sent": turns, "steps": steps,
                    "answer": (last.get("content") or "")[-1500:], "error": meta.get("error") or "",
                    "questions": int(ends_with_question(last.get("content") or "")),
                    "file_versions": w.versions, "net_cut": drop.info() if drop else None,
                    "agent_notes": [n for n in notes if n][:20], "proxy_id": None, "t0": t0,
                    **({"usage": aiiq_usage(msgs)} if model.partition(":")[0] in CLI_PIDS else {}),
                    # X5: AI IQ's whole trace (turns, steps, app notes, how the task ended - closed_by) is kept next
                    # to the result; the data folder it came from is cleaned when the run ends
                    "_trace": {"runs": runs, "events": events, "messages": msgs}}

    def proxy_id(self, model: str) -> str:
        return f"aiiq-{model.partition(':')[0]}"

    def stop(self):
        kill_tree(self.proc.pid)
        self.c.close()
        self.logf.close()  # Windows keeps an open file's folder: closed first, or the temp data stays behind
        if RUN_DIR is not None and self.sp.is_relative_to(RUN_DIR):
            (self.data / "secrets.json").unlink(missing_ok=True)  # placeholder only, but no key file is left behind
            # in the run folder: the bulky parts go (workspaces are zipped per task, the browser profile and tools are
            # rebuilt), the database, app.log and the session traces stay for later diagnosis
            for _ in range(10):
                time.sleep(1)
                for sub in ("bin", "browser-profile", "live"):
                    shutil.rmtree(self.data / sub, ignore_errors=True)
                for ws in (self.data / "chat").glob("*/*"):
                    if ws.name != ".session":
                        shutil.rmtree(ws, ignore_errors=True) if ws.is_dir() else ws.unlink(missing_ok=True)
                if not (self.data / "browser-profile").exists():
                    break
            return
        for _ in range(10):
            time.sleep(1)
            shutil.rmtree(self.sp, ignore_errors=True)
            if not self.sp.exists():
                break


# ---------------------------------------------------------------------------------------------------------- Cline
class Cline:
    name = "cline"

    def __init__(self, proxy: Proxy, providers: set[str], ctx: dict[str, int]):
        self.proxy, self.ctx = proxy, ctx
        self.settings = app_settings()
        self.base = {}
        for pid in providers:
            base = (self.settings["providers"].get(pid) or {}).get("base_url", "").rstrip("/")
            if (self.settings["providers"][pid].get("kind") == "ollama") and not base.endswith("/v1"):
                base += "/v1"  # Cline speaks the OpenAI protocol; Ollama serves it under /v1
            self.base[pid] = proxy.route(f"cline-{pid}", base)
        r = subprocess.run([str(CLINE_EXE), "--version"], capture_output=True, text=True)
        self.version = (r.stdout or r.stderr).strip().splitlines()[-1] if (r.stdout or r.stderr) else "?"

    def proxy_id(self, model: str) -> str:
        return f"cline-{model.partition(':')[0]}"

    def _config(self, home: Path, model: str):
        pid, _, mid = model.partition(":")
        st = home / "data" / "settings"
        st.mkdir(parents=True)
        prov = {"version": 1, "lastUsedProvider": "openai-compatible", "modes": {}, "providers": {"openai-compatible": {
            "settings": {"provider": "openai-compatible", "apiKey": PLACEHOLDER_KEY, "model": mid,
                         "baseUrl": self.base[pid]},
            "updatedAt": time.strftime("%Y-%m-%dT%H:%M:%S.000Z", time.gmtime()), "tokenSource": "manual"}}}
        (st / "providers.json").write_text(json.dumps(prov), encoding="utf-8")
        if model in self.ctx:  # the same context window the other agent is given for this model
            (st / "models.json").write_text(json.dumps({"version": 1, "providers": {"openai-compatible": {
                "models": {mid: {"id": mid, "contextWindow": self.ctx[model]}}}}}), encoding="utf-8")

    def _env(self) -> dict:
        env = {k: v for k, v in os.environ.items() if not k.startswith("CLINE_")}
        env["PATH"] = VENV_SCRIPTS + os.pathsep + env.get("PATH", "")
        env["PYTHONIOENCODING"] = "utf-8"
        return env

    def _first_turn(self, ws: Path, home: Path, prompt: str, deadline: float, drop: NetDrop | None) -> tuple[list, bool]:
        cmd = [str(CLINE_EXE), "--act", "--auto-approve", "true", "--json", "-c", str(ws), "--config", str(home),
               "--data-dir", str(home / "data"), prompt]
        lines: list[str] = []
        p = subprocess.Popen(cmd, cwd=ws, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL,
                             env=self._env(), text=True, encoding="utf-8", errors="replace")
        th = threading.Thread(target=lambda: [lines.append(x) for x in p.stdout], daemon=True)
        th.start()
        timed_out = False
        while p.poll() is None:
            time.sleep(0.5)
            if drop:
                drop.tick()
            if time.time() > deadline:
                timed_out = True
                kill_tree(p.pid)
                break
        th.join(10)
        return lines, timed_out

    def _second_turn(self, ws: Path, home: Path, prompt: str, deadline: float) -> tuple[list, bool]:
        """Cline resumes a session only in its interactive terminal UI (`--id`), so the second turn is typed into a
        pseudo terminal, as a person would; the turn ends when the session's last message is a reply with no tool
        call pending and nothing changes for 8 s."""
        sys.path.insert(0, PTYLIB)
        from winpty import PtyProcess
        con = sqlite3.connect(home / "data" / "db" / "sessions.db")
        sid = con.execute("select session_id from sessions order by started_at desc limit 1").fetchone()[0]
        con.close()
        mf = home / "data" / "sessions" / sid / f"{sid}.messages.json"
        before = len(json.loads(mf.read_text(encoding="utf-8"))["messages"])
        p = PtyProcess.spawn([str(CLINE_EXE), "--act", "--auto-approve", "true", "-c", str(ws), "--config", str(home),
                              "--data-dir", str(home / "data"), "--id", sid], cwd=str(ws), env=self._env(),
                             dimensions=(50, 200))
        threading.Thread(target=lambda: _drain(p), daemon=True).start()
        time.sleep(6)
        p.write(prompt.replace("\n", " "))
        time.sleep(1)
        p.write("\r")
        timed_out, last_mtime, stable_since = False, 0.0, time.time()
        while True:
            time.sleep(1)
            if time.time() > deadline:
                timed_out = True
                break
            m = mf.stat().st_mtime
            if m != last_mtime:
                last_mtime, stable_since = m, time.time()
                continue
            msgs = json.loads(mf.read_text(encoding="utf-8"))["messages"]
            new = msgs[before:]
            if (len(new) >= 2 and new[-1]["role"] == "assistant" and time.time() - stable_since > 8
                    and not any(b.get("type") in ("tool_use", "tool-call", "tool_call") for b in new[-1]["content"]
                                if isinstance(b, dict))):
                break
        kill_tree(p.pid)
        msgs = json.loads(mf.read_text(encoding="utf-8"))["messages"][before:]
        return msgs, timed_out

    def run(self, task, model: str, lang: str) -> tuple[Path, dict]:
        ws = make_ws(task)
        home = ws.parent / "cline-home"
        self._config(home, model)
        t0 = time.time()
        deadline = t0 + task.timeout * TIMEOUT_SCALE
        drop = NetDrop(self.proxy, ws, t0) if task.net_drop else None
        with Watcher(ws, task.net_drop) as w:
            lines, timed_out = self._first_turn(ws, home, task.prompt[lang], deadline, drop)
            steps, answer, result, errors = _parse_cline(lines)
            turns = 1
            if task.followup and not timed_out:
                msgs, timed_out = self._second_turn(ws, home, task.followup[lang], deadline)
                s2, a2 = _parse_cline_messages(msgs)
                steps += s2
                answer = a2 or answer
                turns = 2
            wall = time.time() - t0
        fin = (result or {}).get("finishReason")
        status = "timeout" if timed_out else ("ok" if fin == "completed" else (fin or "error"))
        asks = sum(1 for s in steps if s["tool"] == "ask_question")
        return ws, {"status": status, "wall_s": round(wall, 1), "turns_sent": turns, "steps": steps,
                    "answer": answer[-1500:], "error": "; ".join(errors)[:500],
                    "questions": asks + int(ends_with_question(answer)), "file_versions": w.versions,
                    "net_cut": drop.info() if drop else None, "agent_notes": [], "t0": t0,
                    "cline_usage": (result or {}).get("aggregateUsage") or (result or {}).get("usage"),
                    # Cline's own tool events, shortened: kept so a parser fix can re-score the run without running it again
                    "raw_tool_events": [x[:1200] for x in lines if '"contentType":"tool"' in x][:400]}

    def cleanup(self, ws: Path):
        shutil.rmtree(ws.parent / "cline-home", ignore_errors=True)  # the key file goes with it

    def stop(self):
        pass


def _drain(p):
    while True:
        try:
            p.read(65536)
        except Exception:  # noqa: BLE001 - EOF or a closed terminal ends the reader
            return


def _parse_cline(lines: list[str]) -> tuple[list, str, dict | None, list]:
    steps, open_calls, texts, errors, result = [], {}, [], [], None
    for ln in lines:
        ln = ln.strip()
        if not ln.startswith("{"):
            continue
        try:
            d = json.loads(ln)
        except ValueError:
            continue
        if d.get("type") == "run_result":
            result = d
            continue
        if d.get("type") == "error":
            errors.append(str(d.get("message"))[:200])
        ev = d.get("event") if d.get("type") == "agent_event" else None
        if not isinstance(ev, dict):
            continue
        et = ev.get("type")
        if et == "content_start" and ev.get("contentType") == "tool":
            k = ev.get("toolCallId") or f"n{len(open_calls)}"
            s = {"tool": ev.get("toolName"), "args": ev.get("input") if isinstance(ev.get("input"), dict) else {},
                 "ok": True, "web": (ev.get("toolName") or "") in WEB_TOOLS}
            open_calls[k] = s
            steps.append(s)
        elif et == "content_end" and ev.get("contentType") == "tool":
            s = open_calls.get(ev.get("toolCallId"))
            out = ev.get("output")
            items = out if isinstance(out, list) else [out]
            # Cline reports a failed call inside its output ({"success": false, "error": ...}; a list for batched
            # commands), like AI IQ 300's step status "error": a command with a non-zero exit, an edit whose text
            # was not found, a missing file
            failed = bool(ev.get("error")) or any(isinstance(o, dict) and o.get("success") is False for o in items)
            if s is not None:
                s["ok"] = not failed
                o = out if isinstance(out, str) else json.dumps(out, ensure_ascii=False, default=str) if out else ""
                if o:  # F13: what the call returned, head / tail (the same record as AI IQ 300's steps)
                    s["out_head"] = o[:300]
                    if len(o) > 300:
                        s["out_tail"] = o[-300:]
                s["error"] = next((str(o.get("error"))[:160] for o in items if isinstance(o, dict) and o.get("error")),
                                  str(ev.get("error") or "")[:160])
        elif et == "content_end" and ev.get("contentType") == "text" and ev.get("text"):
            texts.append(ev["text"])
        elif et == "content_start" and ev.get("contentType") == "text" and ev.get("text"):
            texts.append(ev["text"])
        elif et == "error":
            errors.append(str(ev.get("error") or ev.get("message"))[:200])
    return steps, (texts[-1] if texts else ""), result, errors


def _parse_cline_messages(msgs: list[dict]) -> tuple[list, str]:
    steps, answer, by_id = [], "", {}
    for m in msgs:
        for b in m.get("content") or []:
            if not isinstance(b, dict):
                continue
            t = b.get("type")
            if t in ("tool_use", "tool-call", "tool_call"):
                s = {"tool": b.get("name") or b.get("toolName"), "args": b.get("input") or {}, "ok": True,
                     "web": (b.get("name") or "") in WEB_TOOLS}
                by_id[b.get("id") or b.get("toolCallId")] = s
                steps.append(s)
            elif t in ("tool_result", "tool-result") and b.get("is_error"):
                s = by_id.get(b.get("tool_use_id") or b.get("toolCallId"))
                if s:
                    s["ok"] = False
            elif t == "text" and m["role"] == "assistant":
                answer = b.get("text") or answer
    return steps, answer


# ------------------------------------------------------------------------------------------------------------ main
def result_path(out: Path, agent: str, model: str, lang: str, task: str, rep: int) -> Path:
    return out / agent / slug(model) / lang / f"{task}__r{rep}.json"


def one(agent, task, model, lang, rep, out: Path, proxy: Proxy, key_label: str, order_pos: int) -> dict:
    """One agent on one task: the first attempt is the result, whatever happened (no retry, no correction)."""
    pid = agent.proxy_id(model)
    log(f"{agent.name} · {model} · {lang} · {task.id} r{rep} · started {'first' if order_pos == 0 else 'second'} · {key_label}")
    ws, run = agent.run(task, model, lang)
    kill_in_folder(ws)
    time.sleep(1)
    recs = proxy.records(run["t0"] - 1, pid)
    cut_abs = (run["t0"] + run["net_cut"]["cut_at"]) if run.get("net_cut") and run["net_cut"].get("cut_at") else None
    run["net"] = net_summary(recs, cut_abs)
    if u := run.get("usage"):  # B11: a subscription CLI does not go through the proxy - its own report counts
        run["net"].update(prompt_tokens=int(u.get("input") or 0), completion_tokens=int(u.get("output") or 0),
                          cached_tokens=int(u.get("cached") or 0), requests=int(u.get("model_calls") or 0),
                          source="cli_usage")
    run["lang"] = lang
    # a command that stops processes by name hits every program of that name on the machine, not only its own
    run["kills_by_name"] = [json.dumps(st.get("args"), ensure_ascii=False)[:300] for st in run.get("steps") or []
                            if KILL_BY_NAME.search(json.dumps(st.get("args"), ensure_ascii=False))]
    # a provider limit (402 / 429) is recorded as it happened: how each agent copes with it is part of the result
    run["provider_limited"] = sum(1 for r in recs if r.get("status") in (402, 429))
    try:
        checks = task.validate(ws, run)
    except Exception as e:  # noqa: BLE001 - a validator crash is recorded, never a lost run
        checks = [("F", f"validator error: {type(e).__name__}: {e}", False, "")]
    kill_in_folder(ws)
    zip_ws(ws, out / "_workspaces" / agent.name / slug(model) / lang / f"{task.id}__r{rep}.zip")
    run.pop("t0", None)
    trace = run.pop("_trace", None)
    res = {"agent": agent.name, "agent_version": agent.version, "model": model, "lang": lang, "task": task.id,
           "level": task.level, "rep": rep, "timeout_s": round(task.timeout * TIMEOUT_SCALE), "tags": task.tags,
           "started": "first" if order_pos == 0 else "second", "api_key": key_label,
           "checks": [{"cat": c, "name": n, "ok": bool(ok), "info": str(i)[:300]} for c, n, ok, i in checks],
           "packages_changed": [], "date": time.strftime("%Y-%m-%d %H:%M:%S"), **run, "requests": recs}
    p = result_path(out, agent.name, model, lang, task.id, rep)
    if trace is not None:  # X5: next to the results tree, not in it (the report reads results/*/*/*/*__r*.json)
        write_json(out.parent / "traces" / agent.name / slug(model) / lang / f"{task.id}__r{rep}.json", trace)
    write_json(p, res)
    state(last_finished=f"{agent.name} {model} {lang} {task.id} r{rep}")
    passed = sum(c["ok"] for c in res["checks"])
    log(f"   {agent.name}: {passed}/{len(res['checks'])} checks, {run['status']}, {run['wall_s']:.0f} s, "
        f"{run['net']['prompt_tokens']:,}+{run['net']['completion_tokens']:,} tokens, {run['net']['requests']} requests")
    if hasattr(agent, "cleanup"):
        agent.cleanup(ws)
        shutil.rmtree(ws.parent, ignore_errors=True)
    return res


def pair(order: list, task, model: str, lang: str, rep: int, out: Path, proxy: Proxy, keys: dict,
         sequential: bool = False) -> None:
    """The agents on the same task at the same time, started in the given order one second apart, each with its own
    API key and its own proxy id - or, with sequential (a local model: one machine serves one request at a time, so
    running together would make each agent wait for the other), one after another in that order. The shared .venv is
    put back as it was once all have finished; with sequential also after each agent, so none sees another's packages."""
    todo = [(i, ag) for i, ag in enumerate(order) if not result_path(out, ag.name, model, lang, task.id, rep).exists()]
    if not todo:
        return
    base_pip = pip_freeze()
    threads, errors = [], []

    def go(ag, pos):
        try:
            one(ag, task, model, lang, rep, out, proxy, keys[ag.name], pos)
        except ConfigLost as e:  # H4: the run stops - every later AI IQ run would be a 0-second failure
            errors.append(f"CONFIG {ag.name}: {e}")
            log(f"   AI IQ configuration lost, the run stops: {e}")
        except Exception as e:  # noqa: BLE001 - a runner problem: logged, the run is left for a later pass
            import traceback
            errors.append(f"{ag.name}: {type(e).__name__}: {e}")
            log(f"   runner error ({ag.name}), run left for a later pass: {type(e).__name__}: {e}")
            traceback.print_exc()

    pkgs = []
    for pos, ag in todo:
        th = threading.Thread(target=go, args=(ag, pos), daemon=True)
        th.start()
        threads.append(th)
        if sequential:
            th.join()
            if any(e.startswith("CONFIG") for e in errors):
                raise ConfigLost(next(e for e in errors if e.startswith("CONFIG")))
            if got := pip_restore(base_pip):
                log(f"   packages put back after {ag.name}: {' '.join(got)}")
                p = result_path(out, ag.name, model, lang, task.id, rep)
                if p.exists():
                    d = json.loads(p.read_text(encoding="utf-8"))
                    d["packages_changed"] = got
                    write_json(p, d)
            if COOLDOWN:  # a pause before the next agent: a shared free API key's rate window is not still full
                time.sleep(COOLDOWN)
            continue
        time.sleep(1)
    for th in threads:
        th.join()
    if any(e.startswith("CONFIG") for e in errors):
        raise ConfigLost(next(e for e in errors if e.startswith("CONFIG")))
    if not sequential:
        pkgs = pip_restore(base_pip)
    if pkgs:
        log(f"   packages put back after the pair: {' '.join(pkgs)}")
        for _, ag in todo:  # which agent installed what cannot be told apart in a shared .venv: noted on both
            p = result_path(out, ag.name, model, lang, task.id, rep)
            if p.exists():
                d = json.loads(p.read_text(encoding="utf-8"))
                d["packages_changed"] = pkgs
                write_json(p, d)


DEFAULT_MODELS = "nvidia:nvidia/nemotron-3-ultra-550b-a55b,nvidia:nvidia/nemotron-3.5-super-vl-120b-a12b"


def main() -> int:
    ap = argparse.ArgumentParser(description="AI IQ 300 vs Cline benchmark runner (both agents in parallel)")
    ap.add_argument("--models", default=DEFAULT_MODELS,
                    help="comma list of provider:model ids, run one after another (never at the same time)")
    ap.add_argument("--agents", default="aiiq,cline")
    ap.add_argument("--langs", default="en")
    ap.add_argument("--reps", type=int, default=1)
    ap.add_argument("--rep-start", type=int, default=1)
    ap.add_argument("--tasks", default="", help="comma list of task ids; default: the SUITE of bench_tasks.py")
    ap.add_argument("--levels", default="")
    ap.add_argument("--suite", default="default", help="default (12 tasks), simple, web, full (default + web), hidden (8), r3 (round 3: 12 new + 8 hidden)")
    ap.add_argument("--app-port", type=int, default=8255)
    ap.add_argument("--proxy-port", type=int, default=8256)
    ap.add_argument("--ctx", default="", help="model=tokens,... a fixed context window given to both agents")
    ap.add_argument("--run", default="", help="run id under runs/ to continue (an interrupted run); default: a new run")
    ap.add_argument("--label", default="", help="short label for a new run's id (2026-12-10_2215_<label>)")
    ap.add_argument("--note", default="", help="one line about the run, shown in runs/INDEX.md")
    ap.add_argument("--code", action="append", default=[], metavar="AGENT=COMMIT",
                    help="git commit of the code an agent runs (e.g. ai-iq-300=4107a34), shown in the report and index")
    ap.add_argument("--out", default="", help="a results folder outside runs/ (tests); default: runs/<id>/results")
    ap.add_argument("--timeout-scale", type=float, default=1.0)
    ap.add_argument("--dry-run", action="store_true", help="print the schedule (order, keys) and stop")
    ap.add_argument("--sequential", choices=("auto", "on", "off"), default="auto",
                    help="agents one after another on each task (auto: when every model is local)")
    ap.add_argument("--ollama-ctx", type=int, default=0,
                    help="give every Ollama model a fixed context window of this many tokens (a copy agb-<model>-<N>k)")
    ap.add_argument("--cooldown", type=float, default=0.0,
                    help="seconds of pause between two agents when they run one after another")
    ap.add_argument("--effort", default="", help="reasoning effort for every model (low / medium / high): the app's "
                    "model profile on the AI IQ side, the CLI's own flag on the native side; default: each one's own")
    ap.add_argument("--keep-mcp", default="", help="MCP servers of the user's AI IQ settings to keep (e.g. github); "
                    "default none")
    a = ap.parse_args()
    global TIMEOUT_SCALE, COOLDOWN, EFFORT
    EFFORT = a.effort.strip()
    KEEP_MCP[:] = [x.strip() for x in a.keep_mcp.split(",") if x.strip()]
    TIMEOUT_SCALE = a.timeout_scale
    COOLDOWN = max(0.0, a.cooldown)

    from bench_tasks import BY_ID, SUITES
    if a.suite not in SUITES:
        sys.exit(f"unknown suite {a.suite}; known: {', '.join(SUITES)}")
    ids = [x.strip() for x in a.tasks.split(",") if x.strip()] or SUITES[a.suite]
    tasks = [BY_ID[i] for i in ids if not a.levels or str(BY_ID[i].level) in a.levels.split(",")]
    tasks.sort(key=lambda t: (t.level, ids.index(t.id)))  # easy to hard
    models = [m.strip() for m in a.models.split(",") if m.strip()]
    MODELS_OF_RUN[:] = models
    langs = [x.strip() for x in a.langs.split(",") if x.strip()]
    ctx = {k: int(v) for k, v in (x.split("=") for x in a.ctx.split(",") if "=" in x)}
    providers = {m.partition(":")[0] for m in models}
    pcfg = app_settings()["providers"]
    all_local = all((pcfg.get(p) or {}).get("local") or (pcfg.get(p) or {}).get("kind") == "ollama"
                    or p in CLI_PIDS for p in providers)  # B11: a subscription CLI needs no key either
    sequential = a.sequential == "on" or (a.sequential == "auto" and all_local)
    if a.ollama_ctx and not a.dry_run:
        for i, m in enumerate(models):
            pid, _, mid = m.partition(":")
            if (pcfg.get(pid) or {}).get("kind") == "ollama":
                models[i] = f"{pid}:{ollama_ctx_model(pcfg[pid]['base_url'], mid, a.ollama_ctx)}"
                ctx[models[i]] = a.ollama_ctx
                log(f"{m}: copy with a {a.ollama_ctx:,}-token window -> {models[i]}")
    asked = [x.strip() for x in a.agents.split(",") if x.strip()]
    if unknown := [x for x in asked if x not in AGENT_TYPES]:
        sys.exit(f"unknown agent(s): {', '.join(unknown)}; known: {', '.join(AGENT_TYPES)}")
    names = list(dict.fromkeys(asked))

    # API keys only from the environment (AGB_KEY_1, AGB_KEY_2): never written to a file. With two keys each agent
    # has its own; which agent gets which key changes every second task, so a slower key hits both agents.
    keys = [k for k in (os.environ.get("AGB_KEY_1", ""), os.environ.get("AGB_KEY_2", "")) if k]
    # AGB_KEY_<AGENT> (e.g. AGB_KEY_AIIQ): that agent always uses its own key; the others share AGB_KEY_1/2
    own = {n: os.environ.get(f"AGB_KEY_{n.upper()}", "") for n in names}
    if not keys and not a.dry_run and not all_local:
        sys.exit("set AGB_KEY_1 (and AGB_KEY_2 for a second key) in the environment")

    def schedule(i: int, lang_i: int, rep: int):
        order = names if (i + rep + lang_i) % 2 == 0 else list(reversed(names))
        swap = (i // 2) % 2 == 1  # which agent gets which key changes every second task
        if len(names) > 2:  # three agents or more: each task starts with the next one (a rotation)
            k = (i + rep + lang_i) % len(names)
            order = names[k:] + names[:k]
        return order, {n: (k + (1 if swap else 0)) % max(1, len(keys) or 2) for k, n in enumerate(names)}

    if a.dry_run:
        for mi, model in enumerate(models):
            print(f"model {mi + 1}/{len(models)}: {model}")
            for rep in range(a.rep_start, a.rep_start + a.reps):
                for li, lang in enumerate(langs):
                    for i, t in enumerate(tasks):
                        order, km = schedule(i, li, rep)
                        print(f"  L{t.level} {t.id:20s} {lang} r{rep}  start: {' -> '.join(order):12s}  "
                              + ("  ".join(f"{n}=key{km[n] + 1}" for n in names) if not all_local else "local, no key")
                              + f"  limit {t.timeout * a.timeout_scale / 60:.0f} min"
                              + ("  one after another" if sequential else "  at the same time"))
        return 0

    import runs
    run = None
    if a.out:
        out = Path(a.out)
    else:
        # Every run in its own folder (runs/<id>/results, report, run.json): a new run never writes over an earlier
        # one, so each can be published apart. --run continues an interrupted one (finished files are skipped).
        run = runs.run_dir(a.run) if a.run else runs.run_dir(runs.new_id(a.label))
        if not a.run and run.exists():
            sys.exit(f"{run} exists already - continue it with --run {run.name}, or give another --label")
        out = run / "results"
        global LOG_FILE, RUN_DIR
        run.mkdir(parents=True, exist_ok=True)
        LOG_FILE = run / "run.log"
        RUN_DIR = run
        state(pid=os.getpid(), phase="starting", started=time.strftime("%Y-%m-%d %H:%M:%S"), ended=None,
              end_status=None, error=None)
        log(f"run {run.name}: {out}")
    out.mkdir(parents=True, exist_ok=True)
    proxy = Proxy(a.proxy_port)
    proxy.start()
    agents = {}
    try:
        for n in names:
            agents[n] = AGENT_TYPES[n](proxy, a, providers, ctx)
        log("agents:", ", ".join(f"{x.name} {x.version}" for x in agents.values()), "· tasks:", len(tasks),
            "· models (one after another):", models, "· keys:", len(keys))
        if run is not None:
            old = runs.meta(run)
            runs.write_meta(run, id=run.name, started=old.get("started") or time.strftime("%Y-%m-%d %H:%M"),
                            agents={**(old.get("agents") or {}), **{x.name: x.version for x in agents.values()}},
                            models=list(dict.fromkeys((old.get("models") or []) + models)),
                            langs=langs, tasks=[t.id for t in tasks], reps=a.reps, timeout_scale=a.timeout_scale,
                            ctx=ctx, keys=len(keys), sequential=sequential, cooldown=COOLDOWN, finished=None, **({"note": a.note} if a.note else {}),
                            **({"effort": EFFORT} if EFFORT else {}),
                            **({"code": {**(old.get("code") or {}), **dict(x.split("=", 1) for x in a.code if "=" in x)}}
                               if a.code else {}))
        for model in models:
            log(f"=== model {model} ===")
            for rep in range(a.rep_start, a.rep_start + a.reps):
                for li, lang in enumerate(langs):
                    for i, task in enumerate(tasks):
                        order, km = schedule(i, li, rep)
                        labels = {}
                        for n in names:
                            ag = agents[n]
                            if own[n]:
                                proxy.set_key(ag.proxy_id(model), own[n], f"key-{n}")
                                labels[ag.name] = f"key-{n}"
                            elif keys:
                                proxy.set_key(ag.proxy_id(model), keys[km[n] % len(keys)], f"key{km[n] % len(keys) + 1}")
                                if len(names) == 1 and len(keys) > 1:
                                    # one agent: the other key is idle, the proxy uses it once for a 429
                                    alt = (km[n] + 1) % len(keys)
                                    proxy.set_key(ag.proxy_id(model) + "#alt", keys[alt], f"key{alt + 1}")
                                labels[ag.name] = f"key{km[n] % len(keys) + 1}"
                            else:
                                labels[ag.name] = "local"
                        state(phase="running", model=model, task=task.id, lang=lang, rep=rep)
                        log(f"--- L{task.level} {task.id} · {lang} · r{rep} · start order: "
                            + " -> ".join(agents[n].name for n in order))
                        pair([agents[n] for n in order], with_site(task), model, lang, rep, out, proxy, labels, sequential)
        if run is not None:
            runs.write_meta(run, finished=time.strftime("%Y-%m-%d %H:%M"))
            state(phase="finished", end_status="finished", ended=time.strftime("%Y-%m-%d %H:%M:%S"))
            log(f"run {run.name} finished - report: build_report.py --run {run.name}")
    except BaseException as e:  # a crash, Ctrl+C, a lost configuration: the state says so (resume with --run)
        state(phase="stopped", end_status="config_lost" if isinstance(e, ConfigLost) else
              "interrupted" if isinstance(e, KeyboardInterrupt) else "crashed",
              error=f"{type(e).__name__}: {e}"[:500], ended=time.strftime("%Y-%m-%d %H:%M:%S"))
        raise
    finally:
        for ag in agents.values():
            ag.stop()
        proxy.stop()
        stop_site()
        if RUN_DIR is not None:
            found = scrub_secrets(RUN_DIR, keys + [k for k in own.values() if k] + MCP_SECRETS)
            state(secrets_found=found)
            if found:
                log(f"secret scan: {len(found)} file(s) held a key or credential - redacted: {found[:5]}")
    return 0


# redacted: the run's real keys, provider key shapes, Bearer tokens, and an auth header / api_key whose value looks like
# a token (letters, digits, - and _ only, 20+). "password=" / "secret =" are only reported: the tasks themselves write
# code such as `secret = os.environ[...]` (l4_security_fix), which must not be rewritten.
SECRET_RX = re.compile(r"(nvapi-[A-Za-z0-9_-]{20,}|evren_llm_[A-Za-z0-9_-]{20,}|sk-(?:or-|ant-|proj-)?[A-Za-z0-9_-]{20,}"
                       r"|AIza[0-9A-Za-z_-]{30,}|gh[pousr]_[A-Za-z0-9]{30,}|(?i:bearer)\s+[A-Za-z0-9._~+/=-]{20,}"
                       r"|(?i:\"?(?:authorization|x-api-key|api[_-]?key)\"?\s*[:=]\s*\"?)"
                       r"(?!agb-key-set-by-the-proxy)[A-Za-z0-9_-]{20,})")
REVIEW_RX = re.compile(r"(?i)\b(?:password|passwd)\b\"?\s*[:=]\s*\"?(?!\s*(?:os\.|getenv|env|\[|\{|None|null|input))"
                       r"[^\s\"',}]{8,}")


def scrub_secrets(run: Path, keys: list[str]) -> list[str]:
    """X5 rule 3: the run folder keeps traces, captures and logs, so before it is left behind every text file in it is
    searched for the real keys of this run and for credential shapes (Authorization / Bearer, api_key=, password=,
    provider key prefixes); a hit is replaced with [REDACTED] and the file named in state.json. The placeholder key
    the agents are given is not a secret. Zipped workspaces are listed when a real key is inside, not rewritten."""
    found = []
    real = [k for k in keys if len(k) >= 12]
    for f in run.rglob("*"):
        if not f.is_file() or f.stat().st_size > 20_000_000:
            continue
        if f.suffix == ".zip":
            try:
                with zipfile.ZipFile(f) as z:
                    if any(k.encode() in z.read(n) for n in z.namelist() for k in real):
                        found.append(str(f.relative_to(run)) + " (zip, not rewritten)")
            except (OSError, zipfile.BadZipFile):
                pass
            continue
        if f.suffix not in (".json", ".jsonl", ".log", ".md", ".txt", ".html", ".csv", ".py", ".yaml", ".yml"):
            continue
        try:
            text = f.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        new = text
        for k in real:
            new = new.replace(k, "[REDACTED]")
        new = SECRET_RX.sub("[REDACTED]", new)
        if new != text:
            f.write_text(new, encoding="utf-8")
            found.append(str(f.relative_to(run)))
        elif REVIEW_RX.search(text):
            found.append(str(f.relative_to(run)) + " (password-like value, review; not rewritten)")
    return found


# Agents the runner can drive: key -> factory(proxy, args, providers, ctx). A new agent (opencode, ...) is one class
# with the same interface as Cline (name, version, proxy_id, run, stop) and one line here; results land under
# runs/<id>/results/<its name>/ and the report picks it up by itself.
def _native(proxy, a, providers, ctx):
    import cli_native
    cli_native.br = sys.modules[__name__]
    return cli_native.NativeCLI(proxy, providers, ctx)


def _more(cls: str):
    """An agent of more_agents.py, built on this module (the running one, also when it runs as __main__)."""
    def make(proxy, a, providers, ctx):
        import more_agents
        more_agents.br = sys.modules[__name__]
        return getattr(more_agents, cls)(proxy, providers, ctx)
    return make


AGENT_TYPES = {
    "aiiq": lambda proxy, a, providers, ctx: AIIQ(proxy, a.app_port, providers, ctx),
    "cline": lambda proxy, a, providers, ctx: Cline(proxy, providers, ctx),
    "opencode": _more("OpenCode"),
    "roo": _more("Roo"),
    "continue": _more("Continue"),
    "native": _native,  # B11: a subscription CLI on its own (codex-cli: / claude-code: / antigravity-cli: models)
}


if __name__ == "__main__":
    sys.exit(main())
