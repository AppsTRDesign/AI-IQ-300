"""llama.cpp llama-server as a local provider (KV plan layer 3, 2026-12-10).

What it adds over Ollama: a chat's KV cache (the model's "memory" of the prompt it already read) is written to disk
when another chat takes the server and read back when the chat returns, so a long local chat is not read again from
the start (on a CPU that was minutes of prefill). llama-server's own endpoints do it:

    llama-server -m <gguf> -c <ctx> -fa on -ctk q8_0 -ctv q8_0 --jinja --slot-save-path <dir> --port <p> -np 1
    POST /slots/0?action=save    {"filename": "<name>"}   -> <dir>/<name>
    POST /slots/0?action=restore {"filename": "<name>"}

The weights are the GGUF files any program of this computer already downloaded (localpool.py): nothing is
downloaded twice. The program itself is data/bin/llama.cpp (backend/llamacpp_setup.py, installer step "llamacpp").

One server, one model at a time. The chat the server holds is set by the orchestrator (CURRENT_CHAT, a context
variable that reaches the provider's request). Cache files are named by chat + model + window + KV type; their total
size is capped (oldest first) and a deleted chat's files go with it. Cloud models never come here.
"""
from __future__ import annotations

import asyncio
import contextvars
import hashlib
import json
import os
import socket
import subprocess
import time
from pathlib import Path

import httpx

from ..config import DATA_DIR, load_settings

CURRENT_CHAT: contextvars.ContextVar[str | None] = contextvars.ContextVar("llamacpp_chat", default=None)
BIN_DIR = DATA_DIR / "bin" / "llama.cpp"
EXE = "llama-server.exe" if os.name == "nt" else "llama-server"
LOG = DATA_DIR / "llamacpp.log"
PID_FILE = DATA_DIR / "llamacpp.pid"
DEFAULTS = {"kv_dir": "", "kv_type": "q8_0", "kv_cap_gb": 20, "threads": 0, "batch_threads": 0, "ctx": 16384,
            "port": 0, "load_mode": "none", "ollama_models": "", "extra_args": ""}


def config() -> dict:
    return {**DEFAULTS, **(load_settings().get("llamacpp") or {})}


def server_exe() -> Path | None:
    """data/bin/llama.cpp of this data folder, else of the app folder (a test instance with its own temp data)."""
    root_bin = Path(__file__).resolve().parents[3] / "data" / "bin" / "llama.cpp"
    for d in (BIN_DIR, root_bin):
        hits = sorted(d.rglob(EXE)) if d.is_dir() else []
        if hits:
            return hits[0]
    return None


def kv_dir() -> Path:
    d = Path(config()["kv_dir"] or DATA_DIR / "kv_cache")
    d.mkdir(parents=True, exist_ok=True)
    return d


# ---------------------------------------------------------------- the GGUF files (another folder set by the user)
def models_root() -> Path:
    from .local_runtime import models_dir
    return Path(config()["ollama_models"] or models_dir())


def models() -> dict[str, dict]:
    """{name: {"gguf": Path, "size": bytes}}: the shared pool, and what Ollama itself says (a store found nowhere else)."""
    from . import localpool
    out = {e["id"]: {"gguf": e["path"], "size": e["size"], "entry": e} for e in localpool.scan()}
    return out or ollama_models()


def _ollama_url() -> str:
    c = next((c for c in (load_settings().get("providers") or {}).values() if c.get("kind") == "ollama"), {})
    return (c.get("base_url") or "http://127.0.0.1:11434").rstrip("/")


def _from_api() -> dict[str, dict] | None:
    """Ollama itself says where each model's GGUF is (its modelfile's FROM lines), wherever its store is (the
    OLLAMA_MODELS of its own settings is not always in the environment). The largest file is the weights; a smaller
    one is a vision projector (not used: text only). None when Ollama does not answer."""
    out: dict[str, dict] = {}
    try:
        with httpx.Client(timeout=10) as c:
            names = [m["name"] for m in c.get(f"{_ollama_url()}/api/tags").json().get("models") or []]
            for name in names:
                mf = c.post(f"{_ollama_url()}/api/show", json={"model": name}).json().get("modelfile") or ""
                files = [Path(ln[5:].strip()) for ln in mf.splitlines() if ln.startswith("FROM ")]
                files = [f for f in files if f.is_file()]
                if files:
                    gguf = max(files, key=lambda f: f.stat().st_size)
                    out[name] = {"gguf": gguf, "size": gguf.stat().st_size}
    except (httpx.HTTPError, ValueError, KeyError, OSError):
        return None
    return out


def ollama_models() -> dict[str, dict]:
    """{"name:tag": {"gguf": Path, "size": bytes}} of every Ollama model whose weights are one GGUF file: asked from
    Ollama, else read from its manifests (Ollama not running)."""
    if (api := _from_api()) is not None:
        return api
    root = models_root()
    out: dict[str, dict] = {}
    base = root / "manifests"
    if not base.is_dir():
        return out
    for f in base.rglob("*"):
        if not f.is_file():
            continue
        try:
            man = json.loads(f.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        layers = [x for x in man.get("layers") or [] if x.get("mediaType") == "application/vnd.ollama.image.model"]
        if len(layers) != 1:
            continue  # split / projector-only / unknown layouts
        blob = root / "blobs" / layers[0]["digest"].replace(":", "-")
        if not blob.exists():
            continue
        rel = f.relative_to(base).parts  # registry.ollama.ai/library/<name>/<tag> or <host>/<ns>/<name>/<tag>
        name = rel[-2] if len(rel) >= 2 and rel[-3:-2] == ("library",) else "/".join(rel[1:-1])
        out[f"{name}:{rel[-1]}"] = {"gguf": blob, "size": blob.stat().st_size}
    return out


# ---------------------------------------------------------------- the server process
class _Server:
    proc: subprocess.Popen | None = None
    model: str = ""
    ctx: int = 0
    port: int = 0
    chat: str | None = None  # whose KV the slot holds now
    lock: asyncio.Lock | None = None


S = _Server()


def _lock() -> asyncio.Lock:
    if S.lock is None:
        S.lock = asyncio.Lock()
    return S.lock


def running() -> bool:
    return S.proc is not None and S.proc.poll() is None


def base_url() -> str:
    return f"http://127.0.0.1:{S.port}"


def _free_port() -> int:
    if p := int(config()["port"] or 0):
        return p
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def threads() -> int:
    if n := int(config()["threads"] or 0):
        return n
    try:
        import psutil
        from .local_runtime import cpu_threads
        return cpu_threads() or max(1, psutil.cpu_count(logical=False) or os.cpu_count() or 4)
    except ImportError:
        return max(1, (os.cpu_count() or 4) // 2)


def batch_threads() -> int:
    if n := int(config()["batch_threads"] or 0):
        return n
    return max(threads(), os.cpu_count() or threads())


def command(gguf: Path, ctx: int, port: int) -> list[str]:
    exe = server_exe()
    cfg = config()
    kv = cfg["kv_type"]
    # Measured 2026-12-10 (i5-12400F, Cyber Coder 35B-A3B Q4_K_M, llama-bench): weights read into RAM ("-lm none",
    # as Ollama does on a CPU) instead of mmap: prompt 60 -> 76 tok/s, output 18 -> 21 (weights repacked for the CPU,
    # no page faults on cold experts). Prompt reading on every logical core: 76 -> 87 tok/s; the output keeps the
    # physical cores (a busy system stays usable).
    argv = [str(exe), "-m", str(gguf), "-c", str(ctx), "-np", "1", "-fa", "on", "-ctk", kv, "-ctv", kv,
            "-t", str(threads()), "-tb", str(batch_threads()), "-lm", cfg["load_mode"] or "none", "--jinja",
            "--slot-save-path", str(kv_dir()), "--host", "127.0.0.1", "--port", str(port), "--no-webui"]
    if extra := str(cfg["extra_args"] or "").strip():
        argv += extra.split()
    return argv


def _tell() -> None:
    from . import localservers
    for pid, c in (load_settings().get("providers") or {}).items():
        if c.get("kind") == "llamacpp":
            localservers.tell(pid)


_ended = 0.0  # when the last server gave its memory back


async def _settled(size: int, wait: float = 20.0) -> None:
    """A model that has just been stopped still gives its memory back for some seconds. Loading the next one on top of it
    has both in RAM at once (a computer went down that way, 2026-12-24): wait until the free memory no longer grows."""
    if not _ended or time.monotonic() - _ended > 60:
        return
    import psutil
    t0, last, still = time.monotonic(), 0, 0
    while time.monotonic() - t0 < wait and still < 4:
        now = psutil.virtual_memory().available
        still = still + 1 if now - last < 64 * 2**20 and now > size * 1.05 else 0
        last = now
        await asyncio.sleep(0.5)


def _stop_proc() -> None:
    global _ended
    p = S.proc
    S.proc, S.model, S.ctx, S.chat = None, "", 0, None
    if p and p.poll() is None:
        p.terminate()  # our own child, by its handle (PID): nothing else is touched
        try:
            p.wait(15)
        except subprocess.TimeoutExpired:
            p.kill()
    PID_FILE.unlink(missing_ok=True)
    if p:
        _ended = time.monotonic()
        _tell()


def stop_orphan() -> bool:
    """App start: a llama-server this app started before a hard exit (crash, killed process) still holds the model's
    RAM. Stopped by the PID it recorded, only when that PID is still our llama-server (same program file)."""
    try:
        rec = json.loads(PID_FILE.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return False
    PID_FILE.unlink(missing_ok=True)
    try:
        import psutil
        p = psutil.Process(int(rec["pid"]))
        if Path(p.exe()).resolve() != Path(rec["exe"]).resolve():
            return False  # the PID was reused by another program
        p.terminate()
        p.wait(15)
        return True
    except Exception:  # noqa: BLE001 - gone already, or no access
        return False


async def _start(model: str, ctx: int) -> None:
    from .providers import ProviderError
    exe = server_exe()
    if not exe:
        raise ProviderError("not_installed", "llama-server is not installed (install.bat or Settings > Providers)")
    info = (await asyncio.to_thread(models)).get(model)
    if not info:
        raise ProviderError("unknown_model", f"llama.cpp: no GGUF file of {model} on this computer")
    import psutil
    if psutil.virtual_memory().available < info["size"] * 1.05:
        await _unload_others()  # a model another server still holds (keep_alive) would sit next to this one in RAM
    await _settled(info["size"])
    from . import memguard
    if memguard.active():
        free = psutil.virtual_memory().available
        if free < info["size"] * 1.05 and memguard.load_check() == "block":
            raise ProviderError("no_memory", f"llama.cpp: {model} needs about {info['size'] / 2**30:.1f} GB, "
                                             f"{free / 2**30:.1f} GB free")
    S.port = _free_port()
    LOG.parent.mkdir(parents=True, exist_ok=True)
    log = open(LOG, "ab")
    # every core works for the model, and below everything else: the computer stays usable meanwhile
    flags = subprocess.CREATE_NO_WINDOW | subprocess.BELOW_NORMAL_PRIORITY_CLASS if os.name == "nt" else 0
    S.proc = subprocess.Popen(command(info["gguf"], ctx, S.port), stdout=log, stderr=subprocess.STDOUT,
                              stdin=subprocess.DEVNULL, creationflags=flags)
    S.model, S.ctx, S.chat = model, ctx, None
    try:  # a hard exit of the app (Windows ends no child with it) is cleaned up at the next start: stop_orphan()
        PID_FILE.write_text(json.dumps({"pid": S.proc.pid, "exe": str(server_exe())}), encoding="utf-8")
    except OSError:
        pass
    t0 = time.monotonic()
    async with httpx.AsyncClient(timeout=5) as c:
        while time.monotonic() - t0 < 600:  # a 20 GB model read from disk the first time
            if S.proc.poll() is not None:
                code = S.proc.returncode
                _stop_proc()
                raise ProviderError("start_failed", f"llama-server ended (exit {code}); see {LOG}")
            try:
                if (await c.get(f"{base_url()}/health")).status_code == 200:
                    memguard._forget_sizes()
                    _tell()
                    return
            except httpx.HTTPError:
                pass
            await asyncio.sleep(0.5)
    _stop_proc()
    raise ProviderError("start_failed", "llama-server did not become ready in 10 minutes")


async def _unload_others() -> None:
    """Idle models of the other local servers give their RAM back before llama-server reads its weights."""
    from . import localservers
    for pid, c in (load_settings().get("providers") or {}).items():
        if (c.get("enabled") or localservers.STATE.get(pid) == "stopping") and c.get("local") and c.get("kind") != "llamacpp":
            await localservers.unload(pid, c)
            global _ended
            _ended = time.monotonic()
    await asyncio.sleep(1.0)


async def release() -> None:
    """Another local model takes over: this chat's KV is saved, the server stops and its RAM comes back."""
    async with _lock():
        await save_current()
        await asyncio.to_thread(_stop_proc)


# ---------------------------------------------------------------- KV files
def cache_name(chat: str, model: str, ctx: int) -> str:
    """Chat + model + window + KV type: a file made under other settings is never read into this server."""
    key = hashlib.sha1(f"{model}|{ctx}|{config()['kv_type']}".encode()).hexdigest()[:10]
    return f"{chat}-{key}.bin"


async def _slot(action: str, name: str) -> dict | None:
    try:
        async with httpx.AsyncClient(timeout=600) as c:
            r = await c.post(f"{base_url()}/slots/0", params={"action": action}, json={"filename": name})
            return r.json() if r.status_code == 200 else None
    except (httpx.HTTPError, ValueError):
        return None


async def save_current() -> dict | None:
    """The chat the server holds goes to disk (chat switch, model switch, app exit)."""
    if not running() or not S.chat:
        return None
    out = await _slot("save", cache_name(S.chat, S.model, S.ctx))
    _trim()
    return out


async def _switch_to(chat: str | None) -> dict:
    """Before a request: the slot must hold this chat's KV (saved / restored as needed)."""
    if chat == S.chat:
        return {"kv": "kept"}
    saved = await save_current()
    S.chat = chat
    if not chat:
        return {"kv": "none", "saved": bool(saved)}
    f = kv_dir() / cache_name(chat, S.model, S.ctx)
    if not f.exists():
        return {"kv": "new", "saved": bool(saved)}
    t0 = time.monotonic()
    res = await _slot("restore", f.name)
    os.utime(f)  # most recently used
    return {"kv": "restored" if res else "restore_failed", "tokens": (res or {}).get("n_restored"),
            "ms": round((time.monotonic() - t0) * 1000), "saved": bool(saved)}


async def prepare(model: str, ctx: int) -> dict:
    """Server up with this model and window, slot holding the current chat. Called by the provider per request."""
    async with _lock():
        if not running() or S.model != model or S.ctx != ctx:
            await save_current()
            await asyncio.to_thread(_stop_proc)
            await _start(model, ctx)
        out = await _switch_to(CURRENT_CHAT.get())
        LAST.update(out)
        return out


LAST: dict = {}


def _trim() -> None:
    cap = float(config()["kv_cap_gb"] or 0) * 2**30
    files = sorted((f for f in kv_dir().glob("*.bin") if f.is_file()), key=lambda f: f.stat().st_mtime)
    total = sum(f.stat().st_size for f in files)
    while cap and total > cap and files:
        f = files.pop(0)
        total -= f.stat().st_size
        f.unlink(missing_ok=True)


def forget_chat(chat: str) -> None:
    """A deleted chat's KV files go with it."""
    if S.chat == chat:
        S.chat = None
    try:
        for f in kv_dir().glob(f"{chat}-*.bin"):
            f.unlink(missing_ok=True)
    except OSError:
        pass


async def shutdown() -> None:
    """App exit: the open chat is saved, then the server (our own child) stops."""
    try:
        await asyncio.wait_for(save_current(), 120)
    except (asyncio.TimeoutError, Exception):  # noqa: BLE001 - exit goes on
        pass
    await asyncio.to_thread(_stop_proc)


def status() -> dict:
    exe = server_exe()
    try:
        inst = json.loads((exe.parent / "install.json").read_text(encoding="utf-8")) if exe else {}
    except (OSError, ValueError):
        inst = {}
    files = list(kv_dir().glob("*.bin"))
    return {"installed": bool(exe), "exe": str(exe or ""), "build": inst.get("tag"), "running": running(),
            "model": S.model, "ctx": S.ctx, "chat": S.chat, "port": S.port, "kv_dir": str(kv_dir()),
            "kv_files": len(files), "kv_gb": round(sum(f.stat().st_size for f in files) / 2**30, 2), "last": LAST}
