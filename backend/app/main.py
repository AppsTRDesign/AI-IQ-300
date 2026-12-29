"""AI IQ 300 FastAPI backend: REST control API, event WebSocket, static frontend."""
from __future__ import annotations

import contextlib
import asyncio
import hashlib
import json
import logging
import os
import re
import shutil
import sys
import time
import threading
import uuid
from contextlib import asynccontextmanager
from functools import lru_cache
from io import BytesIO
from pathlib import Path

from fastapi import FastAPI, File, Form, HTTPException, Query, Request, UploadFile, WebSocket, WebSocketDisconnect
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse, Response
from fastapi.staticfiles import StaticFiles
from typing import Any

from pydantic import BaseModel

from . import approvals, aside, db, i18n, policy, sessions, workspace
from .errors import fail, to_http
from .agents import catalog, orchestrator, runstate, steering
from .config import DATA_DIR, FRONTEND_DIST, LANG_DIR, load_settings, save_settings, secret_status, set_secret
from .config import ui_lang
from .events import bus
from .llm import router
from .process_manager import manager


def _quiet_disconnects(loop: asyncio.AbstractEventLoop) -> None:
    """Windows (Proactor loop): when the browser drops a connection it no longer needs (the video player seeks or is
    closed mid-download of a 206 range, a tab closes), asyncio prints a ConnectionResetError [WinError 10054]
    traceback from _call_connection_lost. Nothing failed; only that one message is dropped, every other error still
    reaches the default handler."""
    default = loop.get_exception_handler()

    def handler(lp, context):
        exc = context.get("exception")
        if isinstance(exc, (ConnectionResetError, ConnectionAbortedError, BrokenPipeError)) and \
                "_call_connection_lost" in str(context.get("handle") or context.get("message") or ""):
            return
        if default:
            default(lp, context)
        else:
            lp.default_exception_handler(context)

    loop.set_exception_handler(handler)


@asynccontextmanager
async def lifespan(app: FastAPI):
    from . import background
    background.LOOP = asyncio.get_running_loop()
    # Python gives 4 threads more than the processor has (8 on a small computer). They mostly wait, for pages and files:
    # six models at work at once took them all, and everything else in the app waited behind (2026-12-20).
    from concurrent.futures import ThreadPoolExecutor
    background.LOOP.set_default_executor(ThreadPoolExecutor(max(32, (os.cpu_count() or 4) + 4), "aiiq"))
    if sys.platform == "win32":
        _quiet_disconnects(asyncio.get_running_loop())
    # Processes from a previous backend instance (dev servers the agent started, then the app was closed hard) are
    # no longer supervised: stop the ones still alive, then mark them orphaned. A dev server left on localhost:8000
    # kept running and locked its chat folder.
    # Before v0.10.3 chat files lived in workspace/: move them into chat/<id>/ once.
    await asyncio.to_thread(workspace.migrate_layout)
    _s = load_settings()  # one Cloudflare account id for chat and images (older settings kept it in one place only)
    _a, _b = (_s.get("providers", {}).get("cloudflare") or {}).get("account_id"), (_s.get("media") or {}).get("cloudflare_account")
    if bool(_a) != bool(_b) and "cloudflare" in _s.get("providers", {}):
        save_settings({"providers": {"cloudflare": {"account_id": _a or _b}}, "media": {"cloudflare_account": _a or _b}})
    from . import skillpacks
    _bg(asyncio.to_thread(skillpacks.place_all))  # the guide of the video programs; skill packs of earlier versions go
    await asyncio.to_thread(_stop_orphans)
    from .llm import llamacpp as _llamacpp
    await asyncio.to_thread(_llamacpp.stop_orphan)  # a llama-server left by a hard exit gives its RAM back
    db.execute("UPDATE processes SET state='orphaned' WHERE state IN ('queued','running','cancelling')")
    # Tasks that were running when the app stopped (power cut, crash): shown as interrupted, resumable.
    await asyncio.to_thread(orchestrator.recover_interrupted)
    from .agents import quota_resume
    quota_resume.restore()  # CLI tasks stopped by a plan limit go on when it resets
    from .agents import auto_resume
    from . import office, office_team
    await asyncio.to_thread(office_team.recover)  # the office's board: what was running when the app ended
    _bg(auto_resume.go())  # tasks the app's end cut off, when the user wants that (off by default)
    _bg(office.watch())  # the virtual office's state, from the events of tasks, automations and MCP programs
    from .config import hf_env
    hf_env()  # Hugging Face downloads (speech model, voice packs and their workers): no console warnings
    from . import venvlock
    _bg(asyncio.to_thread(venvlock.lock))  # agents' pip may add packages to the app's .venv, never change the app's
    from . import external_agents
    # every agy this process starts (also `agy mcp add`, logins) leaves its window-opening updater off
    os.environ.setdefault(external_agents.AGY_NO_AUTO_UPDATE, "true")

    async def module_updates_loop() -> None:
        # every installed module (CLI agents, Android SDK / JDK / Gradle / Kotlin, Flutter, Maestro, llama.cpp, WSL,
        # winget tools): checked once a day, updated when a newer version exists and its automatic switch is on
        # (Settings > Modules)
        from . import updates
        await asyncio.sleep(180)
        while True:
            try:
                await updates.daily()
            except Exception:  # noqa: BLE001 - next round
                pass
            await asyncio.sleep(6 * 3600)
    _bg(module_updates_loop())
    from .tools import syntax
    syntax.warm()  # tree-sitter grammars load in the background (first run downloads them)
    from . import hostinfo, toolchain
    toolchain.setup_paths()
    hostinfo.warm()
    from .tools import sysinfo
    sysinfo.warm()  # hardware details + package lists read once in the background: system_info answers at once
    # ffmpeg / composer fetched in the background when missing, then the tool list in the prompt is refreshed
    asyncio.create_task(toolchain.ensure()).add_done_callback(lambda _t: hostinfo.refresh())  # OS build, shells and tool versions for the system prompt, detected once in the background
    from . import mcp_client
    if mcp_client.servers_cfg():  # connected MCP servers start in the background (Settings shows their state)
        async def _mcp_up() -> None:
            from . import connections
            await mcp_client.ensure()
            await connections.microsoft_check()
        _bg(_mcp_up())
    _bg(mcp_client.sleeper())  # their programs run only while they are used
    from . import external_agents as _ext
    _bg(_ext.info())  # Codex CLI / Claude Code found and signed in: the model picker lists them from the start

    async def _agents_watch() -> None:
        """A sign-in or sign-out done outside the app (a terminal) reaches the picker too: the subscription agents
        are checked again every 5 minutes (the health watcher then pushes the change to every window)."""
        while True:
            await asyncio.sleep(300)
            try:
                await _ext.info(force=True)
            except Exception:  # noqa: BLE001 - the next round tries again
                pass
    _bg(_agents_watch())
    warm = asyncio.create_task(router.warm_info())  # model windows ready before the first task asks
    from .llm import localservers
    pool = asyncio.create_task(localservers.watch())  # local servers follow their switch; one pool of model files
    guard = asyncio.create_task(_ram_guard())  # unloads local models before low RAM freezes the computer
    health = asyncio.create_task(_health_watch())  # local servers / settings changes pushed to the UI
    from . import netwatch
    net = asyncio.create_task(netwatch.watch())  # internet drops / returns pushed to the UI; tasks wait and resume
    from .tools import wsl as _wsl
    sites = asyncio.create_task(_wsl.watch())  # WSL PHP sites stay reachable while the app runs
    from .tools import searx_local
    _bg(searx_local.warm(start=True))  # this app's own SearXNG (WSL / Docker)
    from .workflows import schedule as _wf_schedule
    flows = asyncio.create_task(_wf_schedule.watch())  # timed workflows (Workflow Studio) start on their own
    from .workflows import inbox as _wf_inbox
    inbox = asyncio.create_task(_wf_inbox.watch())  # message triggers: Telegram / Discord bots listen while needed
    from . import remote
    if remote.conf().get("enabled"):  # remote control (phone) - off by default
        _bg(remote.start(app))
    from . import aiiq_connect
    if aiiq_connect.conf()["enabled"]:  # the Claude Duet connection - off by default
        _bg(aiiq_connect.start())
    from . import background
    _bg(asyncio.to_thread(background.refresh))
    from . import leftovers
    _bg(leftovers.watch())  # folders of deleted chats that could not be removed yet are tried again
    yield
    await remote.stop()
    await aiiq_connect.stop()
    net.cancel()
    sites.cancel()
    searx_local.stop()  # this app's WSL SearXNG ends with it (Docker's container is left to Docker)
    flows.cancel()
    inbox.cancel()
    from . import keepawake
    keepawake.release_all()  # Linux / macOS: the inhibitor child process ends with the app
    from .llm import colibri
    colibri.stop()  # a Colibri server this app started ends with it (by PID; one the user started is left alone)
    from .llm import llamacpp
    await llamacpp.shutdown()  # the open chat's KV cache goes to disk, then llama-server (our child) stops
    warm.cancel()
    pool.cancel()
    guard.cancel()
    health.cancel()
    await orchestrator.shutdown()  # tasks store their checkpoint and message before the loop closes
    await manager.shutdown()
    from . import places
    places.release()
    from . import mcp_client
    await mcp_client.shutdown()
    from . import social
    await social.finish(look=False)  # a sign-in window left open would hold the browser's profile at the next start
    from .tools import langserver
    await langserver.shutdown()
    db.checkpoint()  # the write-ahead log is folded into the database file
    from .llm import modelstats
    modelstats.flush()


def _net_snapshot() -> dict:
    from . import netwatch
    return netwatch.snapshot()


async def _ram_guard() -> None:
    """Background RAM guard for local models (llm/memguard.py): unload before low memory freezes the computer."""
    from .llm import memguard
    from .agents.orchestrator import ui_text

    def ollama() -> tuple[str, str]:
        """(provider id, base URL) of the enabled local Ollama server (any id, not only the default one)."""
        for pid, cfg in load_settings()["providers"].items():
            if cfg.get("local") and cfg.get("enabled") and cfg.get("kind", pid) == "ollama":
                return pid, (cfg.get("base_url") or "").rstrip("/")
        return "", ""

    def state() -> dict:
        s = load_settings()
        g = s.get("local_guard") or {}
        pid, base = ollama()
        active = s.get("active_model") or ""
        return {"enabled": g.get("enabled", True), "emergency_unload": bool(g.get("emergency_unload")),
                "low": g.get("low", 12), "base_url": base,
                "active": active.partition(":")[2] if pid and active.startswith(pid + ":") else ""}

    def busy(name: str) -> bool:
        pid, _ = ollama()
        return any((r.model or "") == f"{pid}:{name}" for r in orchestrator.RUNS.values())

    fallbacks = {
        "app": "Free {what} is low ({free} GB of {total} GB): the app released {freed} MB of its own caches.",
        "idle": "Free {what} is low ({free} GB of {total} GB): the unused model {model} was unloaded. The model in use "
                "stays loaded.",
        "shrunk": "Free {what} is critically low ({free} GB of {total} GB): the context window of {model} was reduced "
                  "from {old} to {new}. The model stays loaded and no chat memory is lost.",
        "floor": "Free {what} is critically low ({free} GB of {total} GB) and the window of {model} is already at its "
                 "smallest. Close other programs.",
        "unloaded": "Free {what} is critically low ({free} GB of {total} GB): {model} was unloaded (emergency unload is "
                    "on). The chat and the task's progress are kept; type \"continue\" to resume.",
    }

    def notify(kind: str, **info) -> None:
        lang = ui_lang() or "en"
        info["what"] = "VRAM" if info.get("what") == "vram" else "RAM"
        for k in ("old", "new"):
            if isinstance(info.get(k), int):
                info[k] = f"{info[k] // 1024}K"
        text = ui_text(lang, f"ai_guard_{kind}", fallbacks.get(kind, ""), **info)
        bus.publish("model", "memory", {"model": info.get("model") or "", "message": text, "kind": kind})
        if kind in ("shrunk", "unloaded"):
            pid, _ = ollama()
            bus.publish("model", "context", {"model": f"{pid}:{info.get('model')}"})

    async def relief() -> None:
        """The app's other memory nobody is using right now: a browser window no task needs."""
        from .tools.browser import AGENT
        if AGENT.running() and not orchestrator.any_run_active() and not AGENT.lock.locked():
            await AGENT.close()
        # LM Studio: its models are unloaded only when no task uses that server and it is not the chosen one.
        s = load_settings()
        active = (s.get("active_model") or "").partition(":")[0]
        for pid, cfg in s["providers"].items():
            if cfg.get("local") and cfg.get("enabled") and cfg.get("kind", pid) != "ollama" and pid != active \
                    and not cfg.get("colibri") \
                    and not any((r.model or "").startswith(pid + ":") for r in orchestrator.RUNS.values()):
                from .llm import localservers
                await localservers.unload(pid, cfg)

    lms_last = {"t": 0.0}

    async def other_local(free, total, what, now) -> None:
        """LM Studio (and other non-Ollama local servers) at critical memory: the chosen model is made smaller, never
        closed. A task streaming on it is asked to give memory back itself (stop, summarize, smaller window)."""
        if now - lms_last["t"] < 60:
            return
        s = load_settings()
        active = s.get("active_model") or ""
        pid, _, name = active.partition(":")
        cfg = s["providers"].get(pid) or {}
        if not (name and cfg.get("local") and cfg.get("enabled") and cfg.get("kind", pid) != "ollama") \
                or cfg.get("colibri"):  # Colibri streams experts from disk: its window is not what holds the RAM
            return
        lms_last["t"] = now
        if any((r.model or "") == active for r in orchestrator.RUNS.values()):
            if not memguard.pressure(name):
                memguard._PRESSURE[name] = now
            return
        cur = (await router.context_info(active))["current"]
        new = memguard.shrink(name, cur) if cur else None
        if new and await router.reload_local(active, new):
            notify("shrunk", model=name, old=cur, new=new, free=free, total=total, what=what)
        elif not new:
            notify("floor", model=name, free=free, total=total, what=what)

    await memguard.watchdog(state, busy, notify, relief, other_local)


def _stop_orphans() -> None:
    """Kill the process trees of a previous run's still-running processes. Only when the live process with that PID
    is the same program that was started (PIDs are reused), so nothing else is ever touched."""
    import subprocess
    import sys
    for row in db.query("SELECT pid, argv FROM processes WHERE state IN ('queued','running','cancelling') AND pid"):
        try:
            exe = Path(json.loads(row["argv"])[0]).stem.lower()
            if sys.platform == "win32":
                out = subprocess.run(["tasklist", "/FI", f"PID eq {int(row['pid'])}", "/FO", "CSV", "/NH"],
                                     capture_output=True, text=True, timeout=10, creationflags=0x08000000).stdout.lower()
                if exe and f'"{exe}' in out:
                    subprocess.run(["taskkill", "/PID", str(int(row["pid"])), "/T", "/F"], capture_output=True,
                                   timeout=15, creationflags=0x08000000)
            else:
                import os
                import signal
                cmd = Path(f"/proc/{int(row['pid'])}/cmdline")
                if cmd.exists() and exe in cmd.read_bytes().decode(errors="replace").lower():
                    os.killpg(os.getpgid(int(row["pid"])), signal.SIGTERM)
        except Exception:  # noqa: BLE001 - a process that is gone or not ours is simply left alone
            continue


app = FastAPI(title="AI IQ 300", lifespan=lifespan)
from .workflows.api import router as _workflows_router  # noqa: E402  Workflow Studio (/api/workflows)
app.include_router(_workflows_router)
from .workflows.inbox import router as _hooks_router  # noqa: E402  message web hooks of workflows (/api/hooks)
app.include_router(_hooks_router)
from .notify_api import router as _notify_router  # noqa: E402  notification channels + keep-awake (/api/notify)
app.include_router(_notify_router)
from .office_api import router as _office_router  # noqa: E402
app.include_router(_office_router)
_BG: set[asyncio.Task] = set()


def _bg(coro) -> asyncio.Task:
    """A background task that keeps a reference until it ends (an unreferenced task can be collected mid-flight)."""
    task = asyncio.create_task(coro)
    _BG.add(task)
    task.add_done_callback(_BG.discard)
    return task


LOOPBACK = ("127.0.0.1", "localhost", "[::1]")


def _origin_ok(origin: str | None, host: str | None = None, remote: bool = False) -> bool:
    """Allowed origins from settings, plus the app's own page on a loopback address at whatever port it runs on.
    Only loopback names count for the same-origin case, so a DNS-rebinding page cannot pass as the app.
    Requests through the remote server (remote.py) may come from any host name of that server (a LAN address, the
    tunnel's https name): there every /api call also needs a paired device's token, which a foreign page never has."""
    if origin is None or origin in load_settings()["allowed_origins"]:
        return True
    if remote and host:
        return origin.split("://", 1)[-1] == host
    return bool(host) and origin == f"http://{host}" and host.rsplit(":", 1)[0] in LOOPBACK


def _host_ok(host: str | None) -> bool:
    """The name the browser asked for is this computer's own, or one of the allowed origins. A foreign page can point its
    own name at 127.0.0.1 (DNS rebinding): its GET requests are then "same origin" and carry no Origin header, only
    this name gives them away (finding 340). No name at all: not a browser."""
    if not host or host.rsplit(":", 1)[0].lower() in LOOPBACK or host.lower() in LOOPBACK:
        return True
    return host.lower() in {o.split("://", 1)[-1].lower() for o in load_settings()["allowed_origins"]}


def _foreign(request: Request) -> bool:
    """A request to the control API that no page of this app made."""
    h, remote = request.headers, bool(request.scope.get("aiiq_remote"))
    if not _origin_ok(h.get("origin"), h.get("host"), remote) or not (remote or _host_ok(h.get("host"))):
        return True
    # another site's page asking in the background; opening an address (the return from a sign-in) is a navigation
    return h.get("sec-fetch-site") == "cross-site" and h.get("sec-fetch-mode") != "navigate" and not h.get("origin")


from . import config as app_config  # noqa: E402

# A setting or key changed here, on the phone, by the model or by an MCP program: every open window reads it again
app_config.ON_CHANGE.append(runstate.settings_changed)  # tasks at work take the new values over at once
app_config.ON_CHANGE.append(lambda: bus.publish("lists", "changed", {"what": "settings"}))
from . import mcp_client as _mcp_client  # noqa: E402

# An MCP server came up, went down or signed in (also by itself): the pages and the composer's tool list follow
_mcp_client.ON_CHANGE.append(lambda: bus.publish("lists", "changed", {"what": "mcp"}))
from . import social as _social  # noqa: E402

# A social account was signed in or out, or is another one now: the windows and the tasks at work hear it at once
_social.ON_CHANGE.append(lambda text: bus.publish("lists", "changed", {"what": "social"}))
_social.ON_CHANGE.append(runstate.tell_tasks)


def _tell_windows(method: str, path: str, status: int) -> None:
    """Every window (a second tab, the phone, the desktop window) follows a change made in one of them: which list it
    touched goes to all of them over the socket. Before, only the window that made the change saw it."""
    if method in ("GET", "HEAD", "OPTIONS") or not path.startswith("/api/"):
        return
    part = path.split("/")[2:]
    if len(part) > 2 and (part[2] in ("fs", "file", "upload", "undo", "rollback")):
        bus.publish("files", "changed", {"session_id": part[1]})  # also after a delete that stopped half way
    elif status < 400:
        if part[0] == "projects" or (part[0] == "sessions" and (len(part) < 3 or part[2] in ("delete", "fork"))):
            bus.publish("lists", "changed", {"what": "chats"})
        elif part[0] in ("skills", "agents", "mcp") or (part[0] == "workflows" and part[-1] not in ("run", "draft", "stop")):
            bus.publish("lists", "changed", {"what": part[0]})
        elif part[0] == "catalog":  # a skill or an agent written, brought in or deleted
            bus.publish("lists", "changed", {"what": "skills"})
        elif (part[0] in ("languages", "doc-templates", "leftovers", "usage")
              or (part[0] == "environment" and part[-1] not in ("open", "draft"))
              or (part[0] == "external-agents" and part[-1] == "logout") or (part[0] == "models" and part[-1] == "stats")
              or (part[0] == "voices" and (method == "DELETE" or part[-1] in ("install", "save", "add", "clone")))):
            bus.publish("lists", "changed", {"what": part[0]})  # the pages that list these read again (useListTick)
        elif part[0] == "connections":  # its servers and the account shown on both pages
            bus.publish("lists", "changed", {"what": "mcp"})


@app.middleware("http")
async def origin_guard(request: Request, call_next):
    # Blocks cross-site browser requests to the control API (backend binds to loopback by default).
    if request.url.path.startswith("/api") and _foreign(request):
        return JSONResponse({"detail": "origin not allowed"}, status_code=403)
    from .config import REQUEST_LANG
    tok = REQUEST_LANG.set((request.headers.get("x-aiiq-lang") or "").strip()[:12])
    try:
        answer = await call_next(request)
        _tell_windows(request.method, request.url.path, answer.status_code)
        return answer
    finally:
        REQUEST_LANG.reset(tok)


# ---------- projects & sessions ----------
class ProjectIn(BaseModel):
    name: str
    path: str | None = None
    goal: str | None = None  # "What are you working on?": starts the project's AIIQ.md
    folders: list[str] = []  # more folders of the project (Context > Link local folder)


class ProjectPatch(BaseModel):
    name: str | None = None
    pinned: bool | None = None


class SessionIn(BaseModel):
    project_id: str | None = None
    title: str | None = None


@app.get("/api/projects")
def list_projects():
    from . import office_team
    ours = office_team.public()["project"]
    return [{**p, "office": p["id"] == ours} for p in db.query("SELECT * FROM projects ORDER BY pinned DESC, created DESC")]


@app.post("/api/projects")
def create_project(body: ProjectIn):
    if not body.name.strip():
        raise fail(400, "project_name_required", "Project name is required")
    try:
        proj = workspace.create_project(body.name.strip(), body.path or None)
    except ValueError as e:
        raise to_http(e, 400)
    goal = (body.goal or "").strip()
    if goal and not workspace.read_rules(proj).strip():
        # the project's first instruction: the model reads it at the start of every task (Environment > Instructions)
        workspace.write_rules(proj, f"# {proj['name']}\n\n## Goal\n{goal[:workspace.RULES_MAX - 200]}\n")
    if body.folders:
        from . import environment
        try:
            environment.set_extra_folders(f"p:{proj['id']}", [f for f in body.folders if f != proj["path"]])
        except ValueError:
            pass  # a folder gone in the meantime: the project is still made
    return proj


@app.patch("/api/projects/{pid}")
def rename_project(pid: str, body: ProjectPatch):
    if body.name is not None and body.name.strip():
        db.execute("UPDATE projects SET name=? WHERE id=?", (body.name.strip(), pid))
    if body.pinned is not None:
        db.execute("UPDATE projects SET pinned=? WHERE id=?", (int(body.pinned), pid))
    return {"ok": True}


@app.post("/api/projects/{pid}/archive_chats")
def archive_project_chats(pid: str):
    """Archives every chat of the project (they stay on disk and can be restored)."""
    n = db.execute("UPDATE sessions SET archived=1 WHERE project_id=? AND archived=0", (pid,)).rowcount
    return {"archived": n}


@app.get("/api/projects/{pid}/delete_info")
async def project_delete_info(pid: str):
    """What removing a project would leave: its folder, and whether the app made it (a repository imported from
    GitHub, a project created here) - only such a folder can be deleted with it."""
    from . import leftovers
    proj = workspace.get_project(pid)
    if not proj:
        raise fail(404, "project_not_found", "Project not found")
    folder = Path(proj["path"])
    return {"path": str(folder), "own": leftovers.deletable(folder),
            "chats": len(db.query("SELECT id FROM sessions WHERE project_id=?", (pid,))),
            **await asyncio.to_thread(leftovers.measure, folder)}


@app.delete("/api/projects/{pid}")
async def remove_project(pid: str, files: bool = False):
    """Removes the project and its chats from the app; its servers stop. files=true also deletes the project folder,
    only one the app made itself under chat/projects/ (Sorun 60: a repository imported from GitHub stayed on disk
    after its project was removed, and nothing said so)."""
    from . import leftovers
    proj = workspace.get_project(pid)
    folder = Path(proj["path"]) if proj else None
    from . import gone
    # chats that are tasks of the office go with their place on the board, their habits and their runs
    if tids := gone.collect(sids=[r["id"] for r in db.query("SELECT id FROM sessions WHERE project_id=?", (pid,))])["tids"]:
        await gone.wipe(tids=tids)
    chats = db.query("SELECT id FROM sessions WHERE project_id=?", (pid,))
    # its running tasks stop first (a task kept writing into a deleted chat), and every window drops the chats
    await asyncio.gather(*(orchestrator.cancel_session(r["id"], wait=3.0) for r in chats), return_exceptions=True)
    from .agents import quota_resume
    from . import chat_data
    cli: dict[str, list[dict]] = {}
    for srow in chats:
        db.execute("DELETE FROM messages WHERE session_id=?", (srow["id"],))
        quota_resume.cancel(srow["id"])
        bus.publish("session", "deleted", {"session_id": srow["id"]})
    db.execute("DELETE FROM sessions WHERE project_id=?", (pid,))
    db.execute("DELETE FROM projects WHERE id=?", (pid,))
    for srow in chats:  # big chat folders are deleted in the background, tried again and reported when one stays
        sessions.GONE.add(srow["id"])
        cli[srow["id"]] = chat_data.cli_sessions(srow["id"])
        _bg(leftovers.purge(sessions.CHAT_DIR / srow["id"], (proj or {}).get("name") or ""))
    chat_data.forget_project(pid)  # its notes, its variables (secrets), its extra folders

    async def release() -> None:  # its servers first: they hold the folder's files open
        await _release_owned(f"p:{pid}", [r["id"] for r in chats])
        for srow in chats:  # after its servers stopped: their last lines are records too
            await asyncio.to_thread(chat_data.forget_chat, srow["id"], cli[srow["id"]])
        await asyncio.to_thread(chat_data.pack)
        if files and folder and leftovers.deletable(folder):
            await leftovers.purge(folder, proj.get("name") or folder.name, float(proj.get("created") or 0))
    _bg(release())
    return {"ok": True, "path": str(folder or ""), "files_deleted": bool(files and folder and leftovers.deletable(folder))}


def _alive_owners() -> set[str]:
    return ({f"p:{r['id']}" for r in db.query("SELECT id FROM projects")}
            | {f"s:{r['id']}" for r in db.query("SELECT id FROM sessions")})


async def _release_owned(owner: str = "", sids: list[str] | tuple = ()) -> None:
    """What a deleted chat or project still had running goes with it: its dev servers (processes owned "<chat>:...")
    and its WSL sites. Before, both stayed under Servers after the chats were deleted (user report 2026-12-17)."""
    owned = [p["id"] for p in manager.list() if p.get("state") in ("queued", "running")
             and str(p.get("owner", "")).split(":")[0] in set(sids)]
    if owned:
        await asyncio.gather(*(manager.stop(i) for i in owned), return_exceptions=True)
    from .tools import wsl
    if wsl.windows():
        names = [n for n, s in (wsl.load().get("sites") or {}).items() if owner and s.get("owner") == owner]
        if names:
            await wsl.release_sites(names)


class RulesIn(BaseModel):
    text: str = ""


@app.get("/api/projects/{pid}/rules")
def get_project_rules(pid: str):
    proj = workspace.get_project(pid)
    if not proj:
        raise fail(404, "project_not_found", "Project not found")
    return {"text": workspace.read_rules(proj), "path": str(workspace.rules_path(proj))}


@app.put("/api/projects/{pid}/rules")
def put_project_rules(pid: str, body: RulesIn):
    proj = workspace.get_project(pid)
    if not proj:
        raise fail(404, "project_not_found", "Project not found")
    if len(body.text) > workspace.RULES_MAX:
        raise fail(400, "rules_too_long", f"Rules are limited to {workspace.RULES_MAX} characters")
    try:
        workspace.write_rules(proj, body.text)
    except OSError as e:
        raise fail(500, "rules_write_failed", str(e))
    return {"text": workspace.read_rules(proj), "path": str(workspace.rules_path(proj))}


@app.post("/api/projects/{pid}/reveal")
def reveal_project(pid: str):
    from . import environment
    proj = workspace.get_project(pid)
    if not proj:
        raise HTTPException(404)
    try:
        environment.reveal(Path(proj["path"]))
    except OSError as e:
        raise fail(500, "open_failed", str(e))
    return {"ok": True}


# --- Environment panel: folder, instructions, memory list, variables (environment.py) ---------------------------
class EnvWhere(BaseModel):
    sid: str | None = None
    project_id: str | None = None


class FolderRulesIn(EnvWhere):
    text: str = ""


def _env_where(sid: str | None, project_id: str | None) -> tuple[dict | None, str | None]:
    """The chat's project wins over the one the sidebar shows (an opened chat belongs to its own project)."""
    if sid and sid != "new":
        rows = db.query("SELECT project_id FROM sessions WHERE id=?", (sid,))
        if rows:
            return workspace.get_project(rows[0]["project_id"]), sid
        sid = None
    return workspace.get_project(project_id), None


# --- modules: what the setup wizard installed, and the wizard itself as the in-app package manager (2026-12-15) ---------
# installer.py is the one source: `--status-json` gives the catalog with what is on this computer, `--wizard --manage`
# serves the same wizard page the first install used, so the app and the wizard never disagree on a module.
_MODULES: dict = {"at": 0.0, "data": None, "proc": None, "url": ""}
_MODULES_LOCK = threading.Lock()
_MANAGER_LOCK = threading.Lock()  # one start at a time; the status page does not wait for it


def _installer_py() -> Path:
    return Path(__file__).resolve().parents[2] / "installer.py"


@app.get("/api/modules")
def modules_status(fresh: bool = False):
    import subprocess
    with _MODULES_LOCK:
        if (p := _MODULES["proc"]) and p.poll() is not None:  # the module manager was closed: read what it changed
            _MODULES.update(proc=None, url="", at=0.0)
        age = 10 if _MODULES["proc"] else 120
        newest = 0.0  # a pack or voice that came or went since then, whoever did it: read again
        for d in ("skill_packs", "tts"):
            with contextlib.suppress(OSError):
                newest = max(newest, (DATA_DIR / d).stat().st_mtime)
        if _MODULES["data"] and not fresh and newest < _MODULES["at"] and time.time() - _MODULES["at"] < age:
            return _MODULES["data"]
    try:
        out = subprocess.run([sys.executable, "-X", "utf8", str(_installer_py()), "--status-json"], capture_output=True,
                             text=True, encoding="utf-8", errors="replace", timeout=180, stdin=subprocess.DEVNULL,
                             cwd=str(_installer_py().parent), creationflags=0x08000000 if os.name == "nt" else 0)
        line = next((ln for ln in reversed(out.stdout.splitlines()) if ln.startswith("{")), "")
        data = json.loads(line)
    except (OSError, ValueError, subprocess.SubprocessError) as e:
        raise HTTPException(503, f"installer.py --status-json: {e}") from e
    with _MODULES_LOCK:
        _MODULES.update(at=time.time(), data=data)
    from . import skillpacks
    if (packs := skillpacks.installed()) != _MODULES.get("packs"):  # the / list of every open window
        if _MODULES.get("packs") is not None:
            bus.publish("lists", "changed", {"what": "skills"})
        _MODULES["packs"] = packs
    return data


@app.post("/api/app/quit")
def app_quit(request: Request):
    """Stops this app (the next run.bat closes an older one that still holds the port). 127.0.0.1 only, and only with
    the token launcher.py wrote into data/app_control.json, so a web page cannot stop the app."""
    import secrets

    from . import background
    host = request.client.host if request.client else ""
    token = os.environ.get("AIIQ_CONTROL_TOKEN", "")
    if host not in ("127.0.0.1", "::1", "localhost") or not token \
            or not secrets.compare_digest(request.headers.get("x-aiiq-control", ""), token):
        raise HTTPException(403, {"code": "this_pc_only", "message": "local launcher only"})
    background.end()
    return {"ok": True, "pid": os.getpid()}


class BackgroundIn(BaseModel):
    enabled: bool


@app.get("/api/app/background")
def background_status(request: Request):
    from . import background
    _local_only(request)
    return background.status()


@app.put("/api/app/background")
def background_set(body: BackgroundIn, request: Request):
    """On: the app goes on without a window when its window is closed; off: a windowless app ends (background.py)."""
    from . import background
    _local_only(request)
    try:
        background.set_enabled(body.enabled)
    except OSError as e:
        raise to_http(e, 500)
    return background.status()


class AutoIn(BaseModel):
    on: bool


@app.get("/api/modules/updates")
async def module_updates(request: Request, check: bool = False):
    """Installed / latest version of every updatable piece (Settings > Modules) and what is being updated right now;
    check=1 asks every source again."""
    from . import updates
    return {**(await updates.check_all() if check else updates.status()), "local": not request.scope.get("aiiq_remote")}


@app.post("/api/modules/updates/{pid}")
async def module_update(pid: str, request: Request):
    """One piece ("all": every one that is behind) goes into the queue; the answer is the status, which says what is at
    work. The update goes on when the page is left or closed."""
    from . import updates
    _local_only(request)
    if pid != "all" and pid not in updates._pieces():
        raise fail(404, "unknown_piece", "Unknown module part")
    updates.enqueue(updates.behind() if pid == "all" else [pid])
    return {**updates.status(), "local": True}


@app.put("/api/mobile/levels/{api}")
async def mobile_level(api: str, body: AutoIn, request: Request):
    """Android level on / off (Settings > Modules): on installs the level if needed with its Gradle and JDK; only the
    levels that are on reach the models."""
    from . import updates
    _local_only(request)
    if not api.isdigit():
        raise fail(400, "bad_level", "Android level is a number")
    return await updates.set_level(api, body.on)


@app.delete("/api/modules/updates/{pid}")
async def module_update_cancel(pid: str, request: Request):
    """Out of the queue, or the download at work stopped."""
    from . import updates
    _local_only(request)
    updates.cancel(pid)
    return {**updates.status(), "local": True}


@app.put("/api/modules/updates/{pid}/auto")
async def module_update_auto(pid: str, body: AutoIn, request: Request):
    """Updates itself or not; switched on, a newer version that is already known is installed now."""
    from . import updates
    _local_only(request)  # it installs programs on the computer
    if pid not in updates._pieces():
        raise fail(404, "unknown_piece", "Unknown module part")
    updates.set_auto(pid, body.on)
    if body.on and pid in updates.behind():
        updates.enqueue([pid])
    return {**updates.status(), "local": True}


@app.get("/api/modules/power")
async def module_power():
    """Which of the programs that serve something run now (programs.py)."""
    from . import programs
    return await programs.states()


@app.post("/api/modules/power/{pid}")
async def module_power_set(pid: str, body: AutoIn, request: Request):
    from . import programs
    _local_only(request)
    if pid not in programs.KINDS:
        raise fail(404, "unknown_piece", "Unknown module part")
    if why := await programs.power(pid, body.on):
        raise fail(409, f"power_{why}", "A task is using it" if why == "busy" else "It cannot be started or stopped from here")
    return await programs.states()


@app.post("/api/modules/manager")
def modules_manager(request: Request):
    """Starts the setup wizard in manager mode (127.0.0.1 only) and returns its address; the page opens it."""
    import subprocess
    _local_only(request)  # a request through the tunnel also comes from 127.0.0.1
    host = request.client.host if request.client else ""
    if host not in ("127.0.0.1", "::1", "localhost"):
        raise HTTPException(403, {"code": "this_pc_only", "message": "local only"})
    with _MANAGER_LOCK:
        with _MODULES_LOCK:
            p = _MODULES["proc"]
            if p and p.poll() is None and _MODULES["url"]:
                return {"url": _MODULES["url"]}
        p = subprocess.Popen([sys.executable, "-X", "utf8", "-u", str(_installer_py()), "--wizard", "--manage", "--no-window"],
                             stdout=subprocess.PIPE, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, text=True,
                             encoding="utf-8", errors="replace", cwd=str(_installer_py().parent),
                             env={**os.environ, "AIIQ_LANG": str(ui_lang() or "")},
                             creationflags=0x08000000 if os.name == "nt" else 0)
        said, found = threading.Event(), []

        def listen() -> None:  # in a thread: a wizard that prints nothing is waited for 90 s, not for ever
            for line in p.stdout:  # and to its end, so that its pipe never fills up
                if line.startswith("WIZARD_URL ") and not found:
                    found.append(line.split(" ", 1)[1].strip())
                    said.set()
            said.set()
        threading.Thread(target=listen, daemon=True).start()
        said.wait(90)
        if not found:
            p.kill()
            raise HTTPException(500, "wizard did not start")
        with _MODULES_LOCK:
            _MODULES.update(proc=p, url=found[0], at=0.0)  # a fresh status after the manager ran
        return {"url": found[0]}


@app.get("/api/environment")
def get_environment(sid: str | None = None, project_id: str | None = None):
    from . import environment
    mcp = sid == "mcp-server"  # Settings > MCP > This app as a server: the memory of the programs connected over MCP
    proj, sid = _env_where(sid, project_id)
    key = environment.owner_key(proj, sid)
    from . import memory
    folder = environment.folder(proj, sid)
    rules_file = workspace.rules_path(proj) if proj else folder / workspace.RULES_FILE
    return {
        "folder": str(folder),
        "folder_name": folder.name,
        "project": {"id": proj["id"], "name": proj["name"]} if proj else None,
        "rules": {"text": workspace.read_rules(proj) if proj else workspace.read_folder_rules(folder),
                  "path": str(rules_file), "exists": rules_file.is_file()},
        "notes": memory.space_notes("mcp") if mcp else memory.notes_for(proj["id"] if proj else None, sid),
        "note_lists": memory.indexes(["mcp"] if mcp else memory.scopes_for(proj["id"] if proj else None, sid)),
        "note_scope": "mcp" if mcp else memory.own_scope(proj["id"] if proj else None, sid),
        "git": (folder / ".git").exists(),
        "global_rules": load_settings().get("rules") or "",
        "rules_max": workspace.RULES_MAX,
        "memory": environment.memory_items(proj),
        "auto_memory": environment.auto_memory(),
        "env": environment.masked(environment.get_env(key)),
        "env_scope": "project" if proj else ("chat" if sid else ""),
        "folders": [environment.folder_info(f) for f in environment.extra_folders(key)],
    }


# --- where the commands of a chat run (places.py) -------------------------------------------------------------------
class PlaceIn(EnvWhere):
    id: str = "local"
    dir: str = ""
    trust: bool = False  # the user compared the machine's key and trusts it


class PlaceNew(BaseModel):
    kind: str = "ssh"
    name: str = ""
    host: str = ""
    port: int = 0
    identity: str = ""
    dir: str = ""
    tunnel: str = ""


def _place_fail(e):
    logging.getLogger("places").warning("%s: %s", e.code, e)
    return HTTPException(status_code=409, detail={"code": f"place_{e.code or 'error'}", "message": str(e), **e.extra})


def _place_key(sid: str | None, project_id: str | None) -> tuple[str, Path | None]:
    from . import environment
    if sid == "mcp-server":
        return "s:mcp-server", None
    proj, sid = _env_where(sid, project_id)
    return environment.owner_key(proj, sid), (environment.folder(proj, sid) if proj or sid else None)


@app.get("/api/places")
async def get_places(sid: str | None = None, project_id: str | None = None, fresh: bool = False, cloud: bool = True):
    from . import places
    return await places.listing(_place_key(sid, project_id)[0], fresh, cloud)


@app.get("/api/places/current")
def get_place(sid: str | None = None, project_id: str | None = None):
    """Only the chosen one: read from the file, nothing is started or asked."""
    from . import places
    key, root = _place_key(sid, project_id)
    p = places.of(key)
    return {"id": p["id"], "kind": p["kind"], "name": p["name"], "dir": p.get("dir") or "",
            "folder": places.remote_dir(p, root) if root else ""} if p else places.LOCAL


@app.post("/api/places/check")
async def check_place(body: PlaceIn):
    """Starts / reaches the place and tells what it is (system, tools, user). Nothing is chosen yet."""
    from . import places
    if body.id in ("", "local"):
        return places.LOCAL
    if not (p := places.by_id(body.id)):
        raise fail(404, "place_missing", "This place no longer exists")
    try:
        facts = await places.look(p, trust=body.trust)
    except places.PlaceError as e:
        raise _place_fail(e) from None
    return {"id": p["id"], "kind": p["kind"], "name": p["name"], **facts}


@app.put("/api/places")
async def put_place(body: PlaceIn):
    """The chat's (its project's) commands run there from now on. For SSH the folders are made equal at once."""
    from . import places
    key, root = _place_key(body.sid, body.project_id)
    if not key:
        raise fail(400, "env_no_chat", "Start the chat first")
    before = places.of(key)
    try:
        p = places.choose(key, body.id, body.dir)
        did = None
        if p["id"] != "local":
            await places.facts_of(p)
            p = places.of(key) or p
            if p["kind"] != "wsl" and root:
                root.mkdir(parents=True, exist_ok=True)
                did = {k: len(v) for k, v in (await places.equal(p, root)).items()}
    except places.PlaceError as e:
        places.choose(key, before["id"] if before else "local", (before or {}).get("dir") or "")
        raise _place_fail(e) from None
    bus.publish("lists", "changed", {"what": "places"})
    return {"current": {"id": p["id"], "kind": p["kind"], "name": p["name"], "dir": p.get("dir") or ""},
            "folder": places.remote_dir(p, root) if p["id"] != "local" and root else "", "files": did}


@app.post("/api/places")
def add_place(body: PlaceNew):
    from . import places
    try:
        return places.add(**body.model_dump())
    except places.PlaceError as e:
        raise _place_fail(e) from None


@app.delete("/api/places/{pid}")
def delete_place(pid: str):
    from . import places
    if not places.remove(pid):
        raise fail(404, "place_missing", "This place no longer exists")
    return {"ok": True}


class PlaceKey(BaseModel):
    id: str
    password: str = ""  # used once, never kept
    user: str = ""
    identity: str = ""


@app.get("/api/places/key")
def place_public_key():
    """The public half: what a machine without a password sign-in needs in ~/.ssh/authorized_keys."""
    from . import place_setup, places
    try:
        return {"key": place_setup.public_key()}
    except places.PlaceError as e:
        raise _place_fail(e) from None


@app.post("/api/places/key")
async def place_give_key(body: PlaceKey):
    from . import place_setup, places
    if not (p := places.by_id(body.id)):
        raise fail(404, "place_missing", "This place no longer exists")
    try:
        p = await place_setup.give_key(p, body.password, body.user.strip(), body.identity.strip())
    except places.PlaceError as e:
        raise _place_fail(e) from None
    return {"id": p["id"], "kind": p["kind"], "name": p["name"]}


@app.get("/api/places/tunnels")
async def place_tunnels():
    from . import place_setup
    return await place_setup.tunnels()


@app.post("/api/places/tunnels/line")
async def place_tunnel_line():
    """The app's own tunnel and a 24-hour host token for the line the user pastes on the other computer."""
    from . import place_setup, places
    try:
        return await place_setup.host_line()
    except places.PlaceError as e:
        raise _place_fail(e) from None


class PlaceLogin(BaseModel):
    what: str


@app.post("/api/places/login")
async def place_login(body: PlaceLogin):
    from . import place_setup, places
    if body.what not in place_setup.LOGIN:
        raise fail(400, "place_missing", "Nothing to sign in to")
    try:
        return await place_setup.login(body.what)
    except places.PlaceError as e:
        raise _place_fail(e) from None


@app.get("/api/places/login")
def place_login_state(what: str):
    from . import place_setup
    return place_setup.login_state(what)


@app.post("/api/places/login/stop")
def place_login_stop(body: PlaceLogin):
    from . import place_setup
    place_setup.stop_login(body.what)
    return {"ok": True}


@app.post("/api/places/install")
async def place_install(body: PlaceLogin):
    from . import place_setup, places
    if body.what not in place_setup.INSTALL:
        raise fail(400, "place_missing", "Nothing to install")
    try:
        await place_setup.install(body.what)
    except places.PlaceError as e:
        raise _place_fail(e) from None
    return {"ok": True}


class CodespaceNew(BaseModel):
    repo: str
    machine: str
    branch: str = ""


@app.get("/api/places/codespaces/repos")
async def codespace_repos():
    from . import place_setup, places
    try:
        return {"repos": await place_setup.repos()}
    except places.PlaceError as e:
        raise _place_fail(e) from None


@app.get("/api/places/codespaces/machines")
async def codespace_machines(repo: str):
    from . import place_setup, places
    try:
        return {"machines": await place_setup.machines(repo)}
    except places.PlaceError as e:
        raise _place_fail(e) from None


@app.post("/api/places/codespaces")
async def codespace_new(body: CodespaceNew):
    from . import place_setup, places
    try:
        return await place_setup.create_codespace(body.repo, body.machine, body.branch)
    except places.PlaceError as e:
        raise _place_fail(e) from None


@app.delete("/api/places/codespaces/{name}")
async def codespace_end(name: str, delete: bool = False):
    """delete=false only stops it: its files stay and the quota for its hours ends."""
    from . import place_setup, places
    try:
        await place_setup.end_codespace(name, delete)
    except places.PlaceError as e:
        raise _place_fail(e) from None
    return {"ok": True}


class PlaceFolderNew(BaseModel):
    id: str
    path: str
    name: str


@app.post("/api/places/folders")
async def place_folder_new(body: PlaceFolderNew):
    from . import places
    if not (p := places.by_id(body.id)):
        raise fail(404, "place_missing", "This place no longer exists")
    try:
        return await places.new_folder(p, body.path, body.name)
    except places.PlaceError as e:
        raise _place_fail(e) from None


@app.get("/api/places/folders")
async def place_folders(id: str, path: str = ""):  # noqa: A002
    from . import places
    if not (p := places.by_id(id)):
        raise fail(404, "place_missing", "This place no longer exists")
    try:
        return await places.folders(p, path)
    except places.PlaceError as e:
        raise _place_fail(e) from None


class FoldersIn(EnvWhere):
    folders: list[str] = []


@app.put("/api/environment/folders")
def put_environment_folders(body: FoldersIn):
    """Edit environment > Folders: more folders the model may work in besides the main one."""
    from . import environment
    proj, sid = _env_where(body.sid, body.project_id)
    key = environment.owner_key(proj, sid)
    if not key:
        raise fail(400, "env_no_chat", "Start the chat first, then add folders")
    main_folder = str(environment.folder(proj, sid).resolve())
    try:
        out = environment.set_extra_folders(key, [f for f in body.folders if str(Path(f).resolve()) != main_folder])
    except ValueError as e:
        raise fail(400, "folder_not_found", str(e))
    return {"folders": [environment.folder_info(f) for f in out]}


PICK_FOLDER = r'''
import sys, tkinter as tk
from tkinter import filedialog
root = tk.Tk(); root.withdraw(); root.attributes("-topmost", True); root.update()
p = filedialog.askdirectory(parent=root, initialdir=sys.argv[1] or None, title=sys.argv[2], mustexist=True)
sys.stdout.write(p or "")
'''


class PickFolderIn(BaseModel):
    start: str = ""
    title: str = ""


@app.post("/api/fs/pick_folder")
async def pick_folder(body: PickFolderIn, request: Request):
    """The system's own folder dialog (Explorer on Windows), opened on this computer. A phone (remote control)
    cannot see it, so it gets 403 and the page uses its in-app folder browser instead."""
    _local_only(request)
    try:
        proc = await asyncio.create_subprocess_exec(
            sys.executable, "-c", PICK_FOLDER, body.start or "", body.title or "Select a folder",
            stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE)
        try:
            out, err = await asyncio.wait_for(proc.communicate(), 600)
        finally:
            if proc.returncode is None:  # a dialog nobody answered closes with its request
                proc.kill()
    except (OSError, asyncio.TimeoutError) as e:
        raise fail(501, "picker_unavailable", f"The system folder dialog is not available: {e}")
    if proc.returncode:
        raise fail(501, "picker_unavailable", (err or b"").decode("utf-8", "replace")[-300:] or "no folder dialog")
    path = out.decode("utf-8", "replace").strip()
    return {"path": str(Path(path).resolve()) if path else None}


class EnvVarsIn(EnvWhere):
    items: list[dict] = []


@app.put("/api/environment/env")
def put_environment_env(body: EnvVarsIn):
    from . import environment
    proj, sid = _env_where(body.sid, body.project_id)
    try:
        env = environment.set_env(environment.owner_key(proj, sid), body.items)
    except ValueError as e:
        raise fail(400, "env_invalid", str(e))
    return {"env": environment.masked(env)}


class MemoryEditIn(EnvWhere):
    scope: str
    old: str
    new: str | None = None  # None: delete


@app.post("/api/environment/memory")
def edit_environment_memory(body: MemoryEditIn):
    from . import environment
    proj, _ = _env_where(body.sid, body.project_id)
    try:
        environment.edit_memory(proj, body.scope, body.old, body.new)
    except KeyError:
        raise fail(404, "memory_not_found", "This rule is no longer in the file")
    return {"memory": environment.memory_items(proj)}


class OnIn(BaseModel):
    on: bool


@app.put("/api/environment/auto_memory")
def put_auto_memory(body: OnIn):
    save_settings({"agent": {"auto_memory": body.on}})
    return {"auto_memory": body.on}


@app.put("/api/environment/folder_rules")
def put_folder_rules(body: FolderRulesIn):
    """The folder's AIIQ.md (a project's, or a chat's own folder): read at the start of every task there."""
    from . import environment
    if len(body.text) > workspace.RULES_MAX:
        raise fail(400, "rules_too_long", f"Rules are limited to {workspace.RULES_MAX} characters")
    proj, sid = _env_where(body.sid, body.project_id)
    if proj:
        workspace.write_rules(proj, body.text)
        return {"text": body.text.strip(), "path": str(workspace.rules_path(proj))}
    path = workspace.write_folder_rules(environment.folder(proj, sid), body.text)
    return {"text": body.text.strip(), "path": str(path)}


class NoteIn(BaseModel):
    name: str
    body: str
    description: str = ""
    type: str = "project"
    scope: str = ""  # note_scope of GET /api/environment; an edited note stays where it is


class MemoryPreviewIn(EnvWhere):
    sources: list[str] = []  # ids of memory_import.sources()
    files: list[dict] = []  # [{name, text}] Markdown files the user picked


class MemoryImportIn(EnvWhere):
    items: list[dict] = []
    scope: str = ""


@app.get("/api/memory")
def list_memory(project_id: str | None = None, sid: str | None = None):
    from . import memory
    proj, sid = _env_where(sid, project_id)
    from .agents import experience
    if not (proj or sid):
        return {"notes": memory.all_notes()}
    notes, lessons = memory.notes_for(proj["id"] if proj else None, sid), experience.listing(memory.own_scope(proj["id"] if proj else None, sid))
    ids = sorted({x["chat"] for x in [*notes, *lessons] if x.get("chat")})
    names = db.query(f"SELECT id,title FROM sessions WHERE id IN ({','.join('?' * len(ids))})", tuple(ids)) if ids else []
    return {"notes": notes, "lessons": lessons, "chats": {r["id"]: r["title"] for r in names}}  # where each was learned


@app.delete("/api/memory/lessons/{role}/{lesson_id}")
def delete_lesson(role: str, lesson_id: str, project_id: str | None = None, sid: str | None = None):
    """What the agents of a team learned in this project (or chat): one lesson is thrown away."""
    from . import memory
    from .agents import experience
    proj, sid = _env_where(sid, project_id)
    if not experience.remove(memory.own_scope(proj["id"] if proj else None, sid), role, lesson_id):
        raise fail(404, "memory_not_found", "This lesson no longer exists")
    return {"ok": True}


@app.get("/api/memory/import/sources")
def memory_import_sources(sid: str | None = None, project_id: str | None = None):
    from . import environment, memory_import
    proj, sid = _env_where(sid, project_id)
    return {"sources": memory_import.sources(environment.folder(proj, sid))}


@app.post("/api/memory/import/preview")
def memory_import_preview(body: MemoryPreviewIn):
    from . import environment, memory, memory_import
    proj, sid = _env_where(body.sid, body.project_id)
    try:
        return memory_import.preview(environment.folder(proj, sid), body.sources, body.files,
                                     memory.notes_for(proj["id"] if proj else None, sid))
    except ValueError as e:
        raise fail(400, "memory_import", str(e))


@app.post("/api/memory/import")
def memory_import_apply(body: MemoryImportIn):
    from . import memory, memory_import
    proj, sid = _env_where(body.sid, body.project_id)
    return memory_import.apply(body.items, "mcp" if body.scope == "mcp" else memory.own_scope(proj["id"] if proj else None, sid))


@app.post("/api/memory")
def create_memory(body: NoteIn):
    from . import memory
    try:
        return memory.save(body.name, body.body, body.description, body.type, body.scope)
    except ValueError as e:
        raise fail(400, "memory_invalid", str(e))


@app.put("/api/memory/{note_id}")
def update_memory(note_id: str, body: NoteIn):
    from . import memory
    if not (old := memory.get(note_id)):
        raise fail(404, "memory_not_found", "This note no longer exists")
    try:
        return memory.save(body.name, body.body, body.description, body.type, old["scope"], note_id=note_id)
    except ValueError as e:
        raise fail(400, "memory_invalid", str(e))


@app.delete("/api/memory/{note_id}")
def delete_memory(note_id: str):
    from . import memory
    from .agents import memory_keeper
    note = memory.get(note_id)
    if not note or not memory.delete(note_id):
        raise fail(404, "memory_not_found", "This note no longer exists")
    memory_keeper.recard(note_id, note, "deleted")
    return {"ok": True}


@app.put("/api/environment/global_rules")
def put_global_rules(body: RulesIn):
    if len(body.text) > workspace.RULES_MAX:
        raise fail(400, "rules_too_long", f"Rules are limited to {workspace.RULES_MAX} characters")
    save_settings({"rules": body.text.strip()})
    return {"text": body.text.strip()}


class EnvOpenIn(EnvWhere):
    what: str = "folder"  # folder | terminal
    path: str | None = None  # one of the environment's added folders instead of the main one


@app.post("/api/environment/open")
def environment_open(body: EnvOpenIn):
    from . import environment
    proj, sid = _env_where(body.sid, body.project_id)
    path = environment.folder(proj, sid)
    if body.path:  # only a folder the environment really holds
        inside = Path(body.path).is_dir() and Path(body.path).resolve().is_relative_to(path.resolve())  # a folder of the work area itself
        if not inside and body.path not in environment.extra_folders(environment.owner_key(proj, sid)):
            raise fail(404, "folder_not_found", "This folder is not part of the environment")
        path = Path(body.path)
    path.mkdir(parents=True, exist_ok=True)
    try:
        if body.what == "terminal":
            return {"ok": True, "program": environment.open_terminal(path)}
        environment.reveal(path)
    except OSError as e:
        raise fail(500, "open_failed", str(e))
    return {"ok": True}


class DraftIn(EnvWhere):
    model: str
    lang: str | None = None


@app.post("/api/environment/draft")
async def environment_draft(body: DraftIn):
    """A first AIIQ.md written by the chosen model from the folder; the user reviews it before saving."""
    from . import environment
    proj, sid = _env_where(body.sid, body.project_id)
    lang = (body.lang or ui_lang() or "tr").lower()
    folder = Path(proj["path"]) if proj else environment.folder(proj, sid)
    msgs = environment.draft_messages(folder, lang, workspace.read_rules(proj) if proj else workspace.read_folder_rules(folder))
    try:
        reply = await asyncio.wait_for(router.complete(body.model, msgs, {"temperature": 0.2}), 180)
    except Exception as e:  # noqa: BLE001  busy / out of quota / offline
        raise fail(502, "draft_failed", f"{type(e).__name__}: {str(e)[:300]}") from None
    text = environment.clean_draft(reply)
    if not text:
        raise fail(502, "draft_failed", "The model returned nothing")
    return {"text": text}


class MkdirIn(BaseModel):
    parent: str
    name: str


@app.post("/api/fs/mkdir")
def fs_mkdir(body: MkdirIn):
    import re
    name = body.name.strip()
    if not name or re.search(r'[<>:"/\\|?*]', name) or name in (".", ".."):
        raise fail(400, "invalid_name", "Invalid folder name")
    parent = Path(body.parent).expanduser().resolve()
    if not parent.is_dir():
        raise fail(400, "folder_not_found", "Parent folder not found")
    target = parent / name
    try:
        target.mkdir()
    except FileExistsError:
        raise fail(409, "name_exists", "A folder with this name already exists")
    except OSError as e:
        raise to_http(e, 400)
    return {"path": str(target)}


@app.get("/api/fs/dirs")
def fs_dirs(path: str = ""):
    try:
        return workspace.list_dirs(path)
    except ValueError as e:
        raise to_http(e, 400)


@app.get("/api/search")
def search_chats(q: str = "", limit: int = 40):
    """Full-text search over every chat's messages (sidebar search): newest hits first, each with its chat."""
    return {"results": db.search(q[:200], max(1, min(limit, 100))) if q.strip() else []}


@app.get("/api/sessions")
def list_sessions(project_id: str | None = None):
    cols = "id, project_id, title, created, updated, pinned, archived, context_used, unread, title_auto"
    if project_id:
        return db.query(f"SELECT {cols} FROM sessions WHERE project_id=? AND archived=0 "
                        "ORDER BY pinned DESC, updated DESC", (project_id,))
    return db.query(f"SELECT {cols} FROM sessions WHERE archived=0 ORDER BY pinned DESC, updated DESC LIMIT 1000")


@app.post("/api/sessions")
def create_session(body: SessionIn):
    sid, now = uuid.uuid4().hex[:12], time.time()
    db.execute("INSERT INTO sessions(id,project_id,title,created,updated) VALUES(?,?,?,?,?)",
               (sid, body.project_id, body.title or "", now, now))
    return db.query("SELECT * FROM sessions WHERE id=?", (sid,))[0]


def _session(sid: str) -> dict:
    rows = db.query("SELECT * FROM sessions WHERE id=?", (sid,))
    if not rows:
        raise fail(404, "session_not_found", "Chat not found")
    return rows[0]


STEP_DETAIL_SHOWN = 2000  # characters of a stored step's detail sent with the chat; the rest loads when opened


def _light_steps(row: dict) -> None:
    """A chat page carries every step of every answer: whole files written, long command outputs and notes made a
    long chat megabytes to load and render. Long details go out cut; the step loads in full when the user opens it."""
    for i, s in enumerate((row.get("meta") or {}).get("steps") or []):
        d = s.get("detail")
        if isinstance(d, str) and len(d) > STEP_DETAIL_SHOWN:
            s["detail"] = d[:STEP_DETAIL_SHOWN]
            s["lazy"] = {"mid": row["id"], "i": i, "chars": len(d)}


@app.get("/api/messages/{mid}/steps/{i}")
def message_step(mid: int, i: int):
    """One stored step in full (opened in the trace after the chat loaded it cut)."""
    rows = db.query("SELECT meta FROM messages WHERE id=?", (mid,))
    steps = (json.loads(rows[0]["meta"] or "{}").get("steps") or []) if rows else []
    if not 0 <= i < len(steps):
        raise fail(404, "not_found", "No such step")
    return steps[i]


@app.get("/api/sessions/{sid}/messages")
def get_messages(sid: str, limit: int = 0, before: int | None = None):
    """All messages, or (limit > 0) the latest `limit` ones before message id `before`: a long chat opens with
    its last page and loads older pages while the user scrolls up. The 'X-Has-More' answer says if older exist."""
    if limit > 0:
        rows = db.query("SELECT * FROM messages WHERE session_id=? AND id<? ORDER BY id DESC LIMIT ?",
                        (sid, before or 1 << 62, limit + 1))
        more = len(rows) > limit
        rows = list(reversed(rows[:limit]))
    else:
        rows, more = db.query("SELECT * FROM messages WHERE session_id=? ORDER BY id", (sid,)), False
    for r in rows:
        r["meta"] = json.loads(r["meta"] or "{}")
        r["meta"].pop("sent", None)  # the request as the local model read it (B12): for the model only
        if limit > 0:
            _light_steps(r)
    if sid and limit > 0:
        db.execute("UPDATE sessions SET unread=0 WHERE id=?", (sid,))
        return {"messages": rows, "has_more": more}
    return rows


@app.delete("/api/sessions/{sid}/messages/{mid}")
def delete_message(sid: str, mid: int):
    """Removes one message from the chat (and so from what later turns send to the model)."""
    if orchestrator.active_run(sid):
        run = orchestrator.active_run(sid)
        rows = db.query("SELECT MAX(id) AS m FROM messages WHERE session_id=? AND role='user'", (sid,))
        if rows and rows[0]["m"] == mid and run:
            raise fail(409, "run_busy", "This message belongs to the running task")
    n = db.execute("DELETE FROM messages WHERE session_id=? AND id=?", (sid, mid)).rowcount
    if not n:
        raise fail(404, "message_not_found", "Message not found")
    # a summary made of it goes too (as with several messages at once), and the meter counts again
    db.execute("UPDATE sessions SET context_used=0, context_stats=NULL WHERE id=?", (sid,))
    db.execute("UPDATE sessions SET summary=NULL, summary_upto=0 WHERE id=? AND summary_upto>=?", (sid, mid))
    return {"ok": True}


class SessionPatch(BaseModel):
    title: str | None = None
    pinned: bool | None = None
    archived: bool | None = None
    unread: bool | None = None
    project_id: str | None = None
    move: bool = False  # project_id is applied only with move=true (null = no project)


@app.patch("/api/sessions/{sid}")
def patch_session(sid: str, body: SessionPatch):
    data = body.model_dump(exclude_none=True)
    move = data.pop("move", False)
    data.pop("project_id", None)
    for k, v in data.items():
        if k == "title":  # typed by the user: plain text, and the app never renames this chat again
            v = orchestrator.clean_title(str(v)) or str(v)[:70]
            db.execute("UPDATE sessions SET title_auto=0 WHERE id=?", (sid,))
        db.execute(f"UPDATE sessions SET {k}=? WHERE id=?", (int(v) if isinstance(v, bool) else v, sid))
    if move:
        if orchestrator.active_run(sid):
            raise fail(409, "run_busy", "This chat is still working; wait for it or stop it first")
        if body.project_id and not workspace.get_project(body.project_id):
            raise fail(404, "project_not_found", "Project not found")
        db.execute("UPDATE sessions SET project_id=? WHERE id=?", (body.project_id or None, sid))
    return _session(sid)


@app.post("/api/sessions/{sid}/fork")
def fork_session(sid: str):
    """A separate copy of the chat: same project, messages and summary; later work in either stays apart."""
    src = _session(sid)
    new, now = uuid.uuid4().hex[:12], time.time()
    db.execute("INSERT INTO sessions(id,project_id,title,created,updated,summary,summary_upto,context_used,context_stats) "
               "VALUES(?,?,?,?,?,?,?,?,?)", (new, src["project_id"], (src["title"] or "")[:54] + " (2)", now, now,
                                             src["summary"], 0, src["context_used"], src["context_stats"]))
    from . import memory
    memory.copy_chat(sid, new)
    upto = src["summary_upto"] or 0
    mapped = 0
    for r in db.query("SELECT role, content, meta, id FROM messages WHERE session_id=? ORDER BY id", (sid,)):
        mid = db.add_message(new, r["role"], r["content"], json.loads(r["meta"] or "{}"))
        if r["id"] <= upto:
            mapped = mid
    db.execute("UPDATE sessions SET summary_upto=? WHERE id=?", (mapped, new))
    if not src["project_id"]:
        # A chat without a project works in its own folder: the copy gets its files too (the copied messages name
        # them), plus the working state, but not rebuildable dependency folders.
        try:
            old_root, new_root = sessions.CHAT_DIR / sid, sessions.CHAT_DIR / new
            if old_root.is_dir():
                shutil.copytree(old_root, new_root, dirs_exist_ok=True,
                                ignore=shutil.ignore_patterns("node_modules", ".venv", "venv", "__pycache__", ".git",
                                                              "messages.jsonl", "session.json"))
        except OSError as e:
            import logging
            logging.getLogger("aiiq").warning("fork: copying the chat folder failed: %s", e)
    return _session(new)


@app.get("/api/sessions/{sid}/export")
def export_session(sid: str):
    """The chat as Markdown (share / copy)."""
    s = _session(sid)
    out = [f"# {s['title'] or 'Chat'}\n"]
    for r in db.query("SELECT role, content, created FROM messages WHERE session_id=? ORDER BY id", (sid,)):
        who = "**User**" if r["role"] == "user" else "**AI IQ 300**"
        out.append(f"{who} · {time.strftime('%Y-%m-%d %H:%M', time.localtime(r['created']))}\n\n{r['content'] or ''}\n")
    return {"title": s["title"], "markdown": "\n---\n\n".join(out)}


@app.get("/api/sessions/{sid}/active")
def active(sid: str):
    return orchestrator.active_run(sid) or {}


# ---------- the chat's ledger and working memory (Environment > Memory) ----------
# What the agent really carries into its prompts, shown as it is. The engine's evidence (files, commands, failures,
# checks, tasks) is read-only; the user's own notes are separate and editable. Every call checks that the chat exists.
class LedgerNoteIn(BaseModel):
    text: str


def _ledger_sid(sid: str) -> dict:
    sess = _session(sid)  # 404 for a chat that does not exist
    try:
        sessions.path(sid, create=False)  # and only a valid chat id ever reaches the file system
    except ValueError:
        raise fail(400, "session_invalid", "Invalid chat id")
    return sess


@app.get("/api/sessions/{sid}/ledger")
def get_ledger(sid: str):
    from .agents import ledger
    _ledger_sid(sid)
    led = ledger.load(sid)
    if led and (cur := led.get("current")):
        cur["running"] = ledger.is_running(cur)
    return {"schema": ledger.SCHEMA, "ledger": led, "view": ledger.view(sid), "servers": ledger.live_servers(sid)}


@app.post("/api/sessions/{sid}/ledger/notes")
def add_ledger_note(sid: str, body: LedgerNoteIn):
    from .agents import ledger
    _ledger_sid(sid)
    try:
        return ledger.add_note(sid, body.text)
    except ValueError:
        raise fail(400, "note_empty", "The note is empty")


@app.put("/api/sessions/{sid}/ledger/notes/{nid}")
def edit_ledger_note(sid: str, nid: str, body: LedgerNoteIn):
    from .agents import ledger
    _ledger_sid(sid)
    try:
        ok = ledger.edit_note(sid, nid, body.text)
    except ValueError:
        raise fail(400, "note_empty", "The note is empty")
    if not ok:
        raise fail(404, "note_not_found", "Note not found")
    return {"ok": True}


@app.delete("/api/sessions/{sid}/ledger/notes/{nid}")
def delete_ledger_note(sid: str, nid: str):
    from .agents import ledger
    _ledger_sid(sid)
    if not ledger.edit_note(sid, nid, None):
        raise fail(404, "note_not_found", "Note not found")
    return {"ok": True}


@app.delete("/api/sessions/{sid}/ledger")
def clear_ledger(sid: str):
    """Forget the chat's ledger (refused while a task runs: it writes the ledger as it goes)."""
    from .agents import ledger
    _ledger_sid(sid)
    if orchestrator.active_run(sid):
        raise fail(409, "chat_busy", "The chat is working; stop the task first")
    ledger.clear(sid)
    return {"ok": True}


@app.get("/api/sessions/{sid}/workmem")
def get_workmem(sid: str):
    """The last working-memory block sent during a run, or the current disk view while idle."""
    from .agents import workmem
    from .agents.runstate import RUNS
    sess = _ledger_sid(sid)
    run = next((r for r in RUNS.values() if r.session["id"] == sid), None)
    if run and run.sent_workmem is not None:
        return {"text": run.sent_workmem, "running": True, "sent": True}

    class _Idle:  # no task running: only the chat's recorded files (the ledger), nothing made "in this task"
        steps: list = []
        started = 0
    text = workmem.view(run or _Idle(), workspace.session_root(sess), sid)
    return {"text": text, "running": bool(run)}


@app.get("/api/sessions/{sid}/context")
async def session_context(sid: str, model: str):
    sess = _session(sid) if sid != "new" else {}
    # A running task: its live count and model, never the stored value from the end of the previous task (opening
    # the panel mid-task used to reset a red meter to the old, lower number).
    live = orchestrator.live_context(sid) if sess else None
    if live and live["model"]:
        model = live["model"]
    try:
        info = await router.context_info(model)
    except router.ProviderError as e:
        # A model remembered by the browser whose provider is now off or gone: a plain answer, no server traceback
        raise HTTPException(409, f"{e.code}: {e}") from None
    used = live["used"] if live else (
        sess.get("context_used") or (orchestrator.estimate_tokens(orchestrator._history(sid)) if sess else 0))
    stats = (live or {}).get("stats") or (json.loads(sess["context_stats"]) if sess.get("context_stats") else {})
    outputs: dict[str, dict] = {}
    if sess:  # files this chat wrote (newest first): the running task's steps, then the recorded ones
        running = [list(reversed(r.steps)) for r in list(orchestrator.RUNS.values())
                   if (r.session or {}).get("id") == sid]
        stored = _stored_file_steps(sid)
        gone: set[str] = set()  # newest first: a delete seen before a write means the file is gone now
        for steps in (*running, stored):
            for st in steps:
                d = st.get("data") or {}
                if d.get("made"):  # what an answer handed over: files of commands, of members, of Codex / Claude Code
                    for p in d["made"]:
                        outputs.setdefault(p, {"path": p, "ts": st.get("ts")})
                    continue
                if st.get("status") != "done" or not d.get("path"):
                    continue
                if d.get("tool") == "delete_file" and d["path"] not in outputs:
                    gone.add(d["path"])
                elif d.get("tool") in ("write_file", "edit_file", "make_doc") and d["path"] not in gone:
                    outputs.setdefault(d["path"], {"path": d["path"], "ts": st.get("ts")})
        # Deleted or moved later by a command: a file that is not on disk is no output any more.
        root = workspace.session_root(sess)
        outputs = {p: o for p, o in outputs.items()
                   if (Path(p) if Path(p).is_absolute() else root / p).exists()} if root else outputs
        if root and outputs:  # the package a build left in dist/ is what the chat was about: first in the list
            from .agents import factory
            if (pack := await asyncio.to_thread(factory.app_file, root)):
                rel = Path(pack).resolve().relative_to(root.resolve()).as_posix()
                outputs = {rel: {"path": rel, "ts": int(Path(pack).stat().st_mtime)}, **{p: o for p, o in outputs.items() if p != rel}}
    tasks = [p for p in manager.list() if str(p.get("owner", "")).startswith(f"{sid}:")]
    try:  # plan 6: where trimming starts, in the meter's units (the panel's buffer)
        from .agents.history import FIXED_PARTS
        fixed = sum(int(v) for k, v in stats.items() if k in FIXED_PARTS)
        # the running turn's own point holds only for the window that turn ran with
        turn_at = stats.get("_compress_at") if live and live.get("window") in (0, info["current"]) else 0
        compress_at = int(min(info["current"], turn_at or orchestrator.compress_point(info, fixed)))
    except Exception:  # noqa: BLE001
        compress_at = 0
    return {**info, "used": used, "summarized": bool(sess.get("summary")), "stats": stats,
            "outputs": list(outputs.values())[:100], "tasks": tasks, "compress_at": compress_at}


_FILE_STEPS: dict[str, tuple] = {}  # sid -> ((last assistant id, count), file steps newest first)


def _stored_file_steps(sid: str) -> list[dict]:
    """The file steps (write / edit / make_doc / delete) of a chat's stored answers, newest first. Plan 8
    (2026-12-09): parsed once per change of the chat's answers - every panel open, task end and live resync parsed the
    meta JSON of every answer of a long chat again."""
    row = db.query("SELECT MAX(id) AS m, COUNT(*) AS n FROM messages WHERE session_id=? AND role='assistant'", (sid,))
    key = (row[0]["m"], row[0]["n"]) if row else (None, 0)
    hit = _FILE_STEPS.get(sid)
    if hit and hit[0] == key:
        return hit[1]
    out = []
    for r in db.query("SELECT meta, created FROM messages WHERE session_id=? AND role='assistant' ORDER BY id DESC", (sid,)):
        try:
            meta = json.loads(r["meta"] or "{}")
        except ValueError:
            continue
        steps = meta.get("steps") or []
        made = [*(meta.get("outputs") or []), *(f["path"] for f in (meta.get("changes") or {}).get("files") or []
                                                if f.get("path") and f.get("status") != "deleted")]
        if made:
            out.append({"status": "done", "ts": r["created"], "data": {"made": made[:200]}})
        out += [st for st in steps if (st.get("data") or {}).get("tool") in
                ("write_file", "edit_file", "make_doc", "delete_file")]
    if len(_FILE_STEPS) > 200:
        _FILE_STEPS.pop(next(iter(_FILE_STEPS)))
    _FILE_STEPS[sid] = (key, out)
    return out


class CompressIn(BaseModel):
    model: str


@app.post("/api/sessions/{sid}/compress")
async def compress_session(sid: str, body: CompressIn):
    from .llm.providers import ProviderError
    _session(sid)
    if orchestrator.active_run(sid):
        raise fail(409, "compress_busy", "Cannot compress while the chat is running")
    from . import external_agents
    if external_agents.main_agent(body.model):  # Codex CLI / Claude Code / Antigravity: their own session
        from .agents import external_main
        try:
            return await external_main.compress(_session(sid), body.model)
        except RuntimeError as e:
            raise fail(502, "compress_failed", str(e))
    await orchestrator._await_bg_compress(sid)  # one already running in the background writes the same summary
    try:
        return await orchestrator.compress(sid, body.model, keep_recent=2)
    except ProviderError as e:
        raise to_http(e, 502)


class IdsIn(BaseModel):
    ids: list = []
    all: bool = False


@app.post("/api/sessions/delete")
async def delete_sessions(body: IdsIn):
    """Several chats at once (the selection in the chat list): each with everything it has, like delete_session."""
    sids = [str(x) for x in body.ids][:500]
    # All of them stop at once (not one after another, each waiting up to 8 s for its task), and the folders go in
    # the background: the chats disappear right away instead of after minutes of node_modules being deleted.
    from . import gone
    await asyncio.gather(*(orchestrator.cancel_session(s, wait=3.0) for s in sids), return_exceptions=True)
    return {"ok": True, "deleted": len(sids), "gone": await gone.wipe(sids=sids, stopped=True)}


@app.post("/api/sessions/{sid}/messages/delete")
async def delete_messages(sid: str, body: IdsIn):
    """Selected messages (or all) of a chat, with what was built from them: their lines in the chat record
    (messages.jsonl), a summary that covers them, the saved progress of an interrupted task and, when the chat is
    emptied, its whole history record (state, summaries, checkpoints). The files of its working folder stay."""
    _session(sid)
    if orchestrator.active_run(sid):
        # The user confirmed the deletion while the chat works: the task stops (it would write about messages that
        # no longer exist), then the messages go. Refusing with "stop it first" looked like nothing happened.
        await orchestrator.cancel_session(sid, wait=3.0)
    ids = [int(x) for x in body.ids if str(x).isdigit()]
    if body.all:
        n = db.execute("DELETE FROM messages WHERE session_id=?", (sid,)).rowcount
    elif ids:
        n = db.execute(f"DELETE FROM messages WHERE session_id=? AND id IN ({','.join('?' * len(ids))})",
                       (sid, *ids)).rowcount
    else:
        return {"ok": True, "deleted": 0}
    left = db.query("SELECT COUNT(*) AS c FROM messages WHERE session_id=?", (sid,))[0]["c"]
    row = db.query("SELECT summary_upto FROM sessions WHERE id=?", (sid,))
    upto = (row[0]["summary_upto"] or 0) if row else 0
    reset = body.all or not left or any(i <= upto for i in ids)
    if reset:  # the summary was made of deleted messages: it goes too, so nothing of them reaches the model again
        db.execute("UPDATE sessions SET summary=NULL, summary_upto=0, context_used=0, context_stats=NULL WHERE id=?", (sid,))
    try:
        rec = sessions.path(sid, create=False)
        if rec.exists():
            if not left:  # an emptied chat: its whole history record
                for f in rec.iterdir():
                    if f.is_file():
                        f.unlink(missing_ok=True)
                    else:
                        await aside.remove(f)
            else:
                for name in ("run_state.json", "partial_call.json"):
                    (rec / name).unlink(missing_ok=True)
                if reset:
                    (rec / "summary.md").unlink(missing_ok=True)
                tr = rec / "messages.jsonl"
                if tr.exists() and ids:  # the record keeps only the messages that still exist
                    gone = set(ids)

                    def keep(ln: str) -> bool:  # a half-written line (crash mid-append) must not stop the cleanup
                        try:
                            return json.loads(ln).get("id") not in gone
                        except ValueError:
                            return True
                    lines = [ln for ln in tr.read_text(encoding="utf-8").splitlines() if ln.strip() and keep(ln)]
                    tr.write_text("\n".join(lines) + ("\n" if lines else ""), encoding="utf-8")
    except (ValueError, OSError):
        pass
    return {"ok": True, "deleted": n, "left": left}


@app.get("/api/sessions/{sid}/delete_info")
async def session_delete_info(sid: str):
    """What deleting the chat deletes (its folder, how much is in it) and what it leaves: files in a project, files
    and cloned repositories the chat put somewhere else on the computer."""
    from . import leftovers
    sess = _session(sid)
    root = workspace.session_root(sess)
    own = sessions.CHAT_DIR / sid
    return {"path": str(own), "project": str(root) if sess.get("project_id") else "",
            "outside": await asyncio.to_thread(leftovers.outside, sid, root),
            **await asyncio.to_thread(leftovers.measure, own)}


class LeftoverIn(BaseModel):
    path: str


@app.get("/api/leftovers")
async def list_leftovers():
    from . import chat_data, leftovers
    return {"items": await asyncio.to_thread(leftovers.orphans), "data": await asyncio.to_thread(chat_data.remains)}


@app.post("/api/leftovers/clear")
async def clear_leftovers():
    """What deleted chats left in data/ (Settings > General), all of it; project folders are deleted one by one only."""
    from . import chat_data, leftovers
    await asyncio.to_thread(chat_data.clear_remains)
    for o in await asyncio.to_thread(leftovers.orphans):
        if not o["project"]:
            await leftovers.purge(Path(o["path"]), o["title"] or o["name"], 1.0)
    return await list_leftovers()


@app.post("/api/leftovers/delete")
async def delete_leftover(body: LeftoverIn):
    """Deletes one listed leftover folder (asked for by the user); refused for a folder a chat or project uses."""
    from . import leftovers
    p = Path(body.path)
    if not leftovers.deletable(p) or leftovers._in_use(p):
        raise fail(400, "leftover_in_use", "This folder belongs to a chat or project")
    return await leftovers.purge(p, leftovers.pending().get(str(p), {}).get("title") or p.name, 1.0)


@app.delete("/api/sessions/{sid}")
async def delete_session(sid: str):
    from . import gone
    return {"ok": True, "gone": await gone.wipe(sids=[sid])}


async def drop_chat(sid: str) -> None:
    """Deletes the chat (already stopped), its messages and its whole chat/<id>/ folder (files and record). The chat is gone at once
    (database rows, event to every window); its folder is moved aside and removed in a worker thread, so a chat with
    an Expo / node_modules tree (tens of thousands of files) no longer freezes the whole app while it is deleted."""
    # Dev servers this chat started hold its files open (Windows cannot delete them): stopped first.
    owned = [p["id"] for p in manager.list()
             if str(p.get("owner", "")).startswith(f"{sid}:") and p.get("state") in ("queued", "running")]
    if owned:
        await asyncio.gather(*(manager.stop(i) for i in owned), return_exceptions=True)
    from . import chat_data, leftovers
    rows = db.query("SELECT project_id, title, created FROM sessions WHERE id=?", (sid,))
    cli = chat_data.cli_sessions(sid) if rows else []  # read before its folder goes
    sessions.GONE.add(sid)  # a task that is still stopping cannot write its record back
    db.execute("DELETE FROM messages WHERE session_id=?", (sid,))
    db.execute("DELETE FROM sessions WHERE id=?", (sid,))
    bus.publish("session", "deleted", {"session_id": sid})
    own_root = bool(rows and not rows[0]["project_id"])
    from .agents import quota_resume
    quota_resume.cancel(sid)  # a planned "go on after the plan limit" never wakes a deleted chat

    async def remove_files() -> None:
        if own_root:  # a project's sites belong to the project, which stays
            await _release_owned(f"s:{sid}")
        await asyncio.to_thread(chat_data.forget_chat, sid, cli)
        if rows and re.fullmatch(r"[0-9a-f]{6,32}", sid):
            await leftovers.purge(sessions.CHAT_DIR / sid, rows[0]["title"] or "",
                                  float(rows[0]["created"] or 0) if own_root else 0.0)
        await asyncio.to_thread(chat_data.pack)
    _bg(remove_files())


# ---------- chat runs ----------
class ChatIn(BaseModel):
    text: str
    model: str | None = None
    account_id: str | None = None  # Cloudflare Workers AI
    permission_mode: str | None = None
    plan_mode: bool = False
    resume: bool = False
    budget_add: int = 0  # continue after a budget stop: tokens added to the task's budget (the button names them)
    goal_mode: bool = False
    factory_mode: str | bool = ""  # "web" / "app" factory: eight stages from design to the package (true = web)
    team_mode: bool = False  # Multi-agent mode (+ menu): the work is split over the chosen members
    team_members: list[str] = []  # pool model ids, "codex", "claude"
    team_people: list[str] = []  # the office's people by id (office_team.py): their names, jobs and ways of working go along
    team_as: dict[str, str] = {}  # person -> another role in this chat only
    attachments: list[dict] = []
    images: list[str] = []
    ui_lang: str | None = None
    chips: list[dict] = []  # composer mode / template chips: shown as chips in the sent message
    voice: bool = False  # live voice talk (composer): the user spoke this, the answer is read aloud to them


def _guide(sid: str, body: ChatIn, text: str, root: Path) -> dict:
    """The chat is working: the message does not start a second task (two would write over each other) and does not
    stop the first; it reaches the running task as guidance."""
    if run := steering.of(sid):
        hint = steering.add(run, text, body.text, body.attachments, body.images)
        return {"run_id": run.id, "steered": True, "steer_id": hint["id"], "mid": hint["mid"], "cwd": str(root)}
    raise fail(409, "run_busy", "This chat is still working; wait for it or stop it first")


@app.post("/api/sessions/{sid}/chat")
async def chat(sid: str, body: ChatIn, request: Request):
    if request.scope.get("aiiq_remote"):
        from . import remote
        # A task sent from the phone waits for approvals on risky steps - unless the user chose Full access for it:
        # then nothing is asked, as on this computer (user decision 2026-12-09).
        chosen = body.permission_mode or load_settings().get("permission_mode")
        if remote.conf().get("ask_mode") and chosen != "full":
            body.permission_mode = "ask"
    session = {**_session(sid), "context_used": 0}
    if orchestrator.active_run(sid):
        root = workspace.session_root(session)
        return _guide(sid, body, await asyncio.to_thread(_with_attachments, body.text, body.attachments, root), root)
    if body.resume:
        from .agents.continuity import resumable_checkpoint
        if not resumable_checkpoint(sid):
            raise fail(409, "no_checkpoint", "This chat has no unfinished task to resume.")
    if not (body.model or load_settings().get("active_model")):
        raise fail(400, "no_model", "No model selected; pick a model under the message box")
    if body.permission_mode and body.permission_mode not in policy.MODES:
        raise fail(400, "bad_permission_mode", "Invalid permission mode")
    if not session["title"]:
        title_src = body.text
        strip = next((c.get("strip") for c in body.chips if isinstance(c, dict) and c.get("strip")), "")
        if strip and title_src.startswith(strip):  # the chips' labels, not the instruction behind them
            labels = " · ".join(str(c.get("label") or "") for c in body.chips if isinstance(c, dict) and c.get("label"))
            title_src = f"{labels}: {title_src[len(strip):].strip()}" if labels else title_src[len(strip):]
        db.execute("UPDATE sessions SET title=? WHERE id=?", (orchestrator.clean_title(title_src)[:60], sid))
    root = workspace.session_root(session)
    # Reading and copying attachments (pictures, videos) runs off the event loop: a large file copied here held
    # every other chat's stream and the websocket until it was done.
    saved: list[str] = []
    text = await asyncio.to_thread(_with_attachments, body.text, body.attachments, root, saved)
    if orchestrator.active_run(sid):  # another window sent a message while the attachments were copied
        return _guide(sid, body, text, root)
    from . import office_team
    crew = await asyncio.to_thread(office_team.for_chat, body.team_people, body.team_as, body.model or "") if body.team_mode and body.team_people else {}
    run = orchestrator.start_run(session, text, body.model_dump() | {"text": text, "display_text": body.text, "saved_attachments": saved,
                                                                      **crew})
    return {"run_id": run.id, "cwd": str(root)}


@app.post("/api/sessions/{sid}/steer/{hid}/now")
async def steer_now(sid: str, hid: str):
    """"Read it now": the model stops what it writes (the written part is kept) and reads the waiting message."""
    run = steering.of(sid)
    if not run or not steering.hurry(run, hid):
        raise fail(409, "steer_gone", "The message has already been read")
    from . import external_agents
    if external_agents.main_agent(run.model) and not run.__dict__.get("steer_reach"):  # a coding agent hears it with its next step
        async def reach() -> None:
            try:
                if await steering.reach(run, hid):  # none came: its turn ends here, the next one in the same session starts with the message
                    run.__dict__["steer_restart"] = True
                    await orchestrator.cancel_run(run.id, "steer")
            finally:
                run.__dict__.pop("steer_reach", None)
        run.__dict__["steer_reach"] = asyncio.create_task(reach())
    return {"ok": True}


@app.delete("/api/sessions/{sid}/steer/{hid}")
async def steer_withdraw(sid: str, hid: str):
    """Deletes a waiting message, or takes it back to edit it."""
    run = steering.of(sid)
    hint = steering.withdraw(run, hid) if run else None
    if not hint:
        raise fail(409, "steer_gone", "The message has already been read")
    return {"ok": True, "text": hint["text"], "attachments": hint["attachments"]}


@app.post("/api/sessions/{sid}/finish")
async def finish_task(sid: str):
    """"Finish as it is" under a task that stopped at a limit: its saved progress is dropped, nothing is continued."""
    _session(sid)
    if orchestrator.active_run(sid):
        raise fail(409, "run_busy", "This chat is still working; wait for it or stop it first")
    from .agents.continuity import _drop_checkpoint
    _drop_checkpoint(sid)
    last = db.query("SELECT id, meta FROM messages WHERE session_id=? AND role='assistant' ORDER BY id DESC LIMIT 1", (sid,))
    if last:
        meta = {**json.loads(last[0]["meta"] or "{}"), "resumable": False}
        db.execute("UPDATE messages SET meta=? WHERE id=?", (json.dumps(meta, ensure_ascii=False), last[0]["id"]))
    return {"ok": True}


_attachment_copy_lock = threading.Lock()


def _save_attachment(source: Path, folder: Path) -> Path:
    folder.mkdir(parents=True, exist_ok=True)
    with _attachment_copy_lock:
        dest = folder / source.name
        if dest.exists():
            with source.open("rb") as stream:
                digest = hashlib.file_digest(stream, "sha256").hexdigest()
            while dest.exists():
                with dest.open("rb") as stream:
                    if hashlib.file_digest(stream, "sha256").hexdigest() == digest:
                        return dest
                dest = (folder / digest / source.name if dest.parent == folder
                        else folder / uuid.uuid4().hex / source.name)
        dest.parent.mkdir(parents=True, exist_ok=True)
        temp = dest.with_name(f".{uuid.uuid4().hex}.tmp")
        try:
            shutil.copyfile(source, temp)
            os.replace(temp, dest)
        finally:
            temp.unlink(missing_ok=True)
        return dest


def _studio_note(path: str, x: dict) -> str:
    at = "; ".join(str(v)[:300] for v in (x.get("about"), x.get("selected") and f"selected: {x['selected']}", x.get("time") and f"playhead at {x['time']} s") if v)
    return (f"\n\n[Open in the user's Video Studio, beside this chat: {path}" + (f" ({at})" if at else "") + ". The studio plays the project file "
            f'itself. For each change call edit_video {{"base": "{path}", <only the changes>, "render": "no"}}: it is saved in a moment and the user '
            "sees it on the timeline at once, so work in small steps (first the scenes, then texts, then music). Render only when the user "
            "asks for the finished file; the studio has a button for it too.]")


def _with_attachments(text: str, attachments: list, root: Path, saved: list[str] | None = None) -> str:
    saved = [] if saved is None else saved
    seen: dict[str, str] = {}
    inline_left = 32000
    for a in attachments:  # sent from the Video Studio: what is open there, and that every saved change shows at once
        if a.get("kind") == "ref" and isinstance(a.get("studio"), dict):
            text += _studio_note(str(a.get("path") or ""), a["studio"])
    shown = [str(a.get("path") or "") for a in attachments if a.get("kind") == "ref" and a.get("path") and not a.get("studio")]
    if shown:  # the file the user has open in the editor beside the chat (a path in the working folder, not copied)
        text += "\n\n[Open in the user's editor: " + ", ".join(shown) + "]"
    for a in attachments:  # inline small text attachments as context
        if a.get("kind") == "ref":
            continue
        p = Path(a.get("path", ""))
        if p.is_file() and a.get("kind") == "text" and p.stat().st_size < 200_000:
            content = p.read_text(encoding="utf-8", errors="replace")
            if content in seen:
                text += f"\n[Attachment {p.name} has the same content as {seen[content]}]"
                continue
            seen[content] = p.name
            if len(content) <= inline_left:
                inline_left -= len(content)
                text += f"\n\n[Attached file: {p.name}]\n```\n{content}\n```"
                continue
        if p.is_file() and a.get("kind") in ("image", "binary", "text"):
            # Pictures and other files are also copied into the working folder: tools (inspect_media, image editing,
            # a "make one like this") find them there in this and later messages ("the file is not in the folder").
            try:
                dest = _save_attachment(p, root / "attachments")
                saved.append(dest.relative_to(root).as_posix())
            except (OSError, ValueError):
                pass
    if saved:
        text += "\n\n[Attached files, saved in the working folder: " + ", ".join(saved) + "]"
    return text


@app.post("/api/runs/{run_id}/cancel")
async def cancel(run_id: str):
    return {"ok": await orchestrator.cancel_run(run_id)}


class ApprovalIn(BaseModel):
    hash: str
    approved: bool


@app.post("/api/approvals/{aid}")
def approve(aid: str, body: ApprovalIn):
    if not approvals.resolve(aid, body.hash, body.approved):
        raise fail(409, "approval_stale", "This approval is no longer valid")
    return {"ok": True}


# ---------- uploads ----------
def _keep_upload(folder: Path, name: str, data: bytes) -> Path:
    """Browsers name every pasted picture image.png: a second one with other content gets a free name (image-2.png)
    instead of taking the place of the first, which an earlier message may still show."""
    folder.mkdir(parents=True, exist_ok=True)
    first = dest = policy.resolve_in(folder, name)
    n = 2
    while True:
        try:
            with open(dest, "xb") as f:
                f.write(data)
            return dest
        except FileExistsError:
            if dest.is_file() and dest.stat().st_size == len(data) and dest.read_bytes() == data:
                return dest
        dest, n = first.with_name(f"{first.stem}-{n}{first.suffix}"), n + 1


@app.post("/api/sessions/{sid}/upload")
async def upload(sid: str, file: UploadFile):
    _session(sid)
    try:
        dest_dir = sessions.path(sid) / "uploads"
    except ValueError:
        raise fail(400, "bad_request", "Invalid chat id")
    data = await file.read()
    dest = await asyncio.to_thread(_keep_upload, dest_dir, Path(file.filename or "file").name, data)
    is_image = (file.content_type or "").startswith("image/")
    kind = "image" if is_image else "text" if _looks_text(data) else "binary"
    return {"name": dest.name, "path": str(dest), "size": len(data), "kind": kind}


@app.get("/api/sessions/{sid}/upload/raw")
def upload_raw(sid: str, name: str):
    """An attachment uploaded earlier (a saved composer draft brings its image back after a reload)."""
    _session(sid)
    try:
        dest = policy.resolve_in(sessions.path(sid) / "uploads", Path(name).name)
    except ValueError:
        raise fail(400, "bad_request", "Invalid name")
    if not dest.is_file():
        raise fail(404, "not_found", "Attachment not found")
    return policy.shown(dest)


def _looks_text(data: bytes) -> bool:
    try:
        data[:4096].decode("utf-8")
        return b"\x00" not in data[:4096]
    except UnicodeDecodeError:
        return False


# ---------- files (Monaco) ----------
def _root(sid: str, project_id: str | None = None) -> Path:
    """sid 'new' = a chat not created yet: the project folder if one is selected (else no folder yet)."""
    if sid == "new":
        return workspace.session_root(None, project_id)
    if sid == "mcp":  # Files > AI programs: the folders of the programs connected over MCP
        from . import mcp_server
        root = Path(mcp_server.cfg()["root"])
        root.mkdir(parents=True, exist_ok=True)
        return root
    return workspace.session_root(_session(sid))


def _resolve(sid: str, path: str, project_id: str | None = None) -> Path:
    try:
        return policy.resolve_in(_root(sid, project_id), path)
    except PermissionError as e:
        raise to_http(e, 403)


def _find_file(sid: str, path: str, project_id: str | None = None) -> Path:
    """A file the model mentioned: the exact path, else the one file under the working folder whose path ends
    with it (models often write `report.xlsx` for `multitask/report.xlsx`). Newest wins when several match."""
    p = _resolve(sid, path, project_id)
    if p.is_file() or not path.strip() or ".." in path:
        return p
    root = _root(sid, project_id).resolve()
    tail = re.sub(r"^(\./)+", "", Path(path.replace("\\", "/")).as_posix())
    best, seen = None, 0
    for d, dirs, names in os.walk(root):
        dirs[:] = [x for x in dirs if x not in HIDDEN_DIRS and not x.startswith(".")]
        for n in names:
            seen += 1
            if n == Path(tail).name:
                c = Path(d) / n
                if c.relative_to(root).as_posix().endswith(tail) and (best is None or c.stat().st_mtime > best.stat().st_mtime):
                    best = c
        if seen > 20_000:
            break
    return best or p


@app.get("/api/sessions/{sid}/files")
def files(sid: str, project_id: str | None = None):
    root = _root(sid, project_id)
    if sid == "new" and not project_id:
        return {"root": "", "items": [], "pending": True}
    return {"root": str(root), "items": workspace.tree(root, 3000)}


def _text_of(raw: bytes) -> tuple[str, str, bytes, str] | None:
    """(text with \\n line ends, encoding, byte order mark, line end) of a file for the editor, so that saving gives it
    back the way it was: a Windows-1254 file lost its Turkish letters for good, a .bat file its line ends. None: the
    bytes are no text in an encoding that can be written back."""
    import codecs
    import locale
    marks = {codecs.BOM_UTF8: "utf-8", codecs.BOM_UTF16_LE: "utf-16-le", codecs.BOM_UTF16_BE: "utf-16-be"}
    bom = next((m for m in marks if raw.startswith(m)), b"")
    if not bom and b"\0" in raw:
        return None
    for enc in [marks[bom]] if bom else ["utf-8", locale.getencoding(), "cp1254"]:
        try:
            text = raw[len(bom):].decode(enc)
        except (UnicodeDecodeError, LookupError):
            continue
        crlf, lf = text.count("\r\n"), text.count("\n")
        eol = "\r\n" if crlf * 2 > lf else "\n" if lf else "\r" if "\r" in text else ""
        return text.replace("\r\n", "\n").replace("\r", "\n"), enc, bom, eol
    return None


@app.get("/api/sessions/{sid}/file")
def read_file(sid: str, path: str, project_id: str | None = None):
    p = _resolve(sid, path, project_id)
    if not p.is_file():
        raise HTTPException(404)
    raw = p.read_bytes()
    if found := _text_of(raw):
        return {"path": path, "content": found[0]}
    return {"path": path, "content": raw.decode("utf-8", "replace"), "readonly": True}


class FileIn(BaseModel):
    path: str
    content: str


@app.put("/api/sessions/{sid}/file")
def write_file(sid: str, body: FileIn, project_id: str | None = None):
    p = _resolve(sid, body.path, project_id)
    p.parent.mkdir(parents=True, exist_ok=True)
    text, enc, bom = body.content, "utf-8", b""
    if p.is_file():
        found = _text_of(p.read_bytes())
        if not found:
            raise fail(409, "file_not_text", "This file is not text in a known encoding; saving it here would damage it")
        _, enc, bom, eol = found
        if eol:
            text = text.replace("\r\n", "\n").replace("\r", "\n").replace("\n", eol)
    try:
        data = bom + text.encode(enc)
    except UnicodeEncodeError:  # a new character the old code page does not have: UTF-8 has them all
        data = text.encode("utf-8")
    p.write_bytes(data)
    return {"ok": True}


# ---------- file manager ----------
HIDDEN_DIRS = {".git", "node_modules", "__pycache__", ".venv", ".aiiq", ".session"}


def _entry(p: Path, root: Path) -> dict:
    try:
        st = p.stat()
    except OSError:
        return {}
    is_dir = p.is_dir()
    return {"name": p.name, "path": p.relative_to(root).as_posix(), "dir": is_dir,
            "size": 0 if is_dir else st.st_size, "mtime": st.st_mtime,
            "ext": "" if is_dir else p.suffix.lstrip(".").lower(),
            "children": (any(True for c in p.iterdir() if not (c.is_dir() and c.name in HIDDEN_DIRS)) if is_dir else False)}


@app.get("/api/sessions/{sid}/fs/list")
def fs_list(sid: str, path: str = "", project_id: str | None = None, hidden: bool = False):
    root = _root(sid, project_id).resolve()
    if sid == "new" and not project_id:
        # A chat that does not exist yet has no folder: chat/<id>/ is made with its first message.
        return {"root": "", "path": "", "items": [], "pending": True}
    d = _resolve(sid, path or ".", project_id)
    if d.is_file():
        raise fail(404, "folder_not_found", "Folder not found")
    while not d.is_dir() and d != root:  # deleted meanwhile, here or in Windows: the nearest folder that is still there
        d = d.parent
    if not d.is_dir():
        return {"root": str(root), "path": "", "items": []}
    items = []
    try:
        for c in d.iterdir():
            if not hidden and (c.name in HIDDEN_DIRS or (c.name.startswith(".") and c.name != ".gitkeep")):
                continue
            e = _entry(c, root)
            if e:
                items.append(e)
    except PermissionError as e:
        raise to_http(e, 403)
    items.sort(key=lambda e: (not e["dir"], e["name"].lower()))
    return {"root": str(root), "path": "" if d == root else d.relative_to(root).as_posix(), "items": items[:5000]}


@app.get("/api/sessions/{sid}/fs/stamp")
def fs_stamp(sid: str, path: str = "", project_id: str | None = None):
    """Changes when something was added to or taken out of the folder on screen: asked every second, costs one look."""
    if sid == "new" and not project_id:
        return {"stamp": ""}
    root = _root(sid, project_id)
    d = _resolve(sid, path or ".", project_id)

    def at(p: Path) -> int:
        try:
            return p.stat().st_mtime_ns
        except OSError:
            return 0
    seen = [at(d)]
    if sid == "mcp" and not path and d.is_dir():  # the programs page also shows each program's conversations
        seen += [at(p) for p in sorted(root.iterdir()) if p.is_dir()]
    return {"stamp": "-".join(map(str, seen))}


class FsOp(BaseModel):
    op: str  # mkdir | newfile | rename | delete
    path: str
    name: str | None = None


@app.post("/api/sessions/{sid}/fs/op")
def fs_op(sid: str, body: FsOp, project_id: str | None = None):
    import re
    root = _root(sid, project_id).resolve()
    target = _resolve(sid, body.path or ".", project_id)
    name = (body.name or "").strip()
    if body.op in ("mkdir", "newfile", "rename") and (not name or re.search(r'[<>:"/\\|?*]', name) or name in (".", "..")):
        raise fail(400, "invalid_name", "Invalid name")
    try:
        if body.op in ("mkdir", "newfile"):
            new = target / name
            if new.exists():
                raise fail(409, "name_exists", "An item with this name already exists")
            new.mkdir() if body.op == "mkdir" else new.write_text("", encoding="utf-8")
            return _entry(new, root)
        if target == root:
            raise fail(400, "root_protected", "The root folder cannot be changed")
        if body.op == "rename":
            new = target.with_name(name)
            # Windows and macOS find readme.md under the name README.md too: the same file may change its letters
            if new.exists() and not (name.casefold() == target.name.casefold() and new.samefile(target)):
                raise fail(409, "name_exists", "An item with this name already exists")
            target.rename(new)
            return _entry(new, root)
        if body.op == "delete":
            from .config import rmtree_long
            rmtree_long(target, strict=True) if target.is_dir() else target.unlink(missing_ok=True)
            return {"ok": True}
    except OSError as e:
        raise to_http(e, 400)
    raise fail(400, "unknown_op", "Unknown operation")


class RevealIn(BaseModel):
    path: str = ""


@app.post("/api/sessions/{sid}/fs/reveal")
def fs_reveal(sid: str, body: RevealIn, request: Request, project_id: str | None = None):
    """Shows a file or folder in the computer's own file manager (Explorer, Finder, the Linux desktop's one)."""
    from . import environment
    _local_only(request, "reveal_local_only", "The file manager opens on the computer the app runs on, not here")
    root = _root(sid, project_id).resolve()
    p = _find_file(sid, body.path, project_id) if body.path else root
    if not p.exists():
        raise fail(404, "file_not_found", "File not found")
    try:
        environment.reveal(p, select=p.resolve() != root)
    except OSError as e:
        raise fail(500, "open_failed", str(e))
    return {"ok": True}


@app.get("/api/mcp-files")
def mcp_files_overview():
    """Every MCP program's conversation folders, newest first."""
    from . import mcp_server, mcp_spaces
    names = {mcp_spaces.service(s.get("client") or "", s.get("via") or "") for s in mcp_server.clients_seen()}
    return mcp_spaces.overview(_root("mcp"), names)


@app.get("/api/sessions/{sid}/fs/zip")
async def fs_zip(sid: str, path: list[str] = Query(...), project_id: str | None = None):
    """The chosen files and folders as one .zip."""
    import tempfile

    from starlette.background import BackgroundTask

    from . import mcp_files
    root = _root(sid, project_id).resolve()
    items = [p for p in (_resolve(sid, x or ".", project_id) for x in path[:500]) if p.exists()]
    if not items:
        raise HTTPException(404)
    base = items[0] if items[0] == root else items[0].parent
    if any(not p.is_relative_to(base) for p in items):
        base = root
    fd, tmp = tempfile.mkstemp(suffix=".zip", prefix="aiiq-")
    os.close(fd)
    try:
        await asyncio.to_thread(mcp_files.write_zip, tmp, base, items)
    except OSError as e:
        os.unlink(tmp)
        raise to_http(e, 400)
    name = (items[0].stem if items[0].is_file() else items[0].name) if len(items) == 1 else base.name
    return FileResponse(tmp, filename=f"{name or 'files'}.zip", background=BackgroundTask(os.unlink, tmp))


@app.post("/api/sessions/{sid}/fs/upload")
async def fs_upload(sid: str, file: UploadFile, path: str = "", project_id: str | None = None):
    d = _resolve(sid, path or ".", project_id)
    if path and not d.exists():  # folder uploads recreate their structure
        d.mkdir(parents=True, exist_ok=True)
    if not d.is_dir():
        raise fail(404, "folder_not_found", "Folder not found")
    dest = _resolve(sid, (Path(path or ".") / Path(file.filename or "file").name).as_posix(), project_id)
    dest.write_bytes(await file.read())
    return _entry(dest, _root(sid, project_id).resolve())


@app.api_route("/api/sessions/{sid}/fs/raw", methods=["GET", "HEAD"])
def fs_raw(request: Request, sid: str, path: str, project_id: str | None = None, download: bool = False,
           thumbnail: bool = False, fit: bool = False):
    """thumbnail=true: a small WebP (a screenshot's top strip); with fit=true the whole picture, for gallery and file
    tiles, which otherwise pulled every multi-megabyte PNG at full size into a chat (open item 14)."""
    p = _find_file(sid, path, project_id)
    if not p.is_file():
        raise HTTPException(404)
    if thumbnail and not download:
        try:
            stat = p.stat()
            tag = f'"{stat.st_mtime_ns:x}-{stat.st_size:x}-{int(fit)}"'
            head = {"Cache-Control": "private, no-cache", "ETag": tag}  # same path, new shot: always revalidated
            if request.headers.get("if-none-match") == tag:
                return Response(status_code=304, headers=head)
            return Response(_image_thumbnail(p, stat.st_mtime_ns, stat.st_size, fit), media_type="image/webp",
                            headers=head)
        except (OSError, ValueError):
            pass  # SVG, GIF and other pictures Pillow cannot shrink: the file itself
    return policy.shown(p, download)  # always its name: saved from an open tab it was "raw", without an ending


@lru_cache(maxsize=96)
def _image_thumbnail(path: Path, mtime_ns: int, size: int, fit: bool = False) -> bytes:
    from PIL import Image
    with Image.open(path) as image:
        if image.format not in {"PNG", "JPEG", "WEBP"}:
            raise ValueError("unsupported thumbnail format")
        width, height = image.size
        if fit:
            strip = image.convert("RGBA" if image.mode in ("RGBA", "LA", "P") else "RGB")
            strip.thumbnail((400, 400), Image.Resampling.LANCZOS)
            with BytesIO() as buffer:
                strip.save(buffer, format="WEBP", quality=78)
                return buffer.getvalue()
        viewport = min(height, width * 2) if height > width * 1.2 else height
        strip = image.crop((0, 0, width, viewport)).convert("RGB")
        strip.thumbnail((464, 440), Image.Resampling.LANCZOS)
        with BytesIO() as buffer:
            strip.save(buffer, format="WEBP", quality=76)
            return buffer.getvalue()


@app.get("/api/sessions/{sid}/fs/exists")
def fs_exists(sid: str, path: str, project_id: str | None = None):
    """Whether a file the answer names exists (its chip opens it): an answer, not a 404 for every missing name."""
    try:
        return {"exists": _find_file(sid, path, project_id).is_file()}
    except HTTPException:
        return {"exists": False}


# ---------- video studio (Settings-free, per chat folder) ----------
# The studio and the edit_video tool share one project format: <name>.timeline.json next to <name>.mp4.
_PROBE_CACHE: dict[str, tuple[float, dict]] = {}


async def _probe_cached(p: Path) -> dict:
    from .tools import video_edit
    key, mt = str(p), p.stat().st_mtime
    hit = _PROBE_CACHE.get(key)
    if hit and hit[0] == mt:
        return hit[1]
    try:
        info = await asyncio.to_thread(video_edit._probe_sync, p)
    except Exception:  # noqa: BLE001  not a readable media file
        info = {"duration": 0, "video": False, "audio": False}
    _PROBE_CACHE[key] = (mt, info)
    return info


@app.get("/api/sessions/{sid}/video/media")
async def video_media(sid: str, project_id: str | None = None):
    """Pictures, videos and sounds in the working folder, with their length (for the studio's media bin)."""
    from .tools import video_edit
    root = _root(sid, project_id).resolve()
    out = []
    kinds = video_edit.IMAGE_EXT | video_edit.VIDEO_EXT | video_edit.AUDIO_EXT

    def found() -> list[Path]:  # a big project (node_modules) took seconds here, with the whole app standing still
        got = []
        for base, dirs, names in os.walk(root):
            dirs[:] = [d for d in dirs if not d.startswith(".") and d not in ("node_modules", "__pycache__", "vendor")]
            got += [Path(base) / n for n in names if not n.startswith(".") and Path(n).suffix.lower() in kinds
                    and not Path(n).stem.endswith("_preview")]
        return sorted(got, key=lambda p: p.stat().st_mtime, reverse=True)
    if root.is_dir():
        files = await asyncio.to_thread(found)
        for p in files[:400]:
            kind = video_edit._kind_of(p.name)
            info = await _probe_cached(p) if kind != "image" else {"duration": 0}
            out.append({"path": p.relative_to(root).as_posix(), "kind": kind, "duration": round(info.get("duration") or 0, 2),
                        "audio": bool(info.get("audio")), "size": p.stat().st_size})
    return {"media": out}


@app.get("/api/sessions/{sid}/video/project")
async def video_project(sid: str, path: str = "", project_id: str | None = None, fresh: bool = False):
    """Opens a studio project: a .timeline.json, the project of a rendered video, or a new one around a video. Without a path the
    one worked on last (an empty timeline over a chat's finished project looked like lost work, 2026-12-28); fresh: a new one."""
    import json as _json

    from .tools import video_edit
    root = _root(sid, project_id).resolve()
    data: dict = {"aspect": "16:9", "look": "none", "scenes": [], "clips": [], "output": "videos/studio.mp4"}
    proj = None
    projects = await asyncio.to_thread(_studio_projects, root)
    if fresh:
        n = 1
        while (root / data["output"]).exists() or video_edit.project_path(root / data["output"]).exists():
            n += 1
            data["output"] = f"videos/studio-{n}.mp4"
    elif not path and projects:
        path = projects[0]
    if path:
        p = _resolve(sid, path, project_id)
        cand = p if p.name.endswith(".timeline.json") else video_edit.project_path(p)
        if not cand.is_file() and not p.name.endswith(".timeline.json"):
            # a video opened before in the studio: its edit project (<name>_edit.timeline.json) opens again
            edit = p.with_name(f"{p.stem}_edit.timeline.json")
            cand = edit if edit.is_file() else cand
        if cand.is_file():
            try:
                data = {**data, **_json.loads(cand.read_text(encoding="utf-8"))}
                proj = cand.relative_to(root).as_posix()
            except (ValueError, OSError):
                pass
        elif p.is_file():
            kind = video_edit._kind_of(p.name)
            rel = p.relative_to(root).as_posix()
            if kind == "audio":
                data["music"] = {"src": rel}
            else:
                data["scenes"] = [{"src": rel, **({"dur": 5} if kind == "image" else {})}]
                if kind == "video":
                    info = await _probe_cached(p)
                    data["scenes"][0]["dur"] = round(info.get("duration") or 5, 2)
            data["output"] = (Path(rel).parent / f"{Path(rel).stem}_edit.mp4").as_posix()
    data.setdefault("scenes", [])
    data.setdefault("clips", [])
    return {"timeline": data, "project": proj, "rev": _rev(root / proj) if proj else "", "projects": projects}


def _studio_projects(root: Path) -> list[str]:
    """The studio projects of a folder, the newest first."""
    found = [x for d in (root, root / "videos", root / "media") if d.is_dir() for x in d.glob("*.timeline.json")]
    return [x.relative_to(root).as_posix() for x in sorted(found, key=lambda x: x.stat().st_mtime, reverse=True)[:40]]


def _rev(p: Path) -> str:
    try:
        return str(p.stat().st_mtime_ns)
    except OSError:
        return ""


@app.get("/api/sessions/{sid}/video/live")
async def video_live(sid: str, path: str = "", rev: str = "", since: float = 0, project_id: str | None = None):
    """What a model changed while the studio is open: the project when its file is another than the studio knows (rev), and the
    newest other project written since the studio opened."""
    root = _root(sid, project_id).resolve()
    p = _resolve(sid, path, project_id) if path else None

    def newest() -> str:
        found = [(x.stat().st_mtime, x) for d in {root, root / "videos", *([p.parent] if p else [])} if d.is_dir()
                 for x in d.glob("*.timeline.json") if x != p]
        at, x = max(found, default=(0, None))
        if not x or at <= since:
            return ""

        def shown(f: Path):  # what is on it, without the name of its video
            d = json.loads(f.read_text(encoding="utf-8"))
            return {k: d.get(k) for k in ("scenes", "clips")}
        try:  # the open project rendered under another name is no new project (2026-12-28)
            if p and p.is_file() and shown(p) == shown(x):
                return ""
        except (OSError, ValueError, AttributeError):
            pass
        return x.relative_to(root).as_posix()
    out: dict = {"rev": _rev(p) if p else "", "other": await asyncio.to_thread(newest) if since else "", "now": time.time()}
    if p and out["rev"] and out["rev"] != rev:
        out.update(await video_project(sid, path, project_id))
    return out


@app.post("/api/sessions/{sid}/video/adopt")
def video_adopt(sid: str):
    """The studio was opened before its chat existed (folder chat/_new) and the first message made the chat: its files go along."""
    session = _session(sid)
    old, root = workspace.session_root(None), workspace.session_root(session)
    if session.get("project_id") or not old.is_dir():
        return {"moved": 0}
    moved = 0
    for f in [x for x in old.rglob("*") if x.is_file()]:
        to = root / f.relative_to(old)
        if not to.exists():
            to.parent.mkdir(parents=True, exist_ok=True)
            shutil.move(str(f), str(to))
            moved += 1
    for d in sorted((x for x in old.rglob("*") if x.is_dir()), reverse=True):
        try:
            d.rmdir()  # only an empty one goes
        except OSError:
            pass
    return {"moved": moved}


class StudioIn(BaseModel):
    timeline: dict
    project_id: str | None = None
    rev: str | None = None  # the file's state the change was made on; another one on the disk: nothing is written over it


def _studio_target(sid: str, tl: dict, project_id: str | None) -> Path:
    out = str(tl.get("output") or "videos/studio.mp4").strip() or "videos/studio.mp4"
    if Path(out).suffix.lower() not in (".mp4", ".mov", ".mkv"):
        out += ".mp4"
    tl["output"] = out
    return _resolve(sid, out, project_id)


@app.put("/api/sessions/{sid}/video/project")
async def video_project_save(sid: str, body: StudioIn):
    from .tools import video_edit
    root = _root(sid, body.project_id).resolve()
    target = _studio_target(sid, body.timeline, body.project_id)
    there = video_edit.project_path(target)
    if body.rev and (now := _rev(there)) and now != body.rev:  # a model saved meanwhile: the studio joins the two
        rel = there.relative_to(root).as_posix()
        return {"conflict": True, **await video_project(sid, rel, body.project_id)}
    p = video_edit.save_project(body.timeline, root, target)
    return {"project": p.relative_to(root).as_posix() if p else None, "rev": _rev(p) if p else ""}


@app.post("/api/sessions/{sid}/video/render")
async def video_render(sid: str, body: StudioIn):
    """Renders the studio's timeline with the same engine the edit_video tool uses."""
    from .tools import video_edit
    root = _root(sid, body.project_id).resolve()
    target = _studio_target(sid, body.timeline, body.project_id)
    sources = {str(x.get("src")) for x in (body.timeline.get("scenes") or []) + (body.timeline.get("clips") or [])
               if isinstance(x, dict)}
    if target.relative_to(root).as_posix() in sources:
        raise fail(400, "video_output_is_source", "The output file is also a source of this video: pick another output name")
    t0 = time.monotonic()
    try:
        res = await video_edit.render(body.timeline, root, target, ui_lang() or "tr")
    except video_edit.TimelineError as e:
        raise fail(400, "timeline", str(e)) from None
    except RuntimeError as e:
        raise fail(500, "render_failed", str(e)[-600:]) from None
    rel = lambda p: p.relative_to(root).as_posix() if p else None  # noqa: E731
    return {"path": rel(target), "preview": rel(res.get("preview")), "project": rel(res.get("project")),
            "duration": res["duration"], "width": res["width"], "height": res["height"], "size": res["size"],
            "audio": res["audio"], "gaps": res["gaps"], "scenes": res["scenes"], "animated": res.get("animated"),
            "voice_swaps": res.get("voice_swaps") or [], "ms": int((time.monotonic() - t0) * 1000)}


def _first_json(text: str) -> dict:
    text = re.sub(r"^```(?:json)?\s*|\s*```$", "", (text or "").strip())
    start = text.find("{")
    if start < 0:
        raise ValueError("no JSON in the answer")
    depth, in_str, esc = 0, False, False
    for i, ch in enumerate(text[start:], start):
        if in_str:
            esc = (ch == "\\") and not esc
            if ch == '"' and not esc:
                in_str = False
            elif ch != "\\":
                esc = False
            continue
        if ch == '"':
            in_str = True
        elif ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                return json.loads(text[start:i + 1])
    raise ValueError("unfinished JSON in the answer")


@app.get("/api/video/music")
async def video_music(kind: str = "ambient", seconds: int = 30, seed: int = 0, sid: str = ""):
    """Original background music of a style for the studio's live preview (the render makes the same track)."""
    from .tools import video_edit
    if kind not in video_edit.GENERATED:
        raise fail(400, "bad_music", "unknown music style")
    seconds = max(5, min(int(seconds), 600))
    import tempfile
    try:  # with the chat whose video it is for, so it goes with the chat
        d = sessions.path(_session(sid)["id"]) / "music_cache"
    except (HTTPException, ValueError, OSError):
        d = Path(tempfile.gettempdir()) / "aiiq-music"
    d.mkdir(parents=True, exist_ok=True)
    p = d / f"{kind}-{seconds}-{int(seed)}.wav"
    if not p.is_file():
        p = await video_edit.make_music(kind, seconds, p, int(seed))
    return FileResponse(p, media_type="audio/wav")


@app.get("/api/video/engines")
async def video_engines():
    """The free AI video engines (Hugging Face ZeroGPU Spaces) and their live state, for Settings > Web and media:
    image-to-video (animate_image, the studio's "Animate with AI") and text-to-video (generate_video = a FLUX first
    frame + Wan 2.2). A Space that sleeps wakes on the first call; one that errors is skipped."""
    import httpx
    from .config import get_secret
    from .tools import animate

    async def state(c, space, kind):
        try:
            r = await c.get(f"https://huggingface.co/api/spaces/{space}", params={"expand[]": "runtime"})
            rt = (r.json().get("runtime") or {}) if r.status_code == 200 else {}
            stage = rt.get("stage") or ("MISSING" if r.status_code == 404 else f"HTTP {r.status_code}")
        except Exception as e:  # noqa: BLE001
            stage = f"offline: {type(e).__name__}"
        return {"id": space, "kind": kind, "stage": stage, "hardware": ((rt or {}).get("hardware") or {}).get("current"),
                "url": f"https://huggingface.co/spaces/{space}"} if isinstance(stage, str) else {}

    async with httpx.AsyncClient(timeout=10) as c:
        rows = await asyncio.gather(*(state(c, s, k) for s, k in animate.SPACES))
    return {"engines": [r for r in rows if r], "token": bool(get_secret("huggingface_api_key"))}


# ---------- the video programs in the studio (HyperFrames, Remotion, OpenMontage: backend/app/video_studio.py)
def _program_fail(e: Exception):
    return fail(502, "video_program", str(e)[-700:])


@app.get("/api/video/programs")
async def video_programs():
    from . import video_studio
    return video_studio.programs()


@app.get("/api/video/programs/{pid}")
async def video_program(pid: str, q: str = "", name: str = ""):
    """What a program offers: hyperframes parts (q) or one part (name), remotion projects or one's compositions, openmontage tools."""
    from . import video_studio as vs
    if not vs.programs().get(pid, {}).get("installed"):
        raise fail(404, "video_program", f"{pid} is not installed")
    try:
        if pid == "ready":  # the app's own templates and moving parts, there without any program
            whole, parts = await asyncio.gather(vs.data("templates", "list"), vs.data("motion", "list"))
            return {**whole, "parts": parts["parts"]}
        if pid == "hyperframes":
            if name:
                return await vs.data("hf", "part", name)
            rows = await vs.data("hf", "parts", *[w for w in q.split()[:6] if not w.startswith("-")])
            own = {p.stem for p in (FRONTEND_DIST / "video-parts" / "hf").glob("*.webp")}
            return {"total": len(rows), "items": [{**r, "own": r["name"] in own} for r in rows]}
        if pid == "remotion":
            return {"items": await vs.data("rm", "list", *([name] if re.fullmatch(r"[A-Za-z0-9][\w-]{0,60}", name) else []))}
        return {"items": await vs.data("om", "tools", timeout=400), "pipelines": await vs.data("om", "pipelines")}
    except (vs.ProgramError, ValueError, OSError) as e:
        raise _program_fail(e) from None


class ProgramIn(BaseModel):
    name: str
    comp: str = "Main"
    values: dict = {}
    texts: dict = {}
    files: dict = {}
    seconds: float = 0
    size: str = ""
    project_id: str | None = None


@app.post("/api/sessions/{sid}/video/programs/{pid}")
async def video_program_make(sid: str, pid: str, body: ProgramIn):
    """Makes a part, a composition or a tool's result as a file of the working folder, ready to be a clip or a scene."""
    from . import video_studio as vs
    if not vs.programs().get(pid, {}).get("installed"):
        raise fail(404, "video_program", f"{pid} is not installed")
    if not re.fullmatch(r"[A-Za-z0-9][\w-]{0,80}", body.name) or not re.fullmatch(r"[A-Za-z0-9][\w-]{0,80}", body.comp):
        raise fail(400, "video_program", "bad name")
    root, t0 = _root(sid, body.project_id).resolve(), time.monotonic()
    try:
        if pid == "ready" and body.comp == "template":
            return {"files": [], **await vs.template(root, body.name, body.values), "ms": int((time.monotonic() - t0) * 1000)}
        if pid == "ready":
            res = {"files": [(await vs.moving(root, body.name, body.values, body.comp == "solid")).relative_to(root).as_posix()]}
        elif pid == "hyperframes":
            res = {"files": [(await vs.part(root, body.name, body.values, body.texts, body.seconds, body.size, body.files)).relative_to(root).as_posix()]}
        elif pid == "remotion":
            res = {"files": [(await vs.composition(root, body.name, body.comp, body.values)).relative_to(root).as_posix()]}
        else:
            res = await vs.tool(root, body.name, body.values)
    except (vs.ProgramError, ValueError, OSError) as e:
        raise _program_fail(e) from None
    info = await _probe_cached(root / res["files"][0]) if res["files"] else {}
    return {**res, "duration": round(info.get("duration") or 0, 2), "ms": int((time.monotonic() - t0) * 1000)}


# ---------- sound effects: drawn here, made by ElevenLabs, or free recordings (tools/sound.py, tools/sfx.py) ----------
@app.get("/api/sounds")
def sounds_list():
    from .tools import sfx, sound
    from .voice import voicefx
    return {"sounds": [{"id": k, "group": g, "seconds": s, "endless": e} for k, (g, s, e, _) in sfx.SOUNDS.items()], "elevenlabs": sound.eleven_ready(), "effects": list(voicefx.FX)}


@app.get("/api/sounds/search")
async def sounds_search(q: str):
    from .tools import sound
    try:
        return {"items": await sound.search(q)}
    except sound.SoundError as e:
        raise fail(502, "music_library", str(e)) from None


@app.get("/api/sounds/{name}.wav")
def sounds_play(name: str):
    import io
    import wave

    import numpy as np

    from .tools import sfx
    if name not in sfx.SOUNDS:
        raise fail(404, "not_found", name)
    b = io.BytesIO()
    with wave.open(b, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sfx.SR)
        w.writeframes((sfx.make(name) * 32767).astype(np.int16).tobytes())
    return Response(b.getvalue(), media_type="audio/wav", headers={"Cache-Control": "max-age=86400"})


class SoundIn(BaseModel):
    name: str = ""  # a built-in one
    prompt: str = ""  # ElevenLabs
    row: dict | None = None  # one of the search's rows
    seconds: float = 0
    project_id: str | None = None


@app.post("/api/sessions/{sid}/sounds")
async def sounds_make(sid: str, body: SoundIn):
    from .tools import sound
    root = _root(sid, body.project_id).resolve()
    base = sound._name(body.name or body.prompt or str((body.row or {}).get("title") or ""))
    n, ext = 1, ".wav" if body.name else ".mp3"
    while (target := root / "sounds" / f"{base}{'' if n == 1 else f'-{n}'}{ext}").exists():
        n += 1
    try:
        if body.name:
            await sound.built_in(body.name, target, min(300, max(0, body.seconds)))
        elif body.row and str(body.row.get("url") or "").startswith("https://"):
            await sound.recording({k: str(body.row.get(k) or "") for k in ("url", "title", "creator", "license", "source")}, target)
        else:
            await sound.eleven(body.prompt, target, body.seconds)
    except Exception as e:  # noqa: BLE001 - told to the user as it is
        raise fail(502, "music_download", str(e)[:300]) from None
    info = await _probe_cached(target)
    return {"path": target.relative_to(root).as_posix(), "duration": round(info.get("duration") or 0, 2)}


# ---------- royalty-free music library (Openverse: Jamendo, Freesound, Wikimedia; commercial-use licences) ----------
@app.get("/api/music/library")
async def music_library(q: str = "", page: int = 1):
    import httpx
    params = {"q": (q or "background music").strip()[:80], "license_type": "commercial", "category": "music",
              "page_size": 20, "page": max(1, min(int(page), 20)), "mature": "false"}
    # Openverse answers some query combinations with a passing 500: retry, then ask from Jamendo (all music) directly.
    tries = [params, params, {**params, "source": "jamendo"}, {k: v for k, v in params.items() if k != "category"}]
    rows, err = None, None
    async with httpx.AsyncClient(timeout=20, headers={"User-Agent": "AI-IQ-300 (music library)"}) as c:
        for p in tries:
            try:
                r = await c.get("https://api.openverse.org/v1/audio/", params=p)
                r.raise_for_status()
                rows = r.json().get("results") or []
                break
            except Exception as e:  # noqa: BLE001
                err = e
                if isinstance(e, httpx.HTTPStatusError) and e.response.status_code < 500:
                    break
    if rows is None:
        raise fail(502, "music_library", f"{type(err).__name__}: {str(err)[:200]}")
    out = []
    for x in rows:
        url = x.get("url") or ""
        if not url:
            continue
        lic = (("" if (x.get("license") or "").lower() in ("cc0", "pdm") else "CC ") + f"{(x.get('license') or '').upper()} {x.get('license_version') or ''}").strip()
        out.append({"title": x.get("title") or "?", "creator": x.get("creator") or "?", "license": lic,
                    "duration": round((x.get("duration") or 0) / 1000, 1), "url": url, "source": x.get("foreign_landing_url") or url,
                    "provider": x.get("source") or x.get("provider") or "", "genres": x.get("genres") or []})
    return {"tracks": out}


class TrackIn(BaseModel):
    url: str
    title: str = "track"
    creator: str = ""
    license: str = ""
    source: str = ""
    project_id: str | None = None


@app.post("/api/sessions/{sid}/music/download")
async def music_download(sid: str, body: TrackIn):
    """A library track into the chat's music/ folder, its credit written to music/CREDITS.txt."""
    import httpx
    if not re.match(r"https://", body.url):
        raise fail(400, "bad_url", "https only")
    slug = re.sub(r"[^a-z0-9]+", "-", body.title.lower()).strip("-")[:40] or "track"
    target = _resolve(sid, f"music/{slug}.mp3", body.project_id)
    if not target.is_file():
        try:
            async with httpx.AsyncClient(timeout=60, follow_redirects=True) as c:
                r = await c.get(body.url)
            r.raise_for_status()
            if not r.headers.get("content-type", "").startswith(("audio/", "application/octet-stream")):
                raise ValueError(f"not an audio file ({r.headers.get('content-type')})")
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(r.content)
        except Exception as e:  # noqa: BLE001
            raise fail(502, "music_download", f"{type(e).__name__}: {str(e)[:200]}") from None
        with open(target.parent / "CREDITS.txt", "a", encoding="utf-8") as f:
            f.write(f"{target.name}: \"{body.title}\" by {body.creator} - {body.license} - {body.source}\n")
    root = _root(sid, body.project_id).resolve()
    info = await _probe_cached(target)
    return {"path": target.relative_to(root).as_posix(), "duration": round(info.get("duration") or 0, 2)}


class VoiceClipIn(BaseModel):
    text: str
    voice: str = ""  # empty: the default voice of `lang`
    lang: str = ""  # empty: the voice's own language, else the app's
    rate: float | None = None  # null = Settings > Voices
    project_id: str | None = None
    mood: str | None = None  # voice/emotion.py: happy, sad, whisper ... ("" none, null = Settings > Voices)
    emotion: float | None = None
    effect: str = ""  # voice/voicefx.py: telephone, robot ...
    effect_amount: float = .6


@app.post("/api/sessions/{sid}/video/voice")
async def video_voice(sid: str, body: VoiceClipIn):
    """A voice-over clip for the studio: the text read by the chosen free neural voice, saved under media/voice/."""
    import hashlib
    from .tools import speech
    if not body.text.strip():
        raise fail(400, "empty", "Nothing to read")
    from .voice import engines
    from .voice.render import chain_for, settings as voice_settings
    lang = speech.reading_lang(body.lang, body.voice, ui_lang() or "tr")
    vs = voice_settings()
    tone = {k: vs.get(k) for k in ("rate", "pitch", "emotion", "studio", "room", "pause", "mood")}
    if body.rate:
        tone["rate"] = body.rate
    if body.mood is not None:
        tone["mood"] = body.mood
    if body.emotion is not None:
        tone["emotion"] = max(0.0, min(1.0, body.emotion))
    try:  # the voice that will read, not only the one asked for: another default voice makes another clip
        voice = (await chain_for(body.voice, lang))[0]
    except engines.VoiceError as e:
        raise fail(502, "tts_failed", str(e)[:300]) from None
    h = hashlib.sha1(f"{voice}|{lang}|{tone}|{body.text}{f'|{body.effect}|{body.effect_amount}' if body.effect else ''}".encode()).hexdigest()[:10]
    swaps = [{"from": body.voice, "to": voice, "why": "off"}] if body.voice and voice != body.voice.removeprefix("edge:") else []
    target = _resolve(sid, f"media/voice/voice-{h}.mp3", body.project_id)
    if not target.is_file():
        target.parent.mkdir(parents=True, exist_ok=True)
        try:
            res = await speech.text_to_speech(body.text.strip(), target, lang, body.voice, "", tone["rate"],
                                              mood=tone.get("mood") or "", emotion=tone.get("emotion"),
                                              effect=body.effect, effect_amount=body.effect_amount)
        except Exception as e:  # noqa: BLE001
            raise fail(502, "tts_failed", str(e)[:300]) from None
        swaps = res["swaps"]
        if any(s["why"] == "failed" for s in swaps):  # not kept under this name, so the next try asks the chosen voice
            target = target.replace(target.with_name(f"{target.stem}-{int(time.time())}.mp3"))
    root = _root(sid, body.project_id).resolve()
    info = await _probe_cached(target)
    return {"path": target.relative_to(root).as_posix(), "duration": round(info.get("duration") or 0, 2), "swaps": swaps}


@app.post("/api/stt")
async def stt(file: UploadFile, language: str = "", model: str = "base"):
    """Speech to text for any recording or video (offline faster-whisper): text with times, and SRT subtitles."""
    import tempfile
    from .tools import speech
    if model not in ("tiny", "base", "small", "medium"):
        model = "base"
    d = Path(tempfile.mkdtemp(prefix="aiiq-stt-"))
    try:
        src = d / (Path(file.filename or "audio").name or "audio")
        src.write_bytes(await file.read())
        try:
            res = await speech.speech_to_text(src, d, language or None, model)
        except Exception as e:  # noqa: BLE001
            raise fail(500, "stt_failed", f"{type(e).__name__}: {str(e)[:300]}") from None
        plain = res["txt"].read_text(encoding="utf-8") if res.get("txt") else ""
        srt = res["srt"].read_text(encoding="utf-8") if res.get("srt") else ""
        return {"language": res.get("language"), "text": plain.strip(), "srt": srt, "segments": res.get("segments"),
                "seconds": res.get("duration")}
    finally:
        shutil.rmtree(d, ignore_errors=True)


# ---------- logo maker ----------
class LogoIconIn(BaseModel):
    prompt: str
    style: str = "minimal"
    colors: str = ""
    n: int = 3


@app.post("/api/logo/icons")
async def logo_icons(body: LogoIconIn):
    """Logo symbols drawn by the image services (keyed ones first, free FLUX last), background removed (PNG)."""
    import base64
    import random
    from .tools import imagegen, logo
    prompt = (f"{body.prompt.strip()[:300]}, {body.style} logo symbol, flat vector icon, simple bold shapes, centered, "
              f"isolated on a pure white background, no text, no letters, no words, no watermark"
              + (f", colors {body.colors[:80]}" if body.colors else ""))
    async def one(seed: int):
        try:
            data, sid, _ = await imagegen.generate(prompt, 768, 768, seed)
            png = await asyncio.to_thread(logo.cutout, data)
            return {"png": "data:image/png;base64," + base64.b64encode(png).decode(), "service": sid}
        except Exception as e:  # noqa: BLE001
            return {"error": str(e)[:200]}
    res = await asyncio.gather(*(one(random.randint(1, 10**6)) for _ in range(max(1, min(body.n, 4)))))
    icons = [r for r in res if r.get("png")]
    if not icons:
        raise fail(502, "logo_icons", "; ".join(r.get("error", "") for r in res)[:400])
    return {"icons": icons, "errors": [r["error"] for r in res if r.get("error")]}


@app.post("/api/logo/cutout")
async def logo_cutout(file: UploadFile):
    """Transparent background for an uploaded logo / picture (the plain background around it is removed)."""
    import base64
    from .tools import logo
    data = await file.read()
    try:
        png = await asyncio.to_thread(logo.cutout, data)
    except Exception as e:  # noqa: BLE001
        raise fail(400, "cutout", str(e)[:200]) from None
    return {"png": "data:image/png;base64," + base64.b64encode(png).decode()}


class LogoSuggestIn(BaseModel):
    brand: str
    slogan: str = ""
    industry: str = ""
    model: str
    lang: str | None = None


@app.post("/api/logo/suggest")
async def logo_suggest(body: LogoSuggestIn):
    """Three brand directions from the selected model: fonts, colours, layout, symbol prompt (the maker draws them)."""
    from .tools import logo
    from .agents.checks import LANG_NAMES
    lang = LANG_NAMES.get((body.lang or "tr").lower(), "English")
    messages = [{"role": "system", "content": logo.SUGGEST.replace("LANG", lang)},
                {"role": "user", "content": json.dumps({"brand": body.brand, "slogan": body.slogan, "industry": body.industry},
                                                       ensure_ascii=False)}]
    try:
        reply = await asyncio.wait_for(router.complete(body.model, messages, {"temperature": 0.8}), 120)
        data = _first_json(reply)
    except Exception as e:  # noqa: BLE001
        raise fail(502, "logo_suggest", f"{type(e).__name__}: {str(e)[:300]}") from None
    return {"variants": logo.clean_variants(data.get("variants") or [])}


@app.get("/api/sessions/{sid}/fs/preview")
def fs_preview(sid: str, path: str, request: Request, project_id: str | None = None):
    """A web page from the working folder, served on the separate preview origin (assets load relatively). A remote
    device (a phone, the tunnel) gets the same page through the remote address: 127.0.0.1 is the phone there."""
    p = _find_file(sid, path, project_id)
    if not p.is_file():
        raise fail(404, "file_not_found", "File not found")
    from . import gateway, preview_server
    root = _root(sid, project_id).resolve()
    url = preview_server.url_for(root, p.resolve().relative_to(root).as_posix())
    template = False
    if p.suffix.lower() in (".html", ".htm") and p.stat().st_size < 400_000:
        # a page a program fills in (Jinja, Twig, EJS...): as a plain file it showed its tags; the chat's running server shows the page (2026-12-27)
        from .tools import pagewalk, servers
        if template := bool(pagewalk._TEMPLATE.search(p.read_text("utf-8", "replace"))):
            if up := next((x for x in reversed(servers.of_chat(sid)) if servers.state(x) == "running"), None):
                url, template = f"http://127.0.0.1:{up.port}/", False
    if request.scope.get("aiiq_remote"):
        url = gateway.remote_url(url) or url
    return {"url": url, "template": template}


@app.get("/api/sessions/{sid}/fs/slides")
def fs_slides(sid: str, path: str, project_id: str | None = None):
    """PowerPoint preview: every slide's title, text lines and notes (browsers cannot render .pptx)."""
    p = _find_file(sid, path, project_id)
    if not p.is_file() or p.suffix.lower() != ".pptx":
        raise fail(404, "file_not_found", "File not found")
    from .tools import slides_view
    try:
        return slides_view.slides(p)  # positioned shapes: text, pictures, tables, charts, backgrounds
    except Exception as e:
        raise fail(400, "bad_document", f"Unreadable presentation: {e}")


@app.get("/api/sessions/{sid}/history")
async def history(sid: str, project_id: str | None = None):
    root = _root(sid, project_id)
    if sid == "mcp":
        return []
    return [] if root.parent == workspace.CHATS_DIR or not root.exists() else await workspace.git_history(root)


@app.post("/api/sessions/{sid}/undo/{run_id}")
async def undo_task(sid: str, run_id: str):
    """Put back the files one stopped or failed task changed (only files still as the task left them)."""
    from .tools import undo
    if not re.fullmatch(r"[\w-]{4,64}", run_id or ""):
        raise fail(400, "bad_run", "invalid task id")
    session = _session(sid)
    if orchestrator.active_run(sid):
        raise fail(409, "busy", "A task is running in this chat; stop it first.")
    res = undo.restore(sessions.path(sid), workspace.session_root(session), run_id)
    for row in db.query("SELECT id, meta FROM messages WHERE session_id=? AND role='assistant' ORDER BY id DESC LIMIT 50",
                        (sid,)):
        try:
            meta = json.loads(row["meta"] or "{}")
        except ValueError:
            continue
        if (meta.get("undo") or {}).get("run") == run_id:
            meta["undo"]["done"] = {k: res[k] for k in ("restored", "removed", "skipped")}
            db.execute("UPDATE messages SET meta=? WHERE id=?", (json.dumps(meta, ensure_ascii=False), row["id"]))
            break
    return res


@app.get("/api/sessions/{sid}/traces/{run_id}")
async def task_trace(sid: str, run_id: str):
    """One task's trace (turns and steps in order) with its counts; see agents/trace.py."""
    from .agents import trace
    if not re.fullmatch(r"[\w-]{4,64}", run_id or ""):
        raise fail(400, "bad_run", "invalid task id")
    _session(sid)
    lines = trace.load(sid, run_id)
    if not lines:
        raise fail(404, "no_trace", "no trace for this task")
    return {"summary": trace.summary(lines), "events": lines}


@app.post("/api/sessions/{sid}/rollback/{sha}")
async def rollback(sid: str, sha: str, project_id: str | None = None):
    if sid == "mcp":
        raise fail(404, "unknown_op", "Unknown operation")
    try:
        return {"sha": await workspace.git_rollback(_root(sid, project_id), sha)}
    except (ValueError, RuntimeError) as e:
        raise to_http(e, 400)


# ---------- processes ----------
class ProcIn(BaseModel):
    command: str
    shell: str = "powershell"
    cwd: str = "."
    session_id: str


@app.get("/api/processes")
def processes():
    """With the last lines of each: a page that was opened again showed a running command with no output (2026-12-26)."""
    return [{**p.public(), "tail": [str(ln) for ln in list(p.tail)[-200:]]} for p in manager.procs.values()]


@app.post("/api/processes")
async def start_process(body: ProcIn):
    """User-initiated command from the UI terminal. Forbidden commands are still refused."""
    from .tools.registry import ToolContext, build_argv
    if policy.decide_command(body.command, "full").action == "deny":
        raise fail(403, "forbidden_command", "Command forbidden by policy")
    root = _root(body.session_id)
    cwd = policy.resolve_in(root, body.cwd)
    ctx = ToolContext("user", root, "full", asyncio.Event())
    info = await manager.start(build_argv(ctx, body.shell, body.command), str(cwd), policy.minimal_env(),
                               owner=f"{body.session_id}:user", label=body.command)
    return info.public()


@app.post("/api/processes/{pid}/stop")
async def stop_process(pid: str):
    return {"ok": await manager.stop(pid, by="user")}


# ---------- servers (Environment panel > Servers) ----------
_URL_IN_LOG = re.compile(r"https?://(?:localhost|127\.0\.0\.1|0\.0\.0\.0|\[::1?\])(?::(\d{2,5}))", re.I)


@app.get("/api/servers")
async def servers(sid: str = ""):
    """What serves pages right now: the servers tasks started (start tool, kept running until stopped) and the WSL
    PHP sites, with their address and whether the port answers."""
    from .tools import wsl
    from .tools.shell_tools import _port_of
    alive = _alive_owners()
    chats = {o[2:] for o in alive if o.startswith("s:")}
    gone_procs = []
    procs = []
    for p in manager.procs.values():
        if not (p.background and p.state == "running"):
            continue
        head = str(p.owner or "").split(":")[0]
        if ":" in str(p.owner or "") and re.fullmatch(r"[0-9a-f]{12}", head) and head not in chats:
            gone_procs.append(p.id)  # its chat was deleted (or deleted while the app was closed): stopped, not listed
            continue
        m = next((m for ln in reversed(list(p.tail)) if (m := _URL_IN_LOG.search(ln))), None)
        port = None if p.__dict__.get("coding_agent") else int(m.group(1)) if m else _port_of(p.label or " ".join(p.argv))
        procs.append({"id": p.id, "label": p.label or Path(p.argv[-1]).name, "owner": p.owner, "started": p.started,
                      "expires_at": p.expires_at, "job": p.job, "port": port, "url": f"http://localhost:{port}/" if port else ""})
    if gone_procs:
        _bg(asyncio.gather(*(manager.stop(i) for i in gone_procs), return_exceptions=True))
    sites = []
    if wsl.windows():
        dead = wsl.orphans(alive)
        if dead:
            _bg(wsl.release_sites(dead))
        st = wsl.load()
        rows = [(n, s) for n, s in (st.get("sites") or {}).items() if s.get("port") and n not in dead]
        ups = await asyncio.gather(*(wsl.answers(int(s["port"]), 1.0) for _, s in rows))
        sites = [{"name": n, "port": int(s["port"]), "url": s.get("url") or f"http://localhost:{s['port']}/",
                  "path": s.get("windows_path") or s.get("src") or "", "up": up,
                  "stopped": bool(s.get("stopped"))}
                 for (n, s), up in zip(rows, ups)]
        if sid and (own := db.query("SELECT * FROM sessions WHERE id=?", (sid,))):  # which of them serve this chat's folder
            home = Path(workspace.session_root(own[0])).resolve()
            for s in sites:
                s["here"] = bool(s["path"]) and Path(s["path"]).resolve().is_relative_to(home)
        stopped = bool(st.get("stopped"))
    else:
        stopped = False
    again = None  # this chat's project has no server running: how it is started (the factory board's Live preview too)
    if sid and not any(str(p["owner"] or "").startswith(f"{sid}:") for p in procs) and (rows := db.query("SELECT * FROM sessions WHERE id=?", (sid,))):
        from .agents import relaunch
        root = await asyncio.to_thread(workspace.session_root, rows[0])
        here = [s for s in sites if s["path"] and root and Path(s["path"]).resolve().is_relative_to(Path(root).resolve())]
        if not here and (c := await asyncio.to_thread(relaunch.candidates, sid, Path(root))):
            again = {"command": c[0].get("shown") or c[0]["command"], "cwd": c[0]["cwd"]}
    return {"processes": procs, "sites": sites, "wsl_stopped": stopped, "again": again}


class WakeIn(BaseModel):
    url: str


@app.post("/api/servers/wake")
async def wake_server(body: WakeIn, request: Request):
    """The in-app browser opens a local address: a WSL site whose VM had stopped is started (and a copy site
    refreshed) before the page loads; `frame_url` is the address for the frame (frame_proxy: a site that forbids
    framing is still shown)."""
    from . import frame_proxy, preview_server
    from .tools import wsl
    ok = await wsl.wake_for(body.url)
    await wsl.sync_copy(url=body.url)
    own = {request.url.port or 0}
    if preview_server._SERVER is not None:
        own.add(preview_server._SERVER.server_address[1])
    try:
        from . import remote
        own.add(int(remote.conf().get("port") or 0))
    except Exception:  # noqa: BLE001
        pass
    if request.scope.get("aiiq_remote"):
        # on a phone / through the tunnel a localhost address is the phone itself: the page goes through the remote
        # address (gateway.py strips frame-blocking headers too)
        from . import gateway
        return {"ok": ok, "frame_url": gateway.remote_url(body.url) or body.url}
    return {"ok": ok, "frame_url": frame_proxy.frame_url(body.url, own, request.url.hostname or "")}


@app.post("/api/servers/sites/{name}/{action}")
async def stop_start_site(name: str, action: str):
    """Pause (stop) or serve again (start) one WSL site: its record, port, files and database stay."""
    from .tools import wsl
    sites = wsl.load().get("sites") or {}
    if action not in ("stop", "start") or not re.fullmatch(r"[a-z0-9-]{1,60}", name) or name not in sites:
        raise fail(404, "site_not_found", "No such site")
    try:
        out = await (wsl.site_stop(name) if action == "stop" else wsl.site_start(name))
    except wsl.WslError as e:
        raise to_http(e, 400)
    return out


# ---------- models, settings, catalog ----------
@app.get("/api/models")
async def models():
    return await router.list_all_models()


@app.get("/api/web/search")
async def web_search_test(q: str):
    """Settings > Web and media: try the configured search engines with a query."""
    from .tools import web
    t0 = time.perf_counter()
    web._CACHE.pop(" ".join(sorted(q.lower().split())), None)  # a test always asks the engines (web.search's key)
    report: dict = {}
    results, engines = await web.search(q, report=report)
    return {"engines": engines, "count": len(results), "ms": int((time.perf_counter() - t0) * 1000), "results": results[:8],
            "report": report}


class EngineTestIn(BaseModel):
    q: str = ""


# ---------- this app's own SearXNG (Settings > Web and media > SearXNG) ----------
class SearxIn(BaseModel):
    options: dict | None = None  # safe_search, default_lang, autocomplete, timeouts, retries, enable_http2
    engines: dict[str, bool] | None = None  # engine name -> on
    dns: list[str] | None = None  # WSL service only: the DNS servers of the SearXNG process


_SEARX_JOB: dict = {}


@app.get("/api/searxng")
async def searxng_status():
    from .tools import searx_local
    return {**await searx_local.status(), "job": dict(_SEARX_JOB)}


@app.put("/api/searxng")
async def searxng_apply(body: SearxIn):
    from .tools import searx_local
    try:
        return await searx_local.apply(body.options, body.engines, body.dns)
    except searx_local.SearxError as e:
        raise HTTPException(400, str(e)) from e


@app.post("/api/searxng/restart")
async def searxng_restart():
    from .tools import searx_local
    ok = await searx_local.restart() if searx_local.load().get("backend") else False
    return {**await searx_local.status(), "restarted": ok}


@app.post("/api/searxng/install")
async def searxng_install():
    """Installs it here (Docker when its engine runs, else the WSL Ubuntu): minutes; the panel polls the status."""
    from .tools import searx_local
    if _SEARX_JOB.get("state") == "running":
        return dict(_SEARX_JOB)
    _SEARX_JOB.clear()
    _SEARX_JOB.update(state="running", frac=0.0, detail="")

    async def job():
        try:
            await searx_local.setup(meter=lambda f, d: _SEARX_JOB.update(frac=round(f, 3), detail=d),
                                    progress=lambda m: _SEARX_JOB.update(line=m[:160]))
            _SEARX_JOB.update(state="done", frac=1.0)
        except Exception as e:  # noqa: BLE001 - shown in the panel
            _SEARX_JOB.update(state="error", error=str(e)[:400])
    _bg(job())
    return dict(_SEARX_JOB)


@app.post("/api/web/test/{engine}")
async def web_engine_test(engine: str, body: EngineTestIn):
    from .tools import web
    return await web.test_engine(engine, body.q.strip() or "OpenAI API documentation")


@app.post("/api/maps/test/{provider}")
async def maps_test(provider: str, body: EngineTestIn):
    """One place provider alone with a sample search, its own error shown (Settings > Web and media)."""
    from .tools import maps
    t0 = time.monotonic()
    q = body.q.strip() or "eczane"
    try:
        res = await maps.find_places(q, near="Kadıköy, İstanbul", radius=2000, limit=5,
                                     lang=ui_lang() or "tr", provider=provider)
    except Exception as e:  # noqa: BLE001
        return {"ok": False, "error": str(e)[:300]}
    ok = bool(res["results"]) and res["provider"] != "-"
    return {"ok": ok, "count": len(res["results"]), "ms": int((time.monotonic() - t0) * 1000), "provider": res["provider"],
            "results": [{"title": r.get("name", ""), "url": r.get("maps_url") or r.get("url") or ""} for r in res["results"][:5]],
            **({} if ok else {"error": "; ".join(res["notes"]) or "no results"})}


# ---------- the local image engine's models (backend/app/image_models.py)
class ImageModelIn(BaseModel):
    repo: str = ""
    file: str = ""


class ImageTuneIn(BaseModel):
    steps: int | None = None
    cfg: float | None = None
    px: int | None = None
    reset: bool = False


class ImageTestIn(BaseModel):
    prompt: str
    model: str = ""
    width: int = 1024
    height: int = 1024
    seed: int | None = None


def _image_fail(e: Exception):
    return fail(400, "image_local", str(e)[:400] or type(e).__name__)


@app.get("/api/image/local")
async def image_local():
    from . import image_models
    return await asyncio.to_thread(image_models.view)


@app.get("/api/image/local/search")
async def image_local_search(q: str = ""):
    import httpx

    from . import image_models
    try:
        return {"items": await image_models.search(q)}
    except (image_models.ModelError, httpx.HTTPError, ValueError) as e:
        raise _image_fail(e) from None


@app.post("/api/image/local/install")
async def image_local_install(body: ImageModelIn):
    from . import image_models
    try:
        return image_models.start(body.repo, body.file)
    except image_models.ModelError as e:
        raise _image_fail(e) from None


@app.post("/api/image/local/folder")
def image_local_folder(request: Request):
    from . import environment, image_models
    _local_only(request, "reveal_local_only", "The file manager opens on the computer the app runs on, not here")
    try:
        environment.reveal(image_models.SD_HOME)
    except (OSError, RuntimeError) as e:
        raise _image_fail(e) from None
    return {"ok": True}


@app.post("/api/image/local/stop")
async def image_local_stop():
    from . import image_models
    image_models.stop()
    return {"ok": True}


@app.put("/api/image/local/models/{mid}")
async def image_local_tune(mid: str, body: ImageTuneIn):
    from . import image_models
    try:
        image_models.tune(mid, body.model_dump())
    except image_models.ModelError as e:
        raise _image_fail(e) from None
    return {"ok": True}


@app.delete("/api/image/local/models/{mid}")
async def image_local_remove(mid: str):
    from . import image_models
    try:
        await asyncio.to_thread(image_models.remove, mid)
    except (image_models.ModelError, OSError) as e:
        raise _image_fail(e) from None
    return {"ok": True}


@app.post("/api/image/local/test")
async def image_local_test(body: ImageTestIn):
    from . import image_models
    if not body.prompt.strip():
        raise fail(400, "image_local", "no prompt")
    try:
        return await image_models.test(body.prompt.strip(), max(256, min(2048, body.width)), max(256, min(2048, body.height)), body.seed, body.model)
    except (image_models.ModelError, OSError) as e:
        raise _image_fail(e) from None


@app.get("/api/image/local/tests/{name}")
async def image_local_picture(name: str):
    from . import image_models
    p = image_models.TESTS / name
    if not re.fullmatch(r"\d{10,16}\.png", name) or not p.is_file():
        raise fail(404, "image_local", "no such picture")
    return FileResponse(p, media_type="image/png")


@app.post("/api/media/test/{service}")
async def media_test(service: str, body: EngineTestIn):
    """One image service alone (Settings > Web and media > Image services): a small picture, or its own error."""
    from .tools import imagegen, services
    t0 = time.monotonic()
    if service != "pollinations" and service in services.CATALOG and not services.has_key(service):
        return {"ok": False, "error": "no key saved for this service: enter and save the key first"}
    try:
        data = await imagegen.generate_with(service, body.q.strip() or "a cup of coffee on a wooden table, photo", 256, 256)
    except Exception as e:  # noqa: BLE001
        return {"ok": False, "error": str(e)[:300]}
    clean = service != "pollinations" or bool(imagegen.token())
    return {"ok": True, "ms": int((time.monotonic() - t0) * 1000), "count": 1, "provider": service,
            "results": [{"title": f"{len(data) // 1024} KB" + (" · logo-free" if clean else " · with the free tier's logo"),
                         "url": ""}]}


@app.get("/api/media/models/{kind}/{service}")
async def media_models(kind: str, service: str):
    """The models an image / video service may use (only that kind), its default and the current choice."""
    from .tools import mediamodels
    if kind not in mediamodels.MODELS or service not in mediamodels.MODELS[kind]:
        return {"choices": [], "default": "", "current": ""}
    return {"choices": await mediamodels.choices(kind, service), "default": await mediamodels.default(kind, service),
            "current": await mediamodels.current(kind, service)}


@app.post("/api/video/test/{service}")
async def video_test(service: str, body: EngineTestIn, real: bool = False):
    """One AI video service alone (Settings > Web and media > AI video). Without real: a key / availability check that costs
    nothing. With real=true: a real 2-4 s clip from a small generated picture (paid services charge for it)."""
    import httpx
    from .config import get_secret
    from .tools import animate, services
    t0 = time.monotonic()
    spec = services.CATALOG.get(service)
    if not spec or spec["kind"] != "video":
        return {"ok": False, "error": "unknown video service"}
    if not services.has_key(service):
        return {"ok": False, "error": "no key saved for this service: enter and save the key first"}
    try:
        if real:
            from PIL import Image, ImageDraw
            import tempfile
            pic = Path(tempfile.mkdtemp()) / "test.jpg"
            im = Image.new("RGB", (768, 432), (40, 90, 160))
            d = ImageDraw.Draw(im)
            d.ellipse((300, 120, 470, 290), fill=(250, 200, 60))
            d.rectangle((0, 330, 768, 432), fill=(30, 130, 60))
            im.save(pic, quality=90)
            clip = await services.call(service, lambda: animate.make_with(service, pic, body.q.strip() or
                                       "the sun slowly rises over green hills, gentle camera move", 4.0))
            size = Path(clip).stat().st_size
            return {"ok": size > 1000, "ms": int((time.monotonic() - t0) * 1000), "count": 1, "provider": service,
                    "results": [{"title": f"MP4 {size // 1024} KB", "url": ""}]}
        async with httpx.AsyncClient(timeout=20) as c:
            if spec.get("free"):
                r = await c.get(f"https://huggingface.co/api/spaces/{spec['space']}", params={"expand[]": "runtime"})
                stage = ((r.json().get("runtime") or {}).get("stage") if r.status_code == 200 else f"HTTP {r.status_code}")
                ok, info = stage == "RUNNING" or stage in ("SLEEPING", "PAUSED"), str(stage)
            elif service == "veo":
                from .tools import mediamodels
                names = mediamodels.of_kind("video", await mediamodels.gemini_models())
                ok, info = bool(names), ", ".join(names[:4]) or "this Gemini key lists no Veo model"
            elif service == "replicate":
                r = await c.get("https://api.replicate.com/v1/account",
                                headers={"Authorization": f"Bearer {get_secret('replicate_api_key')}"})
                ok, info = r.status_code == 200, (r.json().get("username") if r.status_code == 200 else f"HTTP {r.status_code}: {r.text[:120]}")
            elif service == "runway":
                r = await c.get("https://api.dev.runwayml.com/v1/organization",
                                headers={"Authorization": f"Bearer {get_secret('runway_api_key')}", "X-Runway-Version": "2024-11-06"})
                ok = r.status_code == 200
                info = (f"credits: {r.json().get('creditBalance')}" if ok else f"HTTP {r.status_code}: {r.text[:120]}")
            else:  # fal.ai: an unknown request id answers 404 with a valid key, 401 / 403 with a wrong one
                r = await c.get("https://queue.fal.run/fal-ai/fast-sdxl/requests/00000000-0000-0000-0000-000000000000/status",
                                headers={"Authorization": f"Key {get_secret('fal_api_key')}"})
                ok, info = r.status_code not in (401, 403), ("key accepted" if r.status_code not in (401, 403) else f"HTTP {r.status_code}: {r.text[:120]}")
    except Exception as e:  # noqa: BLE001
        return {"ok": False, "error": str(e)[:300]}
    return {"ok": ok, "ms": int((time.monotonic() - t0) * 1000), "count": 1, "provider": service,
            "results": [{"title": info, "url": ""}], **({} if ok else {"error": info})}


@app.post("/api/stock/test/{service}")
async def stock_test(service: str, body: EngineTestIn):
    """One photo service alone (Settings > Web and media > Photo services): a sample search with its own error."""
    from .tools import stock, services
    t0 = time.monotonic()
    if service in services.CATALOG and not services.has_key(service):
        return {"ok": False, "error": "no key saved for this service: enter and save the key first"}
    try:
        items = await stock.test_service(service, body.q.strip() or "coffee cup")
    except Exception as e:  # noqa: BLE001
        return {"ok": False, "error": str(e)[:300]}
    return {"ok": bool(items), "ms": int((time.monotonic() - t0) * 1000), "count": len(items), "provider": service,
            "results": [{"title": f"{x['title'][:60]} · {x['author']} · {x['license']}", "url": x.get("source", "")}
                        for x in items[:5]],
            **({} if items else {"error": "no photo found for this query"})}


@app.get("/api/services")
def services_status():
    """Quota and status of the keyed image and photo services (usage counters, blocks, remaining quota headers)."""
    from .tools import services
    return {"services": services.status()}


@app.get("/api/models/providers")
def model_providers():
    """Fast (no network): which providers are usable now. The UI then loads each one's models in parallel."""
    from . import external_agents
    # Codex CLI / Claude Code, signed in, as main models (from the last check; refreshed in the background)
    return {**router.usable_providers(), **external_agents.picker_providers()}


@app.get("/api/models/of/{pid}")
async def models_of(pid: str, refresh: bool = False):
    from . import external_agents
    if pid in external_agents.MAIN_PIDS:
        if refresh or not external_agents.cached():
            await external_agents.info(force=refresh)
        return external_agents.picker_models(pid)
    return await router.models_for(pid, refresh)


@app.get("/api/models/fast")
async def fast_model(than: str):
    """A model that answers right now, for a task whose model is slow or broken on its provider's side."""
    return await router.fast_alternative(than)


class SwitchIn(BaseModel):
    model: str


@app.post("/api/sessions/{sid}/switch_model")
def switch_model(sid: str, body: SwitchIn):
    _session(sid)
    router.split_model_id(body.model)
    return {"ok": orchestrator.switch_model(sid, body.model)}


@app.get("/api/models/context")
async def model_context(model: str):
    return await router.context_info(model)


class ModelIn(BaseModel):
    model: str
    num_ctx: int | None = None


@app.post("/api/models/activate")
async def activate_model(body: ModelIn):
    save_settings({"active_model": body.model})
    _bg(router.activate(body.model))
    _bg(router.context_info(body.model))  # its window is known before the first message
    return {"ok": True}


class ProfileIn(BaseModel):
    model: str
    thinking: str = "auto"
    vision: str = "auto"
    streaming: str = "auto"
    tools: str = "auto"
    temperature: float | None = None
    max_tokens: int | None = None
    effort: str | None = None


@app.put("/api/models/profile")
def put_model_profile(body: ProfileIn):
    """Model profile: per-model thinking / vision / streaming / tool-call overrides and sampling limits.
    Everything on 'auto' (and no numbers) removes the profile."""
    if ":" not in body.model:
        raise fail(400, "bad_model", "Model id must be 'provider:model'")
    data = body.model_dump()
    for k, choices in router.PROFILE_CHOICES.items():
        if data[k] not in choices:
            raise fail(400, "bad_profile", f"{k} must be one of {', '.join(choices)}")
    if body.temperature is not None and not 0 <= body.temperature <= 2:
        raise fail(400, "bad_profile", "temperature must be between 0 and 2")
    if body.effort is not None and body.effort not in router.EFFORT_LEVELS:
        raise fail(400, "bad_profile", f"effort must be one of {', '.join(router.EFFORT_LEVELS)}")
    if body.max_tokens is not None and not 1 <= body.max_tokens <= 1_000_000:
        raise fail(400, "bad_profile", "max_tokens must be between 1 and 1000000")
    if data["effort"] == "off":  # one way to say it: off is the switch, a level is a level
        data.update(thinking="off", effort=None)
    prof = {k: v for k, v in data.items() if k != "model" and v not in ("auto", None)}
    save_settings({"model_profiles": {body.model: None}})  # replace, do not merge with the old profile
    if prof:
        save_settings({"model_profiles": {body.model: prof}})
    return {"model": body.model, "profile": prof}


@app.put("/api/models/context")
async def set_model_context(body: ModelIn):
    info = await router.context_info(body.model)
    n = max(2048, min(int(body.num_ctx or info["max"]), info["max"]))
    save_settings({"context": {"num_ctx": {body.model: n}}})
    return {**info, "current": n}


# ---------- voices: local (Piper, Kokoro, Chatterbox) + Microsoft's online voices ----------
async def _all_voices(lang: str = "") -> tuple[list[dict], str | None]:
    """Every voice for the pickers: local ones (installed or downloadable) first, then the online ones."""
    from . import tts
    from .voice import catalog
    local = await catalog.local_voices(lang)
    err = None
    try:
        edge = [{**v, "engine": "edge", "lang": tts.lang_code(v["locale"]), "country": v["locale"].split("-")[-1],
                 "quality": "high", "offline": False, "installed": True} for v in await tts.voices(lang)]
    except tts.TTSError as e:  # offline: the local voices still work
        edge, err = [], str(e)
    from .voice import cloud
    return local + edge + await cloud.voices(lang), err


@app.get("/api/tts/voices")
async def tts_voices(lang: str = ""):
    voices, err = await _all_voices(lang)
    return {"ok": bool(voices), "voices": voices, **({"error": err} if err and not voices else {})}


def _studio_presets():
    from .voice.studio import PRESETS
    return PRESETS


@app.get("/api/voices")
async def voices_list(lang: str = ""):
    from .voice import catalog, cloud, packs, render
    voices, err = await _all_voices(lang)
    packs.stop_idle()
    return {"voices": voices, "online_error": err, "progress": catalog.PROGRESS, "settings": render.settings(),
            "presets": list(_studio_presets()), "hardware": packs.hardware(), "cloud": cloud.status(),
            "order": render.engine_order(), "off": sorted(render.engine_off()),
            "engines": {"piper": sum(1 for v in voices if v["engine"] == "piper" and v["installed"]),
                        "kokoro": catalog.kokoro_installed(), "chatterbox": catalog.cbx_python() is not None,
                        "edge": not err}}


@app.get("/api/voices/cloud")
def voices_cloud():
    from .voice import cloud
    return {"services": cloud.status()}


@app.get("/api/voices/cloud/models/{sid}")
async def voices_cloud_models(sid: str):
    """The built-in models plus the ones the key can use right now (a new model shows up without an update)."""
    from .voice import cloud
    if sid not in cloud.CLOUD:
        raise fail(404, "not_found", "Unknown voice service")
    models = cloud.CLOUD[sid]["models"]
    live = await cloud.live_models(sid)
    choices = list(dict.fromkeys(live + models)) if live else models  # the account's own list (newest first) leads
    return {"choices": choices, "live": live, "default": models[0] if models else "", "current": cloud.model_of(sid),
            "info": cloud.MODEL_INFO.get(sid, {}), "expressive": [m for m in choices if cloud.EXPRESSIVE.search(m)]}


@app.get("/api/voices/cloud/balance")
async def voices_cloud_balance():
    """Remaining credit per keyed cloud voice service (exact for ElevenLabs, this app's spend for the others)."""
    from .voice import cloud
    return {"services": await cloud.balance()}


def _eleven_fail(e):
    code = getattr(e, "code", "failed")
    status = {"not_configured": 400, "key_rejected": 401, "missing_permissions": 403, "rate_limit": 429,
              "voice_limit": 409, "plan_required": 402}.get(code, 502)
    return fail(status, f"eleven_{code}", str(e)[:300])


@app.get("/api/voices/cloud/elevenlabs/library")
async def eleven_library(search: str = "", language: str = "", gender: str = "", age: str = "", category: str = "",
                         sort: str = "cloned_by_count", page: int = 0, accent: str = "", use_case: str = "",
                         featured: bool = False, free: bool = False):
    from .voice import cloud
    try:
        return await cloud.eleven_library(search, language, gender, age, category, sort, page, accent, use_case,
                                          featured, free)
    except cloud.CloudError as e:
        raise _eleven_fail(e)
    except Exception as e:  # noqa: BLE001 - offline
        raise fail(502, "eleven_failed", str(e)[:300] or type(e).__name__)


class ElevenAddIn(BaseModel):
    owner: str
    voice_id: str
    name: str = ""


_ELEVEN_ID = re.compile(r"[A-Za-z0-9_-]{1,80}")


@app.post("/api/voices/cloud/elevenlabs/add")
async def eleven_add(body: ElevenAddIn):
    """A Voice Library voice is added to the user's ElevenLabs account (needed once before it can speak)."""
    from .voice import cloud
    if not (_ELEVEN_ID.fullmatch(body.owner) and _ELEVEN_ID.fullmatch(body.voice_id)):
        raise fail(400, "bad_voice", "Unknown voice")
    try:
        return await cloud.eleven_add(body.owner, body.voice_id, body.name.strip()[:80])
    except cloud.CloudError as e:
        raise _eleven_fail(e)
    except Exception as e:  # noqa: BLE001
        raise fail(502, "eleven_failed", str(e)[:300] or type(e).__name__)


class ElevenCloneIn(BaseModel):
    name: str
    studio: str = ""  # a clone studio recording (its id) ...
    kind: str = "clean"
    ref: str = ""  # ... or a saved own voice (refs/<name>.wav)
    denoise: bool = True
    consent: bool = False


@app.post("/api/voices/cloud/elevenlabs/clone")
async def eleven_clone(body: ElevenCloneIn):
    """Instant Voice Cloning on ElevenLabs from a clone-studio clip or a saved own voice (the user's consent again:
    the clip leaves the computer)."""
    from .voice import catalog, clone, cloud
    if not body.consent:
        raise fail(400, "consent_required", "Confirm that this is your voice or that you have permission to use it")
    name = re.sub(r"[\x00-\x1f\x7f]", "", body.name).strip()[:80]
    if not name:
        raise fail(400, "bad_name", "Give the voice a name")
    if body.studio:
        if not clone.ok_id(body.studio) or body.kind not in ("raw", "clean"):
            raise HTTPException(404)
        src = clone.file_of(body.studio, body.kind)
    elif re.fullmatch(r"[\w-]{1,40}", body.ref):
        src = catalog.REFS_DIR / f"{body.ref}.wav"
    else:
        raise fail(400, "bad_voice", "Pick a recording or a saved voice")
    if not src.exists():
        raise fail(404, "studio_gone", "This recording is no longer here; add it again")
    try:
        return await cloud.eleven_clone(name, src.read_bytes(), body.denoise)
    except cloud.CloudError as e:
        raise _eleven_fail(e)
    except Exception as e:  # noqa: BLE001
        raise fail(502, "eleven_failed", str(e)[:300] or type(e).__name__)


@app.delete("/api/voices/cloud/elevenlabs/voice/{voice_id}")
async def eleven_delete(voice_id: str):
    from .voice import cloud
    if not _ELEVEN_ID.fullmatch(voice_id):
        raise fail(400, "bad_voice", "Unknown voice")
    try:
        await cloud.eleven_delete(voice_id)
    except cloud.CloudError as e:
        raise _eleven_fail(e)
    except Exception as e:  # noqa: BLE001
        raise fail(502, "eleven_failed", str(e)[:300] or type(e).__name__)
    from .voice import render
    return {"ok": True, "defaults": render.forget(lambda v: v == f"elevenlabs:{voice_id}")}


@app.post("/api/voices/cloud/test/{sid}")
async def voices_cloud_test(sid: str):
    """The key of a cloud voice service works (its voice list or model is fetched; nothing is spoken)."""
    from .voice import cloud
    if sid not in cloud.CLOUD:
        raise fail(404, "not_found", "Unknown voice service")
    return await cloud.test(sid)


class VoiceIdIn(BaseModel):
    id: str


_VOICE_TASKS: set = set()


@app.post("/api/voices/install")
async def voices_install(body: VoiceIdIn):
    """Download a local voice in the background; GET /api/voices shows the progress."""
    from .voice import catalog, packs
    if not catalog.voice_id_ok(body.id):
        raise fail(400, "bad_voice", "Unknown voice")
    engine = body.id.split(":", 1)[0]
    if engine in packs.PACKS and packs.fit(engine)["state"] == "no":
        raise fail(400, "voice_hardware", "This voice pack needs an NVIDIA GPU this computer does not have")
    cur = catalog.PROGRESS.get(body.id)
    if cur and cur.get("state") in ("downloading", "measuring", "installing"):
        return {"ok": True, "progress": cur}

    async def job() -> None:
        try:
            await catalog.install(body.id)
            bus.publish("system", "voice", {"id": body.id, "state": "done"})
        except Exception as e:  # noqa: BLE001
            bus.publish("system", "voice", {"id": body.id, "state": "error", "error": str(e)[:300]})
        bus.publish("lists", "changed", {"what": "voices"})
    t = asyncio.create_task(job())
    _VOICE_TASKS.add(t)
    t.add_done_callback(_VOICE_TASKS.discard)
    await asyncio.sleep(0)
    return {"ok": True, "progress": catalog.PROGRESS.get(body.id)}


@app.delete("/api/voices/{vid:path}")
def voices_remove(vid: str):
    from .voice import catalog, engines, render
    if vid.startswith("ref:"):
        name = vid[4:]
        if not re.fullmatch(r"[\w-]{1,40}", name):
            raise fail(400, "bad_voice", "Unknown voice")
        for ext in (".wav", ".txt"):  # the clip and its transcript
            (catalog.REFS_DIR / f"{name}{ext}").unlink(missing_ok=True)
        return {"ok": True, "defaults": render.forget(lambda v: v.split(":", 1)[-1].split("@")[0] == f"ref-{name}")}
    if not catalog.voice_id_ok(vid):
        raise fail(400, "bad_voice", "Unknown voice")
    if vid.startswith("chatterbox:"):
        engines.CBX.stop()
    engines._PIPER.pop(vid.split(":", 1)[1], None)
    if vid.startswith("kokoro:"):
        engines._KOKORO.clear()
    catalog.remove(vid)
    engine = vid.split(":", 1)[0]  # Piper's voices are single files; the others leave with their whole engine
    return {"ok": True, "defaults": render.forget(lambda v: v == vid if engine == "piper" else v.split(":", 1)[0] == engine and ":" in v)}


class VoicePreviewIn(BaseModel):
    text: str
    voice: str = ""  # empty: the default voice of `lang`
    lang: str = ""
    strict: bool = True  # only this voice: a preview that plays another one misleads
    rate: float | None = None
    pitch: float | None = None
    emotion: float | None = None
    preset: str | None = None
    room: bool | None = None
    pause: float | None = None
    mood: str | None = None


@app.get("/api/voices/emotion")
def voices_emotion(voice: str = ""):
    """How a voice (or every engine of the user) acts emotion: tags, direction, style, moods, intensity, prosody."""
    from .voice import emotion
    return {"moods": emotion.MOODS, **({"voice": emotion.support(voice)} if voice else {}), "engines": emotion.table()}


@app.post("/api/voices/preview")
async def voices_preview(body: VoicePreviewIn):
    from . import tts
    tone = {k: v for k, v in body.model_dump().items() if k in ("pitch", "emotion", "preset", "room", "pause", "mood") and v is not None}
    try:
        audio, used = await tts.synthesize(body.text, body.voice, body.rate, tone, body.lang, body.strict)
    except tts.TTSError as e:
        raise fail(400 if str(e) in ("nothing to read", "unknown voice") else 502, "tts_failed", str(e))
    return Response(audio, media_type="audio/mpeg", headers={"Cache-Control": "no-store", "X-Voice": used})


@app.get("/api/voices/auto")
async def voices_auto(lang: str = "tr"):
    """The voice that speaks this language now: the user's default, else the first of the backup order."""
    from .voice import engines, render
    try:
        return {"voice": (await render.chain_for("", lang))[0]}
    except engines.VoiceError:
        return {"voice": ""}


@app.post("/api/voices/reference")
async def voices_reference(file: UploadFile, name: str = Form(...), consent: bool = Form(False)):
    """The user's own voice (or one they have permission to use) as a Chatterbox reference: 5-30 s, cleaned to
    24 kHz mono WAV; its pitch gives the gender label."""
    from .voice import catalog, engines
    if not consent:
        raise fail(400, "consent_required", "Confirm that this is your voice or that you have permission to use it")
    name = re.sub(r"[^\w-]+", "-", name.strip())[:40].strip("-")
    if not name:
        raise fail(400, "bad_name", "Give the voice a name")
    data = await file.read()
    if len(data) > 30 * 1024 * 1024:
        raise fail(400, "too_large", "Reference clip is too large")
    try:
        x, sr = await asyncio.to_thread(engines.decode, data, 24000)
    except Exception as e:  # noqa: BLE001
        raise fail(400, "bad_audio", f"Could not read the audio: {str(e)[:200]}")
    secs = len(x) / sr
    if secs < 4:
        raise fail(400, "too_short", "The clip must be at least 5 seconds of speech")
    x = x[: int(sr * 30)]
    catalog.REFS_DIR.mkdir(parents=True, exist_ok=True)
    import wave
    import numpy as np
    with wave.open(str(catalog.REFS_DIR / f"{name}.wav"), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes((np.clip(x / max(1e-6, float(np.abs(x).max())) * 0.9, -1, 1) * 32767).astype(np.int16).tobytes())
    hz = catalog.pitch_hz(x, sr)
    return {"ok": True, "name": name, "seconds": round(min(secs, 30), 1), "gender": catalog.save_reference(name, catalog.REFS_DIR / f"{name}.wav", hz)}


# ---------- clone studio: analyse + clean a reference, listen before/after, try it on cloning engines, save ----------
@app.get("/api/voices/studio")
def studio_info():
    from .voice import catalog, clone
    meta = catalog._meta()
    return {"engines": clone.clone_engines(), "defaults": clone.DEFAULTS,
            "refs": [{"name": p.stem, "seconds": round(p.stat().st_size / 2 / clone.SR, 1),
                      "gender": (meta.get(f"ref:{p.stem}") or {}).get("gender") or "unknown"} for p in catalog.own_refs()]}


@app.post("/api/voices/studio")
async def studio_start(file: UploadFile, options: str = Form("{}"), consent: bool = Form(False)):
    from .voice import clone, engines
    if not consent:
        raise fail(400, "consent_required", "Confirm that this is your voice or that you have permission to use it")
    data = await file.read()
    if len(data) > 60 * 1024 * 1024:
        raise fail(400, "too_large", "The recording is too large")
    try:
        x, _ = await asyncio.to_thread(engines.decode, data, clone.SR)
    except Exception as e:  # noqa: BLE001
        raise fail(400, "bad_audio", f"Could not read the audio: {str(e)[:200]}")
    if len(x) < clone.SR * 3:
        raise fail(400, "too_short", "The recording must be at least 5 seconds of speech")
    try:
        opts = json.loads(options or "{}")
    except ValueError:
        opts = {}
    return await asyncio.to_thread(clone.start, x, opts if isinstance(opts, dict) else {})


class StudioRedoIn(BaseModel):
    options: dict = {}


@app.post("/api/voices/studio/{sid}/clean")
async def studio_redo(sid: str, body: StudioRedoIn):
    from .voice import clone
    if not clone.ok_id(sid):
        raise HTTPException(404)
    try:
        return await asyncio.to_thread(clone.redo, sid, body.options)
    except FileNotFoundError:
        raise fail(404, "studio_gone", "This recording is no longer in the studio; add it again")


@app.get("/api/voices/studio/{sid}/{kind}.wav")
def studio_audio(sid: str, kind: str):
    from .voice import clone
    if not clone.ok_id(sid) or kind not in ("raw", "clean"):
        raise HTTPException(404)
    f = clone.file_of(sid, kind)
    if not f.exists():
        raise HTTPException(404)
    return FileResponse(f, media_type="audio/wav", headers={"Cache-Control": "no-store"})


class StudioTryIn(BaseModel):
    engine: str
    text: str
    kind: str = "clean"
    mood: str = ""


@app.post("/api/voices/studio/{sid}/try")
async def studio_try(sid: str, body: StudioTryIn):
    """The studio clip spoken by a cloning engine, before it is saved."""
    from . import tts
    from .voice import clone
    if not clone.ok_id(sid) or body.kind not in ("raw", "clean"):
        raise HTTPException(404)
    if not clone.file_of(sid, body.kind).exists():
        raise fail(404, "studio_gone", "This recording is no longer in the studio; add it again")
    if body.engine not in {e["engine"] for e in clone.clone_engines()}:
        raise fail(400, "bad_engine", "This engine is not installed or does not clone voices")
    name = clone.voice_name(sid, body.kind)
    vid = f"chatterbox:{name}@tr" if body.engine == "chatterbox" else f"{body.engine}:{name}"
    try:
        audio, _used = await tts.synthesize(body.text[:600], vid, 1.0, strict=True, tone={"preset": "natural", **({"mood": body.mood} if body.mood else {})})
    except tts.TTSError as e:
        raise fail(502, "tts_failed", str(e))
    return Response(audio, media_type="audio/mpeg", headers={"Cache-Control": "no-store"})


class StudioSaveIn(BaseModel):
    name: str
    kind: str = "clean"


@app.post("/api/voices/studio/{sid}/save")
async def studio_save(sid: str, body: StudioSaveIn):
    """Keep the clip as the user's own narrator voice: every cloning engine lists it (xtts:ref-<name> ...)."""
    from .voice import clone
    if not clone.ok_id(sid) or body.kind not in ("raw", "clean"):
        raise HTTPException(404)
    name = re.sub(r"[^\w-]+", "-", body.name.strip())[:40].strip("-_")
    if not name:
        raise fail(400, "bad_name", "Give the voice a name")
    try:
        res = await asyncio.to_thread(clone.save, sid, name, body.kind)
    except FileNotFoundError:
        raise fail(404, "studio_gone", "This recording is no longer in the studio; add it again")
    res["voices"] = [{"engine": e["engine"], "id": f"chatterbox:ref-{name}@tr" if e["engine"] == "chatterbox"
                      else f"{e['engine']}:ref-{name}"} for e in clone.clone_engines()]
    return res


# ---------- document templates (make_doc template=<id>; the gallery above the composer) ----------
@app.get("/api/doc-templates")
def doc_templates_list(kind: str = "", lang: str = "tr"):
    from .tools import doc_templates as dt
    return {"templates": [{"id": t["id"], "kinds": t["kinds"], "name": dt.text(t, "name", lang),
                           "desc": dt.text(t, "desc", lang), "outline": dt.text(t, "outline", lang) or [],
                           "colors": t["colors"], "user": bool(t.get("user")),
                           "instruction": dt.instruction(t, lang)} for t in dt.all_templates(kind)]}


@app.get("/api/doc-templates/{tid}/preview")
def doc_template_preview(tid: str, kind: str = "", lang: str = "tr"):
    """The template's thumbnail: real HTML in its colours, type and cover (shown scaled in an iframe)."""
    from .tools import doc_templates as dt
    t = dt.get(tid)
    if not t:
        raise fail(404, "not_found", "No such template")
    return Response(dt.preview_html(t, lang, kind), media_type="text/html",
                    headers={"Cache-Control": "max-age=300"})


@app.delete("/api/doc-templates/{tid}")
def doc_template_delete(tid: str):
    from .tools import doc_templates as dt
    if not dt.delete_user(tid):
        raise fail(404, "not_found", "Only templates you made can be deleted")
    return {"ok": True}


class TTSIn(BaseModel):
    text: str
    voice: str = ""  # empty: the default voice of `lang`
    lang: str = ""
    rate: float | None = None


@app.post("/api/tts")
async def tts_speak(body: TTSIn):
    from . import tts
    try:
        audio, used = await tts.synthesize(body.text, body.voice, body.rate, None, body.lang)
    except tts.TTSError as e:
        bad_input = str(e) in ("nothing to read", "unknown voice")
        raise fail(400 if bad_input else 502, "tts_failed", str(e))
    return Response(audio, media_type="audio/mpeg", headers={"Cache-Control": "no-store", "X-Voice": used})


class TTSFileIn(BaseModel):
    text: str
    voice: str = ""  # empty: the default voice of `lang` (a dialog keeps a voice per speaker)
    lang: str = ""
    path: str
    speakers: dict[str, str] | None = None
    srt: bool = False  # the recording had subtitles: their times change with the voice
    rate: float | None = None
    pitch: float | None = None
    emotion: float | None = None
    preset: str | None = None
    pause: float | None = None
    mood: str | None = None


@app.post("/api/sessions/{sid}/tts-file")
async def tts_file(sid: str, body: TTSFileIn):
    """The voice picker under a generated audio: the same text again with the voice the user chose, written over the
    file in the chat's folder (only a sound file inside the folder)."""
    from .tools import speech
    root = workspace.session_root(_session(sid)).resolve()
    target = (root / body.path).resolve()
    if root not in target.parents or target.suffix.lower() not in (".mp3", ".wav", ".m4a", ".ogg", ".flac"):
        raise fail(400, "bad_path", "Only a sound file inside the chat's folder")
    try:
        res = await speech.text_to_speech(body.text[:20000], target,
                                          speech.reading_lang(body.lang, body.voice, ui_lang() or "tr"), body.voice, "",
                                          body.rate, pitch=body.pitch, emotion=body.emotion, preset=body.preset or None,
                                          pause=body.pause, mood=body.mood, speakers=body.speakers, srt=body.srt)
    except Exception as e:  # offline, unknown voice
        raise fail(502, "tts_failed", str(e)[:300])
    # The chosen voice and tone are kept with the answer, so the card shows them after a reload too.
    now = {"voice": res["voice"], "voice_name": await speech.voice_name(res["voice"]), "lang": res["lang"],
           "rate": body.rate, "pitch": body.pitch, "emotion": body.emotion, "mood": body.mood, "studio": body.preset,
           "speakers": (body.speakers or {}) if res["dialog"] and not body.voice else None}
    for row in db.query("SELECT id, meta FROM messages WHERE session_id=? AND role='assistant' ORDER BY id DESC LIMIT 20",
                        (sid,)):
        try:
            meta = json.loads(row["meta"] or "{}")
        except ValueError:
            continue
        hit = [s for s in meta.get("steps") or [] if (s.get("data") or {}).get("tts") and s["data"].get("path") == body.path]
        if hit:
            for s in hit:
                s["data"]["tts"] = {k: v for k, v in {**s["data"]["tts"], **now}.items() if v is not None}
            db.execute("UPDATE messages SET meta=? WHERE id=?", (json.dumps(meta, ensure_ascii=False), row["id"]))
            break
    return {"ok": True, "path": body.path, "voice": res["voice"], "voice_name": now["voice_name"], "swaps": res["swaps"],
            "bytes": res["bytes"]}


# ---------- providers ----------
class ProviderIn(BaseModel):
    name: str
    kind: str = "openai"
    base_url: str = ""
    enabled: bool = True
    local: bool = False
    streaming: bool = True
    auth_header: str | None = None
    model: str | None = None
    account_id: str | None = None  # Cloudflare Workers AI
    # flags a ready local provider carries (providers_default.json): kept when it is added from its preset
    experimental: bool | None = None
    colibri: bool | None = None
    concurrency: int | None = None


def _local_presets() -> dict:
    """The ready local providers (Ollama, LM Studio, Colibri ...) exactly as the app ships them: one source for the
    defaults and for Settings > Providers > Add (U1, 2026-12-09)."""
    import json as _json
    from pathlib import Path as _Path
    data = _json.loads((_Path(__file__).parent / "providers_default.json").read_text(encoding="utf-8"))
    return {k: v for k, v in data.items() if isinstance(v, dict) and v.get("local")}


@app.get("/api/providers/installed")
def provider_programs():
    """{provider id: its program is on this computer} for the local ones (a row looked ready without it)."""
    return router.local_programs()


@app.get("/api/providers/presets")
def provider_presets():
    """Ready providers for the Add dialog: the local ones, each with whether this install already has that id, and the
    shipped cloud ones the user deleted (there was no way back to them)."""
    from .config import DEFAULT_SETTINGS
    have = load_settings().get("providers") or {}
    rows = {**_local_presets(), **{k: v for k, v in DEFAULT_SETTINGS["providers"].items() if k not in have}}
    return {"presets": [{"id": k, **{f: v[f] for f in ("name", "kind", "base_url", "local", "experimental", "colibri",
                                                       "concurrency", "key_url") if f in v}, "exists": k in have}
                        for k, v in rows.items()]}


@app.put("/api/providers/{pid}")
def put_provider(pid: str, body: ProviderIn):
    import re
    from .config import DEFAULT_SETTINGS
    if not re.fullmatch(r"[a-z0-9_-]{1,40}", pid) or body.kind not in ("openai", "ollama", "anthropic", "gemini", "cloudflare") \
            and (pid, body.kind) != ("llamacpp", "llamacpp"):  # the app's own llama-server: one, with its own id
        raise fail(400, "invalid_provider", "Invalid provider id or protocol")
    if body.colibri and pid != "colibri":
        # The Colibri panel (start/stop, model folder, port) drives the provider with the id "colibri" only (U2).
        raise fail(400, "colibri_single", "Colibri can be added once, with the id 'colibri'")
    router.invalidate_models(pid)
    before = load_settings()["providers"]
    shipped = DEFAULT_SETTINGS["providers"].get(pid) or {}
    # a shipped provider that was deleted comes back with all it had (limits, the link to its key page)
    base = shipped if pid not in before and shipped.get("kind") == body.kind else {}
    patch = {"providers": {pid: {**base, **body.model_dump(exclude_none=True)}}}
    if pid == "cloudflare" and body.account_id is not None:
        _sync_shared(patch)
    out = save_settings(patch)
    _follow_switches(before)
    return out


@app.delete("/api/providers/{pid}")
async def delete_provider(pid: str):
    before = load_settings()["providers"]
    cfg = before.get(pid) or {}
    if cfg.get("local") and cfg.get("enabled"):
        # its server stops first: once the entry is gone nothing in the app could free the model in its memory
        from .llm import localservers
        save_settings({"providers": {pid: {"enabled": False}}})
        _follow_switches(before)
        await localservers.settled(pid, 30)
    set_secret(f"{pid}_api_key", None)
    router.invalidate_models(pid)
    s = load_settings()
    patch: dict = {"providers": {pid: None}}

    def gone(m) -> bool:
        return str((m.get("model") if isinstance(m, dict) else m) or "").startswith(pid + ":")
    for k in ("active_model", "vision_model", "fallback_model"):  # a model of a deleted provider stays chosen nowhere
        if gone(s.get(k)):
            patch[k] = ""
    pool = (s.get("multi_model") or {}).get("pool") or []
    if any(map(gone, pool)):
        patch["multi_model"] = {"pool": [e for e in pool if not gone(e)]}
    return save_settings(patch)


@app.get("/api/providers/{pid}/terms")
async def provider_terms(pid: str):
    """EVREN: current terms status + text, so the user can read them before accepting."""
    from .llm.providers import ProviderError
    prov = router.get_provider(pid, require_enabled=False)
    if not hasattr(prov, "terms"):
        raise fail(400, "no_terms", "This provider has no terms to accept")
    try:
        return await prov.terms()
    except ProviderError as e:
        raise to_http(e, 502)


class TermsIn(BaseModel):
    version: int


@app.post("/api/providers/{pid}/terms/accept")
async def provider_terms_accept(pid: str, body: TermsIn):
    """Called only from the UI after the user read the terms and clicked accept."""
    from .llm.providers import ProviderError
    try:
        r = await router.get_provider(pid, require_enabled=False).accept_terms(body.version)
        router.invalidate_models(pid)
        return r
    except (ProviderError, AttributeError) as e:
        raise to_http(e, 502)


@app.post("/api/providers/{pid}/test")
async def test_provider(pid: str):
    from .llm.providers import ProviderError
    t0 = time.perf_counter()
    try:
        out = await asyncio.wait_for(router.get_provider(pid, require_enabled=False).test(), 20)
        router.invalidate_models(pid)  # the model list is re-read at once, so an old error does not linger
        return {"ok": True, "ms": int((time.perf_counter() - t0) * 1000), **out}
    except ProviderError as e:
        return {"ok": False, "code": e.code, "error": str(e)}
    except asyncio.TimeoutError:
        return {"ok": False, "code": "timeout", "error": "Timed out after 20 s"}
    except Exception as e:
        return {"ok": False, "code": "error", "error": f"{type(e).__name__}: {e}"}


@app.get("/api/models/health")
async def models_health():
    """Asked by the UI at start and on focus (the server pushes changes itself, see _health_watch)."""
    return await _health_now()


async def _health_watch() -> None:
    """Watches local servers and the settings file in the background and pushes a 'health' event to every window
    only when something changed (a local server started / stopped, a model was pulled, settings saved elsewhere).
    The page used to ask every 3 s, which filled the server log with health requests during long tasks."""
    last = None
    while True:
        try:
            now = await _health_now()
            if now != last:
                if last is not None:
                    bus.publish("health", "changed", now)
                last = now
        except Exception:  # noqa: BLE001 - a failing check never stops the watcher
            pass
        await asyncio.sleep(4)


async def _health_now() -> dict:
    """Is each enabled local server up (and its model list fingerprint), and the settings revision."""
    import httpx
    from .config import SETTINGS_FILE
    from .llm import localpool, localservers
    settings = load_settings()

    async def ping(pid: str, cfg: dict) -> tuple[bool, str]:
        """(up, fingerprint of the model list): the list call itself is the ping, so a model pulled in Ollama or
        loaded in LM Studio shows up too, not only a server that starts."""
        if cfg.get("kind") == "llamacpp":
            # The app starts llama-server itself at the first request: ready = installed (its models: the shared pool)
            from .llm import llamacpp
            return bool(llamacpp.server_exe()), await asyncio.to_thread(localpool.signature)
        if cfg.get("colibri"):
            from .llm import colibri
            if colibri.launcher():
                return True, await asyncio.to_thread(localpool.signature)
        base = (cfg.get("base_url") or "").rstrip("/")
        ollama = cfg.get("kind", pid) == "ollama"
        url = f"{base}/api/tags" if ollama else f"{base}/models"
        try:
            async with httpx.AsyncClient(timeout=1.5) as c:
                r = await c.get(url)
        except httpx.HTTPError:
            if await asyncio.to_thread(localservers.asleep, pid, cfg):  # closed until it is needed, as llama.cpp above
                return True, await asyncio.to_thread(localpool.signature)
            return False, ""
        if r.status_code >= 500:
            return False, ""
        try:
            data = r.json()
            names = sorted(str(m.get("name") or m.get("id") or "") for m in (data.get("models") if ollama else data.get("data")) or [])
        except (ValueError, AttributeError, TypeError):
            names = []
        return True, str(hash(tuple(names)) & 0xFFFFFFFF)
    # Only the local servers the user turned on are watched (a switched-off one is never pinged).
    local = {pid: cfg for pid, cfg in settings["providers"].items() if cfg.get("local") and cfg.get("enabled")}
    res = dict(zip(local, await asyncio.gather(*(ping(p, c) for p, c in local.items()))))
    # 2026-12-15 (user decision): a local server that is running is no longer switched on by itself. Every provider
    # stays off until the user turns it on, so a fresh install never picks a model that is not wanted.
    try:
        rev = SETTINGS_FILE.stat().st_mtime_ns
    except OSError:
        rev = 0
    on = {p for p, c in local.items() if c.get("enabled")}
    from . import external_agents as _ext  # signed-in subscription agents and their models (the picker's groups)
    agents_rev = str(hash(tuple(sorted((a, tuple(m["id"] for m in row.get("models") or []))
                                       for a, row in _ext.cached().items() if _ext.listed(a, row)))) & 0xFFFFFFFF)
    return {"agents_rev": agents_rev, "local": {p: res[p][0] for p in on}, "models_rev": {p: res[p][1] for p in on if res[p][0]},
            "settings_rev": str(rev)}


@app.get("/api/system/memory")
async def system_memory():
    """Settings > local model memory: this computer's RAM / VRAM as the guard sees it, and for the chosen local model
    whether its weights fit (and the largest window that does)."""
    from .llm import memguard
    out = {"machine": await asyncio.to_thread(memguard.machine), "guard": load_settings().get("local_guard") or {},
           "model": None}
    active = load_settings().get("active_model") or ""
    pname = active.partition(":")[0]
    if (load_settings()["providers"].get(pname) or {}).get("local"):
        try:
            info = await router.context_info(active)
            if ram := info.get("ram"):
                out["model"] = {"id": active, "need_gb": ram.get("weights_gb"), "free_gb": ram.get("free_gb"),
                                "fits": not ram.get("short"), "max_ctx": ram.get("max"), "window": info.get("current")}
        except Exception:  # noqa: BLE001 - the server may be off: the machine part is still useful
            pass
    return out


@app.get("/api/local/status")
async def local_status():
    """Settings > Providers: each local program of this computer now - installed, starting / stopping, why its last
    start failed, the models in its memory (null: it does not say), and whether it runs although it is switched off here
    (Ollama has its own entry in Windows' start-up folder)."""
    from .llm import localservers
    providers = load_settings()["providers"]
    here = await asyncio.to_thread(router.local_programs)

    async def held(pid: str) -> list[str] | None:
        try:
            return await asyncio.wait_for(localservers.loaded(pid, providers[pid]), 5)
        except Exception:  # noqa: BLE001 - closed, or busy loading
            return None

    async def runs(pid: str) -> bool:
        return localservers.kind_of(pid, providers[pid]) in ("ollama", "lmstudio") and await localservers._answers(providers[pid])
    names, live = await asyncio.gather(asyncio.gather(*(held(p) for p in here)), asyncio.gather(*(runs(p) for p in here)))
    return {p: {"installed": here[p], "loaded": m, "running": r, **_power(p)} for p, m, r in zip(here, names, live, strict=True)}


@app.get("/api/local/{pid}/runtime")
async def local_runtime_get(pid: str):
    from .llm import local_runtime
    cfg = load_settings()["providers"].get(pid) or {}
    if not cfg.get("local"):
        raise fail(404, "not_local", "Not a local provider")
    if cfg.get("kind") == "ollama":
        return {"kind": "ollama", **await local_runtime.ollama_status(cfg.get("base_url", "").rstrip("/")), **_power(pid)}
    return {"kind": "lmstudio", "runtime": cfg.get("runtime") or {}, "lms": bool(router._lms()),
            "running": await local_runtime.lmstudio_running(cfg.get("base_url", "")), **_power(pid)}


def _power(pid: str) -> dict:
    from .llm import localservers
    cfg = load_settings()["providers"].get(pid) or {}
    return {"power": localservers.STATE.get(pid, ""), "power_error": localservers.ERROR.get(pid, ""),
            "waits": localservers.asleep(pid, cfg)}  # closed is its normal state until a request needs it


@app.get("/api/local/pool")
async def local_pool():
    """The models on this computer, who downloaded each and which local program can use it."""
    from .llm import localpool
    return await asyncio.to_thread(localpool.overview)


class PoolIn(BaseModel):
    enabled: bool | None = None
    folders: list[str] | None = None


@app.put("/api/local/pool")
async def local_pool_put(body: PoolIn):
    from .llm import localpool
    patch = body.model_dump(exclude_none=True)
    if bad := next((f for f in patch.get("folders") or [] if not Path(f).expanduser().is_dir()), None):
        raise fail(400, "no_folder", f"No such folder: {bad}")
    save_settings({"model_pool": patch})
    await asyncio.to_thread(localpool.sync)
    router.invalidate_models()
    return await asyncio.to_thread(localpool.overview)


class PoolCopyIn(BaseModel):
    model: str


@app.post("/api/local/pool/ollama")
async def local_pool_copy(body: PoolCopyIn):
    """A model of the pool into Ollama's list on the user's word: one on another drive is copied (Settings says the
    size first), one taken off the list comes back."""
    from .llm import localpool
    e = await asyncio.to_thread(localpool.find, body.model)
    if not e:
        raise fail(404, "unknown_model", "No such model file")
    import shutil
    from .llm.local_runtime import models_dir
    root = models_dir()
    copy = root.is_dir() and root.stat().st_dev != e["path"].stat().st_dev
    if copy and shutil.disk_usage(root).free < e["size"] * 1.02 + 2**30:
        raise fail(400, "no_disk", "Not enough free disk space")
    await asyncio.to_thread(localpool.sync, e["id"], copy)
    router.invalidate_models("ollama")
    return await asyncio.to_thread(localpool.overview)


class RuntimeIn(BaseModel):
    values: dict


@app.put("/api/local/{pid}/runtime")
async def local_runtime_put(pid: str, body: RuntimeIn):
    from .llm import local_runtime
    cfg = load_settings()["providers"].get(pid) or {}
    if not cfg.get("local"):
        raise fail(404, "not_local", "Not a local provider")
    try:
        if cfg.get("kind") == "ollama":
            local_runtime.write_vars(body.values)
            return {"kind": "ollama", **await local_runtime.ollama_status(cfg.get("base_url", "").rstrip("/")), **_power(pid)}
        rt = local_runtime.clean_lms(body.values)
    except ValueError as e:
        raise fail(400, "bad_runtime", str(e))
    save_settings({"providers": {pid: {"runtime": None}}})
    save_settings({"providers": {pid: {"runtime": rt}}})
    return {"kind": "lmstudio", "runtime": rt, "lms": bool(router._lms()),
            "running": await local_runtime.lmstudio_running(cfg.get("base_url", "")), **_power(pid)}


@app.post("/api/local/{pid}/profile")
async def local_runtime_profile(pid: str, kind: str = "read"):
    """H2: the recommended local profile, applied after the user confirmed it in the UI. kind: read (f16 KV + Flash
    Attention, fastest prompt reading), write (f16 KV without Flash Attention, fastest writing) or off (Ollama's and
    the app's own defaults again)."""
    from .llm import local_runtime
    cfg = load_settings()["providers"].get(pid) or {}
    if cfg.get("kind") != "ollama" or not cfg.get("local"):
        raise fail(400, "not_ollama", "The recommended profile is for a local Ollama server")
    local_runtime.apply_profile(kind)
    return {"kind": "ollama", **await local_runtime.ollama_status(cfg.get("base_url", "").rstrip("/")), **_power(pid)}


@app.post("/api/local/{pid}/tune")
async def local_runtime_tune(pid: str, body: dict):
    """Measures the prompt reading speed for a few num_batch / num_thread pairs and keeps the fastest (each pair
    reloads the model once: started by the user, never inside a task)."""
    from .llm import local_runtime
    cfg = load_settings()["providers"].get(pid) or {}
    if cfg.get("kind") != "ollama" or not cfg.get("local"):
        raise fail(400, "not_ollama", "Tuning is for a local Ollama server")
    model = str(body.get("model") or "")
    model = model[len(pid) + 1:] if model.startswith(pid + ":") else model  # "ollama:name:tag" -> "name:tag"
    if not model:
        raise fail(400, "no_model", "Give the model to measure")
    return await local_runtime.tune_prefill(cfg.get("base_url", "").rstrip("/"), model,
                                            int(body.get("num_ctx") or 4096))


@app.delete("/api/local/{pid}/tune")
async def local_runtime_untune(pid: str):
    """Forgets the measured num_batch / num_thread: requests carry the server's own defaults again."""
    from .llm import local_runtime
    cfg = load_settings()["providers"].get(pid) or {}
    if cfg.get("kind") != "ollama" or not cfg.get("local"):
        raise fail(400, "not_ollama", "Tuning is for a local Ollama server")
    save_settings({"local_profile": dict.fromkeys(("num_batch", "num_thread", "prefill_tps", "tuned_model"))})
    return {"kind": "ollama", **await local_runtime.ollama_status(cfg.get("base_url", "").rstrip("/")), **_power(pid)}


class WarmIn(BaseModel):
    model: str
    session: str = ""


@app.post("/api/models/warm")
async def warm_model(body: WarmIn):
    """The user started writing to a local model: it is loaded and reads the prompt's known start meanwhile."""
    from .llm import warm
    if router.is_local(body.model):
        _bg(warm.quietly(body.model, body.session))
    return {"ok": True}


@app.post("/api/local/{pid}/prefetch")
async def local_runtime_prefetch(pid: str, body: dict):
    """H3: read a model's file into the page cache and load it now."""
    from .llm import local_runtime
    cfg = load_settings()["providers"].get(pid) or {}
    if cfg.get("kind") != "ollama" or not cfg.get("local"):
        raise fail(400, "not_ollama", "Prefetch is for a local Ollama server")
    model = str(body.get("model") or "")
    if not model:
        raise fail(400, "no_model", "No model given")
    out = await asyncio.to_thread(local_runtime.prefetch, model, 120.0, cfg.get("base_url"))
    try:
        # the window the app's requests use: with None Ollama loads its own default, and the first request then
        # reloads the runner ("runner options changed") and loses its prompt cache
        await router.get_provider(pid).load(model, (await router.context_info(f"{pid}:{model}")).get("current"))
        out["loaded"] = True
    except Exception as e:  # noqa: BLE001
        out["loaded"], out["error"] = False, str(e)[:200]
    return out


@app.get("/api/llamacpp")
async def llamacpp_status():
    """llama.cpp (KV plan layer 3): install, server, the chat its slot holds and the saved KV caches."""
    from .llm import llamacpp
    return await asyncio.to_thread(llamacpp.status)


@app.post("/api/llamacpp/install")
async def llamacpp_install():
    """Downloads llama.cpp's official build into data/bin/llama.cpp (backend/llamacpp_setup.py, as install.bat)."""
    from .llm import llamacpp
    if llamacpp.running():
        await llamacpp.release()  # its files are in use on Windows while it runs
    script = Path(__file__).resolve().parents[1] / "llamacpp_setup.py"
    proc = await asyncio.create_subprocess_exec(sys.executable, str(script), stdout=asyncio.subprocess.PIPE,
                                                stderr=asyncio.subprocess.STDOUT)
    out, _ = await proc.communicate()
    tail = (out or b"").decode("utf-8", "replace").strip().splitlines()[-1:] or [""]
    if proc.returncode != 0:
        raise fail(500, "llamacpp_install_failed", tail[0][:300])
    router._MODEL_CACHE.pop("llamacpp", None)
    return await asyncio.to_thread(llamacpp.status)


@app.get("/api/colibri")
async def colibri_status():
    """Colibri engine: settings, command line, process, /health and /v1/models of its OpenAI-compatible server."""
    from .llm import colibri
    return await colibri.status()


@app.put("/api/colibri")
async def colibri_save(body: dict):
    from .llm import colibri
    try:
        colibri.save(body)
    except ValueError as e:
        raise fail(400, "bad_colibri", str(e))
    return await colibri.status()


@app.post("/api/colibri/start")
async def colibri_start():
    from .llm import colibri, localservers
    out = await localservers.start_colibri()
    if not out.get("ok"):
        raise fail(400, out.get("error", "colibri_start_failed"), out.get("detail") or out.get("error", ""))
    return {**out, **await colibri.status()}


@app.post("/api/colibri/stop")
async def colibri_stop():
    from .llm import colibri
    out = await asyncio.to_thread(colibri.stop)
    return {**out, **await colibri.status()}


@app.post("/api/local/{pid}/restart")
async def local_runtime_restart(pid: str):
    cfg = load_settings()["providers"].get(pid) or {}
    from .llm import localservers
    from .llm.providers import ProviderError
    if not localservers.kind_of(pid, cfg):
        raise fail(400, "not_ollama", "Only a server of this computer can be restarted from here")
    try:
        out = await localservers.restart(pid, cfg)
    except ProviderError as e:
        out = {"ok": False, "error": str(e)}
    if out.get("ok"):
        localservers.ERROR.pop(pid, None)
    router.invalidate_models(pid)
    return out


@app.get("/api/models/suggest-tags")
async def models_suggest_tags(model: str):
    """Multi-model pool: the tags (capabilities and agent roles) a model's reported features suggest."""
    return {"model": model, "tags": await router.suggest_tags(model)}


@app.get("/api/external-agents/list")
async def external_agents_list():
    """The subscription CLI programs the app knows (cli_agents registry), in screen order: id and name only, no
    program is started (the settings screen, the multi-agent picker and the composer follow this list)."""
    from .cli_agents import REGISTRY
    return [{"id": a, "name": ad.name, "pid": ad.pid} for a, ad in REGISTRY.items()]


@app.get("/api/external-agents")
async def external_agents_info(refresh: bool = False):
    """Codex CLI / Claude Code on this computer: found, version, sign-in state as the program says it, models."""
    from . import external_agents
    return await external_agents.info(force=refresh)


class ExternalTest(BaseModel):
    agent: str
    model: str = ""
    effort: str = ""


@app.post("/api/external-agents/test")
async def external_agents_test(body: ExternalTest):
    from . import external_agents
    if body.agent not in external_agents.AGENTS:
        raise HTTPException(404, {"code": "unknown_item", "message": "unknown agent"})
    return await external_agents.test(body.agent, body.model, body.effort)


class ExternalLogin(BaseModel):
    agent: str
    remote: bool = False  # the page asking is on another device (phone, another computer)
    manual: bool = False  # sign in with a code: the app opens the link itself, so its tab ends on the app's page


@app.post("/api/external-agents/login")
async def external_agents_login(body: ExternalLogin, request: Request):
    """Starts the program's own sign-in: a link (and a one-time code) to finish on OpenAI's / Anthropic's page."""
    from . import external_agents
    if body.agent not in external_agents.AGENTS:
        raise HTTPException(404, {"code": "unknown_item", "message": "unknown agent"})
    return await external_agents.login_start(body.agent, body.remote or bool(request.scope.get("aiiq_remote")),
                                             manual=body.manual)


@app.get("/api/external-agents/login/{lid}")
def external_agents_login_state(lid: str):
    from . import external_agents
    return external_agents.login_view(lid)


class ExternalCode(BaseModel):
    code: str


@app.post("/api/external-agents/login/{lid}/code")
async def external_agents_login_code(lid: str, body: ExternalCode):
    from . import external_agents
    return await external_agents.login_code(lid, body.code)


@app.delete("/api/external-agents/login/{lid}")
async def external_agents_login_cancel(lid: str):
    from . import external_agents
    return await external_agents.login_cancel(lid)


@app.post("/api/external-agents/{agent}/logout")
async def external_agents_logout(agent: str):
    from . import external_agents
    if agent not in external_agents.AGENTS:
        raise HTTPException(404, {"code": "unknown_item", "message": "unknown agent"})
    return await external_agents.logout(agent)


@app.post("/api/external-agents/quota/sync")
async def external_quota_sync():
    """The quota screen's Sync button: every signed-in subscription agent's plan windows read now (Claude Code with a
    one-word request that stops as soon as it reports them)."""
    from . import external_agents
    return await external_agents.sync_quota(claude=True)


@app.get("/api/usage")
async def get_usage():
    """Quota screen: per-provider usage in the 5-hour and weekly windows with reset times, configured limits,
    cooldowns after quota/rate errors and the providers' own rate-limit headers; plus pool availability."""
    from .llm import usage
    settings = load_settings()
    mm = settings.get("multi_model") or {}
    pool = []
    for e in router.pool() if mm.get("enabled") else []:
        ok, why = router.availability(e["model"])
        pool.append({**e, "available": ok, "reason": why, "cooldown": usage.cooldown(e["model"]),
                     "limit": usage.over_limit(e["model"], mm.get("limits") or {}),
                     "headroom": round(usage.headroom(e["model"], mm.get("limits") or {}), 3)})
    # Shown: providers with usage, cooldowns or limits, plus cloud providers ready to use (key set).
    ready = {pid for pid, cfg in settings["providers"].items() if not cfg.get("local") and router.usable(pid, cfg)}
    from . import external_agents
    # Codex CLI / Claude Code as main models: their runs in the same windows, with the plan quota they reported
    ext = {pid: {"name": external_agents.NAMES[a]} for pid, a in external_agents.MAIN_PIDS.items()}
    # a signed-in program shows even before its first run here (its plan windows come from the program)
    ready |= {pid for pid, a in external_agents.MAIN_PIDS.items() if external_agents.listed(a)}
    # a provider that is switched off (or has no key any more) is not listed: its past use stays stored
    on = {pid: cfg for pid, cfg in settings["providers"].items() if router.usable(pid, cfg)}
    ext = {pid: row for pid, row in ext.items() if pid in ready}
    snap = usage.snapshot({**on, **ext}, mm.get("limits") or {}, ready)
    try:  # the plans as the programs report them now (Codex logs, agy usage), not only after this app's runs
        plan = await asyncio.wait_for(external_agents.sync_quota(), 20)
    except Exception:  # noqa: BLE001 - the screen still opens with the last values
        plan = external_agents.plan_load()
    for pid, a in external_agents.MAIN_PIDS.items():
        if pid in snap:
            snap[pid]["subscription"] = True  # the plan's own windows are shown, not the app's limits
            if plan.get(a):
                snap[pid]["plan"] = plan[a]
    # The providers' own account data (credits, balance, free tier): asked in parallel, at most 8 s.
    accounts = await asyncio.gather(*(usage.account(pid, settings["providers"].get(pid) or {}) for pid in snap),
                                    return_exceptions=True)
    for pid, acc in zip(list(snap), accounts):
        if isinstance(acc, dict) and acc:
            snap[pid]["account"] = acc
    return {"providers": snap, "pool": pool, "now": time.time()}


@app.post("/api/usage/clear")
async def clear_usage_cooldowns(model: str | None = None, probe: bool = True):
    """'Try again now': forget the cooldown of a model (or a whole provider, 'pid:'), then really ask the provider
    with a one-token request, so the user sees at once whether it works again or why not."""
    from .llm import usage
    from .llm.providers import ProviderError
    usage.clear(model)
    if not probe or not model:
        return {"ok": True}
    target = model
    if model.endswith(":"):  # a provider: its first model (the active one when it belongs to it)
        active = load_settings().get("active_model") or ""
        if active.startswith(model):
            target = active
        else:
            listing = await router.models_for(model[:-1])
            if not listing["models"]:
                return {"ok": False, "error": listing.get("error") or "no models"}
            target = model + listing["models"][0]["id"]
    t0 = time.monotonic()
    try:
        await asyncio.wait_for(router.complete(target, [{"role": "user", "content": "ping"}], {"max_tokens": 8}), 45)
    except ProviderError as e:
        return {"ok": False, "model": target, "code": e.code, "error": str(e)[:400]}
    except asyncio.TimeoutError:
        return {"ok": False, "model": target, "code": "timeout", "error": "no answer in 45 s"}
    return {"ok": True, "model": target, "ms": int((time.monotonic() - t0) * 1000)}


# ---------- MCP servers ----------
class McpIn(BaseModel):
    name: str
    transport: str = "stdio"
    command: str = ""
    args: list[str] = []
    cwd: str = ""
    url: str = ""
    enabled: bool = True
    env: dict[str, str] | None = None  # None: keep the saved values
    headers: dict[str, str] | None = None
    oauth_client: str = ""  # how the browser sign-in names this app: auto, cimd, dcr or own (mcp_client.OAUTH_CLIENTS)


class McpProbeIn(BaseModel):
    url: str
    headers: dict[str, str] | None = None


@app.post("/api/mcp-probe")
async def mcp_probe(body: McpProbeIn):
    """The add form's detection: what the address answers before it is saved (sign-in, ways in, the server's name)."""
    import re
    from . import mcp_client
    if not re.match(r"https?://\S+$", body.url.strip()):
        raise fail(400, "invalid_mcp", "An http(s) URL is required")
    return await mcp_client.probe(body.url.strip(), {k.strip(): v for k, v in (body.headers or {}).items() if k.strip()})


def _mcp_view() -> dict:
    from . import connections, mcp_client, mcp_extras
    st, lang = mcp_client.status(), str(load_settings().get("language") or "en")
    google_closed = connections.google_mcp_blocked()  # Google answers its own MCP servers only for accepted projects
    out = {}
    for sid, cfg in (load_settings().get("mcp_servers") or {}).items():
        if not cfg or not (cfg.get("command") or cfg.get("url")):
            # An entry with no command and no URL (a "{}" left in settings.json) never starts; it showed as a blank
            # row. Shown with what is wrong; the user edits or removes it (audit 2026-12-09, microsoft-learn).
            out[sid] = {"name": (cfg or {}).get("name") or sid, "enabled": False, "running": False, "tools": [],
                        "broken": True, "env_keys": [], "header_keys": [],
                        "error": "empty entry: no command and no URL - edit it or remove it"}
            continue
        sec = mcp_client.secret_parts(sid)
        out[sid] = {**{k: v for k, v in cfg.items() if k not in ("env", "headers")},
                    "env_keys": sorted(sec.get("env") or {}), "header_keys": sorted(sec.get("headers") or {}),
                    **({"google_closed": True} if google_closed and cfg.get("managed") == "google" else {}),
                    **st.get(sid, {"running": False, "error": None, "tools": []})}
        out[sid]["about"] = mcp_extras.about(sid, cfg, out[sid].get("tools") or [], lang)
    return out


@app.get("/api/mcp")
def mcp_list():
    return _mcp_view()


@app.put("/api/mcp/{sid}")
async def mcp_put(sid: str, body: McpIn):
    import json as _json
    import re
    from . import mcp_client
    if not re.fullmatch(r"[a-z0-9_-]{1,32}", sid) or body.transport not in ("stdio", "http"):
        raise fail(400, "invalid_mcp", "Invalid server id or transport")
    if body.transport == "stdio" and not body.command.strip():
        raise fail(400, "invalid_mcp", "A command is required for stdio servers")
    if body.transport == "http" and not re.match(r"https?://", body.url):
        raise fail(400, "invalid_mcp", "An http(s) URL is required")
    cfg = body.model_dump(exclude={"env", "headers"})
    if cfg.get("oauth_client") not in mcp_client.OAUTH_CLIENTS or body.transport != "http":
        cfg.pop("oauth_client", None)
    # keys the form does not send stay ("managed" of a Connections server, "bundle" of one installed from a file):
    # switching such a server off and on again made it an ordinary entry
    old = (load_settings().get("mcp_servers") or {}).get(sid) or {}
    cfg.update({k: v for k, v in old.items() if k in ("managed", "bundle", "oauth_client") and k not in cfg})
    save_settings({"mcp_servers": {sid: None}})
    save_settings({"mcp_servers": {sid: cfg}})
    if body.env is not None or body.headers is not None:
        sec = mcp_client.secret_parts(sid)

        def kept(new: dict, old: dict) -> dict:
            # the form never gets a stored value back: a saved name sent empty keeps it, a name not sent is removed
            return {k.strip(): (v if v != "" else old[k.strip()]) for k, v in new.items()
                    if k.strip() and (v != "" or k.strip() in old)}
        if body.env is not None:
            sec["env"] = kept(body.env, sec.get("env") or {})
        if body.headers is not None:
            sec["headers"] = kept(body.headers, sec.get("headers") or {})
        set_secret(f"mcp_{sid}", _json.dumps(sec) if (sec.get("env") or sec.get("headers")) else None)
    await mcp_client.restart(sid) if body.enabled else await mcp_client.drop(sid)
    return _mcp_view().get(sid)


@app.delete("/api/mcp/{sid}")
async def mcp_delete(sid: str):
    from . import mcp_client
    from . import mcp_extras
    save_settings({"mcp_servers": {sid: None}})
    set_secret(f"mcp_{sid}", None)
    set_secret(f"mcp_oauth_{sid}", None)
    mcp_client.oauth_cancel(sid)
    await mcp_client.drop(sid)
    mcp_extras.remove_bundle(sid)  # a server installed from a file: its folder goes too
    return {"ok": True}


# Every sign-in callback of the app. With remote control's tunnel on, its https address is the suggested base: OAuth
# providers want https (or loopback), and a phone can reach it; otherwise the address this page was opened on.
# Google is not among them: its client is a Desktop app, which Google sends back to the loopback address on any port.
# ---------- AI IQ 300 as an MCP server for other programs (mcp_server.py) ----------
def _mcp_reject(why: str, headers) -> JSONResponse:
    from . import mcp_server
    mcp_server.turned_away(headers, why)
    return JSONResponse({"jsonrpc": "2.0", "id": None, "error": {"code": -32001, "message": why}},
                        status_code=401 if "token" in why else 403)


@app.post("/mcp")
async def mcp_endpoint(request: Request):
    """MCP Streamable HTTP: one JSON-RPC message (or a batch) per POST, a JSON answer (202 for notifications)."""
    import secrets as _secrets
    from . import mcp_server
    why = mcp_server.allowed_request(request.headers, request.client.host if request.client else "",
                                     bool(request.scope.get("aiiq_remote")))
    if why:
        return _mcp_reject(why, request.headers)
    mcp_server.turned_away(request.headers, "")
    try:
        body = await request.json()
    except ValueError:
        return JSONResponse({"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": "Parse error"}},
                            status_code=400)
    mcp_server._local["base"] = _loopback_base(request) + "/connect"
    sid = request.headers.get("mcp-session-id") or ""
    new = ""
    first = body[0] if isinstance(body, list) and body else body
    if isinstance(first, dict) and first.get("method") == "initialize":
        new = sid = _secrets.token_hex(16)
    if isinstance(body, list):
        out = [r for r in await mcp_server.together([lambda m=m: mcp_server.handle(m, sid) for m in body], body) if r]
    else:
        # a stdio proxy of before 2026-12-20 that is still running reads plain JSON only
        events = "text/event-stream" in request.headers.get("accept", "") and \
            request.headers.get("user-agent") != "aiiq-mcp-stdio-proxy"
        out, more = await mcp_server.answer_or_stream(body, sid, None, "", stream=events)
        if more:
            from fastapi.responses import StreamingResponse
            return StreamingResponse(more, media_type="text/event-stream", headers={"Cache-Control": "no-store"})
    headers = {"Mcp-Session-Id": new} if new else {}
    if not out:
        return Response(status_code=202, headers=headers)
    return JSONResponse(out, headers=headers)


class _CardPage(Response):
    """What a card links to, for the programs on this computer: the pages the internet address has (aiiq_connect.page)."""
    async def __call__(self, scope, receive, send):
        from . import aiiq_connect
        answer = aiiq_connect.answering(send)
        if scope.get("aiiq_remote") or not await aiiq_connect.page(scope, send, answer, self.base, True):
            await answer(404)


@app.api_route("/connect/{rest:path}", methods=["GET", "HEAD", "POST"], include_in_schema=False)
def card_page(rest: str, request: Request):
    r = _CardPage()
    r.base = _loopback_base(request) + "/connect"
    return r


@app.get("/mcp")
def mcp_endpoint_get():
    # no server-initiated stream: every tool call answers in its own POST
    return Response(status_code=405, headers={"Allow": "POST, DELETE"})


@app.delete("/mcp")
def mcp_endpoint_delete(request: Request):
    from . import mcp_server
    if not mcp_server.allowed_request(request.headers, request.client.host if request.client else "",
                                      bool(request.scope.get("aiiq_remote"))):
        mcp_server.end_session(request.headers.get("mcp-session-id") or "")
    return Response(status_code=204)


def _mcp_paths() -> tuple[str, str]:
    from . import agent_bridge, mcp_server
    return agent_bridge._python(), str(mcp_server.proxy_script())  # pythonw on Windows: no console flashes


def _mcp_server_info(request: Request) -> dict:
    from . import aiiq_connect, mcp_clients, mcp_live, mcp_server
    from .tools.registry import TOOLS
    c = mcp_server.cfg()
    local = not request.scope.get("aiiq_remote")
    names = mcp_server.tool_names("full")
    read = set(mcp_server.tool_names("read"))
    py, proxy = _mcp_paths()
    url = _loopback_base(request) + "/mcp"
    tok = mcp_server.token(create=False)
    return {**c, "url": url, "name": mcp_server.NAME, "token": tok if local else "", "local": local,
            "protocols": list(mcp_server.PROTOCOLS), "python": py, "proxy": proxy,
            "tools": [{"name": n, "description": ((TOOLS[n].description if n in TOOLS else mcp_server.OWN_TOOLS[n]["description"])
                                                  or "").split(". ")[0][:240], "read": n in read,
                       "destructive": n in mcp_server.DESTRUCTIVE, "group": mcp_server.group_of(n)}
                      for n in names if n in TOOLS or n in mcp_server.OWN_TOOLS],
            "active": len(mcp_server.tool_names()), "running": mcp_live.running(), "turned": dict(mcp_server.turned) if local else {}, "log": list(mcp_server.LOG)[:40],
            "sessions": mcp_server.clients_seen(),
            # the other way in has its own switch: with the server "off" the internet address may still be open
            "internet": {"enabled": aiiq_connect.conf()["enabled"], "state": aiiq_connect.S.state},
            "clients": mcp_clients.status(url, tok) if local else []}


class McpServerIn(BaseModel):
    enabled: bool | None = None
    access: str | None = None
    root: str | None = None


@app.get("/api/mcp-server")
def mcp_server_get(request: Request):
    return _mcp_server_info(request)


@app.patch("/api/mcp-server")
def mcp_server_patch(body: McpServerIn, request: Request):
    from . import mcp_server
    _local_only(request)
    try:
        mcp_server.set_config(body.enabled, body.access, body.root)
    except (ValueError, OSError) as e:
        raise fail(400, "mcp_server_config", str(e))
    return _mcp_server_info(request)


@app.post("/api/mcp-server/token")
def mcp_server_token(request: Request):
    from . import mcp_clients, mcp_server
    _local_only(request)
    tok = mcp_server.renew_token()
    # the programs AI IQ 300 was added to get the new token at once (else they would all stop working)
    mcp_clients.refresh_added(_loopback_base(request) + "/mcp", tok, *_mcp_paths())
    return _mcp_server_info(request)


@app.post("/api/mcp-server/clients/{cid}")
async def mcp_server_client_add(cid: str, request: Request):
    import subprocess
    from . import mcp_clients, mcp_server
    _local_only(request)
    if not mcp_server.cfg()["enabled"]:
        mcp_server.set_config(enabled=True)  # adding a program means using the server
    try:
        await asyncio.to_thread(mcp_clients.add, cid, _loopback_base(request) + "/mcp", mcp_server.token(),
                                *_mcp_paths())
    except (ValueError, RuntimeError, OSError, subprocess.TimeoutExpired) as e:
        raise fail(400, "mcp_client_add", str(e))
    return _mcp_server_info(request)


@app.delete("/api/mcp-server/clients/{cid}")
async def mcp_server_client_remove(cid: str, request: Request):
    import subprocess
    from . import mcp_clients
    _local_only(request)
    try:
        await asyncio.to_thread(mcp_clients.remove, cid)
    except (ValueError, RuntimeError, OSError, subprocess.TimeoutExpired) as e:
        raise fail(400, "mcp_client_remove", str(e))
    return _mcp_server_info(request)


CALLBACKS = (("mcp", "MCP OAuth", "/api/mcp/oauth/callback"),)


def _loopback_base(request: Request) -> str:
    """This app on 127.0.0.1 at the port it listens on (also when the page was opened through the tunnel or the LAN):
    Google's desktop clients accept only loopback addresses (user decision 2026-12-17: no tunnel for Google)."""
    server = request.scope.get("server") or ("127.0.0.1", request.url.port or 8300)
    return f"http://127.0.0.1:{server[1]}"


def _callback_base(request: Request, choice: str = "") -> str:
    from . import remote
    tunnel = remote.public_url()
    choice = choice or load_settings().get("callback_base") or "auto"
    if tunnel and choice in ("auto", "tunnel"):
        return tunnel
    return str(request.base_url).rstrip("/")


@app.get("/api/connections/callbacks")
def connections_callbacks(request: Request):
    from . import remote
    tunnel = remote.public_url()
    local = str(request.base_url).rstrip("/")
    choice = load_settings().get("callback_base") or "auto"
    base = _callback_base(request)
    return {"tunnel": tunnel, "local": local, "choice": choice, "base": base, "remote_on": remote.running(),
            "items": [{"id": i, "name": n, "path": p, "url": base + p, "local_url": local + p,
                       "tunnel_url": tunnel + p if tunnel else ""} for i, n, p in CALLBACKS]}


class CallbackChoiceIn(BaseModel):
    choice: str


@app.put("/api/connections/callbacks")
def connections_callbacks_set(body: CallbackChoiceIn, request: Request):
    if body.choice not in ("auto", "local"):
        raise fail(400, "bad_choice", "auto or local")
    save_settings({"callback_base": body.choice})
    return connections_callbacks(request)


@app.post("/api/mcp/{sid}/oauth")
async def mcp_oauth_start(sid: str, request: Request):
    """Browser sign-in for an HTTP MCP server (OAuth with PKCE): returns the URL the UI opens in a new tab."""
    from . import mcp_client
    redirect = _callback_base(request) + "/api/mcp/oauth/callback"
    try:
        return {"url": await mcp_client.oauth_start(sid, redirect, _loopback_base(request) + "/api/mcp/oauth/callback")}
    except mcp_client.NoBrowserSignIn as e:
        raise fail(400, "mcp_oauth_key", str(e)) from None
    except mcp_client.MCPError as e:
        raise fail(400, "mcp_oauth", str(e)) from None
    except Exception as e:  # noqa: BLE001  network, bad metadata
        raise fail(502, "mcp_oauth", f"{type(e).__name__}: {str(e)[:200]}") from None


class McpCredentialsIn(BaseModel):
    header: str = "Authorization"
    key: str = ""
    client_id: str = ""
    client_secret: str = ""


@app.get("/api/mcp/{sid}/credentials")
def mcp_credentials_info(sid: str, request: Request):
    """The return address to enter at the service when an app is registered there by hand."""
    return {"redirect_uri": _callback_base(request) + "/api/mcp/oauth/callback"}


@app.put("/api/mcp/{sid}/credentials")
async def mcp_credentials(sid: str, body: McpCredentialsIn):
    """Connect a server whose service does not register apps by itself: an API key, or the user's own client ID."""
    import re
    from . import mcp_client
    cfg = (load_settings().get("mcp_servers") or {}).get(sid)
    if not cfg or cfg.get("transport") != "http":
        raise fail(404, "not_found", "Unknown MCP server")
    if not (body.key.strip() or body.client_id.strip()) or not re.fullmatch(r"[A-Za-z0-9-]{1,64}", body.header.strip()) \
            or re.search(r"[\r\n]", body.key.strip()):
        raise fail(400, "invalid_mcp", "Give an API key with a plain header name, or a client ID")
    mcp_client.set_credentials(sid, body.header, body.key, body.client_id, body.client_secret)
    if body.key.strip():
        await mcp_client.restart(sid)
    return _mcp_view().get(sid)


@app.delete("/api/mcp/{sid}/oauth/pending")
def mcp_oauth_cancel(sid: str):
    """The user gave up a sign-in (closed the service's tab, pressed Cancel): the row stops waiting."""
    from . import mcp_client
    mcp_client.oauth_cancel(sid)
    return _mcp_view().get(sid) or {}


@app.get("/api/mcp-icon")
async def mcp_icon(key: str = "", domain: str = "", gh: str = "", src: str = "", sid: str = "", link: str = ""):
    """A connector's logo (cached in data/icons); 404 when it has none (the UI shows its initial instead). link: the icon beside
    a link in a chat, "own" for one the user wrote, "seen" for a model's (only what is stored, nothing is asked)."""
    from . import mcp_extras
    try:
        img = await (mcp_extras.icon(link=link, domain=domain) if link else mcp_extras.icon(key=key, domain=domain, gh=gh, src=src, sid=sid))
    except Exception:  # noqa: BLE001  offline, odd site
        img = None
    if not img:
        raise HTTPException(404)
    data, ctype = img
    return Response(data, media_type=ctype, headers={"Cache-Control": "public, max-age=604800",
                                                     "Content-Security-Policy": "default-src 'none'; style-src 'unsafe-inline'"})


@app.post("/api/mcp/bundle")
async def mcp_bundle_stage(file: UploadFile):
    """An uploaded .mcpb / .dxt / .zip: unpacked into a staging folder and described; nothing installed yet."""
    import tempfile
    from . import mcp_extras
    fd, tmp = tempfile.mkstemp(suffix=".zip")
    try:
        with os.fdopen(fd, "wb") as out:
            size = 0
            while chunk := await file.read(1 << 20):
                size += len(chunk)
                if size > 300 * 1024 * 1024:
                    raise fail(413, "mcp_bundle", "The file is larger than 300 MB")
                out.write(chunk)
        return await asyncio.to_thread(mcp_extras.stage, file.filename or "bundle.zip", Path(tmp))
    except mcp_extras.BundleError as e:
        raise fail(400, "mcp_bundle", str(e)) from None
    finally:
        try:
            os.unlink(tmp)
        except OSError:
            pass


class McpBundleIn(BaseModel):
    id: str
    values: dict = {}


@app.post("/api/mcp/bundle/{token}/install")
async def mcp_bundle_install(token: str, body: McpBundleIn):
    import json as _json
    import re
    from . import mcp_client, mcp_extras
    sid = body.id.strip().lower()
    if not re.fullmatch(r"[a-z0-9_-]{1,32}", sid):
        raise fail(400, "invalid_mcp", "Invalid server id")
    try:
        r = await mcp_extras.install(token, sid, body.values or {})
    except mcp_extras.BundleError as e:
        raise fail(400, "mcp_bundle", str(e)) from None
    save_settings({"mcp_servers": {sid: None}})
    save_settings({"mcp_servers": {sid: r["cfg"]}})
    set_secret(f"mcp_{sid}", _json.dumps({"env": r["env"]}) if r["env"] else None)
    await mcp_client.restart(sid)
    return _mcp_view().get(sid)


@app.post("/api/mcp/bundle/open-addons")
def mcp_bundle_open_addons():
    """Open the folder that keeps uploaded Blender add-on zips (Blender installs them from disk)."""
    from . import mcp_extras
    d = mcp_extras.BUNDLE_DIR / "_addons"
    d.mkdir(parents=True, exist_ok=True)
    from . import environment
    try:
        environment.reveal(d)
    except OSError as e:
        raise fail(500, "open_failed", str(e))
    return {"path": str(d)}


@app.get("/api/mcp/local-scan")
async def mcp_local_scan(request: Request):
    """MCP servers listening on this computer's common ports (e.g. Blender's MCP server, a dev server)."""
    from . import mcp_extras
    skip = {request.url.port or 0}
    try:
        from . import remote
        skip.add(int(getattr(remote, "PORT", 0) or 0))
    except Exception:  # noqa: BLE001
        pass
    return {"servers": await mcp_extras.scan_local(skip)}


@app.get("/api/mcp/oauth/callback")
async def mcp_oauth_callback(state: str = "", code: str = "", error: str = "", error_description: str = ""):
    from . import mcp_client
    lang = ui_lang() or "tr"
    from .agents.checks import ui_text
    ok_txt = ui_text(lang, "auth_mcp_ok", "The MCP server is connected and ready.")
    msg, ok, sid = ok_txt, True, None
    if error or not code:
        msg, ok = f"{error or 'no code'}: {error_description}", False
        sid = mcp_client.oauth_failed(state, msg)  # the waiting row in Settings stops and shows the reason
    else:
        try:
            sid = await mcp_client.oauth_finish(state, code)
            await mcp_client.restart(sid)
        except Exception as e:  # noqa: BLE001
            msg, ok = str(e)[:300], False
    from . import auth_page
    fail_txt = ui_text(lang, "auth_mcp_fail", "Could not connect the MCP server. Details below; try again from "
                       "Settings > MCP.")
    cfg = (load_settings().get("mcp_servers") or {}).get(sid or "") or {}
    page = auth_page.render(ok, cfg.get("name") or "MCP", ok_txt if ok else fail_txt, "" if ok else msg)
    return HTMLResponse(page, status_code=200 if ok else 400)


# ---------- Connections (Settings > Connections: GitHub, Google, Microsoft) ----------
class ConnIn(BaseModel):
    token: str | None = None
    client_id: str = ""
    client_secret: str = ""
    services: list[str] = []
    org: bool = False
    forget_client: bool = False
    full_name: str = ""
    branch: str = ""
    stash: bool = False


async def _conn(coro):
    from . import connections
    try:
        return await coro if asyncio.iscoroutine(coro) else coro
    except connections.ConnError as e:
        raise fail(400, e.code, str(e)) from None


@app.get("/api/connections")
async def connections_status():
    from . import connections, social
    return {**await asyncio.to_thread(connections.status), "social": await social.refresh(), "social_signing": social.signing()}


@app.post("/api/connections/social/{sid}/signin")
async def connections_social_signin(sid: str):
    """window false: this computer cannot show one; the page is then shown inside the app."""
    from . import social
    from .tools.browser import BrowserError
    if sid not in social.SITES:
        raise fail(404, "err_not_found")
    try:
        return {"window": await social.signin(sid)}
    except (BrowserError, OSError) as e:
        raise fail(400, "err_browser", str(e)) from None


@app.post("/api/connections/social/signin/finish")
async def connections_social_finish():
    from . import social
    return await social.finish()


@app.delete("/api/connections/social/{sid}")
async def connections_social_off(sid: str):
    from . import social
    from .tools.browser import BrowserError
    if sid not in social.SITES:
        raise fail(404, "err_not_found")
    try:
        return await social.disconnect(sid)
    except BrowserError as e:
        raise fail(400, "err_browser", str(e)) from None


@app.post("/api/connections/github")
async def connections_github(body: ConnIn):
    from . import connections
    return await _conn(connections.github_connect(body.token))


@app.delete("/api/connections/github")
async def connections_github_off():
    from . import connections
    await connections.github_disconnect()
    return connections.status()


@app.get("/api/connections/github/repos")
async def connections_github_repos(q: str = ""):
    from . import connections
    return await _conn(connections.github_repos(q))


@app.post("/api/connections/github/import")
async def connections_github_import(body: ConnIn):
    from . import connections
    return await _conn(connections.github_import(body.full_name, body.branch))


@app.get("/api/connections/github/imports")
def connections_github_imports():
    from . import connections
    return connections.github_imports()


@app.post("/api/connections/github/import/cancel")
def connections_github_import_cancel(body: ConnIn):
    from . import connections
    return connections.github_import_cancel(body.full_name)


class GhRemoveIn(BaseModel):
    project_id: str
    delete_files: bool = False


@app.post("/api/connections/github/remove")
async def connections_github_remove(body: GhRemoveIn):
    from . import connections
    r = await _conn(connections.github_remove(body.project_id))
    # the clone is deleted in the background, tried again and reported when something stays (leftovers.py)
    done = await remove_project(body.project_id, files=body.delete_files and r["owned"])
    return {**r, "deleted_files": done["files_deleted"], "left": 0}


@app.get("/api/connections/github/projects")
def connections_github_projects():
    from . import connections
    return connections._github_projects()


@app.get("/api/projects/{pid}/git")
async def project_git_status(pid: str, fetch: bool = True):
    from . import connections
    return await _conn(connections.project_git(pid, fetch))


@app.post("/api/projects/{pid}/git/pull")
async def project_git_pull(pid: str, body: ConnIn):
    from . import connections
    return await _conn(connections.project_pull(pid, body.stash))


@app.get("/api/connections/google/apis")
async def connections_google_apis(force: bool = False):
    from . import connections
    return await connections.google_api_check(force)


@app.put("/api/connections/google/client")
def connections_google_client(body: ConnIn):
    from . import connections
    try:
        return connections.google_client(body.client_id, body.client_secret)
    except connections.ConnError as e:
        raise fail(400, e.code, str(e)) from None


@app.put("/api/connections/google/services")
async def connections_google_services(body: ConnIn):
    from . import connections
    return await _conn(connections.google_services(body.services))


@app.post("/api/connections/{kind}/tools")
async def connections_tools(kind: str):
    """The connection's MCP servers back on (or set up again after they were removed in Settings > MCP)."""
    from . import connections
    return await _conn(connections.tools_on(kind))


@app.post("/api/connections/google")
def connections_google(body: ConnIn, request: Request):
    from . import connections
    redirect = _loopback_base(request) + "/api/connections/google/callback"
    try:
        return {"url": connections.google_start(redirect, body.services)}
    except connections.ConnError as e:
        raise fail(400, e.code, str(e)) from None


@app.get("/api/connections/google/callback")
async def connections_google_callback(state: str = "", code: str = "", error: str = ""):
    from . import connections
    from .agents.checks import ui_text
    lang = ui_lang() or "tr"
    ok, msg = True, ui_text(lang, "auth_google_ok", "Your Google account is connected; the services you chose are ready.")
    if error or not code:
        ok, msg = False, error or "no code"
    else:
        try:
            await connections.google_finish(state, code)
        except Exception as e:  # noqa: BLE001
            ok, msg = False, str(e)[:300]
    connections.google_login_result(ok, "" if ok else msg)
    from . import auth_page
    fail_txt = ui_text(lang, "auth_google_fail", "Google could not be connected. Details below; try again from "
                       "Settings > Connections.")
    page = auth_page.render(ok, "Google Workspace", msg if ok else fail_txt, "" if ok else msg)
    return HTMLResponse(page, status_code=200 if ok else 400)


@app.get("/api/auth/result")
def auth_result(agent: str, ok: int = 1):
    """The sign-in tab of a subscription agent (Codex CLI, Claude Code, Antigravity CLI) after the program finished
    its sign-in. Their own callback pages (e.g. Antigravity's localhost:9951 "Sign-in complete") are the programs'
    and stay untouched; the app opened that tab, so it moves it here once the login process says done or failed."""
    from . import auth_page, external_agents
    name = external_agents.NAMES.get(agent)
    if not name:
        raise fail(404, "unknown_agent", "Unknown agent")
    from .agents.checks import ui_text
    lang = ui_lang() or "tr"
    msg = (ui_text(lang, "auth_agent_ok", "Your {name} account is connected; this agent can now be used in chats and "
                   "teams.", name=name) if ok else
           ui_text(lang, "auth_agent_fail", "{name} sign-in did not finish. Try again from Settings > Providers > "
                   "Subscription agents.", name=name))
    return HTMLResponse(auth_page.render(bool(ok), name, msg))


@app.delete("/api/connections/google")
async def connections_google_off(forget_client: bool = False):
    from . import connections
    revoked = await connections.google_disconnect(forget_client)
    return {**connections.status(), "google_revoked": revoked}


@app.delete("/api/connections/google/login")
def connections_google_cancel():
    from . import connections
    connections.google_cancel()
    return connections.status()


@app.delete("/api/connections/microsoft/login")
def connections_microsoft_cancel():
    from . import connections
    connections.microsoft_cancel()
    return connections.status()


@app.post("/api/connections/microsoft")
async def connections_microsoft(body: ConnIn):
    from . import connections
    return await _conn(connections.microsoft_connect(body.org))


@app.delete("/api/connections/microsoft")
async def connections_microsoft_off():
    from . import connections
    await connections.microsoft_disconnect()
    return connections.status()


@app.delete("/api/mcp/{sid}/oauth")
async def mcp_oauth_signout(sid: str):
    from . import mcp_client
    mcp_client.oauth_signout(sid)
    await mcp_client.restart(sid)
    return _mcp_view().get(sid)


@app.post("/api/mcp/{sid}/restart")
async def mcp_restart(sid: str):
    from . import mcp_client
    if sid not in (load_settings().get("mcp_servers") or {}):
        raise fail(404, "not_found", "Unknown MCP server")
    await mcp_client.restart(sid)
    return _mcp_view().get(sid)


@app.post("/api/mcp-check")
async def mcp_check():
    """The servers reached over HTTP are asked whether they still answer (a page that shows them was opened)."""
    from . import mcp_client
    from . import connections
    await asyncio.gather(mcp_client.check(), connections.microsoft_check(wake=True))
    return _mcp_view()


@app.get("/api/mcp-catalog")
async def mcp_catalog_list():
    """The ready-made servers (one click adds one). Their logos are fetched in the background the first time."""
    from . import mcp_extras
    from .mcp_catalog import catalog
    _bg(mcp_extras.warm_icons())
    return catalog()


@app.get("/api/mcp-registry")
async def mcp_registry(q: str = "", limit: int = 40):
    """Search the official MCP registry (+ npm, GitHub) for a need: the same search the model's mcp_search uses, with
    every row found and its GitHub stars, weekly downloads and last update (the page sorts and filters them)."""
    from . import mcp_client
    try:
        return {"results": await mcp_client.search_servers(q, max(1, min(limit, 80)), full=True)}
    except Exception as e:  # noqa: BLE001  offline, registry down
        raise fail(502, "mcp_registry", f"{type(e).__name__}: {str(e)[:200]}") from None


class McpCallIn(BaseModel):
    tool: str
    arguments: dict = {}


@app.post("/api/mcp/{sid}/call")
async def mcp_call(sid: str, body: McpCallIn):
    """The user runs an MCP tool directly (Settings > MCP > Try): the same call the model makes with the mcp tool."""
    from . import mcp_client
    if sid not in (load_settings().get("mcp_servers") or {}):
        raise fail(404, "not_found", "Unknown MCP server")
    t0 = time.monotonic()
    try:
        ok, text = await mcp_client.call(sid, body.tool, body.arguments or {})
    except Exception as e:  # noqa: BLE001  not running, bad arguments, timeout
        return {"ok": False, "text": str(e)[:4000], "ms": round((time.monotonic() - t0) * 1000)}
    return {"ok": ok, "text": text[:200000], "ms": round((time.monotonic() - t0) * 1000)}


@app.get("/api/settings")
def get_settings():
    return {**load_settings(), "secrets": secret_status()}


@app.patch("/api/settings")
def patch_settings(body: dict):
    body.pop("secrets", None)
    body.pop("remote", None)  # only on the computer, and together with its server (PUT /api/remote)
    for k in ("duet", "mcp_server"):  # the same: PUT /api/duet, PATCH /api/mcp-server
        body.pop(k, None)
    if isinstance(body.get("app"), dict):
        body["app"].pop("background", None)  # together with the sign-in entry (PUT /api/app/background)
    if body.get("permission_mode") and body["permission_mode"] not in policy.MODES:
        raise fail(400, "bad_permission_mode", "Invalid permission mode")
    before = load_settings()
    current = before["providers"]
    _sync_shared(body)
    for pid in body.get("providers") or {}:
        router.invalidate_models(pid)
    out = save_settings(body)
    _follow_switches(current)
    was, now = ("searxng" not in ((s.get("search") or {}).get("disabled") or []) for s in (before, out))
    if was != now:
        from .tools import searx_local
        searx_local.switched()
    if [(s.get("performance") or {}).get("lazy", True) for s in (before, out)] == [True, False]:
        from . import background, mcp_client  # everything up from the start: what sleeps starts now
        from .llm import localservers
        from .tools import searx_local
        searx_local.switched()
        localservers.start_all()
        if background.LOOP and not background.LOOP.is_closed():
            asyncio.run_coroutine_threadsafe(mcp_client.ensure(), background.LOOP)
    return out


def _follow_switches(before: dict) -> None:
    """The switch of a local provider starts / stops its server (llm/localservers.py)."""
    from .llm import localservers
    for pid, cfg in load_settings()["providers"].items():
        if cfg.get("local") and bool(cfg.get("enabled")) != bool((before.get(pid) or {}).get("enabled")):
            localservers.switched(pid)


class SecretIn(BaseModel):
    name: str
    value: str | None = None


def _sync_shared(body: dict) -> None:
    """One value for what a provider and a media service share (they are one account): the Cloudflare account id
    typed in the image card is the provider's account id and the other way round."""
    media = body.get("media") if isinstance(body.get("media"), dict) else None
    cf = ((body.get("providers") or {}).get("cloudflare") or {}) if isinstance(body.get("providers"), dict) else {}
    if media and "cloudflare_account" in media:
        body.setdefault("providers", {}).setdefault("cloudflare", {})["account_id"] = str(media["cloudflare_account"]).strip()
    elif isinstance(cf, dict) and "account_id" in cf:
        body.setdefault("media", {})["cloudflare_account"] = str(cf["account_id"] or "").strip()


# A key shared by a chat provider and the media services: saving it in either place turns on both
SHARED_KEYS = {"gemini_api_key": ("gemini", ["media"]), "cloudflare_api_key": ("cloudflare", ["media"]),
               "huggingface_api_key": ("huggingface", ["media", "video"]), "together_api_key": ("together", ["media"]),
               "openai_api_key": ("openai", ["media"])}


@app.put("/api/secrets")
def put_secret(body: SecretIn):
    set_secret(body.name, body.value)
    from .tools import services
    services.key_changed(body.name)
    pid = body.name.removesuffix("_api_key")
    s = load_settings()
    # Cloud providers ship disabled; saving a key for one turns it on (also when the key was typed in a media card).
    # (A local one is not: its switch starts a program, and its key is only for a server that asks for one.)
    if body.value and pid != body.name and (cfg := s["providers"].get(pid)) and not cfg.get("enabled") and not cfg.get("local"):
        save_settings({"providers": {pid: {"enabled": True}}})
    if body.value:
        # ... and the media services that use the same key are switched on too (a disabled one comes back)
        sid = SHARED_KEYS.get(body.name, (pid, []))[0]
        for section in ("media", "video"):
            off = list((s.get(section) or {}).get("disabled") or [])
            if sid in off:
                save_settings({section: {"disabled": [x for x in off if x != sid]}})
    router.invalidate_models(pid)
    return secret_status()


@app.get("/api/agents")
def agents():
    return catalog.public(catalog.agents(), "agents")


@app.get("/api/skills")
def skills(packs: bool = False):
    """packs: asked for by pages opened before the skill packs went (v1.7.8); the answer is the same."""
    return catalog.public(catalog.skills(), "skills")


@app.get("/api/catalog/{kind}/{name}")
def catalog_read(kind: str, name: str):
    try:
        return {"name": name, "content": catalog.read(kind, name)}
    except FileNotFoundError:
        return {"name": name, "content": catalog.template(kind, name), "new": True}
    except ValueError as e:
        raise to_http(e, 400)


class CatalogIn(BaseModel):
    content: str


@app.put("/api/catalog/{kind}/{name}")
async def catalog_write(kind: str, name: str, body: CatalogIn):
    try:
        catalog.write(kind, name, body.content)
    except ValueError as e:
        raise to_http(e, 400)
    _localize_later(kind, name)
    return {"ok": True}


def _localize_later(kind: str, name: str) -> None:
    """Translate a new/changed item's title and description into every installed language in the background."""
    path = catalog.DIRS[kind] / f"{name}.md"

    async def job():
        try:
            await asyncio.to_thread(catalog.localize, i18n.installed_languages(), [path])
        except Exception:
            pass  # offline: the item keeps its generic text
    _bg(job())  # callers are async endpoints, so a loop is running


@app.delete("/api/catalog/{kind}/{name}")
def catalog_delete(kind: str, name: str):
    try:
        catalog.delete(kind, name)
    except ValueError as e:
        raise to_http(e, 400)
    return {"ok": True}


class ImportIn(BaseModel):
    url: str


@app.post("/api/catalog/{kind}/import")
async def catalog_import(kind: str, body: ImportIn):
    try:
        name = await catalog.import_url(kind, body.url.strip())
    except Exception as e:
        raise to_http(e, 400)
    _localize_later(kind, name)
    return {"name": name}


class RepoSkillsIn(BaseModel):
    spec: str
    paths: list[str] = []


@app.post("/api/skills/repo")
async def skills_repo_list(body: RepoSkillsIn):
    """The SKILL.md files of a GitHub repository ('npx skills add owner/repo', owner/repo or its URL)."""
    try:
        return await catalog.repo_skills(body.spec)
    except Exception as e:
        raise to_http(e, 400)


@app.post("/api/skills/repo/import")
async def skills_repo_import(body: RepoSkillsIn):
    try:
        names = await catalog.import_repo_skills(body.spec, body.paths)
    except Exception as e:
        raise to_http(e, 400)
    for n in names:
        _localize_later("skills", n)
    return {"names": names}


@app.post("/api/catalog/{kind}/upload")
async def catalog_upload(kind: str, file: UploadFile):
    data = await file.read()
    try:
        content = data.decode("utf-8")
        name = catalog.name_from(content, Path(file.filename or "imported").stem)
        catalog.write(kind, name, content)
    except (UnicodeDecodeError, ValueError) as e:
        raise to_http(e, 400)
    _localize_later(kind, name)
    return {"name": name}


# ---------- i18n ----------
@app.get("/api/languages")
def languages():
    """Every installed language; missing: texts a machine-translated one still shows in English."""
    out, packs = [], {}
    for f in sorted(LANG_DIR.glob("*.json")):
        try:
            packs[f.stem] = json.loads(f.read_text(encoding="utf-8"))
        except (OSError, ValueError):  # one damaged file never empties the list
            continue
    en = [k for k in packs.get("en", {}) if not k.startswith("_")]
    for code, data in packs.items():
        shipped = code in i18n.SHIPPED
        out.append({"code": code, "name": data.get("_meta", {}).get("name", code), "shipped": shipped,
                    "missing": 0 if shipped else sum(k not in data for k in en)})
    return out


@app.get("/api/languages/jobs")
def language_jobs():
    """Translations going on right now: a page opened again picks up their progress."""
    return [j for j in LANG_JOBS.values() if j["state"] in ("running", "catalog")]


@app.get("/api/languages/{code}")
def language(code: str):
    f = policy.resolve_in(LANG_DIR, f"{code}.json")
    if not f.is_file():
        raise HTTPException(404)
    data = json.loads(f.read_text(encoding="utf-8"))
    if code != "en":  # a text a language has no translation for yet shows in English, never as its raw key
        try:
            en = json.loads((LANG_DIR / "en.json").read_text(encoding="utf-8"))
            data = {**{k: v for k, v in en.items() if k not in data}, **data}
        except (OSError, ValueError):
            pass
    return data


class LangIn(BaseModel):
    code: str
    name: str


LANG_JOBS: dict[str, dict] = {}  # code -> translation job (parts with their state), polled by the Languages tab


def _lang_job(code: str, name: str) -> None:
    """Translate en.json part by part (a few parts at a time), then write the file. A language that is there already
    gets only the texts it lacks (new in this version, or a part that failed). Parts that fail are left out of the
    file: they show in English and are asked for again the next time."""
    job = LANG_JOBS[code]
    try:
        src = json.loads((LANG_DIR / "en.json").read_text(encoding="utf-8"))
        target = LANG_DIR / f"{code}.json"
        try:
            have = {k: v for k, v in json.loads(target.read_text(encoding="utf-8")).items() if k in src and not k.startswith("_")}
        except (OSError, ValueError):
            have = {}
        keys = [k for k in src if not k.startswith("_") and k not in have]
        texts = [str(src[k]) for k in keys]
        parts = i18n.plan_parts(texts)
        job["parts"] = [{"n": len(p), "state": "waiting", "error": ""} for p in parts]
        job["total"] = len(texts)

        def on_part(k: int, state: str, error: str) -> None:
            job["parts"][k].update(state=state, error=error)

        values = i18n.translate_parts(texts, code, on_part=on_part)
        lost = {i for p, idx in zip(job["parts"], parts) if p["state"] == "failed" for i in idx}
        if texts and len(lost) == len(texts) and not have:
            raise RuntimeError(next(p["error"] for p in job["parts"] if p["state"] == "failed"))
        out = {"_meta": {"name": name, "code": code}} | have | {k: v for i, (k, v) in enumerate(zip(keys, values)) if i not in lost}
        app_config.atomic_write(target, json.dumps(out, ensure_ascii=False, indent=2))
        job["state"] = "catalog"
        try:  # agent/skill titles and descriptions in the new language too
            catalog.localize([code])
        except Exception:
            pass  # the language is usable; catalog items fall back to their generic text
        failed = sum(1 for p in job["parts"] if p["state"] == "failed")
        job["state"] = "partial" if failed else "done"
    except Exception as e:  # noqa: BLE001
        job.update(state="failed", error=str(e)[:300])
    job["ended"] = time.time()


@app.post("/api/languages")
async def add_language(body: LangIn):
    """Start translating en.json into a new language (needs internet). Progress: GET /api/languages/jobs/{code}."""
    import re
    if not re.fullmatch(r"[a-z]{2,3}(-[A-Za-z]{2,4})?", body.code):
        raise fail(400, "invalid_language", "Invalid language code")
    if body.code in i18n.SHIPPED:
        raise fail(400, "language_shipped", "This language is already part of the app")
    old = LANG_JOBS.get(body.code)
    if old and old["state"] in ("running", "catalog"):
        return {"code": body.code, "name": body.name, "job": body.code}
    LANG_JOBS[body.code] = {"code": body.code, "name": body.name, "state": "running", "parts": [], "total": 0,
                            "error": "", "started": time.time()}
    job = asyncio.get_running_loop().run_in_executor(None, _lang_job, body.code, body.name)
    job.add_done_callback(lambda _f: bus.publish("lists", "changed", {"what": "languages"}))  # every window lists it
    return {"code": body.code, "name": body.name, "job": body.code}


@app.get("/api/languages/jobs/{code}")
def language_job(code: str):
    job = LANG_JOBS.get(code)
    if not job:
        raise HTTPException(404)
    return job


@app.delete("/api/languages/{code}")
def delete_language(code: str):
    if code in i18n.SHIPPED:
        raise fail(400, "default_language", "The app's own languages cannot be deleted")
    f = policy.resolve_in(LANG_DIR, f"{code}.json")
    if f.is_file():
        f.unlink()
    catalog.drop_language(code)
    if load_settings().get("language") == code:  # it was in use: every window goes on in English
        save_settings({"language": "en"})
    return {"ok": True}


@app.put("/api/languages/{code}")
def save_language(code: str, body: dict):
    f = policy.resolve_in(LANG_DIR, f"{code}.json")
    f.write_text(json.dumps(body, ensure_ascii=False, indent=2), encoding="utf-8")
    return {"ok": True}


@app.get("/api/sessions/{sid}/factory")
async def factory_info(sid: str, kind: str = "web"):
    """Quick links of the factory board: the running site, phpMyAdmin, the newest package, the SQL file; for an app the
    APK, its id and the screenshots."""
    from .agents import factory
    root = workspace.session_root(_session(sid))
    if kind == "app":
        return await asyncio.to_thread(factory.app_info, root)
    info = await asyncio.to_thread(factory.info, sid, root)
    if info.get("db_login"):  # MySQL: phpMyAdmin opens signed in (written once into the WSL)
        from .tools import wsl
        try:
            info["pma_auto"] = await asyncio.wait_for(wsl.ensure_pma_autologin(), 60)
        except Exception:  # noqa: BLE001 - the login dialog stays the way in
            info["pma_auto"] = False
        if info["pma_auto"]:
            info["db"] = f"{info['db']}index.php?route=/database/structure&db={info['db_login']['database']}"
    return info


async def _run_on_device(sid: str, root: Path, info: dict) -> dict:
    from .tools.media_tools import mobile_env
    from .tools.registry import ToolContext
    from .tools import mobile
    if not info["apk"].endswith(".apk"):
        raise fail(404, "no_apk", "No APK built yet")
    if not mobile._which("adb") or not mobile._which("emulator"):
        raise fail(409, "no_emulator", "The Android emulator is not installed")
    ctx = ToolContext("device", root, "full", asyncio.Event(), owner=f"{sid}:device", lang=ui_lang(), session_dir=root / ".session")
    await mobile.close_hidden()  # one a task started without a window: the app ran in it and nobody saw it (2026-12-24)
    steps = [{"action": "start"}, {"action": "install", "path": info["apk"]}]
    if info["app_id"]:
        steps.append({"action": "launch", "package": info["app_id"]})
    for args in steps:
        res = await mobile_env(ctx, args, "")
        if not res.ok:
            raise fail(500, f"device_{args['action']}", (res.output or args["action"])[-800:])
    seen = await asyncio.to_thread(mobile.show_window)
    return {"device": True, "window": seen, "serial": ctx.mobile_target[0]}


@app.post("/api/sessions/{sid}/factory/start")
async def factory_start(sid: str, kind: str = "web"):
    """App Factory: the newest APK is installed and opened on the emulator (started when none runs). Web Factory: live
    preview with no server running (the task's temporary server stopped, or the app restarted): the built app
    is started with its own run command, kept for the session (Processes panel), and its address returned."""
    from .agents import factory, relaunch
    from .tools.registry import ToolContext
    session = _session(sid)
    root = workspace.session_root(session)
    if kind == "app":
        return await _run_on_device(sid, root, factory.app_info(root))
    info = await asyncio.to_thread(factory.info, sid, root)
    if info.get("preview"):
        return {"url": info["preview"]}
    if not info.get("start"):
        raise fail(404, "no_start_command", "No run command found for this project")
    ctx = ToolContext("preview", root, "full", asyncio.Event(), owner=f"{sid}:preview",
                      lang=ui_lang(), session_dir=root / ".session")
    out = await relaunch.start(ctx, sid, root)
    if not out.get("url"):
        raise fail(500, "start_failed", out.get("error") or "the app did not start")
    return out


# ---------- SQLite editor (any .db / .sqlite file of a chat or project; 2026-12-17 user request: a .db opened as text
# in the code editor, and the factory board's viewer could not edit) ----------
SQLITE_MAGIC = b"SQLite format 3\x00"


def _sqlite_path(sid: str, path: str, project_id: str | None) -> Path:
    path = re.sub(r"-(wal|shm|journal)$", "", path or "")  # the side files belong to the database next to them
    p = _find_file(sid, path, project_id)
    if not p.is_file():
        raise fail(404, "file_not_found", "File not found")
    try:
        with open(p, "rb") as f:
            head = f.read(16)
    except OSError as e:
        raise fail(400, "not_sqlite", str(e)) from None
    if head != SQLITE_MAGIC and p.stat().st_size:
        raise fail(400, "not_sqlite", "Not an SQLite database")
    return p


def _sql_cell(v):
    if isinstance(v, (bytes, bytearray, memoryview)):
        return {"blob": len(bytes(v))}
    if isinstance(v, str) and len(v) > 20000:
        return v[:20000] + "…"
    return v


def _q(name: str) -> str:
    return '"' + name.replace('"', '""') + '"'


def _sqlite_open(p: Path, write: bool = False):
    import sqlite3
    try:
        con = (sqlite3.connect(p, timeout=8) if write
               else sqlite3.connect(f"file:{p.as_posix()}?mode=ro", uri=True, timeout=8))
    except sqlite3.Error as e:
        raise fail(400, "not_sqlite", str(e)) from None
    return con


def _sqlite_objects(con) -> list[dict]:
    rows = con.execute("SELECT name, type FROM sqlite_master WHERE type IN ('table','view') AND name NOT LIKE 'sqlite_%' "
                       "ORDER BY type, name").fetchall()
    out = []
    for name, kind in rows:
        try:
            n = con.execute(f"SELECT COUNT(*) FROM {_q(name)}").fetchone()[0]
        except Exception:  # noqa: BLE001 - a broken view still lists
            n = None
        out.append({"name": name, "kind": kind, "rows": n})
    return out


@app.get("/api/sessions/{sid}/sqlite")
def sqlite_view(sid: str, path: str, table: str = "", limit: int = 100, offset: int = 0, order: str = "",
                desc: bool = False, q: str = "", project_id: str | None = None):
    """Tables and views with row counts; one table's columns, structure and a page of rows (sorted, searched), each
    row with its rowid so a cell can be edited."""
    import sqlite3
    from .sqlite_structure import can_undo
    p = _sqlite_path(sid, path, project_id)
    con = _sqlite_open(p)
    try:
        objs = _sqlite_objects(con)
        out = {"path": str(p), "name": p.name, "size": p.stat().st_size, "mtime": p.stat().st_mtime, "tables": objs}
        names = {o["name"]: o["kind"] for o in objs}
        pick = table if table in names else next((o["name"] for o in objs if o["kind"] == "table"), objs[0]["name"] if objs else "")
        if not pick:
            return out
        info = con.execute(f"PRAGMA table_info({_q(pick)})").fetchall()
        cols = [{"name": r[1], "type": r[2] or "", "notnull": bool(r[3]), "default": r[4], "pk": r[5]} for r in info]
        names_c = [c["name"] for c in cols]
        where, args = "", []
        if q.strip() and names_c:
            where = " WHERE " + " OR ".join(f"CAST({_q(c)} AS TEXT) LIKE ?" for c in names_c)
            args = [f"%{q.strip()}%"] * len(names_c)
        sort = f" ORDER BY {_q(order)} {'DESC' if desc else 'ASC'}" if order in names_c else ""
        lim = max(1, min(limit, 1000))
        editable = names[pick] == "table"
        try:
            cur = con.execute(f"SELECT rowid AS __rowid__, * FROM {_q(pick)}{where}{sort} LIMIT ? OFFSET ?",
                              (*args, lim, max(0, offset))) if editable else None
        except sqlite3.OperationalError:  # WITHOUT ROWID table
            cur, editable = None, False
        if cur is None:
            cur = con.execute(f"SELECT NULL AS __rowid__, * FROM {_q(pick)}{where}{sort} LIMIT ? OFFSET ?", (*args, lim, max(0, offset)))
        rows = [[_sql_cell(v) for v in r] for r in cur]
        total = con.execute(f"SELECT COUNT(*) FROM {_q(pick)}{where}", args).fetchone()[0]
        idx = [{"name": r[1], "unique": bool(r[2]), "own": r[3] == "c"} for r in con.execute(f"PRAGMA index_list({_q(pick)})").fetchall()]
        for i in idx:
            i["columns"] = [r[2] for r in con.execute(f"PRAGMA index_info({_q(i['name'])})").fetchall()]
        fks = [{"column": r[3], "table": r[2], "to": r[4]} for r in con.execute(f"PRAGMA foreign_key_list({_q(pick)})").fetchall()]
        ddl = (con.execute("SELECT sql FROM sqlite_master WHERE name=?", (pick,)).fetchone() or [""])[0]
        out.update(table=pick, kind=names[pick], columns=names_c, cols=cols, rows=rows, total=total, offset=max(0, offset),
                   limit=lim, editable=editable, can_undo=can_undo(p), indexes=idx, foreign_keys=fks, sql=ddl or "")
        return out
    except sqlite3.Error as e:
        raise fail(400, "not_sqlite", str(e)) from None
    finally:
        con.close()


@app.get("/api/sessions/{sid}/sqlite/export")
def sqlite_export_file(sid: str, path: str, format: str = "sql", table: str = "", project_id: str | None = None):
    """The database or one table as SQL, CSV, JSON or a copy of the database (sqlite_export.py)."""
    import sqlite3
    import tempfile
    from starlette.background import BackgroundTask
    from . import sqlite_export
    p = _sqlite_path(sid, path, project_id)
    con = _sqlite_open(p)
    fd, tmp = tempfile.mkstemp(suffix=".export")
    os.close(fd)
    try:
        name = sqlite_export.export(con, p.stem, format, table, Path(tmp))
    except (sqlite3.Error, ValueError, OSError) as e:
        con.close()
        os.unlink(tmp)
        raise fail(400, "sqlite_error", str(e)) from None
    con.close()
    return FileResponse(tmp, filename=name, background=BackgroundTask(os.unlink, tmp))


class SqliteEdit(BaseModel):
    path: str
    table: str = ""
    op: str  # update | insert | delete
    rowid: int | None = None
    rowids: list[int] = []
    column: str = ""
    value: Any = None
    values: dict[str, Any] = {}
    project_id: str | None = None


@app.post("/api/sessions/{sid}/sqlite/edit")
def sqlite_edit(sid: str, body: SqliteEdit):
    """One change to a table, in its own transaction: a cell, a new row, or rows deleted (by rowid)."""
    import sqlite3
    p = _sqlite_path(sid, body.path, body.project_id)
    con = _sqlite_open(p, write=True)
    try:
        kinds = {o["name"]: o["kind"] for o in _sqlite_objects(con)}
        if kinds.get(body.table) != "table":
            raise fail(400, "sqlite_not_table", "Only a table can be edited")
        cols = [r[1] for r in con.execute(f"PRAGMA table_info({_q(body.table)})").fetchall()]
        t = _q(body.table)
        with con:
            if body.op == "update":
                if body.column not in cols or body.rowid is None:
                    raise fail(400, "sqlite_bad_edit", "Unknown column or row")
                n = con.execute(f"UPDATE {t} SET {_q(body.column)}=? WHERE rowid=?", (body.value, body.rowid)).rowcount
                row = con.execute(f"SELECT rowid AS __rowid__, * FROM {t} WHERE rowid=?", (body.rowid,)).fetchone()
                return {"changed": n, "row": [_sql_cell(v) for v in row] if row else None}
            if body.op == "insert":
                vals = {k: v for k, v in body.values.items() if k in cols and v not in ("", None)}
                if vals:
                    cur = con.execute(f"INSERT INTO {t} ({', '.join(_q(k) for k in vals)}) VALUES ({', '.join('?' for _ in vals)})",
                                      tuple(vals.values()))
                else:
                    cur = con.execute(f"INSERT INTO {t} DEFAULT VALUES")
                return {"changed": 1, "rowid": cur.lastrowid}
            if body.op == "delete":
                ids = [int(i) for i in body.rowids][:5000]
                n = con.executemany(f"DELETE FROM {t} WHERE rowid=?", [(i,) for i in ids]).rowcount if ids else 0
                return {"changed": n}
        raise fail(400, "sqlite_bad_edit", "Unknown operation")
    except sqlite3.Error as e:
        raise fail(400, "sqlite_error", str(e)) from None
    finally:
        con.close()


class SqliteChange(BaseModel):
    path: str
    op: str  # create_table | rename_table | drop_table | add_column | edit_column | drop_column | create_index | drop_index | undo
    table: str = ""
    name: str = ""
    column: str = ""
    spec: dict[str, Any] = {}
    columns: list[Any] = []
    unique: bool = False
    project_id: str | None = None


@app.post("/api/sessions/{sid}/sqlite/structure")
def sqlite_structure_change(sid: str, body: SqliteChange):
    """One change of a database's structure (sqlite_structure.py): copied first, checked, the last one can be undone."""
    import sqlite3
    from . import sqlite_structure as structure
    from .config import DATA_DIR
    p = _sqlite_path(sid, body.path, body.project_id)
    try:
        if body.op == "undo":
            return structure.undo(p)
        return structure.change(p, DATA_DIR / "sqlite_copies", body.op, body.table, body.name, body.column, body.spec, body.columns, body.unique)
    except structure.StructureError as e:
        raise fail(400, e.code, str(e)) from None
    except sqlite3.Error as e:
        raise fail(400, "sqlite_error", str(e)) from None


SQL_SECONDS = 60


class SqliteQuery(BaseModel):
    path: str
    sql: str
    project_id: str | None = None


@app.post("/api/sessions/{sid}/sqlite/sql")
def sqlite_sql(sid: str, body: SqliteQuery):
    """The SQL console: a query returns its rows (up to 2000), any other statement (or a script of several) runs in
    one transaction and returns how many rows it changed."""
    import sqlite3
    import time as _t
    p = _sqlite_path(sid, body.path, body.project_id)
    sql = (body.sql or "").strip()
    if not sql:
        raise fail(400, "sqlite_empty", "Empty SQL")
    con = _sqlite_open(p, write=True)
    t0 = _t.perf_counter()
    con.set_progress_handler(lambda: _t.perf_counter() - t0 > SQL_SECONDS, 10_000)  # a query without an end stops
    try:
        before = con.total_changes
        try:
            cur = con.execute(sql)
        except sqlite3.ProgrammingError:  # several statements: a script
            con.executescript(sql)
            con.commit()
            return {"changed": con.total_changes - before, "ms": round((_t.perf_counter() - t0) * 1000, 1)}
        if cur.description:
            rows = [[_sql_cell(v) for v in r] for r in cur.fetchmany(2000)]
            con.commit()
            return {"columns": [d[0] for d in cur.description], "rows": rows, "more": cur.fetchone() is not None,
                    "ms": round((_t.perf_counter() - t0) * 1000, 1)}
        con.commit()
        return {"changed": con.total_changes - before, "ms": round((_t.perf_counter() - t0) * 1000, 1)}
    except sqlite3.Error as e:
        con.rollback()
        raise fail(400, "sqlite_error", str(e)) from None
    finally:
        con.close()


# ---------- remote control (remote.py) ----------
def _local_only(request: Request, code: str = "remote_local_only",
                text: str = "Remote control settings can only be changed on the computer") -> None:
    if request.scope.get("aiiq_remote"):
        raise fail(403, code, text)


@app.get("/api/remote")
def remote_status(request: Request):
    from . import remote
    _local_only(request)
    return remote.status()


class RemoteConfIn(BaseModel):
    enabled: bool | None = None
    port: int | None = None
    ask_mode: bool | None = None
    keep_awake: bool | None = None
    tunnel: bool | None = None


@app.put("/api/remote")
async def remote_update(body: RemoteConfIn, request: Request):
    from . import remote
    _local_only(request)
    before = remote.conf()
    want = max(1024, min(65535, body.port or before["port"]))
    if (body.enabled or (body.port and before["enabled"])) and not (remote.running() and want == before["port"]) \
            and await asyncio.to_thread(remote.port_taken, want):
        raise fail(409, "remote_port_busy", f"Port {want} is used by another program; pick another one")
    c = remote.save_conf({k: v for k, v in body.model_dump().items() if v is not None})
    if not c["enabled"]:
        await remote.stop()
    elif not remote.running() or c["port"] != before["port"]:
        await remote.start(app)
    else:
        if c["keep_awake"] != before["keep_awake"]:
            remote.keep_awake(c["keep_awake"])
        if not c["tunnel"]:
            await remote.tunnel_stop()
        elif body.tunnel and (not before["tunnel"] or remote.S.tunnel is None):  # also "try again" after it ended
            _bg(remote.tunnel_start())
    return remote.status()


@app.post("/api/remote/code")
def remote_code(request: Request):
    """A one-time pairing code (10 minutes) and the links / QR codes that carry it."""
    from . import remote
    _local_only(request)
    if not remote.running():
        raise fail(400, "remote_off", "Turn remote control on first")
    c = remote.new_code()
    st = remote.status()
    far = [st["tunnel_url"].rstrip("/") + "/"] if st["tunnel_url"] else []
    links = st["urls"] + far if st["tunnel_error"] else far + st["urls"]  # an address that may not open yet comes last
    return {**c, "links": [{"url": f"{u}?pair={c['code']}", "qr": remote.qr_svg(f"{u}?pair={c['code']}")} for u in links]}


@app.delete("/api/remote/devices/{dev_id}")
def remote_forget(dev_id: str, request: Request):
    from . import remote
    _local_only(request)
    if not remote.forget(dev_id):
        raise HTTPException(404)
    return {"devices": remote.devices()}


@app.post("/api/remote/cloudflared")
async def remote_cloudflared(request: Request):
    from . import remote
    _local_only(request)
    ok, out = await remote.install_cloudflared()
    if not ok:
        raise fail(500, "cloudflared_install_failed", out)
    return remote.status()


# ---------- Claude Duet: the app's tools as a custom connector on the user's Claude account (aiiq_connect.py) ----------
class ConnectIn(BaseModel):
    enabled: bool | None = None
    access: str | None = None
    domain: str | None = None
    authtoken: str | None = None


@app.get("/api/duet")
def duet_status(request: Request):
    from . import aiiq_connect
    _local_only(request)
    return aiiq_connect.status()


@app.put("/api/duet")
async def duet_update(body: ConnectIn, request: Request):
    from . import aiiq_connect
    _local_only(request)
    try:
        await aiiq_connect.update(body.enabled, body.access, body.domain, body.authtoken)
    except ValueError as e:
        raise fail(400, str(e), "This value was not accepted") from None
    return aiiq_connect.status()


@app.post("/api/duet/{what}")
async def duet_action(what: str, request: Request):
    from . import aiiq_connect
    _local_only(request)
    if what == "ngrok":
        ok, out = await aiiq_connect.install()
        if not ok:
            raise fail(500, "ngrok_install_failed", out)
        if aiiq_connect.conf()["enabled"]:
            await aiiq_connect.start()
    elif what == "key":
        await aiiq_connect.renew_key()
    elif what == "restart" and aiiq_connect.conf()["enabled"]:
        await aiiq_connect.start()
    elif what == "copied":
        aiiq_connect.address_taken()
    else:
        raise fail(404, "not_found", "Unknown action")
    return aiiq_connect.status()


class PairIn(BaseModel):
    code: str


@app.post("/api/remote/pair")
def remote_pair(body: PairIn, request: Request):
    from . import remote
    if not request.scope.get("aiiq_remote"):
        raise fail(400, "remote_not_remote", "Pairing is for a phone or another computer, through the remote address")
    try:
        token = remote.pair(body.code, remote.device_name(request.headers.get("user-agent", "")),
                            request.client.host if request.client else "")
    except PermissionError as e:
        raise fail(403, f"remote_code_{e}", "The pairing code is wrong or expired; make a new one on the computer")
    resp = JSONResponse({"ok": True})
    https = (request.headers.get("origin") or "").startswith("https://")
    resp.set_cookie(remote.COOKIE, token, max_age=365 * 86400, httponly=True, samesite="strict", secure=https, path="/")
    return resp


@app.get("/api/remote/whoami")
def remote_whoami(request: Request):
    """The page asks this once: remote or not, and paired or not (to show the pairing screen)."""
    from . import remote
    if not request.scope.get("aiiq_remote"):
        return {"remote": False, "paired": True}
    dev = remote.check(request.cookies.get(remote.COOKIE), request.client.host if request.client else "")
    return {"remote": True, "paired": bool(dev), "device": (dev or {}).get("name"),
            "ask_mode": bool(remote.conf().get("ask_mode"))}


# ---------- the app's own browser (live_browser.py) ----------
@app.websocket("/ws/browser")
async def browser_ws(ws: WebSocket):
    from . import gateway, live_browser, preview_server
    if not _origin_ok(ws.headers.get("origin"), ws.headers.get("host"), bool(ws.scope.get("aiiq_remote"))):
        await ws.close(code=4403)
        return
    await ws.accept()
    try:
        own = await asyncio.to_thread(gateway._own_ports)
        if preview_server._SERVER is not None:  # pages of the working folder may be opened, the app itself not
            own.discard(preview_server._SERVER.server_address[1])
        app_config.REQUEST_LANG.set((ws.query_params.get("lang") or "")[:5])
        await live_browser.serve(ws, ws.query_params.get("url") or "", own)
    except (WebSocketDisconnect, RuntimeError, asyncio.CancelledError):
        pass


@app.post("/api/browser/files")
async def browser_files(files: list[UploadFile] = File(...)):
    """Files the user picked for a page's file field."""
    from . import live_browser
    return {"ids": [await asyncio.to_thread(live_browser.keep_file, f.filename or "file", await f.read()) for f in files[:20]]}


# ---------- events websocket ----------
@app.websocket("/ws/events")
async def events_ws(ws: WebSocket):
    from . import background, notifier, office
    if not _origin_ok(ws.headers.get("origin"), ws.headers.get("host"), bool(ws.scope.get("aiiq_remote"))):
        await ws.close(code=4403)
        return
    await ws.accept()
    try:
        since = max(0, int(ws.query_params.get("since", 0)))
    except ValueError:
        since = 0
    boot = ws.query_params.get("boot") or ""
    q, replay, truncated = bus.subscribe(since)
    # No await between subscribe() and the snapshots below: everything published later arrives through the queue, so
    # the state the client gets is exact (nothing twice, nothing missing).
    # A new page, a client from before a restart, or one that was away longer than the replay buffer reaches: it
    # gets the state itself - every running task as a snapshot (text, steps, to-dos, waiting approvals) - instead of
    # a partial replay. A short reconnect gets exactly the events it missed.
    fresh = truncated or not since or (bool(boot) and boot != bus.boot)
    now = time.time()
    first = [{"seq": bus.last_seq, "ts": now, "topic": "system", "type": "hello",
              "payload": {"boot": bus.boot, "reset": fresh, "net": _net_snapshot(),
                          "background": background.enabled()}}]
    if fresh:
        first += [{"seq": bus.last_seq, "ts": now, "topic": "run", "type": "snapshot", "payload": r.snapshot()}
                  for r in orchestrator.RUNS.values()]
        first.append({"seq": bus.last_seq, "ts": now, "topic": "office", "type": "snapshot", "payload": office.snapshot()})
        first += bus.recent("process")  # the process panel keeps its output after a reload
    else:
        first += replay
    # 2026-12-21 (a traceback when the app ended with a page open): the page sends nothing on this socket, so a
    # receive that returns means it closed - the server closing it at shutdown included. Waiting only on the queue
    # noticed that at the next 15 s ping, after uvicorn's 3 s grace, and the cancelled task printed a traceback.
    recv = None
    try:
        for i in range(0, len(first), 200):
            await ws.send_json(first[i:i + 200])
        recv = asyncio.ensure_future(ws.receive())
        while True:
            getter = asyncio.ensure_future(q.get())
            done, _ = await asyncio.wait({getter, recv}, timeout=15, return_when=asyncio.FIRST_COMPLETED)
            if getter not in done:
                getter.cancel()
            if recv in done:
                if recv.result().get("type") == "websocket.disconnect":
                    break
                try:  # the page says whether it is in view: then nobody needs a notification
                    (notifier.LOOKING.add if json.loads(recv.result().get("text") or "{}").get("visible") else notifier.LOOKING.discard)(id(ws))
                except (ValueError, AttributeError):
                    pass
                recv = asyncio.ensure_future(ws.receive())
                if getter not in done:
                    continue
            if getter not in done:
                # Keep-alive: the client reconnects by itself when nothing arrives for a while (a connection that
                # died without closing - sleep, network change - used to leave the chat frozen until a reload).
                await ws.send_json({"seq": 0, "ts": time.time(), "topic": "system", "type": "ping", "payload": {}})
                continue
            batch = [getter.result()]
            while len(batch) < 300 and not q.empty():
                batch.append(q.get_nowait())
            batch = _coalesce(batch)
            await ws.send_json(batch if len(batch) > 1 else batch[0])
    except (WebSocketDisconnect, RuntimeError, asyncio.CancelledError):
        pass  # closed, or cancelled at the end of the app: nothing to print
    except Exception:  # noqa: BLE001 - a connection that broke mid-send
        pass
    finally:
        if recv and not recv.done():
            recv.cancel()
        notifier.LOOKING.discard(id(ws))
        bus.unsubscribe(q)  # disconnect does not stop runs or processes


def _coalesce(batch: list[dict]) -> list[dict]:
    """Text pieces of one answer that are waiting together go out as one event (a fast model or a slow client:
    hundreds of tiny messages became one). The merged event carries the last piece's sequence number."""
    out: list[dict] = []
    for e in batch:
        last = out[-1] if out else None
        if (last and e["type"] == "delta" and last["type"] == "delta" and e["topic"] == "run" == last["topic"]
                and e["payload"].get("run_id") == last["payload"].get("run_id")):
            out[-1] = {**e, "payload": {**e["payload"], "text": last["payload"]["text"] + e["payload"]["text"]}}
        else:
            out.append(e)
    return out


@app.post("/api/location/{request_id}")
def location_answer(request_id: str, body: dict):
    """The app's answer to a location request: {lat, lon, accuracy} or {error}."""
    from . import location
    return {"ok": location.answer(request_id, body)}


@app.get("/api/browser/status")
def browser_status():
    """The browser agent window (browser_* tools): is it open, which tabs, how big its saved-sign-in profile is."""
    from . import mcp_client
    from .tools import pw_bridge
    from .tools.browser import AGENT
    srv = mcp_client._servers.get(pw_bridge.server_key() or "")
    # mcp: Playwright MCP is connected and would do the browsing (the built-in window's settings do not reach it)
    return {**AGENT.status(), "mcp": bool(srv and srv.ready and pw_bridge.engine() != "builtin")}


@app.post("/api/browser/close")
async def browser_close():
    """Close the browser window now (its profile, and the sign-ins in it, are kept)."""
    from .tools.browser import AGENT
    await AGENT.close()
    return {"ok": True}


@app.post("/api/browser/reset")
async def browser_reset():
    """Forget every sign-in: close the window and delete its profile folder."""
    from .tools.browser import AGENT
    if AGENT.running() and orchestrator.any_run_active():
        raise fail(409, "browser_busy", "A task is using the browser right now")
    ok = await AGENT.reset_profile()
    return {"ok": ok}


def _pct(values: list[float], q: float) -> int | None:
    v = sorted(x for x in values if x is not None)
    return int(v[min(len(v) - 1, int(q * len(v)))]) if v else None


@app.get("/api/perf")
def perf(last: int = 100):
    """Where chats spend their time, over the latest tasks: first answer, preparation, waiting for the model's first
    token, model total, tools (per tool), team runs, side calls and the app's own overhead (p50 / p95 / max)."""
    rows = list(orchestrator.PERF)[-max(1, min(last, 300)):]
    keys = ("total_ms", "first_ms", "prep_ms", "model_wait_ms", "slowest_wait_ms", "model_ms", "tools_ms", "team_ms",
            "side_ms", "retry_ms", "overhead_ms")
    out = {"tasks": len(rows), "statuses": {}}
    for k in keys:
        vals = [r.get(k) for r in rows if r.get(k) is not None and (k != "team_ms" or r.get(k))]
        out[k] = {"p50": _pct(vals, 0.5), "p95": _pct(vals, 0.95), "max": int(max(vals)) if vals else None}
    tools: dict[str, dict] = {}
    for r in rows:
        out["statuses"][r["status"]] = out["statuses"].get(r["status"], 0) + 1
        for name, t in (r.get("tools") or {}).items():
            x = tools.setdefault(name, {"calls": 0, "ms": 0, "max_ms": 0, "failed": 0})
            x["calls"] += t["n"]
            x["ms"] += t["ms"]
            x["max_ms"] = max(x["max_ms"], t["max_ms"])
            x["failed"] += t["failed"]
    out["tools"] = {k: {**v, "avg_ms": int(v["ms"] / v["calls"])} for k, v in sorted(tools.items(), key=lambda kv: -kv[1]["ms"])}
    by_model: dict[str, list] = {}
    for r in rows:
        by_model.setdefault(r.get("model") or "?", []).append(r.get("first_ms"))
    out["first_ms_by_model"] = {m: {"p50": _pct(v, 0.5), "p95": _pct(v, 0.95), "tasks": len(v)} for m, v in by_model.items()}
    return out


@app.get("/api/models/stats")
def model_stats():
    """Per model: tasks, failures (also tasks that had to move to another model), first-token wait, turn time and
    prompt reading speed - Settings > Models; the pool prefers the fast, reliable ones."""
    from .llm import modelstats, usage
    orchestrator._speed_file()
    stats = modelstats.all_stats()
    for m, v in orchestrator.SPEED.items():
        stats.setdefault(m, {"tasks": 0, "ok": 0, "failed": 0, "fail_pct": 0})["read_ms_per_1k"] = v[0]
    return {"models": stats, "cooling": usage.cooling()}


@app.delete("/api/models/stats")
def model_stats_reset(model: str = ""):
    from .llm import modelstats
    from .config import atomic_write
    modelstats.reset(model or None)
    orchestrator._speed_file()
    if model:  # the measured reading speed goes with it (it is part of the same record in Settings)
        orchestrator.SPEED.pop(model, None)
    else:
        orchestrator.SPEED.clear()
    try:
        atomic_write(orchestrator._speed_file(), json.dumps(orchestrator.SPEED, indent=1))
    except OSError:
        pass
    return {"ok": True}


@app.get("/api/health")
def health():
    p = perf(50)
    from .config import VERSION
    try:  # the setup profile install.bat chose (installer.py): shown on the About page
        prof = json.loads((DATA_DIR / "install_profile.json").read_text(encoding="utf-8")).get("profile", "")
    except (OSError, ValueError):
        prof = ""
    return {"ok": True, "version": VERSION, "install_profile": prof, "runs": list(orchestrator.RUNS), "processes": len(manager.procs),
            "boot": bus.boot, "perf": {k: p[k] for k in ("tasks", "first_ms", "model_wait_ms", "tools_ms", "overhead_ms")}}


# ---------- frontend ----------
if FRONTEND_DIST.exists():
    app.mount("/assets", StaticFiles(directory=FRONTEND_DIST / "assets"), name="assets")

    @app.get("/{full_path:path}")
    def spa(full_path: str):
        if full_path.startswith((".well-known/", "api/")):
            # an MCP client looks here for OAuth metadata before it connects: the page with 200 is not "there is none";
            # the same for an address the app does not have (a page newer than the running server)
            raise HTTPException(404)
        f = (FRONTEND_DIST / full_path).resolve()
        if full_path and f.is_file() and FRONTEND_DIST.resolve() in f.parents and f.name != "index.html":
            return FileResponse(f)
        # index.html must never be cached: it points at the current hashed bundle (stale UI after updates otherwise)
        return FileResponse(FRONTEND_DIST / "index.html", headers={"Cache-Control": "no-cache, no-store, must-revalidate"})
