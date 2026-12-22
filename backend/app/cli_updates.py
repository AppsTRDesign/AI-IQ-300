"""Updates of the subscription CLI programs (Codex CLI, Claude Code, Antigravity CLI): which version is installed,
which one is the latest, and the program's own update command. When they run (once a day, or from Settings >
Modules) is decided in updates.py, with every other program.

Latest version: Codex and Claude Code from their npm packages (the same version numbers as the programs print),
Antigravity from winget (its install source). The update itself is always the program's own `update` command:
it knows how it was installed (npm, native build, winget). A Claude Code that the Claude desktop app keeps for
itself (%LOCALAPPDATA%\\Claude-Data\\...\\claude-code\\<version>) is updated by the desktop app: the app only reports it.
A program is never updated while it runs (its file is in use; Codex's update restarts its background server).
"""
from __future__ import annotations

import asyncio
import json
import re
import time

from .config import DATA_DIR

STATE_FILE = DATA_DIR / "cli_updates.json"
NPM = {"codex": "@openai/codex", "claude": "@anthropic-ai/claude-code"}
WINGET = {"agy": "Google.AntigravityCLI"}
_lock = asyncio.Lock()


def _state() -> dict:
    try:
        d = json.loads(STATE_FILE.read_text(encoding="utf-8"))
        return d if isinstance(d, dict) else {}
    except (OSError, ValueError):
        return {}


def _save(agent: str, **kv) -> dict:
    d = _state()
    d[agent] = {**(d.get(agent) or {}), **kv}
    try:
        STATE_FILE.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")
    except OSError:
        pass
    return d[agent]


def _ver(text: str) -> str:
    m = re.search(r"\d+\.\d+(?:\.\d+)?", text or "")
    return m.group(0) if m else ""


def _key(v: str) -> tuple:
    return tuple(int(x) for x in re.findall(r"\d+", v or ""))


def managed_by_desktop(path: str) -> bool:
    p = (path or "").replace("/", "\\").lower()
    return "\\claude-data\\" in p or ("\\claude\\claude-code\\" in p)


async def _latest(agent: str) -> str:
    if pkg := NPM.get(agent):
        import httpx
        async with httpx.AsyncClient(timeout=15) as c:
            r = await c.get(f"https://registry.npmjs.org/{pkg}/latest")
            r.raise_for_status()
            return str(r.json().get("version") or "")
    if wid := WINGET.get(agent):
        from .external_agents import _run_short
        code, out = await _run_short(["winget", "list", "--id", wid, "--disable-interactivity"], 60, "")
        row = next((ln for ln in out.splitlines() if wid in ln), "")
        found = re.findall(r"\d+\.\d+(?:\.\d+)*", row.split(wid, 1)[-1]) if row else []
        return max(found, key=_key) if found else ""
    return ""


def _running(path: str) -> bool:
    try:
        import psutil
        want = (path or "").lower()
        for p in psutil.process_iter(["exe"]):
            if (p.info.get("exe") or "").lower() == want:
                return True
    except Exception:  # noqa: BLE001 - no psutil: take it as not running
        pass
    return False


async def check(agent: str) -> dict:
    """Installed vs latest version of one program (also saved for the settings card)."""
    from . import external_agents as ext
    path = ext.find(agent)
    if not path:
        return _save(agent, found=False, checked_at=time.time())
    info = (await ext.info(force=False)).get(agent) or {}
    installed = _ver(info.get("version") or "")
    try:
        latest = await _latest(agent)
        err = ""
    except Exception as e:  # noqa: BLE001 - offline: the card says so
        latest, err = "", str(e)[:160]
    if agent == "agy" and installed and latest and _key(latest) < _key(installed):
        latest = installed  # winget's record lags behind agy's own updates
    return _save(agent, found=True, path=path, installed=installed, latest=latest, error=err,
                 desktop=agent == "claude" and managed_by_desktop(path),
                 outdated=bool(installed and latest and _key(latest) > _key(installed)), checked_at=time.time())


async def update(agent: str) -> dict:
    """The program's own update command, then a fresh check."""
    from . import external_agents as ext
    async with _lock:
        path = ext.find(agent)
        if not path:
            return _save(agent, found=False, result="not_found")
        if agent == "claude" and managed_by_desktop(path):
            return {**await check(agent), "result": "desktop"}
        for _ in range(15):  # the app's own short calls (status, model list) end within seconds; a task does not
            if not _running(path):
                break
            await asyncio.sleep(2)
        else:
            return _save(agent, result="busy", result_at=time.time())
        code, out = await ext._run_short([path, "update"], 600, agent)
        ext._FOUND.clear()  # a new version may sit in a new folder
        await ext.info(force=True)
        _save(agent, result="ok" if code == 0 else "failed", result_at=time.time(), output=out[-400:],
              updated_at=time.time() if code == 0 else (_state().get(agent) or {}).get("updated_at"))
        return await check(agent)
