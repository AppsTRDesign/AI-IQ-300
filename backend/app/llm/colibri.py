"""Colibri engine (experimental): huge mixture-of-experts models that do not fit in RAM.

Colibri (github.com/JustVugg/colibri, Apache-2.0) is a C engine that keeps the dense part of a MoE model in RAM, the
hot experts on the GPU (CUDA / Vulkan builds) and streams cold experts from NVMe. Its `coli serve` launcher puts an
OpenAI-compatible HTTP API in front of the engine:

    COLI_MODEL=<model dir> [COLI_API_KEY=<key>] [RAM_GB=<n>] python coli serve --host 127.0.0.1 --port 8000
        --model-id <id> [--ctx N] [--kv-slots N] [--max-queue N] [--queue-timeout S] [--ngen N]

Releases rename options (2.4.0 has no --no-ui, and --max-tokens became --ngen; one unknown option ends the launcher),
so only options its own `serve --help` lists are passed (serve_options). The model folder may also be a .gguf file:
`coli import` then makes the small model directory that points at it (nothing is copied).

Endpoints used here: GET /health (503 {"status": "restarting"} + Retry-After while the engine restarts), GET /v1/models
(the id clients send and its context_length), POST /v1/chat/completions (SSE, keep-alive comments during long
prefills). Requests go through the ordinary OpenAI provider (kind "openai", base_url http://127.0.0.1:<port>/v1); the
key, when set, is the provider's own API key (Bearer). As a local provider it uses the text tool protocol, so engines
without function calling (Inkling, OLMoE: HTTP 400 for tools) work the same as the others.

This module starts and stops that server from the app (Settings > Providers > Colibri), reads its health, models and
log, and shows the exact command line. It never downloads or converts models (`coli setup` / `coli convert` stay the
user's steps).
"""
from __future__ import annotations

import asyncio
import os
import re
import subprocess
import sys
import time
from pathlib import Path

import httpx

from ..config import DATA_DIR, get_secret, load_settings, save_settings

LOG = DATA_DIR / "colibri.log"
DEFAULTS = {"dir": "", "model_dir": "", "model_id": "colibri", "port": 8000, "ctx": 0, "kv_slots": 1,
            "ram_gb": 0, "max_queue": 0, "queue_timeout": 0, "max_tokens": 0, "python": ""}

_proc: subprocess.Popen | None = None
_started: float = 0.0
_serving: str = ""  # the model id the running server was started with
_ctx: int = 0  # its window
_lock = asyncio.Lock()
_options: dict[tuple, set[str]] = {}  # (launcher, its mtime, python) -> options of `coli serve`


def config() -> dict:
    return {**DEFAULTS, **(load_settings().get("colibri") or {})}


def save(values: dict) -> dict:
    clean: dict = {}
    for k, v in (values or {}).items():
        if k not in DEFAULTS:
            continue
        if isinstance(DEFAULTS[k], int):
            try:
                v = max(0, int(v or 0))
            except (TypeError, ValueError):
                raise ValueError(f"{k} must be a number")
            if k == "port" and not 1 <= v <= 65535:
                raise ValueError("port must be 1-65535")
            if k == "kv_slots" and v and not 1 <= v <= 16:
                raise ValueError("kv_slots must be 1-16")
        else:
            v = str(v or "").strip()
        clean[k] = v
    if clean.get("model_dir"):  # a file of the shared pool keeps its name there, so the model list shows it once
        from . import localpool
        if row := next((e for e in localpool.scan() if e["path"] == Path(clean["model_dir"]).expanduser()), None):
            clean["model_id"] = row["id"]
    save_settings({"colibri": clean})
    cfg = config()
    _sync_provider(cfg)
    return cfg


def _sync_provider(cfg: dict) -> None:
    """The provider entry follows the server's port (its base_url is what every request uses)."""
    providers = load_settings().get("providers") or {}
    if "colibri" in providers:
        save_settings({"providers": {"colibri": {"base_url": f"http://127.0.0.1:{int(cfg['port'])}/v1"}}})


def launcher(cfg: dict | None = None) -> Path | None:
    """The `coli` launcher: in the release folder itself or in its c/ folder (source checkout)."""
    cfg = cfg or config()
    # no folder given: the copy the Colibri module installed (colibri_setup.py)
    base = Path(cfg["dir"]).expanduser() if cfg["dir"] else DATA_DIR / "bin" / "colibri"
    for p in (base / "coli", base / "c" / "coli", base / "coli.py"):
        if p.is_file():
            return p
    return None


def families() -> set[str]:
    """The model architectures this copy can read from a GGUF file (its import tool's own table); empty: not known."""
    coli = launcher()
    if not coli:
        return set()
    for tool in (coli.parent / "tools" / "gguf_import.py", coli.parent.parent / "tools" / "gguf_import.py"):
        try:
            key = ("families", tool.stat().st_mtime, str(tool))
            if key not in _options:
                m = re.search(r"^ARCHES\s*=\s*\{(.*?)\}", tool.read_text(encoding="utf-8"), re.M | re.S)
                _options[key] = set(re.findall(r'"([\w.-]+)"\s*:', m[1])) if m else set()
            return _options[key]
        except OSError:
            continue
    return set()


def models() -> list[dict]:
    """The pool's models this engine can run (localpool.py), and the model folder typed in its panel."""
    from . import localpool
    known, cfg = families(), config()
    rows = [e for e in localpool.scan() if not known or e["arch"] in known]
    own = cfg["model_dir"] and Path(cfg["model_dir"]).expanduser()
    if own and own.exists() and not any(e["path"] == own for e in rows):
        rows.append({"id": cfg["model_id"] or "colibri", "path": own, "size": 0, "context": None, "kv": None, "arch": ""})
    return rows


def serving() -> str:
    return _serving if running() else ""


async def ensure(model: str, ctx: int = 0) -> None:
    """The server holds this model (and window): started or changed when needed. A server the user runs is left as it is."""
    from .providers import ProviderError
    cfg = config()
    base = f"http://127.0.0.1:{int(cfg['port'])}"
    headers = {"Authorization": f"Bearer {k}"} if (k := get_secret("colibri_api_key")) else {}
    ctx = int(cfg["ctx"] or 0) or ctx
    from . import localservers
    if localservers.STATE.get("colibri") == "stopping":
        raise ProviderError("disabled", "Colibri is being switched off")
    async with _lock, httpx.AsyncClient(timeout=httpx.Timeout(4, connect=0.8), headers=headers) as c:
        async def ready() -> bool:
            try:
                return (await c.get(f"{base}/health")).status_code < 400
            except httpx.HTTPError:
                return False
        if not (_serving == model and (not ctx or _ctx == ctx)) or not running():
            if not running() and await ready():
                return  # someone else's server on that port
            row = next((e for e in await asyncio.to_thread(models) if e["id"] == model), None)
            if not row:
                raise ProviderError("unknown_model", f"Colibri: no file of {model} that its engine can read")
            await asyncio.to_thread(stop)
            save_settings({"colibri": {"model_dir": str(row["path"]), "model_id": model}})
            out = await asyncio.to_thread(start, ctx)
            if not out.get("ok"):
                raise ProviderError("start_failed", f"Colibri: {out.get('detail') or out.get('error')}")
        end = time.monotonic() + 900
        while not await ready():
            if not running():
                raise ProviderError("start_failed", "Colibri ended: " + " | ".join(log_tail(6).splitlines()[-3:])[-400:])
            if time.monotonic() > end:
                raise ProviderError("start_failed", "Colibri did not become ready in 15 minutes")
            await asyncio.sleep(0.5)


def serve_options(coli: Path, py: str) -> set[str]:
    """The options this copy's `coli serve` takes, from its own help; empty when it cannot be read."""
    try:
        key = (str(coli), coli.stat().st_mtime, py)
    except OSError:
        return set()
    if key not in _options:
        try:
            r = subprocess.run([py, str(coli), "serve", "--help"], capture_output=True, text=True, encoding="utf-8",
                               errors="replace", timeout=30, cwd=str(coli.parent), stdin=subprocess.DEVNULL,
                               env={**os.environ, "PYTHONUTF8": "1", "PYTHONDONTWRITEBYTECODE": "1"},
                               creationflags=subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0)
        except (OSError, subprocess.SubprocessError):
            return set()
        _options[key] = set(re.findall(r"--[a-z][a-z-]*", r.stdout)) if r.returncode == 0 else set()
    return _options[key]


def model_path(cfg: dict) -> Path:
    """The model directory: the one given, or the one `coli import` makes for a given .gguf file."""
    p = Path(cfg["model_dir"]).expanduser()
    return DATA_DIR / "colibri-models" / f"{p.stem}.colibri" if _is_gguf(p) else p


def _is_gguf(p: Path) -> bool:
    """A .gguf file, or a model in Ollama's store (blobs/sha256-..., the same format without the ending)."""
    return p.suffix.lower() == ".gguf" or (p.name.startswith("sha256-") and p.is_file())


def import_gguf(cfg: dict) -> str:
    """`coli import` for a .gguf file, once per file: a small directory (config, tokenizer) that points at it. Returns
    "" when the model directory is there, else what the launcher said."""
    src, out = Path(cfg["model_dir"]).expanduser(), model_path(cfg)
    mark = out / "aiiq-source.txt"
    try:
        stamp = f"{src}|{src.stat().st_size}|{src.stat().st_mtime_ns}|{launcher(cfg).stat().st_mtime_ns}"
        if mark.is_file() and mark.read_text(encoding="utf-8") == stamp:
            return ""
        out.parent.mkdir(parents=True, exist_ok=True)
        r = subprocess.run([cfg["python"] or sys.executable, str(launcher(cfg)), "import", str(src), "--out", str(out)],
                           capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=600,
                           cwd=str(launcher(cfg).parent), stdin=subprocess.DEVNULL, env={**os.environ, "PYTHONUTF8": "1"},
                           creationflags=subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0)
        if r.returncode or not (out / "config.json").is_file():
            return (r.stderr or r.stdout).strip()[-600:] or f"coli import: exit {r.returncode}"
        mark.write_text(stamp, encoding="utf-8")
    except (OSError, subprocess.SubprocessError) as e:
        return str(e)[:300]
    return ""


def command(cfg: dict | None = None) -> tuple[list[str], dict]:
    """(argv, extra environment) of `coli serve` for this configuration."""
    cfg = cfg or config()
    py = cfg["python"] or sys.executable
    coli = launcher(cfg)
    argv = [py, str(coli or "coli"), "serve", "--host", "127.0.0.1", "--port", str(int(cfg["port"])),
            "--model-id", cfg["model_id"] or "colibri"]
    known = serve_options(coli, py) if coli else set()
    for flags, key in ((("--ctx",), "ctx"), (("--kv-slots",), "kv_slots"), (("--max-queue",), "max_queue"),
                       (("--queue-timeout",), "queue_timeout"), (("--max-tokens", "--ngen"), "max_tokens")):
        flag = next((f for f in flags if f in known), None if known else flags[-1])
        if flag and int(cfg.get(key) or 0) > 0:
            argv += [flag, str(int(cfg[key]))]
    env = {"COLI_MODEL": str(model_path(cfg)) if cfg["model_dir"] else ""}
    if int(cfg.get("ram_gb") or 0) > 0:
        env["RAM_GB"] = str(int(cfg["ram_gb"]))
    if key := get_secret("colibri_api_key"):
        env["COLI_API_KEY"] = key
    return argv, env


def command_text(cfg: dict | None = None) -> str:
    """The command line as the user would type it (the key is never shown)."""
    argv, env = command(cfg)
    shown = {k: ("<key>" if k == "COLI_API_KEY" else v) for k, v in env.items()}
    if sys.platform == "win32":
        pre = "; ".join(f'$env:{k}="{v}"' for k, v in shown.items())
        return (pre + "; " if pre else "") + "& " + " ".join(f'"{a}"' if " " in a else a for a in argv)
    pre = " ".join(f"{k}={v!r}" if " " in v else f"{k}={v}" for k, v in shown.items())
    return (pre + " " if pre else "") + " ".join(f"'{a}'" if " " in a else a for a in argv)


def running() -> bool:
    return _proc is not None and _proc.poll() is None


def start(ctx: int = 0) -> dict:
    """Starts `coli serve` in the background (log in data/colibri.log). The engine then loads the model: /health
    answers when it is ready."""
    global _proc, _started, _serving, _ctx
    cfg = config()
    if ctx and not int(cfg["ctx"] or 0):
        cfg["ctx"] = ctx  # the window the app's requests use
    if running():
        return {"ok": True, "already": True}
    if launcher(cfg) is None:
        return {"ok": False, "error": "colibri_no_launcher"}
    src = Path(cfg["model_dir"]).expanduser()
    gguf = _is_gguf(src) and src.is_file()
    if not cfg["model_dir"] or not (gguf or src.is_dir()):
        return {"ok": False, "error": "colibri_no_model"}
    if gguf and (why := import_gguf(cfg)):
        return {"ok": False, "error": "colibri_start_failed", "detail": why}
    argv, extra = command(cfg)
    env = {**os.environ, **extra}
    LOG.parent.mkdir(parents=True, exist_ok=True)
    log = open(LOG, "ab")
    log.write(f"\n--- start {time.strftime('%Y-%m-%d %H:%M:%S')}: {command_text(cfg)}\n".encode("utf-8"))
    log.flush()
    flags = subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0
    try:
        _proc = subprocess.Popen(argv, cwd=str(launcher(cfg).parent), env=env, stdin=subprocess.DEVNULL,
                                 stdout=log, stderr=subprocess.STDOUT, creationflags=flags,
                                 start_new_session=sys.platform != "win32")
    except OSError as e:
        return {"ok": False, "error": "colibri_start_failed", "detail": str(e)[:300]}
    _started, _serving, _ctx = time.time(), cfg["model_id"] or "colibri", int(cfg["ctx"] or 0)
    try:  # an option or model it refuses ends it within a second or two: said now, not as "not running" later
        code = _proc.wait(3)
    except subprocess.TimeoutExpired:
        return {"ok": True, "pid": _proc.pid}
    _proc = None
    tail = [ln for ln in log_tail(40).rpartition("--- start")[2].splitlines()[1:] if ln.strip()]
    return {"ok": False, "error": "colibri_start_failed", "detail": "\n".join(tail[-4:])[-600:] or f"exit {code}"}


def stop() -> dict:
    """Stops the server this app started, with its engine child processes (by PID, never by name)."""
    global _proc
    if not running():
        _proc = None
        return {"ok": True, "stopped": False}
    try:
        import psutil
        parent = psutil.Process(_proc.pid)
        procs = parent.children(recursive=True) + [parent]
        for p in procs:
            try:
                p.terminate()
            except psutil.Error:
                pass
        _, alive = psutil.wait_procs(procs, timeout=10)
        for p in alive:
            try:
                p.kill()
            except psutil.Error:
                pass
    except Exception:  # noqa: BLE001
        _proc.kill()
    _proc = None
    return {"ok": True, "stopped": True}


def log_tail(lines: int = 40) -> str:
    try:
        with open(LOG, "rb") as f:
            f.seek(0, 2)
            f.seek(max(0, f.tell() - 16000))
            rows = f.read().decode("utf-8", "replace").splitlines()
        # the panel's own 5-second checks would push the engine's messages out of view
        return "\n".join([r for r in rows if not re.search(r'"GET /(health|v1/models) ', r)][-lines:])
    except OSError:
        return ""


async def status() -> dict:
    """The server as it is now: process, /health (ready / restarting / down), /v1/models with context lengths."""
    cfg = config()
    base = f"http://127.0.0.1:{int(cfg['port'])}"
    headers = {"Authorization": f"Bearer {k}"} if (k := get_secret("colibri_api_key")) else {}
    text = await asyncio.to_thread(command_text, cfg)  # the first call asks the launcher for its options
    out: dict = {"config": cfg, "launcher": str(launcher(cfg) or ""), "command": text,
                 "process": running(), "serving": serving(), "pid": _proc.pid if running() else None,
                 "uptime_s": int(time.time() - _started) if running() else None,
                 "health": "down", "models": [], "log": log_tail()}
    try:
        # A closed local port is refused at once on Linux but only after ~2 s of retries on Windows: a short connect
        # timeout keeps the panel's 5-second refresh from piling up.
        async with httpx.AsyncClient(timeout=httpx.Timeout(4, connect=0.8), headers=headers) as c:
            r = await c.get(f"{base}/health")
            if r.status_code == 503:
                out["health"] = "restarting"
                out["retry_after"] = r.headers.get("Retry-After")
            elif r.status_code < 400:
                out["health"] = "ready"
                try:
                    out["health_info"] = r.json()
                except ValueError:
                    pass
            elif r.status_code in (401, 403):
                out["health"] = "auth"
            m = await c.get(f"{base}/v1/models")
            if m.status_code < 400:
                out["models"] = [{"id": d.get("id"), "context": d.get("context_length") or d.get("max_model_len")}
                                 for d in (m.json().get("data") or [])]
    except (httpx.HTTPError, ValueError):
        if running():
            out["health"] = "loading"  # the process is up, the API does not answer yet (the engine is loading)
    return out
