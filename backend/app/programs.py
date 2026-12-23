"""Is a program running now, and start / stop it (Settings > Modules).

The page used to show one switch per program, and that switch only meant "update by itself": Docker looked switched off
while it ran (2026-12-23). Here is the real state, read from the program itself. Programs that serve something can be
started and stopped; for the others (Git, Node.js ...) there is nothing to run. WSL is only shown: stopping it would take
Docker and the user's own Linux systems with it.
"""
from __future__ import annotations

import asyncio
import os
import shutil
import subprocess
import sys

from . import aside

JOBS: dict[str, str] = {}  # id -> "starting" | "stopping"
ERROR: dict[str, str] = {}
WIN = sys.platform == "win32"


def _local(kind: str) -> tuple[str, dict]:
    from .config import load_settings
    from .llm import localservers
    return next(((p, c) for p, c in (load_settings().get("providers") or {}).items() if localservers.kind_of(p, c) == kind), ("", {}))


def _busy(kind: str) -> bool:
    """A task of the app is writing with this program's model right now."""
    from .llm import router
    return bool(router._MAIN_ACTIVE.get(_local(kind)[0]))


# ---------------------------------------------------------------- Docker
def _docker_open() -> bool:
    """Docker Desktop is open (Windows / macOS), its engine may still be starting; Linux: the service answers."""
    from .tools import searx_local
    if not (WIN or sys.platform == "darwin"):
        return searx_local.docker_up()
    import psutil
    return any((p.info.get("name") or "").lower().startswith("com.docker.backend") for p in psutil.process_iter(["name"]))


def _docker_ready() -> bool:
    if WIN:
        try:
            return "docker_engine" in os.listdir(r"\\.\pipe")
        except OSError:
            return False
    from .tools import searx_local
    return searx_local.docker_up()


async def _docker() -> dict | None:
    from .tools import searx_local
    if not (exe := searx_local.docker_exe()):
        return None
    if not await asyncio.to_thread(_docker_open):
        return {"run": "off"}
    if not await asyncio.to_thread(_docker_ready):
        return {"run": "starting"}
    code, out = await searx_local._run([exe, "ps", "-q"], 10)
    return {"run": "on", "containers": len(out.split()) if code == 0 else 0}


async def _docker_power(on: bool) -> str:
    from .tools import searx_local
    exe = searx_local.docker_exe()
    if on:
        if WIN:
            return "" if await asyncio.to_thread(searx_local.start_docker_desktop) else "Docker Desktop did not start in 3 minutes"
        code, out = await searx_local._run([exe, "desktop", "start"], 240)
    else:
        code, out = await searx_local._run([exe, "desktop", "stop"], 120)
    return "" if code == 0 else out[-300:]


# ---------------------------------------------------------------- the app's own search engine
async def _searxng() -> dict | None:
    from .tools import searx_local
    if searx_local.load().get("backend") not in ("wsl", "docker"):
        return None

    def alive() -> bool:
        import httpx
        try:  # not a search: that one asks the engines on the internet and takes seconds
            return httpx.get(f"{searx_local.URL}/healthz", timeout=2).status_code == 200
        except httpx.HTTPError:
            return False
    return {"run": "on" if await asyncio.to_thread(alive) else "off"}


async def _searxng_power(on: bool) -> str:
    from .tools import searx_local
    if on:
        return "" if await searx_local.ensure(wait=90, open_desktop=True) else "SearXNG did not answer in time"
    if searx_local.load().get("backend") == "docker":
        code, out = await searx_local._run([searx_local.docker_exe(), "stop", "-t", "5", searx_local.DOCKER_NAME], 60)
        return "" if code == 0 else out[-300:]
    await asyncio.to_thread(searx_local.stop)
    return ""


# ---------------------------------------------------------------- local model programs
async def _server(kind: str) -> dict | None:
    from .llm import localservers, router
    pid, cfg = _local(kind)
    if not pid or not router.local_programs().get(pid):
        return None
    if going := localservers.STATE.get(pid):
        return {"run": going}
    if not await localservers._answers(cfg):
        return {"run": "off", "waits": localservers.asleep(pid, cfg), "error": localservers.ERROR.get(pid) or ""}
    return {"run": "on", "models": await localservers.loaded(pid, {**cfg, "enabled": True}) or []}


async def _server_power(kind: str, on: bool) -> str:
    from .llm import localservers, router
    pid, cfg = _local(kind)
    async with localservers._LOCKS.setdefault(pid, asyncio.Lock()):
        out = await (localservers.start if on else localservers.stop)(pid, cfg)
    router.invalidate_models(pid)
    localservers.tell(pid)
    return "" if out.get("ok") else str(out.get("error") or "it still answers")


async def _llamacpp() -> dict | None:
    from .llm import llamacpp
    if not llamacpp.server_exe():
        return None
    on = llamacpp.running()  # it holds one model: it starts with the model the user picks
    return {"run": "on" if on else "off", "waits": True, "start": False, "models": [llamacpp.S.model] if on else []}


async def _llamacpp_power(on: bool) -> str:
    from .llm import llamacpp
    await llamacpp.release()
    return ""


async def _colibri() -> dict | None:
    from .llm import colibri
    if not colibri.launcher():
        return None
    on = colibri.running()
    return {"run": "on" if on else "off", "waits": True, "start": bool(colibri.config().get("model_dir")),
            "models": [colibri.serving()] if on else []}


async def _colibri_power(on: bool) -> str:
    from .llm import colibri, localservers
    if not on:
        await asyncio.to_thread(colibri.stop)
        return ""
    out = await localservers.start_colibri(_local("colibri")[0] or "colibri")
    return "" if out.get("ok") else str(out.get("detail") or out.get("error") or "")


async def _wsl() -> dict | None:
    if not WIN or not (exe := shutil.which("wsl")):
        return None

    def names() -> list[str] | None:
        try:
            r = subprocess.run([exe, "--list", "--running", "--quiet"], capture_output=True, timeout=10,
                               stdin=subprocess.DEVNULL, creationflags=subprocess.CREATE_NO_WINDOW)
        except (OSError, subprocess.SubprocessError):
            return None
        # nothing running: a sentence in Windows' language and an error code
        return r.stdout.decode("utf-16-le", "replace").split() if r.returncode == 0 else []
    run = await asyncio.to_thread(names)
    if run is None:
        return None
    mine = [n for n in run if not n.lower().startswith("docker-desktop")]
    return {"run": "on" if mine else "off", "fixed": True, "systems": mine}


KINDS = {"ollama": (lambda: _server("ollama"), lambda on: _server_power("ollama", on)),
         "lmstudio": (lambda: _server("lmstudio"), lambda on: _server_power("lmstudio", on)),
         "llamacpp": (_llamacpp, _llamacpp_power), "colibri": (_colibri, _colibri_power),
         "docker": (_docker, _docker_power), "searxng": (_searxng, _searxng_power), "wsl": (_wsl, None)}


async def states() -> dict[str, dict]:
    async def one(pid: str) -> dict | None:
        try:
            st = await asyncio.wait_for(KINDS[pid][0](), 15)
        except Exception:  # noqa: BLE001 - one program that does not answer never hides the others
            st = {"run": "unknown"}
        if st is None:
            return None
        if pid in JOBS:
            st["run"] = JOBS[pid]
        if err := ERROR.get(pid) or st.get("error"):
            st["error"] = err
        return {"start": True, "fixed": False, **st}
    rows = await asyncio.gather(*(one(p) for p in KINDS))
    return {p: r for p, r in zip(KINDS, rows, strict=True) if r}


async def power(pid: str, on: bool) -> str:
    """Starts or stops it in the background (the state says "starting" / "stopping"). Returns why it cannot."""
    act = KINDS[pid][1]
    if act is None:
        return "fixed"
    if pid in JOBS:
        return ""
    if not on and pid in ("ollama", "lmstudio", "llamacpp", "colibri") and _busy(pid):
        return "busy"
    JOBS[pid] = "starting" if on else "stopping"
    ERROR.pop(pid, None)

    async def go() -> None:
        try:
            if err := await act(on):
                ERROR[pid] = err
        except Exception as e:  # noqa: BLE001 - said on the row
            ERROR[pid] = str(e)[:300] or type(e).__name__
        finally:
            JOBS.pop(pid, None)
            from .events import bus
            bus.publish("lists", "changed", {"what": f"local:{pid}"})
    aside.background(go())
    return ""
