"""The switch of a local provider is the switch of its server (user request, 2026-12-22).

On:  Ollama and LM Studio start. Colibri and llama.cpp hold exactly one model, so they start with the model the user
     picks.
Off: the models leave the RAM, then the server stops. An answer being written is waited for.

Only servers of this computer are touched (an address on localhost, and the program is installed here). Processes are
stopped by the port they listen on or as this app's own children, never by name alone.
"""
from __future__ import annotations

import asyncio
import json
import os
import re
import subprocess
import sys
import time

import httpx

from ..config import DATA_DIR, load_settings

_JOBS: set[asyncio.Task] = set()  # starts / stops going on
_LOCKS: dict[str, asyncio.Lock] = {}
STATE: dict[str, str] = {}  # provider -> "starting" | "stopping"
ERROR: dict[str, str] = {}  # provider -> why its last start failed


def tell(pid: str) -> None:
    """Every open window reads this program's state again now, not at its next round."""
    from ..events import bus
    bus.publish("lists", "changed", {"what": f"local:{pid}"})


def _allowed() -> bool:
    return os.environ.get("AIIQ_LOCAL_POWER", "1") != "0"  # the tests never start or stop a program of the computer


def kind_of(pid: str, cfg: dict) -> str:
    """"ollama" | "lmstudio" | "colibri" | "llamacpp", "" for any other server."""
    if not cfg.get("local"):
        return ""
    if cfg.get("kind") == "llamacpp":
        return "llamacpp"
    if not re.search(r"//(?:localhost|127\.|\[::1\]|0\.0\.0\.0)", cfg.get("base_url") or ""):
        return ""  # another computer's server
    if cfg.get("colibri"):
        return "colibri"
    return "ollama" if cfg.get("kind") == "ollama" else "lmstudio" if pid == "lmstudio" else ""


# ---- a server that is closed because nobody needs it yet (Settings > General > "Start programs when needed")
def _known_file(pid: str):
    return DATA_DIR / "cache" / "local_models" / f"{re.sub(r'[^A-Za-z0-9_-]', '_', pid)}.json"


def remember(pid: str, models: list[dict]) -> None:
    """The model list the server gave last: what the app shows while it is closed."""
    f = _known_file(pid)
    text = json.dumps(models, ensure_ascii=False)
    try:
        if not f.is_file() or f.read_text(encoding="utf-8") != text:
            f.parent.mkdir(parents=True, exist_ok=True)
            f.write_text(text, encoding="utf-8")
    except OSError:
        pass


def known(pid: str, cfg: dict) -> list[dict]:
    """The models of a closed server: its files on the disk (Ollama), with what the server said about them last."""
    try:
        last = {m["id"]: m for m in json.loads(_known_file(pid).read_text(encoding="utf-8"))}
    except (OSError, ValueError, KeyError, TypeError):
        last = {}
    if kind_of(pid, cfg) != "ollama":
        return list(last.values())
    from . import localpool
    out = []
    for e in localpool.scan():
        if e["source"] == "ollama":
            out.append(last.get(e["id"]) or {"id": e["id"], "size": e["size"], **localpool.learn(pid, e),
                                             "vision": bool(e.get("mmproj"))})
    return out or list(last.values())


def asleep(pid: str, cfg: dict) -> bool:
    """Closed is its normal state now: switched on, installed here, and started by the first request that needs it."""
    from ..mcp_client import lazy
    from . import router
    return (bool(cfg.get("enabled")) and _allowed() and lazy() and kind_of(pid, cfg) in ("ollama", "lmstudio")
            and bool(router.local_programs().get(pid)))


async def wake(pid: str, cfg: dict) -> None:
    """Before a request: the server is started if it is closed. Raises when it does not come up."""
    if not cfg.get("enabled") or not _allowed() or kind_of(pid, cfg) not in ("ollama", "lmstudio"):
        return
    if await _answers(cfg):
        return
    async with _LOCKS.setdefault(pid, asyncio.Lock()):
        if await _answers(cfg):
            return
        STATE[pid] = "starting"
        tell(pid)
        try:
            up = await start(pid, cfg)
        finally:
            STATE.pop(pid, None)
            tell(pid)
        if up.get("ok"):
            ERROR.pop(pid, None)
            return
        ERROR[pid] = str(up.get("error") or "")
    from .providers import ProviderError
    raise ProviderError("unavailable", f"{cfg.get('name') or pid}: {ERROR[pid]}")


def start_all() -> None:
    """The servers of the switched-on providers, now."""
    from . import router
    here = router.local_programs()
    for pid, cfg in (load_settings().get("providers") or {}).items():
        if cfg.get("enabled") and here.get(pid) and kind_of(pid, cfg) in ("ollama", "lmstudio"):
            switched(pid)


async def unload(pid: str, cfg: dict, keep: str = "") -> None:
    """The provider's models leave the RAM (`keep`: this one stays). A server that is closed is not woken up."""
    from . import router
    kind = kind_of(pid, cfg)
    if kind == "llamacpp":
        from . import llamacpp
        if llamacpp.running():
            await llamacpp.release()  # its chat's KV goes to disk first
    elif kind == "colibri":
        from . import colibri
        if colibri.running() and not (keep and colibri.serving() == keep):
            await asyncio.to_thread(colibri.stop)
    elif cfg.get("kind") == "ollama":
        prov = router.get_provider(pid, require_enabled=False)
        try:
            from . import warm
            warm.stop(keep)
            out = [name for name in await prov.running() if name != keep]
            for name in out:
                await prov.unload(name)
            # Ollama says yes at once but keeps a model until its last request ends (a chat title, the prompt read
            # ahead): the next program loaded its own model next to it (2026-12-22).
            for _ in range(90 if out else 0):
                if not set(out) & set(await prov.running()):
                    break
                await asyncio.sleep(0.5)
        except Exception:  # noqa: BLE001 - closed, or a model that is being loaded
            pass
    elif kind == "lmstudio":
        from . import local_runtime
        if not await local_runtime.lmstudio_running(cfg.get("base_url", "")):
            return
        if lms := router._lms():
            await router._run(lms, "unload", "--all")


async def loaded(pid: str, cfg: dict) -> list[str] | None:
    """The models in memory now; None when this server does not say."""
    from . import router
    if not cfg.get("enabled") and STATE.get(pid) != "stopping":  # switched off, but its last answer is being written
        return []
    kind = kind_of(pid, cfg)
    if kind == "llamacpp":
        from . import llamacpp
        return [llamacpp.S.model] if llamacpp.running() else []
    prov = router.get_provider(pid, require_enabled=False)
    if kind == "colibri":
        from . import colibri
        return [colibri.serving()] if colibri.running() else None if await prov._foreign() else []
    if cfg.get("kind") == "ollama":
        try:
            return await prov.running()
        except Exception:  # noqa: BLE001 - closed
            return []
    if kind == "lmstudio":
        from . import local_runtime
        if not await local_runtime.lmstudio_running(cfg.get("base_url", "")):
            return []
        rows = await prov._lms_models()  # {}: a version before 0.4
        return [k for k, v in rows.items() if v.get("state") == "loaded"] if rows else None
    return None


async def in_memory() -> list[str]:
    """Every local model in the RAM now, with its size: "gemma4-26b (21.7 GB, llama.cpp)"."""
    from . import localpool
    out = []
    for pid, cfg in (load_settings().get("providers") or {}).items():
        for name in (await loaded(pid, cfg) or []) if kind_of(pid, cfg) else []:
            e = await asyncio.to_thread(localpool.named, name)
            size = f"{e['size'] / 2**30:.1f} GB, " if e else ""
            out.append(f"{name.removesuffix(':latest')} ({size}{cfg.get('name') or pid})")
    return out


async def start(pid: str, cfg: dict) -> dict:
    from . import local_runtime, router
    if not _allowed():
        return {"ok": True}
    kind = kind_of(pid, cfg)
    base = (cfg.get("base_url") or "").rstrip("/")
    if kind == "ollama":
        # An Ollama that listens but is slow to answer (a model being loaded on a busy computer) is waited for: it was
        # taken for a closed one and stopped with the work it was doing.
        for _ in range(20):
            if (await local_runtime.server_info(base))["running"]:
                return {"ok": True, "running": True}
            if not await asyncio.to_thread(listeners, local_runtime._port_of(base, 11434)):
                break
            await asyncio.sleep(1)
        return await local_runtime.restart_ollama(base)
    if kind == "lmstudio":
        if await local_runtime.lmstudio_running(base):
            return {"ok": True, "running": True}
        if not (lms := router._lms()):
            return {"ok": False, "error": "not installed"}
        return await local_runtime.start_lmstudio(base, lms, router.lmstudio_exe())
    return {"ok": True, "running": False}


async def stop(pid: str, cfg: dict) -> dict:
    from . import local_runtime, router
    kind = kind_of(pid, cfg)
    if not kind or not _allowed():
        return {"ok": True}
    await unload(pid, cfg)
    if kind == "ollama":
        await asyncio.to_thread(local_runtime._kill_ollama, cfg.get("base_url") or "")
        return {"ok": not (await local_runtime.server_info((cfg.get("base_url") or "").rstrip("/")))["running"]}
    if kind == "lmstudio":
        if await local_runtime.lmstudio_running(cfg.get("base_url", "")) and (lms := router._lms()):
            await router._run(lms, "server", "stop")
        await asyncio.to_thread(local_runtime.close_lmstudio, router.lmstudio_exe())
    return {"ok": True}


async def restart(pid: str, cfg: dict) -> dict:
    """The button in the provider's panel. A server that holds one model comes back with that model."""
    kind = kind_of(pid, cfg)
    if not _allowed():
        return {"ok": True}
    async with _LOCKS.setdefault(pid, asyncio.Lock()):
        STATE[pid] = "starting"
        tell(pid)
        try:
            return await _again(pid, cfg, kind)
        finally:
            STATE.pop(pid, None)
            tell(pid)


async def _again(pid: str, cfg: dict, kind: str) -> dict:
    if kind == "colibri":
        from . import colibri
        await asyncio.to_thread(colibri.stop)
        return await start_colibri(pid)
    if kind == "llamacpp":
        from . import llamacpp
        if not (model := llamacpp.S.model):
            return {"ok": True}
        ctx = llamacpp.S.ctx
        await llamacpp.release()
        await llamacpp.prepare(model, ctx)
        return {"ok": True}
    if kind == "ollama":  # also applies its saved environment variables
        from . import local_runtime
        await unload(pid, cfg)
        return await local_runtime.restart_ollama((cfg.get("base_url") or "").rstrip("/"))
    await stop(pid, cfg)
    return await start(pid, cfg)


async def start_colibri(pid: str = "colibri") -> dict:
    """The model named in its panel, with the window the app's requests use (another one would start it again)."""
    from . import colibri, router
    async with router._SWITCH:
        for other, c in (load_settings().get("providers") or {}).items():  # one local model in the RAM at a time
            if other != pid and kind_of(other, c) and await loaded(other, c):
                await unload(other, c)
        ctx = (await router.context_info(f"{pid}:{colibri.config()['model_id'] or 'colibri'}")).get("current")
        try:
            return await asyncio.to_thread(colibri.start, int(ctx or 0))
        finally:
            tell(pid)


async def _apply(pid: str) -> None:
    """Brings the server to what the switch says now (the user may have pressed it twice)."""
    from . import localpool, router
    try:
        async with _LOCKS.setdefault(pid, asyncio.Lock()):
            cfg = (load_settings().get("providers") or {}).get(pid) or {}
            if cfg.get("enabled"):
                STATE[pid] = "starting"
                out = await start(pid, cfg)
                ERROR.pop(pid, None)
                if not out.get("ok"):
                    ERROR[pid] = str(out.get("error") or "")
            else:
                STATE[pid] = "stopping"
                end = time.monotonic() + 1800
                while router._MAIN_ACTIVE.get(pid) and time.monotonic() < end:
                    await asyncio.sleep(1)  # an answer is being written
                    if ((load_settings().get("providers") or {}).get(pid) or {}).get("enabled"):
                        return  # switched on again meanwhile
                await stop(pid, cfg)
        if cfg.get("enabled") and kind_of(pid, cfg) in ("ollama", "lmstudio"):  # the other two read the files directly
            await asyncio.wait_for(asyncio.shield(asyncio.to_thread(localpool.sync)), 5)
    except asyncio.TimeoutError:
        pass  # a long checksum goes on in its thread
    except Exception as e:  # noqa: BLE001 - said in the panel, never breaks saving a setting
        ERROR[pid] = f"{type(e).__name__}: {e}"[:300]
    finally:
        STATE.pop(pid, None)
        router.invalidate_models(pid)
        tell(pid)


def switched(pid: str) -> None:
    """The provider's switch was moved."""
    cfg = (load_settings().get("providers") or {}).get(pid) or {}
    if not _allowed() or not kind_of(pid, cfg):
        return
    from .. import background
    loop = background.LOOP
    if loop is None or loop.is_closed():
        return
    STATE[pid] = "starting" if cfg.get("enabled") else "stopping"
    tell(pid)

    def go() -> None:
        task = loop.create_task(_apply(pid))
        _JOBS.add(task)
        task.add_done_callback(_JOBS.discard)
    loop.call_soon_threadsafe(go)


async def settled(pid: str, seconds: float = 75) -> None:
    """Waits for a start or stop going on, so the model list asked right after the switch is the real one."""
    end = time.monotonic() + seconds
    while STATE.get(pid) and time.monotonic() < end:
        await asyncio.sleep(0.2)


async def watch() -> None:
    """At the app's start: the servers of the switched-on providers, unless they wait until they are needed. Then: a model
    downloaded or deleted in one program reaches the others."""
    if not _allowed():
        return
    from ..mcp_client import lazy
    from . import localpool
    seen, last = "", None
    while True:
        try:
            on = {p: c for p, c in (load_settings().get("providers") or {}).items() if c.get("enabled") and kind_of(p, c)}
            if last is None and not lazy():
                start_all()
            if on:
                await asyncio.to_thread(localpool.scan, True)
                up = ",".join([p for p, c in on.items() if kind_of(p, c) == "ollama" and await _answers(c)])
                now = f"{localpool.signature()}|{up}|{localpool.enabled()}|{localpool.user_dirs()}"
                if now != seen or "waiting" in localpool._WHY["ollama"].values():
                    seen = now
                    await asyncio.to_thread(localpool.sync)
            last = on
        except Exception:  # noqa: BLE001 - the next round tries again
            pass
        await asyncio.sleep(20)


async def _answers(cfg: dict) -> bool:
    try:
        async with httpx.AsyncClient(timeout=httpx.Timeout(3, connect=0.6)) as c:
            path = "/api/version" if cfg.get("kind") == "ollama" else "/models"
            return (await c.get(f"{(cfg.get('base_url') or '').rstrip('/')}{path}")).status_code < 500
    except httpx.HTTPError:
        return False


def listeners(port: int) -> list[int]:
    """The processes that listen on a port of this computer."""
    import psutil
    try:
        return sorted({c.pid for c in psutil.net_connections("tcp") if c.pid and c.status == psutil.CONN_LISTEN
                       and c.laddr and c.laddr.port == port})
    except (psutil.Error, OSError):
        if sys.platform == "win32":
            return []
        try:  # macOS asks for root to list the connections of other processes
            r = subprocess.run(["lsof", "-nP", f"-iTCP:{port}", "-sTCP:LISTEN", "-t"], capture_output=True, text=True, timeout=10)
            return [int(x) for x in r.stdout.split()]
        except (OSError, ValueError, subprocess.SubprocessError):
            return []
