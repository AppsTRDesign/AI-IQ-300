"""Runtime settings of local model servers.

Ollama reads its tuning from environment variables of the server process (OLLAMA_FLASH_ATTENTION, OLLAMA_KV_CACHE_TYPE,
OLLAMA_VULKAN...). They are stored where Ollama itself looks for them:
  - Windows: the user's environment (HKCU\\Environment, same as `setx NAME value` / `reg delete ... /v NAME`);
  - macOS: `launchctl setenv` for the running session, plus data/ollama_env.json;
  - Linux: data/ollama_env.json (applied when AI IQ 300 restarts `ollama serve`; a systemd service needs an override).
"Auto" removes the variable, so Ollama uses its own default. Changes apply after Ollama restarts (button in the UI).

LM Studio has no server-wide variables: its options are load parameters, kept in the provider's "runtime" settings
and sent every time a model is loaded (REST /api/v1/models/load, or the lms CLI for GPU offload and idle TTL).
"""
from __future__ import annotations

import functools
import asyncio
import json
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

import httpx

from ..config import DATA_DIR

ENV_FILE = DATA_DIR / "ollama_env.json"

# name -> allowed values ("" = automatic: the variable is removed). Numbers: allowed range.
OLLAMA_VARS: dict[str, dict] = {
    "OLLAMA_VULKAN": {"values": ["", "1", "0"]},
    "GGML_VK_DISABLE_F16": {"values": ["", "1"]},
    "OLLAMA_FLASH_ATTENTION": {"values": ["", "1", "0"]},
    "OLLAMA_KV_CACHE_TYPE": {"values": ["", "f16", "q8_0", "q4_0"]},
    "OLLAMA_NUM_PARALLEL": {"range": (1, 16)},
    "OLLAMA_MAX_LOADED_MODELS": {"range": (1, 8)},
    "OLLAMA_CONTEXT_LENGTH": {"range": (2048, 262144)},
    "OLLAMA_KEEP_ALIVE": {"values": ["", "5m", "10m", "30m", "1h", "-1"]},
}

# H2 (2026-12-09): the recommended profile for local models, applied with one button after the user confirms.
# Flash Attention on and a q8_0 KV cache halve the context memory; one parallel slot; the model stays loaded 30 min.
# The app side of the profile (all physical cores, a fixed num_ctx per model, keep-alive) is in settings
# "local_profile" (see apply_profile).
# 2026-12-22, measured on a CPU (i5-12400F, glm4.7-flash 30B-A3B, the same 2392-token prompt, own Ollama 0.40.22
# instance): q8_0 + FA read 26.7 / wrote 9.9 tokens/s; f16 + FA 46.4 / 9.95; f16 without FA 40.0 / 11.0. The f16
# cache reads the prompt 1.7x faster (an agent re-reads a lot), so both profiles use it; they differ in Flash
# Attention: on = fastest reading (long prompts, tools), off = fastest writing (long answers).
PROFILES = {
    "read": {"OLLAMA_FLASH_ATTENTION": "1", "OLLAMA_KV_CACHE_TYPE": "f16", "OLLAMA_NUM_PARALLEL": "1",
             "OLLAMA_KEEP_ALIVE": "30m"},
    "write": {"OLLAMA_FLASH_ATTENTION": "0", "OLLAMA_KV_CACHE_TYPE": "f16", "OLLAMA_NUM_PARALLEL": "1",
              "OLLAMA_KEEP_ALIVE": "30m"},
}
RECOMMENDED = PROFILES["read"]


def profile_kind() -> str:
    """Which recommended profile the saved Ollama variables match ("" = none)."""
    v = read_vars()
    return next((k for k, p in PROFILES.items() if all((v.get(x) or "") == y for x, y in p.items()
                                                       if x != "OLLAMA_KEEP_ALIVE")), "")  # chosen on its own row


def apply_profile(kind: str = "read") -> dict:
    """Writes the chosen recommended Ollama variables and the app's local profile (threads = physical cores, fixed
    num_ctx per model; keep-alive is the variable OLLAMA_KEEP_ALIVE). Ollama needs a restart for its part (the UI offers it)."""
    from ..config import load_settings, save_settings
    if kind == "off":  # back to the defaults: the profile pinned a window per model and had no way out
        write_vars(dict.fromkeys(RECOMMENDED, ""))
        save_settings({"local_profile": {"applied": False, "fixed_ctx": False}})
        return {"vars": read_vars(), "pending": pending()}
    write_vars(PROFILES.get(kind) or RECOMMENDED)
    guard = dict(load_settings().get("local_guard") or {})
    save_settings({"local_profile": {"applied": True, "fixed_ctx": True},
                   "local_guard": {**guard, "spare_core": False}})
    return {"vars": read_vars(), "pending": pending()}


# ---------------------------------------------------------------- prompt reading speed (prefill) of a CPU model
@functools.lru_cache(maxsize=1)
def cpu_threads() -> int | None:
    """Every logical core, where each physical one has two of the same kind; None = the server's own choice (the physical
    cores). Measured 2026-12-24 (i5-12400F, gpt-oss 20B, one load, orders turned round): 12 instead of 6 threads read 65
    instead of 52 tok/s and wrote 18.1 instead of 15.8. Not on a processor with slow and fast cores (the fast ones would
    wait for the slow ones) and not beside an NVIDIA card, which does the work itself."""
    try:
        import psutil
        phys, logical = psutil.cpu_count(logical=False) or 0, psutil.cpu_count(logical=True) or 0
        from .memguard import _vram_nvidia
        return logical if phys and logical == 2 * phys and not _vram_nvidia() else None
    except Exception:  # noqa: BLE001
        return None


def prefill_opts() -> dict:
    """The measured best num_batch / num_thread (settings local_profile, written by tune_prefill): the same values in
    every request and in the preload, because another value makes Ollama reload the model."""
    from ..config import load_settings
    prof = load_settings().get("local_profile") or {}
    return {**({"num_thread": n} if (n := cpu_threads()) else {}),
            **{k: int(prof[k]) for k in ("num_batch", "num_thread") if isinstance(prof.get(k), int) and prof[k] > 0}}


_TUNE_TEXT = ("The quick brown fox jumps over the lazy dog while the engineers measure how fast a local model reads "
              "its prompt on this computer. ") * 60  # ~1.5K tokens of plain text


async def tune_prefill(base_url: str, model: str, num_ctx: int = 4096) -> dict:
    """Measures the prompt reading speed (prompt_eval_count / prompt_eval_duration from Ollama itself) for a few
    num_batch x num_thread pairs and keeps the fastest in settings local_profile. 33-47 tokens/s were measured on a
    6-core i5-12400F where 80-150 are usual (2026-12-09). Each pair reloads the model once; run it from the UI
    (Settings > Local models), not inside a task."""
    import psutil
    from ..config import load_settings, save_settings
    phys = psutil.cpu_count(logical=False) or 4
    logical = psutil.cpu_count(logical=True) or phys
    pairs = [(b, th) for b in (512, 1024) for th in dict.fromkeys((phys, logical))]
    results = []
    async with httpx.AsyncClient(timeout=httpx.Timeout(600, connect=5)) as c:
        for i, (nb, nt) in enumerate(pairs):
            # a different first line each time, so no run is served from the cache of the previous one
            prompt = f"Run {i} {time.time()}\n" + _TUNE_TEXT + "\nExplain in three sentences what this text says."
            try:
                if i:  # the last pair's model goes first and its memory comes back: never two of them in the RAM at once
                    await c.post(f"{base_url}/api/generate", json={"model": model, "keep_alive": 0})
                    last = 0
                    for _ in range(40):
                        now = psutil.virtual_memory().available
                        if last and abs(now - last) < 64 * 2**20:
                            break
                        last = now
                        await asyncio.sleep(1.5)
                r = await c.post(f"{base_url}/api/generate", json={
                    "model": model, "prompt": prompt, "stream": False, "keep_alive": "5m",
                    "options": {"num_ctx": num_ctx, "num_batch": nb, "num_thread": nt, "num_predict": 48}})
                d = r.json()
                n, ns = int(d.get("prompt_eval_count") or 0), int(d.get("prompt_eval_duration") or 0)
                w, ws = int(d.get("eval_count") or 0), int(d.get("eval_duration") or 0)
                if n and ns:
                    results.append({"num_batch": nb, "num_thread": nt, "tokens_per_s": round(n / (ns / 1e9), 1),
                                    "write_per_s": round(w / (ws / 1e9), 1) if w and ws else 0})
            except (httpx.HTTPError, ValueError):
                continue
    if not results:
        return {"ok": False, "results": []}
    # a step of a task: about 1000 tokens read and 300 written; the pair that ends such a step first is the best one
    best = min(results, key=lambda x: 1000 / x["tokens_per_s"] + (300 / x["write_per_s"] if x["write_per_s"] else 300))
    prof = dict(load_settings().get("local_profile") or {})
    save_settings({"local_profile": {**prof, "num_batch": best["num_batch"], "num_thread": best["num_thread"],
                                     "prefill_tps": best["tokens_per_s"], "tuned_model": model}})
    return {"ok": True, "best": best, "results": results}


# ---------------------------------------------------------------- the model files: where, which disk, prefetch
def models_dir() -> Path:
    """Where Ollama keeps its models: OLLAMA_MODELS, else the folder chosen in the Ollama app, else ~/.ollama/models."""
    raw = os.environ.get("OLLAMA_MODELS") or (_win_get("OLLAMA_MODELS") if sys.platform == "win32" else "") or _app_models_dir()
    return Path(raw).expanduser() if raw else Path.home() / ".ollama" / "models"


_APP_DIR: tuple[float, str] = (-1.0, "")


def _app_models_dir() -> str:
    """The model folder set in the Ollama app's own settings (its db.sqlite; not in the environment)."""
    global _APP_DIR
    base = Path(os.environ.get("LOCALAPPDATA") or "~") / "Ollama" if sys.platform == "win32" else \
        Path.home() / "Library" / "Application Support" / "Ollama"
    db = base / "db.sqlite"
    try:
        stamp = max(f.stat().st_mtime for f in (db, db.with_name("db.sqlite-wal")) if f.exists())
    except ValueError:
        return ""
    if stamp != _APP_DIR[0]:
        found = ""
        try:
            import sqlite3
            con = sqlite3.connect(f"{db.as_uri()}?mode=ro", uri=True, timeout=2)
            try:
                found = str((con.execute("SELECT models FROM settings").fetchone() or [""])[0] or "")
            finally:
                con.close()
        except Exception:  # noqa: BLE001 - another version of the app: its own default is used
            pass
        _APP_DIR = (stamp, found)
    return _APP_DIR[1]


_DISK: dict[str, str] = {}


def disk_kind(path: Path) -> str:
    """H4: "HDD", "SSD" or "" (unknown) for the disk that holds `path`. A model read from a spinning disk loads
    many times slower; the UI warns."""
    try:
        path = path.resolve()
    except OSError:
        return ""
    key = path.anchor or str(path)
    if key in _DISK:
        return _DISK[key]
    kind = ""
    try:
        if sys.platform == "win32" and path.drive[:1].isalpha():
            ps = ("$d = Get-Partition -DriveLetter " + path.drive[0] + " | Get-Disk; "
                  "(Get-PhysicalDisk | Where-Object { $_.DeviceId -eq [string]$d.Number }).MediaType")
            out = subprocess.run(["powershell", "-NoProfile", "-Command", ps], capture_output=True, text=True,
                                 timeout=15, creationflags=0x08000000).stdout.strip().upper()
            kind = "HDD" if "HDD" in out else "SSD" if "SSD" in out else ""
        elif sys.platform.startswith("linux"):
            dev = subprocess.run(["df", "--output=source", str(path)], capture_output=True, text=True,
                                 timeout=5).stdout.splitlines()[-1].strip()
            name = Path(dev).name.rstrip("0123456789")
            name = name[:-1] if name.startswith("nvme") and name.endswith("p") else name
            rot = Path(f"/sys/block/{name}/queue/rotational")
            if rot.exists():
                kind = "HDD" if rot.read_text().strip() == "1" else "SSD"
    except (OSError, subprocess.SubprocessError, IndexError):
        kind = ""
    _DISK[key] = kind
    return kind


_IDENT: tuple[float, dict[str, str]] = (0.0, {})


def model_identity(model: str) -> str:
    """A short form of an Ollama model's manifest digest (/api/tags): the manifest names the weights, the chat
    template and the parameters, so it changes when any of them does (a re-pull, a new Modelfile). Asked from Ollama
    itself: its store is not always where OLLAMA_MODELS says (the app's own setting). "" when Ollama does not answer."""
    global _IDENT
    import time
    if time.monotonic() - _IDENT[0] > 60:
        out: dict[str, str] = {}
        try:
            import httpx
            from .llamacpp import _ollama_url
            for m in httpx.get(f"{_ollama_url()}/api/tags", timeout=3).json().get("models", []):
                out[m["name"]] = str(m.get("digest") or "")[:12]
        except Exception:  # noqa: BLE001
            pass
        _IDENT = (time.monotonic(), out)
    tags = _IDENT[1]
    # the app's model ids carry the provider ("ollama:name"); Ollama's own names do not (step 8 check: the key had
    # an empty identity for every local model)
    bare = model.split(":", 1)[1] if ":" in model and model.split(":", 1)[1] else model
    for name in (model, bare):
        if d := tags.get(name) or tags.get(f"{name}:latest"):
            return d
    return ""


def model_blob(model: str, base_url: str | None = None) -> Path | None:
    """The GGUF weights file of an Ollama model. R7 (FINDINGS2 §A, 2026-12-11): first from the running server - its
    /api/show modelfile names the weights in the first FROM line - because the model folder can be set in the Ollama
    app only (here D:\\OllamaModels, not in OLLAMA_MODELS) and newer stores use another manifest layout. The manifest
    under models_dir() stays the fallback when no server answers."""
    url = (base_url or os.environ.get("OLLAMA_HOST") or "http://127.0.0.1:11434").rstrip("/")
    if not url.startswith("http"):
        url = "http://" + url
    try:
        import httpx
        r = httpx.post(f"{url}/api/show", json={"model": model}, timeout=5)
        for line in (r.json().get("modelfile") or "").splitlines() if r.status_code == 200 else []:
            if line.startswith("FROM "):
                p = Path(line[5:].strip().strip('"'))
                if p.is_file():
                    return p
                break  # the first FROM is the weights; a missing file falls back to the manifest below
    except Exception:  # noqa: BLE001 - no server: read the manifest
        pass
    name, _, tag = model.partition(":")
    tag = tag or "latest"
    base = models_dir()
    parts = name.split("/")
    if len(parts) == 1:
        parts = ["registry.ollama.ai", "library", parts[0]]
    elif len(parts) == 2:
        parts = ["registry.ollama.ai", *parts]
    manifest = base / "manifests" / Path(*parts) / tag
    try:
        data = json.loads(manifest.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    for layer in data.get("layers") or []:
        if layer.get("mediaType", "").endswith("image.model") and layer.get("digest"):
            blob = base / "blobs" / layer["digest"].replace(":", "-")
            return blob if blob.is_file() else None
    return None


_PREFETCHED: dict[str, float] = {}


def prefetch(model: str, budget_s: float = 120.0, base_url: str | None = None) -> dict:
    """H3 (an idea from Colibri): read the model file once, in order, into the OS page cache, so the load that
    follows reads memory instead of seeking on the disk. Only when the file fits in the free RAM (otherwise the
    cache would push out what the system needs); at most once per model per 30 minutes."""
    blob = model_blob(model, base_url)
    if blob is None:
        return {"ok": False, "why": "no_blob"}
    size = blob.stat().st_size
    try:
        import psutil
        free = psutil.virtual_memory().available
    except Exception:  # noqa: BLE001
        free = 0
    if not free or size > free * 0.9:
        return {"ok": False, "why": "no_room", "size": size}
    if time.time() - _PREFETCHED.get(str(blob), 0) < 1800:
        return {"ok": True, "cached": True, "size": size}
    t0 = time.monotonic()
    read = 0
    with open(blob, "rb", buffering=0) as f:
        while chunk := f.read(16 << 20):
            read += len(chunk)
            if time.monotonic() - t0 > budget_s:
                break
    _PREFETCHED[str(blob)] = time.time()
    secs = time.monotonic() - t0
    return {"ok": True, "size": size, "read": read, "s": round(secs, 1),
            "mb_s": round(read / (1 << 20) / max(secs, 0.001))}

PENDING_FILE = DATA_DIR / "cache" / "ollama_pending.json"  # variable -> when it was changed


def pending(port: int = 11434) -> list[str]:
    """Variables changed after the Ollama that runs now was started: they count from its next start. Compared with the
    process itself, so a restart of the app does not forget them and one of Ollama from outside is seen."""
    try:
        rows = json.loads(PENDING_FILE.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []
    import psutil

    from .localservers import listeners
    try:
        since = max((psutil.Process(p).create_time() for p in listeners(port)), default=0.0)
    except psutil.Error:
        since = 0.0
    return sorted(n for n, at in rows.items() if at > since) if since else []


def _changed(names: list[str]) -> None:
    try:
        rows = json.loads(PENDING_FILE.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        rows = {}
    rows.update(dict.fromkeys(names, time.time()))
    PENDING_FILE.parent.mkdir(parents=True, exist_ok=True)
    PENDING_FILE.write_text(json.dumps(rows), encoding="utf-8")


def _valid(name: str, value) -> str:
    spec = OLLAMA_VARS.get(name)
    if spec is None:
        raise ValueError(f"unknown variable {name}")
    v = "" if value is None else str(value).strip()
    if not v and name == "OLLAMA_NUM_PARALLEL":
        # Default 1: every parallel slot keeps its own context memory (4 slots made a 35B model use more RAM than
        # the computer had). A higher value is the user's own choice.
        return "1"
    if not v:
        return ""
    v = _normal(name, v)
    if "values" in spec:
        if v not in spec["values"]:
            raise ValueError(f"{name} must be one of {', '.join(x or 'auto' for x in spec['values'])}")
        return v
    lo, hi = spec["range"]
    if not v.isdigit() or not lo <= int(v) <= hi:
        raise ValueError(f"{name} must be a number between {lo} and {hi}")
    return v


# ---------------------------------------------------------------- storage
def _file() -> dict:
    try:
        return json.loads(ENV_FILE.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def _win_get(name: str) -> str:
    import winreg
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment") as k:
            return str(winreg.QueryValueEx(k, name)[0])
    except OSError:
        return ""


def _win_set(name: str, value: str) -> None:
    import winreg
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment", 0, winreg.KEY_SET_VALUE) as k:
        if value:
            winreg.SetValueEx(k, name, 0, winreg.REG_SZ, value)
        else:
            try:
                winreg.DeleteValue(k, name)
            except FileNotFoundError:
                pass


def _win_broadcast() -> None:
    """Tell running programs (Explorer, the Ollama tray app on its next start) that the environment changed."""
    try:
        import ctypes
        ctypes.windll.user32.SendMessageTimeoutW(0xFFFF, 0x001A, 0, "Environment", 0x0002, 2000, None)
    except Exception:  # noqa: BLE001
        pass


_BOOL = {"true": "1", "yes": "1", "on": "1", "1": "1", "false": "0", "no": "0", "off": "0", "0": "0"}


def _normal(name: str, raw: str) -> str:
    """Values set by hand (setx OLLAMA_VULKAN false) are shown as the matching choice (1 / 0)."""
    v = (raw or "").strip()
    if "1" in OLLAMA_VARS[name].get("values", ()) and v.lower() in _BOOL:
        return _BOOL[v.lower()] if _BOOL[v.lower()] in OLLAMA_VARS[name]["values"] else v
    return v


def read_vars() -> dict[str, str]:
    if sys.platform == "win32":
        return {n: _normal(n, _win_get(n)) for n in OLLAMA_VARS}
    saved = _file()
    return {n: _normal(n, str(saved.get(n, ""))) for n in OLLAMA_VARS}


def write_vars(values: dict) -> dict[str, str]:
    clean = {n: _valid(n, v) for n, v in values.items()}
    current = read_vars()
    changed = {n: v for n, v in clean.items() if current.get(n, "") != v}
    if not changed:
        return current
    if sys.platform == "win32":
        for n, v in changed.items():
            _win_set(n, v)
        _win_broadcast()
    else:
        saved = {**_file(), **changed}
        ENV_FILE.parent.mkdir(parents=True, exist_ok=True)
        ENV_FILE.write_text(json.dumps({k: v for k, v in saved.items() if v}, indent=2), encoding="utf-8")
        if sys.platform == "darwin":
            for n, v in changed.items():
                subprocess.run(["launchctl", "setenv" if v else "unsetenv", n, *([v] if v else [])], check=False)
    for n, v in changed.items():  # programs this app starts (ollama serve) see the new values at once
        if v:
            os.environ[n] = v
        else:
            os.environ.pop(n, None)
    # the app sends the keep-alive with every request (providers.keep_alive): that one needs no restart
    if names := [n for n in changed if n != "OLLAMA_KEEP_ALIVE"]:
        _changed(names)
    return read_vars()


# ---------------------------------------------------------------- the Ollama server
def _ollama_exe() -> tuple[str | None, str | None]:
    """(tray app, cli) paths. The tray app (Windows/macOS) starts the server with the user's environment."""
    app = None
    if sys.platform == "win32":
        p = Path(os.environ.get("LOCALAPPDATA", "")) / "Programs" / "Ollama" / "ollama app.exe"
        app = str(p) if p.exists() else None
    elif sys.platform == "darwin" and Path("/Applications/Ollama.app").exists():
        app = "/Applications/Ollama.app"
    return app, shutil.which("ollama")


async def server_info(base_url: str) -> dict:
    out: dict = {"running": False, "version": None, "loaded": []}
    try:
        # a closed port on this computer: refused at once on Linux, after ~2 s of retries on Windows (the panel waited)
        async with httpx.AsyncClient(timeout=httpx.Timeout(2.5, connect=0.8)) as c:
            r = await c.get(f"{base_url}/api/version")
            out["running"] = r.status_code < 500
            out["version"] = r.json().get("version")
            ps = (await c.get(f"{base_url}/api/ps")).json().get("models", [])
            # VRAM share tells whether the GPU (Vulkan/ROCm/CUDA) is really used.
            out["loaded"] = [{"name": m["name"], "size": m.get("size") or 0, "vram": m.get("size_vram") or 0,
                              "context": m.get("context_length")} for m in ps]
    except (httpx.HTTPError, ValueError):
        pass
    return out


def _port_of(base_url: str, default: int) -> int:
    m = re.search(r":(\d+)", base_url.partition("//")[2])
    return int(m[1]) if m else default


def _kill_ollama(base_url: str = "") -> None:
    """Stops the Ollama that serves this address: the process on its port, the model runners it started and the tray app
    that would start it again. Another Ollama on another port goes on."""
    import psutil
    from .localservers import listeners

    def is_ollama(p) -> bool:
        return p.name().lower().startswith("ollama")
    port = _port_of(base_url, 11434)
    procs: dict[int, psutil.Process] = {}
    for pid in listeners(port):
        try:
            p = psutil.Process(pid)
            if not is_ollama(p):
                continue  # another program on that port
            if (up := p.parent()) and is_ollama(up):
                p = up
            for x in [p, *p.children(recursive=True)]:
                procs[x.pid] = x
        except psutil.Error:
            pass
    if port == 11434:  # the tray app without its server, or one that hangs before it listens
        for p in psutil.process_iter(["name"]):
            if (p.info.get("name") or "").lower().startswith("ollama app"):
                procs[p.pid] = p
    for p in procs.values():
        try:
            p.terminate()
        except psutil.Error:
            pass
    _, alive = psutil.wait_procs(list(procs.values()), timeout=8)
    for p in alive:
        try:
            p.kill()
        except psutil.Error:
            pass


async def restart_ollama(base_url: str) -> dict:
    """Stop the Ollama at this address and start it again with the saved variables."""
    app, cli = _ollama_exe()
    if not (app or cli):
        return {"ok": False, "error": "ollama_not_installed"}
    await asyncio.to_thread(_kill_ollama, base_url)
    env = {**os.environ, **{k: v for k, v in read_vars().items() if v}}
    for k, v in read_vars().items():
        if not v:
            env.pop(k, None)
    port = _port_of(base_url, 11434)
    if port != 11434 and f":{port}" not in env.get("OLLAMA_HOST", "") and cli:
        app, env["OLLAMA_HOST"] = None, f"127.0.0.1:{port}"  # the tray app would serve its usual address
    flags = 0
    if sys.platform == "win32":
        flags = subprocess.DETACHED_PROCESS | subprocess.CREATE_NEW_PROCESS_GROUP | subprocess.CREATE_NO_WINDOW
    if app and sys.platform == "darwin":
        argv = ["open", "-g", "-a", app]
    elif cli:
        # The server itself, without a window: "ollama app.exe" opened its own window over the user's work. Not
        # DETACHED_PROCESS: with it Windows ignores NO_WINDOW, and each model runner would get a console of its own.
        argv = [cli, "serve"]
        if sys.platform == "win32":
            flags = subprocess.CREATE_NEW_PROCESS_GROUP | subprocess.CREATE_NO_WINDOW
    else:
        argv = [app]
    subprocess.Popen(argv, env=env, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                     creationflags=flags, close_fds=True, start_new_session=sys.platform != "win32")
    t0 = time.monotonic()
    while time.monotonic() - t0 < 30:
        await asyncio.sleep(0.7)
        info = await server_info(base_url)
        if info["running"]:
            return {"ok": True, **info}
    return {"ok": False, "error": "ollama_start_timeout"}


async def ollama_status(base_url: str) -> dict:
    app, cli = _ollama_exe()
    mdir = models_dir()
    from ..config import load_settings
    prof = load_settings().get("local_profile") or {}
    return {"tuned": {k: prof.get(k) for k in ("num_batch", "num_thread", "prefill_tps", "tuned_model")} if prefill_opts() else None,
            "vars": read_vars(), "pending": await asyncio.to_thread(pending, _port_of(base_url, 11434)), "installed": bool(app or cli),
            "platform": sys.platform, "models_dir": str(mdir),
            "disk": await asyncio.to_thread(disk_kind, mdir) if mdir.exists() else "",
            "profile": bool(prof.get("applied")),
            "recommended": RECOMMENDED, "profiles": PROFILES, "profile_kind": profile_kind(), **await server_info(base_url)}


# ---------------------------------------------------------------- LM Studio load options
LMS_KEYS = {"gpu": ("", "max", "off", "0.25", "0.5", "0.75"), "flash_attention": ("", "on", "off"),
            "offload_kv": ("", "on", "off")}
LMS_NUMBERS = {"ttl": (0, 86400), "eval_batch": (32, 8192)}


def clean_lms(runtime: dict) -> dict:
    out: dict = {}
    for k, allowed in LMS_KEYS.items():
        v = str(runtime.get(k) or "")
        if v not in allowed:
            raise ValueError(f"{k} must be one of {', '.join(a or 'auto' for a in allowed)}")
        if v:
            out[k] = v
    for k, (lo, hi) in LMS_NUMBERS.items():
        v = runtime.get(k)
        if v in (None, "", 0):
            continue
        v = int(v)
        if not lo <= v <= hi:
            raise ValueError(f"{k} must be between {lo} and {hi}")
        out[k] = v
    return out


def lms_rest_body(model: str, num_ctx: int | None, rt: dict) -> dict | None:
    """Body for POST /api/v1/models/load, or None when no REST-only option is set (the CLI path is used)."""
    if not any(k in rt for k in ("flash_attention", "offload_kv", "eval_batch")):
        return None
    body: dict = {"model": model}
    if num_ctx:
        body["context_length"] = num_ctx
    if "flash_attention" in rt:
        body["flash_attention"] = rt["flash_attention"] == "on"
    if "offload_kv" in rt:
        body["offload_kv_cache_to_gpu"] = rt["offload_kv"] == "on"
    if "eval_batch" in rt:
        body["eval_batch_size"] = rt["eval_batch"]
    return body


async def lmstudio_running(base_url: str) -> bool:
    try:
        async with httpx.AsyncClient(timeout=httpx.Timeout(4, connect=0.8)) as c:
            return (await c.get(base_url.rstrip("/") + "/models")).status_code < 500
    except httpx.HTTPError:
        return False


async def start_lmstudio(base_url: str, lms: str, exe: Path | None = None) -> dict:
    """LM Studio's local server on the provider's own port. `lms server start` wakes the program without its window, but
    only once it has been opened: right after the install `lms` answers "no valid installation was found". The program
    is then started here as a service (no window; it sets up ~/.lmstudio) and asked again."""
    port = re.search(r":(\d+)", base_url.partition("//")[2])
    win = sys.platform == "win32"

    async def ask() -> str:
        try:
            r = await asyncio.to_thread(subprocess.run, [lms, "server", "start", "--port", port[1] if port else "1234"],
                                        capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=90,
                                        stdin=subprocess.DEVNULL, env={**os.environ, "NO_COLOR": "1"},
                                        creationflags=subprocess.CREATE_NO_WINDOW if win else 0)
            return "" if r.returncode == 0 else (r.stderr or r.stdout).strip()[-300:] or f"lms: exit {r.returncode}"
        except (OSError, subprocess.SubprocessError) as e:
            return str(e)[:300]

    async def up(seconds: float) -> bool:
        end = time.monotonic() + seconds
        while not (ok := await lmstudio_running(base_url)) and time.monotonic() < end:
            await asyncio.sleep(0.7)
        return ok

    home = Path.home() / ".lmstudio"
    said = ""
    if home.is_dir() or not exe:
        said = await ask()
        if await up(8):
            return {"ok": True, "running": True}
    if exe:
        try:
            subprocess.Popen([str(exe), "--run-as-service"] if not str(exe).endswith(".app") else
                             ["open", "-g", "-a", str(exe), "--args", "--run-as-service"],
                             stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, close_fds=True,
                             creationflags=subprocess.DETACHED_PROCESS | subprocess.CREATE_NEW_PROCESS_GROUP if win else 0,
                             start_new_session=not win)
        except OSError as e:
            return {"ok": False, "error": str(e)[:300]}
        end = time.monotonic() + 60
        while time.monotonic() < end:
            await asyncio.sleep(2)
            if home.is_dir() and not (said := await ask()) and await up(5):
                # its engines are still being moved to ~/.lmstudio: a model asked for now ends with "No LM Runtime found"
                while time.monotonic() < end:
                    r = await asyncio.to_thread(subprocess.run, [lms, "runtime", "ls"], capture_output=True, timeout=30,
                                                stdin=subprocess.DEVNULL,
                                                creationflags=subprocess.CREATE_NO_WINDOW if win else 0)
                    if r.returncode == 0:
                        break
                    await asyncio.sleep(2)
                return {"ok": True, "running": True}
    return {"ok": False, "error": said or "no answer"}


def close_lmstudio(exe: Path | None) -> bool:
    """Ends LM Studio's background program (about 1 GB of RAM) when it has no window: one the user has open stays."""
    if sys.platform != "win32" or not exe:
        return False
    import ctypes
    import psutil
    from ctypes import wintypes
    home = str(exe.parent).lower()
    mine = {}
    for p in psutil.process_iter(["exe", "ppid"]):
        if str(p.info.get("exe") or "").lower().startswith(home):
            mine[p.pid] = p
    shown: set[int] = set()
    user = ctypes.windll.user32

    @ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    def each(hwnd, _):
        if user.IsWindowVisible(hwnd) and user.GetWindowTextLengthW(hwnd):
            pid = wintypes.DWORD()
            user.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
            shown.add(pid.value)
        return True
    user.EnumWindows(each, 0)
    if not mine or shown & set(mine):
        return False
    todo = dict(mine)
    for p in mine.values():
        try:
            for c in p.children(recursive=True):  # its model workers too
                todo.setdefault(c.pid, c)
        except psutil.Error:
            pass
    for p in sorted(todo.values(), key=lambda x: x.pid not in mine or x.info["ppid"] in mine):
        try:  # the main process first: it starts a part that ended again
            p.terminate()
        except psutil.Error:
            pass
    psutil.wait_procs(list(todo.values()), timeout=8)
    return True


def lms_cli_args(rt: dict) -> list[str]:
    args: list[str] = []
    if rt.get("gpu"):
        args += ["--gpu", rt["gpu"]]
    if rt.get("ttl"):
        args += ["--ttl", str(rt["ttl"])]
    return args
