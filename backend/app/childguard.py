"""Helper processes that must not outlive the app (2026-12-17).

A Cloudflare tunnel started by the app stayed alive whenever the app ended without its own shutdown running: the
console window closed, a newer AI IQ 300 closing the older one, a crash. Every start then added one more tunnel
(three cloudflared processes for one app, each with an address nobody showed any more).

tie(pid): on Windows the process joins a job object that the system closes when this process ends in any way, and
the job's members end with it (JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE). Elsewhere a no-op: there the app's own shutdown
and orphans() below do the work.
orphans(argv_tail): processes left by an AI IQ 300 that is gone - the same command line ending, and the process that
started them no longer alive. Picked by PID and exact arguments only, so nothing the user runs by hand is touched."""
from __future__ import annotations

import sys

_JOB = None


def _job():
    global _JOB
    if _JOB is not None or sys.platform != "win32":
        return _JOB
    import ctypes
    from ctypes import wintypes

    class _Basic(ctypes.Structure):
        _fields_ = [("PerProcessUserTimeLimit", ctypes.c_int64), ("PerJobUserTimeLimit", ctypes.c_int64),
                    ("LimitFlags", wintypes.DWORD), ("MinimumWorkingSetSize", ctypes.c_size_t),
                    ("MaximumWorkingSetSize", ctypes.c_size_t), ("ActiveProcessLimit", wintypes.DWORD),
                    ("Affinity", ctypes.c_size_t), ("PriorityClass", wintypes.DWORD),
                    ("SchedulingClass", wintypes.DWORD)]

    class _Io(ctypes.Structure):
        _fields_ = [(n, ctypes.c_uint64) for n in ("ReadOperationCount", "WriteOperationCount", "OtherOperationCount",
                                                   "ReadTransferCount", "WriteTransferCount", "OtherTransferCount")]

    class _Extended(ctypes.Structure):
        _fields_ = [("BasicLimitInformation", _Basic), ("IoInfo", _Io), ("ProcessMemoryLimit", ctypes.c_size_t),
                    ("JobMemoryLimit", ctypes.c_size_t), ("PeakProcessMemoryUsed", ctypes.c_size_t),
                    ("PeakJobMemoryUsed", ctypes.c_size_t)]

    k32 = ctypes.WinDLL("kernel32", use_last_error=True)
    k32.CreateJobObjectW.restype = wintypes.HANDLE
    job = k32.CreateJobObjectW(None, None)
    if not job:
        _JOB = 0
        return _JOB
    info = _Extended()
    info.BasicLimitInformation.LimitFlags = 0x2000  # JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE
    ok = k32.SetInformationJobObject(wintypes.HANDLE(job), 9, ctypes.byref(info), ctypes.sizeof(info))  # Extended
    _JOB = job if ok else 0
    return _JOB


def tie(pid: int) -> bool:
    """The process ends when this app ends (Windows). False when it could not be tied (it is then left as before)."""
    if sys.platform != "win32" or not pid:
        return False
    try:
        import ctypes
        from ctypes import wintypes
        job = _job()
        if not job:
            return False
        k32 = ctypes.WinDLL("kernel32", use_last_error=True)
        k32.OpenProcess.restype = wintypes.HANDLE
        h = k32.OpenProcess(0x0001 | 0x0100, False, int(pid))  # PROCESS_TERMINATE | PROCESS_SET_QUOTA
        if not h:
            return False
        try:
            return bool(k32.AssignProcessToJobObject(wintypes.HANDLE(job), wintypes.HANDLE(h)))
        finally:
            k32.CloseHandle(wintypes.HANDLE(h))
    except Exception:  # noqa: BLE001 - never stops the helper from running
        return False


def orphans(exe_name: str, argv_tail: list[str]) -> list[int]:
    """PIDs of `exe_name` processes whose arguments end with argv_tail and whose parent process is gone."""
    try:
        import psutil
    except ImportError:
        return []
    out = []
    want = [a.lower() for a in argv_tail]
    for p in psutil.process_iter(["pid", "name", "ppid", "cmdline", "create_time"]):
        try:
            info = p.info
            if (info["name"] or "").lower() != exe_name.lower():
                continue
            args = [a.lower() for a in (info["cmdline"] or [])[1:]]
            if args[-len(want):] != want:
                continue
            ppid = info["ppid"]
            parent = psutil.Process(ppid) if ppid and psutil.pid_exists(ppid) else None
            # a parent PID reused by an unrelated, younger process is not the parent any more
            if parent is not None and parent.create_time() <= info["create_time"]:
                continue
            out.append(info["pid"])
        except (psutil.Error, OSError, TypeError):
            continue
    return out


def end(pids: list[int]) -> int:
    """Ends the given processes (terminate, then kill after 3 s). Returns how many ended."""
    try:
        import psutil
    except ImportError:
        return 0
    procs = []
    for pid in pids:
        try:
            pr = psutil.Process(pid)
            pr.terminate()
            procs.append(pr)
        except psutil.Error:
            continue
    gone, alive = psutil.wait_procs(procs, timeout=3)
    for pr in alive:
        try:
            pr.kill()
        except psutil.Error:
            pass
    return len(procs)
