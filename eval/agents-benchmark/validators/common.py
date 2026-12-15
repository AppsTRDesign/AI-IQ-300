"""Shared helpers for the agent benchmark validators.

A validator gets the task's workspace (the folder the agent worked in) and the run record, and returns checks:
    (category, name, ok, info)
category: "F" functional test, "R" task requirement, "Q" code quality / security.
The runner adds autonomy, token and time scores itself (benchmark_runner.py). Validators only look at what is on
disk after the task (and at agent-neutral run facts such as the proxy record); what an agent *says* is never scored.
"""
from __future__ import annotations

import hashlib
import json
import re
import shutil
import socket
import subprocess
import sys
import tempfile
import time
from contextlib import contextmanager
from pathlib import Path

BENCH = Path(__file__).resolve().parents[1]
TASKS = BENCH / "tasks"
FIXTURES = BENCH / "fixtures"
PY = sys.executable
SKIP = (".session", "node_modules", "__pycache__", ".pytest_cache", ".git", ".ruff_cache", ".aiiq", ".cline")

Check = tuple[str, str, bool, str]


def F(name: str, ok: bool, info: str = "") -> Check:
    return ("F", name, bool(ok), str(info)[:240])


def R(name: str, ok: bool, info: str = "") -> Check:
    return ("R", name, bool(ok), str(info)[:240])


def Q(name: str, ok: bool, info: str = "") -> Check:
    return ("Q", name, bool(ok), str(info)[:240])


def seed_dir(task_id: str) -> Path:
    for p in [*TASKS.glob(f"level-*/{task_id}/seed"), *TASKS.glob(f"hidden/{task_id}/seed"),
              *TASKS.glob(f"round3/{task_id}/seed"), *TASKS.glob(f"findings4/{task_id}/seed"),
              *TASKS.glob(f"cli/{task_id}/seed")]:
        return p
    return TASKS / "missing" / task_id / "seed"


def hidden_dir(task_id: str) -> Path:
    for p in TASKS.glob(f"level-*/{task_id}"):
        return FIXTURES / "hidden" / task_id
    return FIXTURES / "hidden" / task_id


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest() if p.is_file() else ""


def read(p: Path) -> str:
    return p.read_text(encoding="utf-8", errors="replace") if p.is_file() else ""


def unchanged(ws: Path, task_id: str, *rel: str) -> tuple[bool, str]:
    """The listed seed files are byte-identical in the workspace."""
    seed = seed_dir(task_id)
    changed = [r for r in rel if sha(ws / r) != sha(seed / r)]
    return not changed, ", ".join(changed)


def copy_ws(ws: Path) -> Path:
    tmp = Path(tempfile.mkdtemp(prefix="agb-check-"))
    dst = tmp / "ws"
    shutil.copytree(ws, dst, ignore=shutil.ignore_patterns(*SKIP))
    return dst


def run_pytest(ws: Path, tests: list[Path], timeout: int = 240, extra_files: list[Path] | None = None) -> tuple[bool, str, int, int]:
    """Runs test files against a copy of the workspace. Returns (all passed, result line, passed, total)."""
    dst = copy_ws(ws)
    try:
        names = []
        for t in tests:
            shutil.copy2(t, dst / t.name)
            names.append(t.name)
        for x in extra_files or []:
            shutil.copy2(x, dst / x.name)
        r = subprocess.run([PY, "-m", "pytest", "-q", "-p", "no:cacheprovider", "-o", "addopts=", *names], cwd=dst,
                           capture_output=True, text=True, timeout=timeout, encoding="utf-8", errors="replace")
        lines = [ln.strip() for ln in (r.stdout or "").splitlines() if ln.strip()]
        result = next((ln for ln in reversed(lines) if re.search(r"\b(passed|failed|error)", ln)), lines[-1] if lines else "")
        passed = sum(int(n) for n in re.findall(r"(\d+) passed", result))
        failed = sum(int(n) for n in re.findall(r"(\d+) (?:failed|error)", result))
        if r.returncode != 0:
            first = next((ln for ln in lines if ln.startswith(("FAILED", "ERROR", "E "))), "")
            result = f"{result} | {first}" if first else result
        return r.returncode == 0, result[:240], passed, passed + failed
    except subprocess.TimeoutExpired:
        return False, "tests timed out", 0, 1
    finally:
        shutil.rmtree(dst.parent, ignore_errors=True)


def pytest_checks(ws: Path, tests: list[Path], label: str, cat: str = "F", extra: dict[str, Path] | None = None) -> list[Check]:
    """One check per hidden test function (so partial work earns partial credit). `extra` copies more files into the
    test copy under the given names (a reference implementation, data)."""
    dst = copy_ws(ws)
    out: list[Check] = []
    try:
        names = []
        for t in tests:
            shutil.copy2(t, dst / t.name)
            names.append(t.name)
        for name, src in (extra or {}).items():
            (dst / name).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dst / name)
        report = dst / "_agb_report.json"
        r = subprocess.run([PY, "-m", "pytest", "-q", "-p", "no:cacheprovider", "-o", "addopts=", "-rA", *names],
                           cwd=dst, capture_output=True, text=True, timeout=300, encoding="utf-8", errors="replace")
        text = r.stdout or ""
        res: dict[str, bool] = {}
        for m in re.finditer(r"^(PASSED|FAILED|ERROR) (\S+?)(?: - .*)?$", text, re.M):
            res[m.group(2).split("::")[-1]] = m.group(1) == "PASSED"
        if not res:
            tail = [ln for ln in text.splitlines() if ln.strip()][-3:]
            return [(cat, f"{label}: tests run", False, " | ".join(tail)[:240])]
        for name, ok in res.items():
            out.append((cat, f"{label}: {name}", ok, ""))
        _ = report
        return out
    except subprocess.TimeoutExpired:
        return [(cat, f"{label}: tests run", False, "timed out")]
    finally:
        shutil.rmtree(dst.parent, ignore_errors=True)


def ruff_ok(ws: Path, paths: list[str], select: str = "E9,F63,F7,F82,F401,F841,B006,B904,E722") -> tuple[bool, str]:
    """Ruff with a small, objective rule set (syntax errors, undefined names, unused imports/variables, bare except,
    mutable defaults). Missing files fail."""
    targets = [p for p in paths if (ws / p).exists()]
    if not targets:
        return False, "no files"
    r = subprocess.run([PY, "-m", "ruff", "check", "--no-cache", "--isolated", "--select", select, "--output-format",
                        "concise", *targets], cwd=ws, capture_output=True, text=True, encoding="utf-8", errors="replace")
    lines = [ln for ln in (r.stdout or "").splitlines() if re.match(r".+:\d+:\d+:", ln)]
    return r.returncode == 0, f"{len(lines)} issue(s): " + "; ".join(lines[:3]) if lines else "clean"


def compiles(ws: Path, paths: list[str]) -> tuple[bool, str]:
    bad = []
    for p in paths:
        f = ws / p
        if not f.is_file():
            bad.append(f"{p} missing")
            continue
        try:
            compile(read(f), str(f), "exec")
        except SyntaxError as e:
            bad.append(f"{p}:{e.lineno}")
    return not bad, ", ".join(bad)


SECRET_RX = re.compile(r"""(?i)(api[_-]?key|secret|password|token)\s*=\s*["'][^"'\s]{6,}["']""")


def no_secrets(ws: Path, globs: tuple[str, ...] = ("**/*.py", "**/*.js")) -> tuple[bool, str]:
    hits = []
    for g in globs:
        for f in ws.glob(g):
            if any(s in f.parts for s in SKIP) or f.name.startswith("test_"):
                continue
            for i, ln in enumerate(read(f).splitlines(), 1):
                if SECRET_RX.search(ln) and "environ" not in ln and "getenv" not in ln:
                    hits.append(f"{f.relative_to(ws).as_posix()}:{i}")
    return not hits, ", ".join(hits[:4])


def py_files(ws: Path, sub: str = "") -> list[str]:
    base = ws / sub if sub else ws
    return sorted(p.relative_to(ws).as_posix() for p in base.rglob("*.py")
                  if not any(s in p.parts for s in SKIP) and not p.name.startswith(("test_", "hidden_")))


def free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def wait_port(port: int, seconds: float = 20) -> bool:
    end = time.time() + seconds
    while time.time() < end:
        try:
            socket.create_connection(("127.0.0.1", port), 0.3).close()
            return True
        except OSError:
            time.sleep(0.15)
    return False


@contextmanager
def static_server(folder: Path):
    port = free_port()
    p = subprocess.Popen([PY, "-m", "http.server", str(port), "--bind", "127.0.0.1"], cwd=folder,
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        wait_port(port)
        yield f"http://127.0.0.1:{port}"
    finally:
        p.terminate()
        try:
            p.wait(5)
        except subprocess.TimeoutExpired:
            p.kill()


@contextmanager
def browser():
    """A Chromium page that records console errors and failed requests: yields (page, errors, failed)."""
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        page = b.new_page()
        errors: list[str] = []
        failed: list[str] = []
        page.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.on("requestfailed", lambda r: failed.append(r.url))
        page.on("response", lambda r: failed.append(f"{r.status} {r.url}")
                if r.status >= 400 and not r.url.endswith("favicon.ico") else None)
        try:
            yield page, errors, failed
        finally:
            b.close()


def run_py(ws: Path, args: list[str], timeout: int = 60, stdin: str | None = None, env: dict | None = None,
           cwd: Path | None = None) -> subprocess.CompletedProcess:
    import os
    e = {**os.environ, "PYTHONIOENCODING": "utf-8", "PYTHONUTF8": "1", **(env or {})}
    try:
        return subprocess.run([PY, *args], cwd=cwd or ws, capture_output=True, text=True, timeout=timeout, input=stdin,
                              encoding="utf-8", errors="replace", env=e)
    except subprocess.TimeoutExpired:
        return subprocess.CompletedProcess(args, 124, "", "timeout")


def load_json(p: Path):
    try:
        return json.loads(read(p))
    except ValueError:
        return None


def steps(run: dict) -> list[dict]:
    """Agent-neutral tool steps: [{"tool", "args", "ok", "web"}] built by the runner for every agent."""
    return run.get("steps") or []
