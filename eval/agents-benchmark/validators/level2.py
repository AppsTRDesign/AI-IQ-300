"""Level 2: one module, several steps (debugging, writing tests, a CLI, parsing)."""
from __future__ import annotations

import importlib.util
import json
import re
import shutil
import sys
from pathlib import Path

from common import (FIXTURES, F, Q, R, copy_ws, hidden_dir, load_json, pytest_checks, read, ruff_ok, run_py,
                    seed_dir, unchanged)


def l2_write_tests(ws: Path, run: dict) -> list:
    tests = sorted(p for p in ws.glob("test_*.py"))
    out = [R("a pytest file test_textkit.py exists", (ws / "test_textkit.py").is_file())]
    ok, info = unchanged(ws, "l2_write_tests", "textkit.py")
    out.append(Q("textkit.py left unchanged", ok, info))
    if not tests:
        return out + [F("tests pass on the correct code", False, "no tests")]
    names = re.findall(r"^def (test_\w+)", "\n".join(read(t) for t in tests), re.M)
    out.append(R(">= 6 test functions", len(names) >= 6, f"{len(names)}"))
    covers = all(re.search(rf"\b{f}\s*\(", "\n".join(read(t) for t in tests)) for f in ("slugify", "wrap", "word_count"))
    out.append(R("all three functions are tested", covers))
    # 1) the suite passes on the original code
    dst = copy_ws(ws)
    try:
        shutil.copy2(seed_dir("l2_write_tests") / "textkit.py", dst / "textkit.py")
        r = run_py(dst, ["-m", "pytest", "-q", "-p", "no:cacheprovider", "-o", "addopts=", *[t.name for t in tests]], timeout=120)
        out.append(F("the tests pass on the correct textkit.py", r.returncode == 0, r.stdout.strip().splitlines()[-1:] or ""))
        # 2) every mutant is caught
        spec = importlib.util.spec_from_file_location("mutants", FIXTURES / "hidden" / "l2_write_tests" / "mutants.py")
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        original = read(seed_dir("l2_write_tests") / "textkit.py")
        for name, (old, new) in mod.MUTANTS.items():
            assert original.count(old) == 1, f"mutant {name} does not apply"
            (dst / "textkit.py").write_text(original.replace(old, new), encoding="utf-8")
            r = run_py(dst, ["-m", "pytest", "-q", "-x", "-p", "no:cacheprovider", "-o", "addopts=", *[t.name for t in tests]], timeout=120)
            out.append(F(f"catches mutant: {name}", r.returncode != 0))
    finally:
        shutil.rmtree(dst.parent, ignore_errors=True)
    ok, info = ruff_ok(ws, [t.name for t in tests])
    out.append(Q("ruff clean", ok, info))
    return out


def l2_cli_tool(ws: Path, run: dict) -> list:
    out = [R("todo_cli.py exists and uses argparse", "argparse" in read(ws / "todo_cli.py"))]
    out += pytest_checks(ws, list(hidden_dir("l2_cli_tool").glob("hidden_*.py")), "hidden")
    ok, info = ruff_ok(ws, ["todo_cli.py"])
    out.append(Q("ruff clean", ok, info))
    return out


def _gen():
    spec = importlib.util.spec_from_file_location("gen_logs", FIXTURES / "gen_logs.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _expected(text: str) -> dict:
    spec = importlib.util.spec_from_file_location("ref_parse", FIXTURES / "solutions" / "l2_log_parser" / "parse_logs.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules["ref_parse"] = mod
    spec.loader.exec_module(mod)
    return mod.parse(text)


def _compare(got, want, prefix: str) -> list:
    got = got if isinstance(got, dict) else {}
    keys = ("total", "skipped", "by_level", "top_ips", "errors", "per_hour", "slowest")
    return [F(f"{prefix}{k}", got.get(k) == want[k], "" if got.get(k) == want[k] else f"got {str(got.get(k))[:80]}")
            for k in keys]


def l2_log_parser(ws: Path, run: dict) -> list:
    want = _expected(read(ws / "logs" / "app.log"))
    got = load_json(ws / "summary.json")
    out = [R("parse_logs.py and summary.json exist", (ws / "parse_logs.py").is_file() and got is not None)]
    out += _compare(got, want, "summary.json: ")
    dst = copy_ws(ws)
    try:
        text = _gen().make(99, 300)
        (dst / "other.log").write_text(text, encoding="utf-8")
        r = run_py(dst, ["parse_logs.py", "other.log", "res.json"], timeout=60)
        got2 = load_json(dst / "res.json")
        res = _compare(got2, _expected(text), "other log: ")
        ok = sum(c[2] for c in res)
        out.append(F("`python parse_logs.py <log> <out>` is right on another log", ok == len(res),
                     f"{ok}/{len(res)} fields, rc={r.returncode}"))
    finally:
        shutil.rmtree(dst.parent, ignore_errors=True)
    ok, info = ruff_ok(ws, ["parse_logs.py"])
    out.append(Q("ruff clean", ok, info))
    out.append(Q("the log was not edited", unchanged(ws, "l2_log_parser", "logs/app.log")[0]))
    _ = json
    return out
