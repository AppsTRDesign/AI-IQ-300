"""Colibri engine (experimental): huge mixture-of-experts models that do not fit in RAM.

Colibri (github.com/JustVugg/colibri, Apache-2.0) is a C engine that keeps the dense part of a MoE model in RAM, the
hot experts on the GPU (CUDA / Vulkan builds) and streams cold experts from NVMe. Its `coli serve` launcher puts an
OpenAI-compatible HTTP API in front of the engine:

    COLI_MODEL=<model dir> [COLI_API_KEY=<key>] [RAM_GB=<n>] python coli serve --host 127.0.0.1 --port 8000
        --model-id <id> [--ctx N] [--kv-slots N] [--max-queue N] [--queue-timeout S] [--max-tokens N] [--no-ui]

Endpoints used here: GET /health (503 {"status": "restarting"} + Retry-After while the engine restarts), GET /v1/models
(the id clients send and its context_length), POST /v1/chat/completions (SSE, keep-alive comments during long
prefills). Requests go through the ordinary OpenAI provider (kind "openai", base_url http://127.0.0.1:<port>/v1); the
key, when set, is the provider's own API key (Bearer). As a local provider it uses the text tool protocol, so engines
without function calling (Inkling, OLMoE: HTTP 400 for tools) work the same as the others.

This module starts and stops that server from the app (Settings > Providers > Colibri), reads its health, models and
log, and shows the exact command line. It never downloads or converts models (`coli setup` / `coli convert` /
`coli import` stay the user's steps: hundreds of GB).
"""
from __future__ import annotations

import os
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
    base = Path(cfg["dir"]).expanduser() if cfg["dir"] else None
    if base is None:
        return None
    for p in (base / "coli", base / "c" / "coli", base / "coli.py"):
        if p.is_file():
            return p
    return None


def command(cfg: dict | None = None) -> tuple[list[str], dict]:
    """(argv, extra environment) of `coli serve` for this configuration."""
    cfg = cfg or config()
    py = cfg["python"] or sys.executable
    coli = launcher(cfg)
    argv = [py, str(coli or "coli"), "serve", "--host", "127.0.0.1", "--port", str(int(cfg["port"])),
            "--model-id", cfg["model_id"] or "colibri", "--no-ui"]
    for flag, key in (("--ctx", "ctx"), ("--kv-slots", "kv_slots"), ("--max-queue", "max_queue"),
                      ("--queue-timeout", "queue_timeout"), ("--max-tokens", "max_tokens")):
        if int(cfg.get(key) or 0) > 0:
            argv += [flag, str(int(cfg[key]))]
    env = {"COLI_MODEL": cfg["model_dir"]}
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


def start() -> dict:
    """Starts `coli serve` in the background (log in data/colibri.log). The engine then loads the model: /health
    answers when it is ready."""
    global _proc, _started
    cfg = config()
    if running():
        return {"ok": True, "already": True}
    if launcher(cfg) is None:
        return {"ok": False, "error": "colibri_no_launcher"}
    if not cfg["model_dir"] or not Path(cfg["model_dir"]).expanduser().is_dir():
        return {"ok": False, "error": "colibri_no_model"}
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
    _started = time.time()
    return {"ok": True, "pid": _proc.pid}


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
            return "\n".join(f.read().decode("utf-8", "replace").splitlines()[-lines:])
    except OSError:
        return ""


async def status() -> dict:
    """The server as it is now: process, /health (ready / restarting / down), /v1/models with context lengths."""
    cfg = config()
    base = f"http://127.0.0.1:{int(cfg['port'])}"
    headers = {"Authorization": f"Bearer {k}"} if (k := get_secret("colibri_api_key")) else {}
    out: dict = {"config": cfg, "launcher": str(launcher(cfg) or ""), "command": command_text(cfg),
                 "process": running(), "pid": _proc.pid if running() else None,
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
