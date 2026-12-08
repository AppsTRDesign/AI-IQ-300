"""run / start: the exit code, error text inside a run that exited 0, and a run that never finished.

A server started with `start` is meant to keep running: that is not "unfinished". Error text in an exit-0 run is a
warning (some programs print a handled traceback), never a pass with nothing said."""
from __future__ import annotations

import re

from .core import Finding, Result

EXIT = re.compile(r"\bexit_code=(-?\d+)")
RUNNING = re.compile(r"\bstate=running\b|\(still running\)|\bstill running in the background\b", re.I)
# Text that means a program crashed or reported a failure, whatever the exit code says
ERROR_TEXT = re.compile(
    r"Traceback \(most recent call last\)|^npm ERR!|^PHP (?:Fatal|Parse) error|^Fatal error:|Uncaught \w*(?:Error|Exception)"
    r"|^panic: |Segmentation fault|^Unhandled exception|^error TS\d+|^error\[E\d+\]|Exception in thread \"",
    re.M)
# A Python http.server (socketserver) prints this block when the browser closes the connection mid-response (a reload,
# a closed tab): WinError 10053 / 10054, a broken pipe. The server keeps serving; it is not the program failing. Only
# a block whose last line is one of these is dropped - a real error in another block is still found.
CLIENT_ABORT = re.compile(
    r"^-{20,}\r?\nException (?:occurred during processing of request|in thread)[^\n]*\n"
    r"(?:(?!-{20,}\r?\n)[^\n]*\n)*?"
    r"(?:ConnectionAbortedError|ConnectionResetError|BrokenPipeError)\b[^\n]*\r?\n-{20,}$", re.M)


def verify(command: str, ok: bool, output: str, background: bool = False) -> Result:
    out = CLIENT_ABORT.sub("(a client closed its connection)", output or "")
    target = (command or "").strip()[:120]
    m = EXIT.search(out)
    code = int(m.group(1)) if m else None
    facts = {"exit_code": code}
    if not ok:
        return Result.of("execution", [Finding("RUN_FAILED", "error", "exit code 0", str(code if code is not None
                                                                                            else "failed"),
                                               f"the command failed (exit code {code})" if code is not None
                                               else "the command failed")], facts=facts, target=target)
    findings, checked, not_checked = [], [], []
    if RUNNING.search(out) and not background:
        findings.append(Finding("RUN_NOT_FINISHED", "unverified", "a finished run", "still running",
                                "the command has not finished: its result is not known yet", repairable=False))
        not_checked.append("result (still running)")
    elif code is not None:
        checked.append(f"exit code {code}")
    if (e := ERROR_TEXT.search(out)) and (code in (0, None)):
        line = out[e.start():].splitlines()[0][:160]
        findings.append(Finding("RUN_ERROR_TEXT", "warning", "no error in the output", line,
                                f"the run exited 0 but its output shows an error: {line}"))
    return Result.of("execution", findings, facts=facts, checked=checked, not_checked=not_checked, target=target)
