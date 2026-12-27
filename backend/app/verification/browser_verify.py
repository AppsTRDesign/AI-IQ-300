"""Browser tools: the page report the browser layer adds to every result (new console errors, failed requests,
the HTTP status of the page) read as findings. A page that did not open is FAILED."""
from __future__ import annotations

import re

from .core import Finding, Result

CONSOLE = re.compile(r"\[(\d+) new console error/warning: ([^\]\n]*)\]")
FAILED_REQ = re.compile(r"\[(\d+) failed request\(s\): ([^\]\n]*)\]")
HTTP_STATUS = re.compile(r"^(?:Opened|Loaded|Navigated to)\b[^\n]*\((?:HTTP )?([45]\d\d)\)", re.M)


def verify(tool: str, ok: bool, output: str) -> Result:
    out = output or ""
    if not ok and "action WORKED" in out:
        # the element left the page after the model's own delete / close click: the expected result (both engines
        # add this note), not a broken page
        return Result.of("browser", [], checked=["page report"], target=tool)
    if not ok:
        rows = [x.strip() for x in out.strip().splitlines()]
        # of a batch the step that stopped it, not the first one, which had worked ("failed: 1. navigate: opened ...")
        line = next((x for x in rows if x.startswith("stopped:")), rows[0] if rows else "failed")[:200]
        return Result.of("browser", [Finding("BROWSER_FAILED", "error", "the page / action worked", line,
                                             f"{tool} failed: {line}")], target=tool)
    findings = []
    for n, txt in CONSOLE.findall(out):
        findings.append(Finding("BROWSER_CONSOLE_ERROR", "warning", "no console errors", f"{n}: {txt[:160]}",
                                f"the page logged {n} console error(s)/warning(s): {txt[:160]}"))
    for n, txt in FAILED_REQ.findall(out):
        findings.append(Finding("BROWSER_REQUEST_FAILED", "warning", "no failed requests", f"{n}: {txt[:160]}",
                                f"{n} request(s) of the page failed: {txt[:160]}"))
    if m := HTTP_STATUS.search(out):
        findings.append(Finding("BROWSER_HTTP_ERROR", "warning", "HTTP 200", m.group(1),
                                f"the page answered HTTP {m.group(1)}"))
    return Result.of("browser", findings, checked=["page report"], target=tool)
