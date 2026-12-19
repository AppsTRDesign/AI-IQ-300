"""Stabilization round 2026-12-06, section 7 (servers and the browser, every provider): a server is ready when its
port answers, not when it printed a line or went quiet; a server that ended right after starting is a failure (even
with exit code 0); Python servers print at once (PYTHONUNBUFFERED); a browser call to a local address of a server
that is still starting waits for it instead of saying nothing runs there."""
import asyncio
import time
from types import SimpleNamespace

import pytest

from app.tools import registry  # noqa: F401  (loads the tool modules in their order)
from app.tools import browser, shell_tools
from app.tools.registry import ToolContext


class Info:
    def __init__(self, state="running", exit_code=None, tail=("Serving",)):
        self.id, self.pid, self.cwd, self.state, self.exit_code = "p1", 1, ".", state, exit_code
        self.owner = "r"
        self.tail = list(tail)
        self.done = asyncio.Event()
        if state != "running":
            self.done.set()


@pytest.fixture
def fake(monkeypatch, tmp_path):
    box = {"info": Info(), "why": "quiet", "busy": lambda port: False, "listens": 0}

    async def spawn(ctx, args, body, background=False):
        return box["info"], None

    async def ready(info, limit=15.0):
        return box["why"]
    monkeypatch.setattr(shell_tools, "_spawn", spawn)
    monkeypatch.setattr(shell_tools, "wait_ready", ready)
    monkeypatch.setattr(shell_tools, "_port_busy", lambda port: box["busy"](port))
    monkeypatch.setattr(shell_tools, "_listens", lambda pid: box["listens"])
    monkeypatch.setattr(shell_tools.asyncio, "sleep", _fast_sleep)
    box["ctx"] = ToolContext("r", tmp_path, "full", asyncio.Event())
    return box


_real_sleep = asyncio.sleep


async def _fast_sleep(s):
    await _real_sleep(0)


def _start(box, cmd, limit_patch=None, monkeypatch=None):
    return asyncio.run(shell_tools.start(box["ctx"], {"shell": "powershell"}, cmd))


def test_quiet_is_not_ready_until_the_port_answers(fake, monkeypatch):
    calls = {"n": 0}

    def busy(port):
        calls["n"] += 1
        return port == 8123 and calls["n"] > 3  # the port opens a moment after the banner went quiet
    fake["busy"] = busy
    res = _start(fake, "php -S localhost:8123 -t .")
    assert res.ok and "ready: port 8123 answers" in res.output


def test_a_server_whose_port_never_answers_is_reported_not_ready(fake, monkeypatch):
    t = iter(range(0, 10_000, 5))
    monkeypatch.setattr(shell_tools.time, "monotonic", lambda: float(next(t)))
    res = _start(fake, "npm run dev -- --port 5173")
    assert "NOT ready" in res.output and "Do not open it in the browser yet" in res.output


def test_a_server_found_on_any_port_when_the_command_names_none(fake):
    fake["listens"] = 5174
    res = _start(fake, "npm run dev")
    assert res.ok and "port 5174 answers" in res.output


def test_a_server_that_ended_at_once_is_a_failure_even_with_exit_code_0(fake):
    fake["info"], fake["why"] = Info(state="exited", exit_code=0, tail=("usage: serve [options]",)), "exited"
    res = _start(fake, "npx serve -p 3000")
    assert not res.ok and "ENDED (exit code 0)" in res.output


def test_a_watcher_or_one_shot_command_that_exits_0_is_fine(fake):
    fake["info"], fake["why"] = Info(state="exited", exit_code=0, tail=("built",)), "exited"
    assert _start(fake, "node build.js").ok


def test_install_chains_get_a_longer_wait():
    assert shell_tools.INSTALL_FIRST.search("npm install && npm run dev")
    assert shell_tools.INSTALL_FIRST.search("pip install -r requirements.txt; uvicorn app:app")
    assert not shell_tools.INSTALL_FIRST.search("npm run dev")


def test_python_servers_print_at_once():
    src = open(shell_tools.__file__, encoding="utf-8").read()
    assert 'env.setdefault("PYTHONUNBUFFERED", "1")' in src


def test_browser_waits_for_a_server_that_is_still_starting(monkeypatch):
    from app import process_manager
    proc = SimpleNamespace(background=True, state="running", started_mono=time.monotonic() - 5)
    monkeypatch.setattr(process_manager.manager, "procs", {"p": proc})
    hits = iter([False, False, True])
    monkeypatch.setattr(shell_tools, "_port_busy", lambda port: next(hits))
    monkeypatch.setattr(browser.asyncio, "sleep", _fast_sleep)
    assert asyncio.run(browser._server_came_up("http://localhost:5173/"))


def test_browser_does_not_wait_without_a_starting_server(monkeypatch):
    from app import process_manager
    old = SimpleNamespace(background=True, state="running", started_mono=time.monotonic() - 3600)
    monkeypatch.setattr(process_manager.manager, "procs", {"p": old})
    assert not asyncio.run(browser._server_came_up("http://localhost:5173/"))
    assert not asyncio.run(browser._server_came_up("https://example.com/"))
