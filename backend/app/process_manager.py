"""Background process supervisor: argv-based spawn, concurrent stdout/stderr streaming, tree kill."""
from __future__ import annotations

import asyncio
import json
import os
import signal
import sys
import time
import uuid
from collections import deque
from dataclasses import dataclass, field

from . import db
from .events import bus

# Windows console programs (cmd, mkdir, many CLIs) write in the OEM code page (e.g. cp857 for Turkish), not UTF-8.
LEGACY = "oem" if sys.platform == "win32" else "latin-1"


def _decode(line: bytes) -> str:
    try:
        return line.decode("utf-8")
    except UnicodeDecodeError:
        return line.decode(LEGACY, errors="replace")

MAX_CONCURRENT = 8
TAIL_LINES = 400
KEEP_FINISHED = 60  # finished processes kept in memory (with their output tail) for the process panel
TERMINAL = ("exited", "failed", "timed_out", "cancelled")


@dataclass
class ProcInfo:
    id: str
    argv: list[str]
    cwd: str
    owner: str
    state: str = "queued"
    pid: int | None = None
    exit_code: int | None = None
    started: float = field(default_factory=time.time)
    tail: deque = field(default_factory=lambda: deque(maxlen=TAIL_LINES))
    proc: asyncio.subprocess.Process | None = None
    done: asyncio.Event = field(default_factory=asyncio.Event)
    cancel_requested: bool = False
    background: bool = False
    started_mono: float = field(default_factory=time.monotonic)
    last_output: float = 0.0  # monotonic time of the latest output line
    expires_at: float | None = None  # wall time when an agent-started server is stopped automatically
    expiry_task: asyncio.Task | None = None
    label: str = ""  # the command as typed (argv ends in a temp script for PowerShell, useless as a name)

    def public(self) -> dict:
        return {"id": self.id, "argv": self.argv, "cwd": self.cwd, "owner": self.owner, "state": self.state,
                "pid": self.pid, "exit_code": self.exit_code, "started": self.started, "expires_at": self.expires_at,
                "label": self.label, "background": self.background}


class ProcessManager:
    def __init__(self) -> None:
        self.procs: dict[str, ProcInfo] = {}
        self._tasks: set[asyncio.Task] = set()
        self._sem: asyncio.Semaphore | None = None

    def _emit(self, info: ProcInfo, type_: str, **payload) -> None:
        bus.publish("process", type_, {"process_id": info.id, "owner": info.owner, **payload})

    def _persist(self, info: ProcInfo) -> None:
        db.execute(
            "INSERT OR REPLACE INTO processes(id,pid,argv,cwd,state,exit_code,started,ended,owner) VALUES(?,?,?,?,?,?,?,?,?)",
            (info.id, info.pid, json.dumps(info.argv), info.cwd, info.state, info.exit_code, info.started,
             time.time() if info.state in TERMINAL else None, info.owner),
        )

    async def start(self, argv: list[str], cwd: str, env: dict[str, str], owner: str = "user",
                    timeout: float | None = None, background: bool = False, label: str = "") -> ProcInfo:
        self._sem = self._sem or asyncio.Semaphore(MAX_CONCURRENT)
        info = ProcInfo(id=uuid.uuid4().hex[:12], argv=argv, cwd=cwd, owner=owner, background=background,
                        label=" ".join(label.split())[:160])
        finished = [k for k, p in self.procs.items() if p.state in TERMINAL]
        for k in finished[:max(0, len(finished) - KEEP_FINISHED)]:  # oldest first (insertion order)
            del self.procs[k]
        self.procs[info.id] = info
        self._persist(info)
        if not background:  # dev servers run for hours: they must not take the slots of short commands
            await self._sem.acquire()
        kwargs: dict = {}
        if sys.platform == "win32":
            kwargs["creationflags"] = 0x00000200 | 0x08000000  # NEW_PROCESS_GROUP | CREATE_NO_WINDOW
        else:
            kwargs["start_new_session"] = True
        try:
            if sys.platform == "win32" and len(argv) == 5 and [a.lower() for a in argv[:4]] == ["cmd", "/d", "/s", "/c"]:
                # cmd reads its own command line: passed as a list, Python escaped the command's quotes as \" (C
                # runtime style), which cmd does not know - `adb install -r "app\x.apk"` reached adb with the quotes
                # ("filename doesn't end .apk"). The line goes to cmd exactly as written.
                info.proc = await asyncio.create_subprocess_shell(
                    argv[4], cwd=cwd, env=env, stdin=asyncio.subprocess.DEVNULL,
                    stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE, **kwargs)
            else:
                info.proc = await asyncio.create_subprocess_exec(
                    *argv, cwd=cwd, env=env, stdin=asyncio.subprocess.DEVNULL,
                    stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE, **kwargs)
        except Exception as e:
            if not background:
                self._sem.release()
            info.state, info.exit_code = "failed", -1
            info.tail.append(f"[spawn error] {e}")
            self._persist(info)
            self._emit(info, "exit", state=info.state, exit_code=-1, error=str(e))
            info.done.set()
            return info
        info.pid, info.state = info.proc.pid, "running"
        self._persist(info)
        self._emit(info, "started", argv=argv, pid=info.pid, cwd=cwd, label=info.label, background=info.background)
        task = asyncio.create_task(self._supervise(info, timeout))
        self._tasks.add(task)  # a reference until it ends (an unreferenced task can be collected mid-flight)
        task.add_done_callback(self._tasks.discard)
        return info

    async def _pump(self, info: ProcInfo, stream: asyncio.StreamReader, name: str) -> None:
        buf = b""
        while chunk := await stream.read(4096):
            buf += chunk
            *lines, buf = buf.split(b"\n")
            for line in lines:
                self._line(info, name, _decode(line).rstrip("\r"))
            if len(buf) > 65536:  # progress bars redraw with \r and never end a line: keep only the latest frame
                self._line(info, name, _decode(buf.rsplit(b"\r", 1)[-1][-4000:]))
                buf = b""
        if buf:
            self._line(info, name, _decode(buf))

    def _line(self, info: ProcInfo, name: str, line: str) -> None:
        info.last_output = time.monotonic()
        info.tail.append(f"[stderr] {line}" if name == "stderr" else line)
        self._emit(info, "log", stream=name, line=line)

    async def _supervise(self, info: ProcInfo, timeout: float | None) -> None:
        p = info.proc
        assert p and p.stdout and p.stderr
        pumps = asyncio.gather(self._pump(info, p.stdout, "stdout"), self._pump(info, p.stderr, "stderr"))
        try:
            # Waited in slices: a command moved to the background meanwhile (detach: a server started from a
            # script) is no longer bound by the command timeout - it was killed at 300 s right after being handed
            # to the model as a running server. Background processes end with stop or the server TTL.
            deadline = time.monotonic() + timeout if timeout else None
            while True:
                left = None if deadline is None or info.background else deadline - time.monotonic()
                if left is not None and left <= 0:
                    raise asyncio.TimeoutError
                try:
                    await asyncio.wait_for(asyncio.shield(p.wait()), min(left, 5) if left is not None else 5)
                    break
                except asyncio.TimeoutError:
                    continue
        except asyncio.TimeoutError:
            info.state = "timed_out"
            await self._kill_tree(info)
            try:
                await asyncio.wait_for(p.wait(), 20)
            except asyncio.TimeoutError:
                info.tail.append("[could not be stopped: the process did not exit]")
        # A child left running in the background (`ruflo daemon start`, `npm start &`, a service) inherits the pipes and
        # holds them open: the command was over, yet every such run waited the full 10 s. Wait only while output still
        # comes (the last lines after exit), at most 10 s.
        end = time.monotonic() + 10
        while not pumps.done() and time.monotonic() < end:
            try:
                await asyncio.wait_for(asyncio.shield(pumps), 0.4)
            except asyncio.TimeoutError:
                if time.monotonic() - (info.last_output or 0) > 1.2:
                    break
        if not pumps.done():
            pumps.cancel()  # the pipe of a still-running descendant: stop reading it
            await asyncio.wait({pumps}, timeout=1)
        if pumps.done() and not pumps.cancelled():
            pumps.exception()  # retrieved, so asyncio logs nothing
        info.exit_code = p.returncode
        if info.cancel_requested:
            info.state = "cancelled"
        elif info.state == "running":
            info.state = "exited" if p.returncode == 0 else "failed"
        if not info.background:
            self._sem.release()
        self._persist(info)
        self._emit(info, "exit", state=info.state, exit_code=info.exit_code)
        info.done.set()

    def detach(self, info: ProcInfo) -> None:
        """A foreground command that turned out to run on (a server started from a script, a watcher): it becomes a
        background process (its slot is freed, it is stopped with its task's servers) instead of blocking the task."""
        if info.background or info.state != "running":
            return
        info.background = True
        if self._sem is not None:
            self._sem.release()
        self._emit(info, "state", state="running", background=True)

    async def _kill_tree(self, info: ProcInfo) -> None:
        p = info.proc
        if not p or p.returncode is not None:
            return
        if sys.platform == "win32":
            killer = await asyncio.create_subprocess_exec(
                "taskkill", "/T", "/F", "/PID", str(p.pid),
                stdout=asyncio.subprocess.DEVNULL, stderr=asyncio.subprocess.DEVNULL)
            await killer.wait()
        else:
            try:
                os.killpg(p.pid, signal.SIGTERM)
                await asyncio.wait_for(p.wait(), 5)
            except (asyncio.TimeoutError, ProcessLookupError):
                try:
                    os.killpg(p.pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass

    async def stop(self, proc_id: str) -> bool:
        info = self.procs.get(proc_id)
        if not info or info.state != "running":
            return False
        info.cancel_requested = True
        info.state = "cancelling"
        self._emit(info, "state", state="cancelling")
        await self._kill_tree(info)
        try:
            # A process that cannot be killed (access denied, a zombie tree) must not hold up whoever stops it: the
            # task that owns it would never finish and its chat would stay "working" for ever.
            await asyncio.wait_for(info.done.wait(), 20)
        except asyncio.TimeoutError:
            info.state = "failed"
            info.tail.append("[could not be stopped: the process did not exit]")
            self._persist(info)
            self._emit(info, "exit", state=info.state, exit_code=info.exit_code)
            info.done.set()
        return True

    def _owned(self, prefix: str) -> list[ProcInfo]:
        return [p for p in self.procs.values() if p.background and p.state == "running" and p.owner.startswith(prefix)]

    def hold(self, prefix: str) -> None:
        """A new task of the chat is running: its servers stay up while it works (the countdown pauses)."""
        for p in self._owned(prefix):
            if p.expires_at is not None:
                p.expires_at = None
                self._emit(p, "state", state=p.state, expires_at=None)

    def expire(self, prefix: str, seconds: float) -> list[ProcInfo]:
        """Safety net: servers an agent started and did not stop are stopped `seconds` after its task ended (a dev
        server on localhost:8000 kept running for hours). Returns the processes that got a countdown."""
        out = self._owned(prefix)
        for p in out:
            p.expires_at = time.time() + seconds
            self._emit(p, "state", state=p.state, expires_at=p.expires_at)
            if not p.expiry_task or p.expiry_task.done():
                p.expiry_task = asyncio.create_task(self._expire(p))
        return out

    async def _expire(self, info: ProcInfo) -> None:
        while info.state == "running":
            if info.expires_at is not None and time.time() >= info.expires_at:
                info.tail.append("[stopped automatically: the task that started it ended and it was not stopped]")
                await self.stop(info.id)
                return
            await asyncio.sleep(max(1.0, min(15.0, (info.expires_at or time.time() + 15) - time.time())))

    async def stop_owner(self, owner: str) -> None:
        await asyncio.gather(*(self.stop(i.id) for i in list(self.procs.values())
                               if i.owner == owner and i.state == "running"))

    async def shutdown(self) -> None:
        await asyncio.gather(*(self.stop(i) for i, p in list(self.procs.items()) if p.state == "running"))

    def list(self) -> list[dict]:
        return [p.public() for p in self.procs.values()]


manager = ProcessManager()
