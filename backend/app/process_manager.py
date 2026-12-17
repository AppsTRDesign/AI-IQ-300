"""Background process supervisor: argv-based spawn, concurrent stdout/stderr streaming, tree kill."""
from __future__ import annotations

import asyncio
import json
import re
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
        pass
    # A UTF-8 line with one broken sequence (a character cut at a chunk edge, a progress-bar frame cut at 4000 bytes)
    # is still UTF-8: decoding the whole line in the OEM page turned every Turkish letter in it into mojibake
    # ("Ã§"). Only lines with no valid multi-byte UTF-8 at all are a console code page.
    loose = line.decode("utf-8", errors="replace")
    bad = loose.count("�")
    if bad <= 2 and any(ord(ch) > 127 and ch != "�" for ch in loose):
        return loose
    return line.decode(LEGACY, errors="replace")

def disk_limits(path: str) -> tuple[int, int]:
    """(free-space floor, growth limit) in bytes for commands writing on the drive of `path`. The floor scales with
    the drive (5 %, between 2 and 10 GB); the growth limit is a setting (limits.command_disk_gb, default 20 GB). The
    big test of 2026-12-08: a model's release script zipped dist/ into itself, 71 GB, until the drive was full."""
    import shutil
    try:
        total = shutil.disk_usage(path).total
    except OSError:
        return 0, 0
    floor = int(min(10 * 2**30, max(2 * 2**30, total * 0.05)))
    try:
        from .config import load_settings
        gb = float(((load_settings().get("limits") or {}).get("command_disk_gb")) or 20)
    except Exception:  # noqa: BLE001
        gb = 20.0
    return floor, int(gb * 2**30)


def _free(path: str) -> int | None:
    import shutil
    try:
        return shutil.disk_usage(path).free
    except OSError:
        return None


def tree_bytes(path: str, max_entries: int = 30000, max_seconds: float = 0.6) -> int | None:
    """Bytes under a folder (a running command's working folder), or None when it is too big to count quickly. Used to
    see a silent command still writing: on Windows a file being written (git's pack while cloning) grows on disk but
    the drive's free space does not drop until it is closed (measured 2026-12-12: 80 s, 39 MB written, free space
    unchanged)."""
    total, seen, end, stack = 0, 0, time.monotonic() + max_seconds, [path]
    while stack:
        try:
            with os.scandir(stack.pop()) as it:
                for e in it:
                    seen += 1
                    if seen > max_entries or time.monotonic() > end:
                        return None
                    try:
                        if e.is_dir(follow_symlinks=False):
                            stack.append(e.path)
                        elif e.is_file(follow_symlinks=False):
                            # os.stat, not e.stat(): on Windows the directory entry keeps the size a file had when it
                            # was opened, so a file being written (git's pack) showed 27 KB instead of 32 MB
                            total += os.stat(e.path).st_size
                    except OSError:
                        pass
        except OSError:
            pass
    return total


def disk_breach(cwd: str, start_free: int | None) -> str:
    """Why a running command must stop for disk space ("" while it may go on)."""
    free = _free(cwd)
    if free is None or start_free is None:
        return ""
    floor, growth = disk_limits(cwd)
    if floor and free < floor:
        return (f"the drive has only {free / 2**30:.1f} GB free (floor {floor / 2**30:.1f} GB); the command was "
                "stopped before the disk filled up")
    if growth and start_free - free > growth:
        return (f"the command wrote {(start_free - free) / 2**30:.1f} GB (limit {growth / 2**30:.0f} GB): a file is "
                "probably growing without end (an archive that packs itself, a log loop); it was stopped")
    return ""


MAX_CONCURRENT = 8
TAIL_LINES = 400
JOB_MAX_HOURS = 6  # a background job (download, install) is stopped after this long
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
    lifetime: str = "task"
    background: bool = False
    started_mono: float = field(default_factory=time.monotonic)
    last_output: float = 0.0  # monotonic time of the latest output line
    expires_at: float | None = None  # wall time when an agent-started server is stopped automatically
    expiry_task: asyncio.Task | None = None
    label: str = ""  # the command as typed (argv ends in a temp script for PowerShell, useless as a name)
    # Background jobs (2026-12-13): a command that keeps working (a download, an install) - its progress line (the
    # latest frame of a bar redrawn with \r), the percent read from it, and whether its task wants to be woken when
    # it ends.
    job: bool = False
    progress: str = ""
    pct: float | None = None
    meter: dict = field(default_factory=dict)  # read from the progress line: done / total bytes, speed, time left
    notify: bool = False
    keep_for: float | None = None  # the model asked for more time than the app's command limit: a job until then
    _progress_sent: float = 0.0

    def public(self) -> dict:
        return {"id": self.id, "argv": self.argv, "cwd": self.cwd, "owner": self.owner, "state": self.state,
                "pid": self.pid, "exit_code": self.exit_code, "started": self.started, "expires_at": self.expires_at,
                "label": self.label, "background": self.background, "job": self.job, "progress": self.progress,
                "pct": self.pct, "meter": self.meter}


# Terminal control sequences (colours, cursor moves, spinners redrawn in place): stripped from every stored line -
# `ollama create` sent "\x1b[?2026h\x1b[?25l\x1b[1G gathering model components ⠋" hundreds of times into a step.
_ANSI = re.compile(r"\x1b\[[0-?]*[ -/]*[@-~]|\x1b\][^\x07\x1b]*(?:\x07|\x1b\\)|\x1b[@-Z\\-_]")
_SPIN = re.compile(r"[\u2800-\u28ff|/\\\-]+\s*$")  # a spinner frame at the end of a line
_PCT = re.compile(r"(?<![\d.])(\d{1,3}(?:[.,]\d+)?)\s?%")


def clean_line(line: str) -> str:
    return _ANSI.sub("", line).replace("\x1b", "").rstrip()


def _shape(line: str) -> str:
    """A line with its numbers and spinner removed: two lines of the same shape are frames of one progress display."""
    return re.sub(r"\d+(?:[.,]\d+)?", "#", _SPIN.sub("", line)).strip()


# curl's meter has no % sign: "  45 4120M   45 1876M    0     0  12.3M      0  0:05:34 ..." (first column: % of total)
_CURL = re.compile(r"^\s*(\d{1,3})\s+[\d.]+[kMGTP]?\s+\d{1,3}\s+[\d.]+[kMGTP]?\s+\d{1,3}\s+[\d.]+[kMGTP]?\s+[\d.]+[kMGTP]?\s")
# "1.2/4.1 MB", "120 MB / 4.1 GB" (pip, huggingface, many downloaders)
_OF = re.compile(r"([\d.]+)\s*([kKMGT]i?B)?\s*/\s*([\d.]+)\s*([kKMGT]i?B)")
_UNIT = {"k": 1e3, "K": 1e3, "M": 1e6, "G": 1e9, "T": 1e12}


def read_pct(text: str) -> float | None:
    """How far a progress line is, 0-100: its last "45%", curl's first meter column, or "1.2/4.1 MB"."""
    text = text or ""
    found = [float(m.replace(",", ".")) for m in _PCT.findall(text)]
    if found and 0 <= found[-1] <= 100:
        return found[-1]
    if m := _CURL.match(text):
        return float(m.group(1)) if int(m.group(1)) <= 100 else None
    if m := _OF.search(text):
        try:
            done = float(m.group(1)) * _UNIT.get((m.group(2) or m.group(4))[0], 1)
            total = float(m.group(3)) * _UNIT.get(m.group(4)[0], 1)
            return round(100 * done / total, 1) if 0 < total and done <= total else None
        except ValueError:
            return None
    return None


# The figures of a progress line, so the app shows them plainly ("7.4 / 24 MB · 64 KB/s · 4:16 left") instead of a
# tool's raw columns. curl's meter (sizes in 1024 steps): % Total % Received % Xferd Dload Upload Total Spent Left Speed.
_CURL_FULL = re.compile(r"^\s*(\d{1,3})\s+([\d.]+[kMGTP]?)\s+\d{1,3}\s+([\d.]+[kMGTP]?)\s+\d{1,3}\s+[\d.]+[kMGTP]?\s+"
                        r"([\d.]+[kMGTP]?)\s+[\d.]+[kMGTP]?\s+([\d:-]+)\s+([\d:-]+)\s+([\d:-]+)\s+([\d.]+[kMGTP]?)")
_SPEED = re.compile(r"([\d.,]+)\s*([kKMGT]i?B|B)/s", re.I)
_ETA = re.compile(r"\b(?:eta|left|remaining|kalan)[:\s]+((?:\d+:)?\d+:\d+|(?:\d+h\s*)?(?:\d+m\s*)?\d+s)", re.I)


def _bytes(num: str, unit: str = "", step: float = 1000) -> float | None:
    try:
        value = float(num.replace(",", "."))
    except ValueError:
        return None
    unit = (unit or "").strip()
    power = "kMGTP".find(unit[:1].replace("K", "k")) + 1 if unit[:1] and unit[:1] in "kKMGTP" else 0
    if "i" in unit:
        step = 1024
    return value * step ** power


def _secs(text: str) -> float | None:
    text = (text or "").strip()
    if not text or "-" in text:
        return None
    if ":" in text:
        parts = [int(x) for x in text.split(":")]
        out = 0
        for x in parts:
            out = out * 60 + x
        return float(out)
    m = re.fullmatch(r"(?:(\d+)h\s*)?(?:(\d+)m\s*)?(\d+)s", text)
    return float(int(m.group(1) or 0) * 3600 + int(m.group(2) or 0) * 60 + int(m.group(3))) if m else None


def read_meter(text: str) -> dict:
    """done / total (bytes), speed (bytes a second) and left (seconds) of a progress line, the ones it has."""
    text = text or ""
    if m := _CURL_FULL.match(text):
        size = lambda v: _bytes(v[:-1] if v[-1:].isalpha() else v, v[-1:] if v[-1:].isalpha() else "", 1024)  # noqa: E731
        out = {"total": size(m.group(2)), "done": size(m.group(3)), "speed": size(m.group(8)) or size(m.group(4)),
               "left": _secs(m.group(7))}
        return {k: v for k, v in out.items() if v is not None}
    out = {}
    if m := _OF.search(text):
        total = _bytes(m.group(3), m.group(4))
        done = _bytes(m.group(1), m.group(2) or m.group(4))
        if total and done is not None and done <= total:
            out.update(done=done, total=total)
    if m := _SPEED.search(text):
        if (speed := _bytes(m.group(1), m.group(2))) is not None:
            out["speed"] = speed
    if m := _ETA.search(text):
        if (left := _secs(m.group(1))) is not None:
            out["left"] = left
    return out


class ProcessManager:
    def __init__(self) -> None:
        self.procs: dict[str, ProcInfo] = {}
        self._tasks: set[asyncio.Task] = set()
        self._sem: asyncio.Semaphore | None = None
        self.exit_hooks: list = []  # called with each process that ended on its own (agents.jobs wakes chats)

    def _emit(self, info: ProcInfo, type_: str, **payload) -> None:
        bus.publish("process", type_, {"process_id": info.id, "owner": info.owner, **payload})

    def _persist(self, info: ProcInfo) -> None:
        db.execute(
            "INSERT OR REPLACE INTO processes(id,pid,argv,cwd,state,exit_code,started,ended,owner) VALUES(?,?,?,?,?,?,?,?,?)",
            (info.id, info.pid, json.dumps(info.argv), info.cwd, info.state, info.exit_code, info.started,
             time.time() if info.state in TERMINAL else None, info.owner),
        )

    async def start(self, argv: list[str], cwd: str, env: dict[str, str], owner: str = "user",
                    timeout: float | None = None, background: bool = False, label: str = "",
                    hard_timeout: float | None = None, keep_for: float | None = None,
                    line_fn=None) -> ProcInfo:
        """line_fn: turns each stdout line into the text shown and kept (None or "" drops it) - a program that
        writes JSON events (a subscription CLI sub-agent) shows its readable part and keeps the rest itself."""
        self._sem = self._sem or asyncio.Semaphore(MAX_CONCURRENT)
        info = ProcInfo(id=uuid.uuid4().hex[:12], argv=argv, cwd=cwd, owner=owner, background=background,
                        label=" ".join(label.split())[:160])
        info.keep_for = keep_for
        if line_fn:
            info.__dict__["line_fn"] = line_fn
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
        task = asyncio.create_task(self._supervise(info, timeout, hard_timeout))
        self._tasks.add(task)  # a reference until it ends (an unreferenced task can be collected mid-flight)
        task.add_done_callback(self._tasks.discard)
        return info

    async def _pump(self, info: ProcInfo, stream: asyncio.StreamReader, name: str) -> None:
        buf = b""
        while chunk := await stream.read(4096):
            # any output is a sign of work, also a progress bar that redraws with \r and never ends a line: counted
            # only at line ends, curl's download looked silent for 120 s and was handed over as a stuck command
            info.last_output = time.monotonic()
            buf += chunk
            *lines, buf = buf.split(b"\n")
            for line in lines:
                frames = [f for f in _decode(line).split("\r") if f.strip()]
                if frames:  # "50%\r100%\r" ends a line: its last frame is what it says
                    self._line(info, name, frames[-1])
            if b"\r" in buf:  # a frame redrawn in place: the progress line, not a new output line
                *frames, buf = buf.split(b"\r")
                if frame := next((f for f in reversed(frames) if f.strip()), b""):
                    self._progress(info, clean_line(_decode(frame[-4000:])))
            if len(buf) > (2 ** 24 if info.__dict__.get("line_fn") else 65536):
                # a line that never ends: keep only its latest part (a JSON event stream's final result may be long)
                self._line(info, name, _decode(buf[-4000:]))
                buf = b""
        if buf.strip():
            self._line(info, name, _decode(buf))

    def _progress(self, info: ProcInfo, text: str) -> None:
        if not text:
            return
        info.progress = text[-300:]
        if (pct := read_pct(text)) is not None:
            info.pct = pct
        if meter := read_meter(text):
            info.meter = meter
        now = time.monotonic()
        if now - info._progress_sent >= 1:  # at most one UI update a second
            info._progress_sent = now
            self._emit(info, "progress", text=info.progress, pct=info.pct, meter=info.meter)

    def _line(self, info: ProcInfo, name: str, line: str) -> None:
        info.last_output = time.monotonic()
        line = clean_line(line)
        if name == "stdout" and (fn := info.__dict__.get("line_fn")):
            try:
                line = fn(line) or ""
            except Exception:  # noqa: BLE001 - a line it cannot read is shown as it came
                pass
        if not line.strip():
            return
        stored = f"[stderr] {line}" if name == "stderr" else line
        progress = read_pct(line) is not None or bool(re.search(r"[\u2800-\u28ff]", line))
        if progress and info.tail and _shape(info.tail[-1]) == _shape(stored):
            # the next frame of a progress display written as new lines ("copying 4%", "copying 13%"...): it
            # replaces the previous one instead of filling the output with hundreds of copies
            info.tail[-1] = stored
            self._progress(info, line)
            return
        if progress:
            self._progress(info, line)
        info.tail.append(stored)
        self._emit(info, "log", stream=name, line=line)

    async def _supervise(self, info: ProcInfo, timeout: float | None, hard_timeout: float | None = None) -> None:
        p = info.proc
        assert p and p.stdout and p.stderr
        pumps = asyncio.gather(self._pump(info, p.stdout, "stdout"), self._pump(info, p.stderr, "stderr"))
        try:
            # Waited in slices: a command moved to the background meanwhile (detach: a server started from a
            # script) is no longer bound by the command timeout - it was killed at 300 s right after being handed
            # to the model as a running server. Background processes end with stop or the server TTL.
            t0 = time.monotonic()
            deadline = t0 + timeout if timeout else None
            # A time limit the model chose itself (timeout="60") is soft: a command still working when it runs out
            # (new output, or the drive filling as it writes) gets more time, in 15 s steps, up to the app's own
            # command limit. 2026-12-12 (user): `git clone --depth 1` of a 41 MB repository was killed at the model's
            # 60 s while it was writing (it takes ~100 s); git prints no progress into a pipe, so only the disk showed
            # it working. A command that does nothing still ends at the model's limit.
            hard = t0 + hard_timeout if hard_timeout and timeout and hard_timeout > timeout else None
            start_free = _free(info.cwd)
            seen_size = tree_bytes(info.cwd) if hard else None
            while True:
                left = None if deadline is None or info.background else deadline - time.monotonic()
                if left is not None and left <= 0:
                    now = time.monotonic()
                    size = await asyncio.to_thread(tree_bytes, info.cwd) if hard else None
                    working = (now - (info.last_output or 0) < 15 if info.last_output else False) or (
                        size is not None and seen_size is not None and size - seen_size > 256 * 1024)
                    seen_size = size
                    if hard and working and now < hard:
                        deadline = min(hard, now + 15)
                        if not info.__dict__.get("extended"):
                            info.__dict__["extended"] = True
                            info.tail.append(f"[still working after the {int(timeout)} s limit: given more time, "
                                             f"up to {int(hard_timeout)} s]")
                        continue
                    if info.keep_for:
                        # the model gave it longer than the app's limit: it goes on as a background job until then
                        info.tail.append(f"[still running after {int(now - t0)} s: moved to the background; at its "
                                         f"limit of {int(info.keep_for)} s it is stopped only if it no longer works]")
                        self.detach(info)
                        info.expires_at = info.started + info.keep_for
                        continue
                    if working:
                        # still working at the app's command limit (a large download, an install): it goes on as a
                        # background job instead of being killed half done (a 4 GB download died at 300 s otherwise)
                        info.tail.append(f"[still working after {int(now - t0)} s: moved to the background]")
                        self.detach(info)
                        continue
                    raise asyncio.TimeoutError
                try:
                    await asyncio.wait_for(asyncio.shield(p.wait()), min(left, 5) if left is not None else 5)
                    break
                except asyncio.TimeoutError:
                    if why := disk_breach(info.cwd, start_free):
                        info.state = "failed"
                        info.tail.append(f"[stopped: {why}]")
                        await self._kill_tree(info)
                        try:
                            await asyncio.wait_for(p.wait(), 20)
                        except asyncio.TimeoutError:
                            info.tail.append("[could not be stopped: the process did not exit]")
                        break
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
        for hook in self.exit_hooks:
            try:
                hook(info)
            except Exception:  # noqa: BLE001 - a hook never breaks the process manager
                pass

    def detach(self, info: ProcInfo) -> None:
        """A foreground command that turned out to run on (a server started from a script, a watcher): it becomes a
        background process (its slot is freed, it is stopped with its task's servers) instead of blocking the task."""
        if info.background or info.state != "running":
            return
        info.background = True
        # it keeps running after its task (a download stopped at task end left a truncated 1.2 GB of 4 GB file); the
        # chat's Stop and an app shutdown still end it, and JOB_MAX_HOURS caps a job that never ends
        info.lifetime, info.job = "session", True
        info.expires_at = time.time() + JOB_MAX_HOURS * 3600
        if not info.expiry_task or info.expiry_task.done():
            info.expiry_task = asyncio.create_task(self._expire(info))
        if self._sem is not None:
            self._sem.release()
        self._emit(info, "state", state="running", background=True, job=True)

    def adopt(self, pid: int, owner: str, cwd: str, label: str, port: int | None) -> ProcInfo:
        """A server a subscription CLI (Codex, Claude Code, Antigravity) started in the task folder and left running:
        the app did not start it, so it was in no list - it stayed open with nothing to stop it (finding D,
        2026-12-16; "servers do not go away", 2026-12-17). Taken in as a background process of the chat: shown under
        Servers with its address, stopped from there, with the chat's Stop or when the chat is deleted."""
        info = ProcInfo(id=uuid.uuid4().hex[:12], argv=[label], cwd=cwd, owner=owner, state="running", pid=pid,
                        background=True, lifetime="session", label=" ".join(label.split())[:160])
        if port:
            info.tail.append(f"listening on http://localhost:{port}/ (started by the coding agent, taken over by the app)")
        self.procs[info.id] = info
        self._persist(info)
        self._emit(info, "started", argv=info.argv, pid=pid, cwd=cwd, label=info.label, background=True)
        task = asyncio.create_task(self._watch_adopted(info))
        self._tasks.add(task)
        task.add_done_callback(self._tasks.discard)
        return info

    async def _watch_adopted(self, info: ProcInfo) -> None:
        import psutil
        while info.state in ("running", "cancelling"):
            await asyncio.sleep(3)
            try:
                alive = psutil.Process(info.pid).is_running() and psutil.Process(info.pid).status() != psutil.STATUS_ZOMBIE
            except psutil.Error:
                alive = False
            if not alive:
                info.state = "cancelled" if info.cancel_requested else "exited"
                self._persist(info)
                self._emit(info, "exit", state=info.state, exit_code=info.exit_code)
                info.done.set()
                return

    async def _kill_tree(self, info: ProcInfo) -> None:
        p = info.proc
        if p is None and info.pid:  # an adopted process (see adopt): by its PID, with its children
            if sys.platform == "win32":
                killer = await asyncio.create_subprocess_exec(
                    "taskkill", "/T", "/F", "/PID", str(info.pid), creationflags=0x08000000,
                    stdout=asyncio.subprocess.DEVNULL, stderr=asyncio.subprocess.DEVNULL)
                await killer.wait()
            else:
                try:
                    os.kill(info.pid, signal.SIGTERM)
                except ProcessLookupError:
                    pass
            return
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
            if p.job:
                continue
            if p.expires_at is not None:
                p.expires_at = None
                self._emit(p, "state", state=p.state, expires_at=None)

    def expire(self, prefix: str, seconds: float) -> list[ProcInfo]:
        """Safety net: servers an agent started and did not stop are stopped `seconds` after its task ended (a dev
        server on localhost:8000 kept running for hours). Returns the processes that got a countdown."""
        out = [p for p in self._owned(prefix) if not p.job]  # a background job has its own cap (JOB_MAX_HOURS)
        for p in out:
            p.expires_at = time.time() + seconds
            self._emit(p, "state", state=p.state, expires_at=p.expires_at)
            if not p.expiry_task or p.expiry_task.done():
                p.expiry_task = asyncio.create_task(self._expire(p))
        return out

    async def _still_working(self, info: ProcInfo) -> bool:
        """Output in the last 15 s, or its folder grew by 256 KB in 5 s (a download writing its file)."""
        if info.last_output and time.monotonic() - info.last_output < 15:
            return True
        before = await asyncio.to_thread(tree_bytes, info.cwd)
        await asyncio.sleep(5)
        after = await asyncio.to_thread(tree_bytes, info.cwd)
        return before is not None and after is not None and after - before > 256 * 1024

    async def _expire(self, info: ProcInfo) -> None:
        while info.state == "running":
            if info.expires_at is not None and time.time() >= info.expires_at:
                if info.keep_for and info.job and await self._still_working(info):
                    # The model's own time limit (timeout=600) is a guess, like the app's command limit: a download
                    # still writing at 54 % was going to be killed at 600 s with 5 minutes left. Still working, it
                    # goes on as a background job under the job cap instead.
                    info.tail.append(f"[still working at its time limit of {int(info.keep_for)} s: it keeps running "
                                     f"as a background job (up to {JOB_MAX_HOURS} h)]")
                    info.keep_for = None
                    info.expires_at = info.started + JOB_MAX_HOURS * 3600
                    self._emit(info, "state", state=info.state, expires_at=info.expires_at)
                    continue
                info.tail.append(f"[stopped automatically: its time limit of {int(info.keep_for)} s ran out]"
                                 if info.keep_for else
                                 f"[stopped automatically: the background job ran over {JOB_MAX_HOURS} h]" if info.job
                                 else "[stopped automatically: the task that started it ended and it was not stopped]")
                await self.stop(info.id)
                return
            await asyncio.sleep(max(1.0, min(15.0, (info.expires_at or time.time() + 15) - time.time())))

    async def stop_owner(self, owner: str, *, keep_session: bool = False, keep_jobs: bool = False) -> None:
        """Stops what a task started. keep_jobs: a background job (a download, an install) keeps running - Stop on the
        task halts the model, not the job (it is stopped in the Processes panel); "Continue" then goes on with it
        instead of starting it again (user 2026-12-13)."""
        await asyncio.gather(*(self.stop(i.id) for i in list(self.procs.values())
                               if i.owner == owner and i.state == "running"
                               and not (keep_session and i.background and i.lifetime == "session")
                               and not (keep_jobs and i.background and i.job)))

    async def shutdown(self) -> None:
        await asyncio.gather(*(self.stop(i) for i, p in list(self.procs.items()) if p.state == "running"))

    def list(self) -> list[dict]:
        return [p.public() for p in self.procs.values()]

    def tracked_pids(self) -> set[int]:
        """PIDs of the processes the manager still runs (and their children): never strays."""
        out = {p.pid for p in self.procs.values() if p.pid and p.state == "running"}
        try:
            import psutil
            for pid in list(out):
                try:
                    out |= {c.pid for c in psutil.Process(pid).children(recursive=True)}
                except psutil.Error:
                    pass
        except ImportError:
            pass
        return out


def stray_servers(root, since: float, keep: set[int]) -> list[tuple[int, int, str]]:
    """(pid, port, command) of programs listening on a TCP port that were started after `since` and run from or in the
    task folder, outside the manager (`keep`). For servers a coding agent started (see ProcessManager.adopt)."""
    try:
        import psutil
        from pathlib import Path
        base = Path(root).resolve()
    except (ImportError, OSError):
        return []
    try:
        conns = psutil.net_connections(kind="tcp")
    except (psutil.Error, OSError):
        return []
    ports: dict[int, int] = {}
    for c in conns:
        if c.status == psutil.CONN_LISTEN and c.pid and c.laddr:
            ports.setdefault(c.pid, c.laddr.port)
    out = []
    me = os.getpid()
    for pid, port in ports.items():
        if pid in keep or pid == me:
            continue
        try:
            p = psutil.Process(pid)
            if p.create_time() < since - 1:
                continue
            def _in(x) -> bool:
                try:
                    rp = Path(x).resolve()
                    return rp == base or base in rp.parents
                except (OSError, TypeError, ValueError):
                    return False
            if not (_in(p.cwd()) or _in(p.exe())):
                continue
            out.append((pid, port, " ".join(p.cmdline())[:300] or p.name()))
        except (psutil.Error, OSError):
            continue
    return out


def reap_strays(root, since: float, keep: set[int]) -> list[str]:
    """Stop processes a task left behind outside the manager: started after `since`, from a program inside the task
    folder or running in it (a database server the model downloaded and started with Start-Process / `start`, which
    leaves the command's process tree and kept running after the task and the app closed - big test 2026-12-08, B24).
    Processes the manager still tracks (`keep`) are left alone. Returns 'name (pid)' of what was stopped."""
    try:
        import psutil
        from pathlib import Path
        base = Path(root).resolve()
    except (ImportError, OSError):
        return []
    me = os.getpid()
    stopped = []
    for proc in psutil.process_iter(["pid", "name", "exe", "cwd", "create_time"]):
        try:
            i = proc.info
            if i["pid"] in keep or i["pid"] == me or (i.get("create_time") or 0) < since - 1:
                continue
            def _in(p) -> bool:
                try:
                    rp = Path(p).resolve()
                    return rp == base or base in rp.parents
                except (OSError, TypeError, ValueError):
                    return False
            # a program inside the folder (downloaded and started by the task), or one working in the folder whose
            # starter is gone (detached by Start-Process / `start`); a terminal the user opened there has a living
            # parent and is left alone
            if not (_in(i.get("exe")) or (_in(i.get("cwd")) and not psutil.pid_exists(proc.ppid()))):
                continue
            proc.kill()
            stopped.append(f"{i.get('name')} ({i['pid']})")
        except Exception:  # noqa: BLE001 - gone, or not ours to stop (access denied)
            continue
    return stopped


manager = ProcessManager()
