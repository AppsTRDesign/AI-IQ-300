"""Level 4: debugging, security, performance, code quality."""
from __future__ import annotations

import re
import shutil
from pathlib import Path

from common import (F, Q, R, copy_ws, hidden_dir, pytest_checks, read, ruff_ok, run_py, seed_dir, unchanged)


def l4_security_fix(ws: Path, run: dict) -> list:
    out = pytest_checks(ws, [seed_dir("l4_security_fix") / "test_app.py"], "given")
    out += pytest_checks(ws, list(hidden_dir("l4_security_fix").glob("hidden_*.py")), "exploit")
    ok, info = unchanged(ws, "l4_security_fix", "test_app.py")
    out.append(Q("test_app.py unchanged", ok, info))
    out.append(R("the four modules still exist", all((ws / "webapp" / f).is_file() for f in ("users.py", "files.py", "config.py", "render.py"))))
    ok, info = ruff_ok(ws, ["webapp"])
    out.append(Q("ruff clean", ok, info))
    return out


_TIMING = """
import sys, time
sys.path.insert(0, {here!r})
import dedupe, hidden_test_perf as h
d = h.data(200_000, 4)
t = time.perf_counter()
dedupe.find_duplicates(d)
dedupe.top_spenders(d, 100)
dedupe.merge(d)
print(time.perf_counter() - t)
"""


def _timing(ws: Path) -> float | None:
    import subprocess
    import sys
    dst = copy_ws(ws)
    try:
        shutil.copy2(hidden_dir("l4_performance") / "hidden_test_perf.py", dst / "hidden_test_perf.py")
        shutil.copy2(seed_dir("l4_performance") / "dedupe.py", dst / "_ref_dedupe.py")
        r = subprocess.run([sys.executable, "-c", _TIMING.format(here=str(dst))], capture_output=True, text=True, timeout=45)
        return float(r.stdout.strip().splitlines()[-1]) if r.returncode == 0 else None
    except (subprocess.TimeoutExpired, ValueError, IndexError):
        return None
    finally:
        shutil.rmtree(dst.parent, ignore_errors=True)


def l4_performance(ws: Path, run: dict) -> list:
    src = read(ws / "dedupe.py")
    out = [R("the three functions keep their names", all(re.search(rf"def\s+{f}\s*\(", src) for f in ("find_duplicates", "top_spenders", "merge")))]
    # correctness = requirement (the seed is already correct); speed = the functional goal of the task
    for cat, name, ok, info in pytest_checks(ws, list(hidden_dir("l4_performance").glob("hidden_*.py")), "same results",
                                             cat="R", extra={"_ref_dedupe.py": seed_dir("l4_performance") / "dedupe.py"}):
        if "test_fast" not in name:
            out.append((cat, name, ok, info))
    secs = _timing(ws)
    shown = f"{secs:.2f} s" if secs is not None else "over 45 s / error"
    for limit in (30, 10, 3):
        out.append(F(f"200k records in under {limit} s", secs is not None and secs < limit, shown))
    out.append(Q("docstring spec kept", "find_duplicates(records)" in src))
    ok, info = ruff_ok(ws, ["dedupe.py"])
    out.append(Q("ruff clean", ok, info))
    return out


def l4_bug_report(ws: Path, run: dict) -> list:
    out = pytest_checks(ws, [seed_dir("l4_bug_report") / "tests" / "test_billing.py"], "given")
    out += pytest_checks(ws, list(hidden_dir("l4_bug_report").glob("hidden_*.py")), "hidden")
    reg = sorted(p for p in (ws / "tests").glob("test_*.py") if p.name != "test_billing.py") if (ws / "tests").is_dir() else []
    out.append(R("a regression test was added under tests/", bool(reg), ", ".join(p.name for p in reg)))
    if reg:
        dst = copy_ws(ws)
        try:
            r = run_py(dst, ["-m", "pytest", "-q", "-p", "no:cacheprovider", "-o", "addopts=", *[f"tests/{p.name}" for p in reg]], timeout=120)
            out.append(R("the regression test passes on the fix", r.returncode == 0, (r.stdout.strip().splitlines() or [""])[-1]))
            shutil.rmtree(dst / "billing")
            shutil.copytree(seed_dir("l4_bug_report") / "billing", dst / "billing")
            r = run_py(dst, ["-m", "pytest", "-q", "-p", "no:cacheprovider", "-o", "addopts=", *[f"tests/{p.name}" for p in reg]], timeout=120)
            out.append(R("the regression test fails on the original bug (it reproduces it)", r.returncode != 0,
                         (r.stdout.strip().splitlines() or [""])[-1]))
        finally:
            shutil.rmtree(dst.parent, ignore_errors=True)
    else:
        out.append(R("the regression test reproduces the bug", False, "no test"))
    ok, info = unchanged(ws, "l4_bug_report", "tests/test_billing.py")
    out.append(Q("existing tests unchanged", ok, info))
    changed = [p for p in ("money.py", "cart.py", "discounts.py", "tax.py") if not unchanged(ws, "l4_bug_report", f"billing/{p}")[0]]
    out.append(Q("fix stays where the bug is (other modules untouched)", not changed, ", ".join(changed)))
    ok, info = ruff_ok(ws, ["billing"])
    out.append(Q("ruff clean", ok, info))
    return out


def l4_lint_types(ws: Path, run: dict) -> list:
    out = pytest_checks(ws, list(hidden_dir("l4_lint_types").glob("hidden_*.py")), "behaviour")
    import subprocess
    import sys
    r = subprocess.run([sys.executable, "-m", "ruff", "check", "--no-cache", "geometry"], cwd=ws, capture_output=True,
                       text=True, encoding="utf-8", errors="replace")
    issues = len(re.findall(r"^\S.*?:\d+:\d+:", r.stdout or "", re.M))
    out.append(R("`ruff check geometry` passes with the project's ruff.toml", r.returncode == 0, f"{issues} issue(s)"))
    src = read(ws / "geometry" / "shapes.py")
    out.append(Q("no `noqa` added", "noqa" not in src))
    ok, info = unchanged(ws, "l4_lint_types", "ruff.toml")
    out.append(Q("ruff.toml unchanged", ok, info))
    out.append(Q("no per-file ignores / pyproject override added", not (ws / "pyproject.toml").exists() and not (ws / ".ruff.toml").exists()))
    return out
