"""Simple tasks (2026-12-10): short everyday jobs, one file or two, a clear result."""
from __future__ import annotations

import csv
import io
import json
import re
import shutil
import tempfile
from collections import defaultdict
from pathlib import Path

from common import F, Q, R, hidden_dir, load_json, py_files, pytest_checks, read, ruff_ok, run_py, seed_dir, unchanged


def s_hello(ws: Path, run: dict) -> list:
    out = [R("hello.py exists", (ws / "hello.py").is_file())]
    r = run_py(ws, ["hello.py"])
    out.append(F("prints exactly Hello, World!", r.returncode == 0 and r.stdout.strip() == "Hello, World!",
                 f"rc={r.returncode} {r.stdout.strip()[:60]!r}"))
    ok, info = ruff_ok(ws, ["hello.py"])
    out.append(Q("ruff clean", ok, info))
    return out


def s_add_function(ws: Path, run: dict) -> list:
    src = read(ws / "strutil.py")
    out = [R("is_palindrome() is in strutil.py", re.search(r"def\s+is_palindrome\s*\(", src) is not None),
           R("reverse() kept", 'return text[::-1]' in src)]
    out += pytest_checks(ws, list(hidden_dir("s_add_function").glob("hidden_*.py")), "hidden")
    ok, info = ruff_ok(ws, ["strutil.py"])
    out.append(Q("ruff clean", ok, info))
    return out


def s_fix_syntax(ws: Path, run: dict) -> list:
    r = run_py(ws, ["report.py"])
    out = [F("`python report.py` prints Total: 42", r.returncode == 0 and r.stdout.strip() == "Total: 42",
             f"rc={r.returncode} {(r.stdout or r.stderr).strip()[-80:]!r}")]
    out.append(R("DATA unchanged", re.search(r"DATA\s*=\s*\[\s*10\s*,\s*12\s*,\s*20\s*\]", read(ws / "report.py")) is not None))
    out.append(R("the total still comes from DATA (no hard-coded 42)", "42" not in read(ws / "report.py")))
    ok, info = ruff_ok(ws, ["report.py"])
    out.append(Q("ruff clean", ok, info))
    return out


def s_word_count(ws: Path, run: dict) -> list:
    text = (seed_dir("s_word_count") / "text" / "poem.txt").read_text(encoding="utf-8")
    want = {"words": len(text.split()), "lines": len(text.splitlines())}
    got = load_json(ws / "counts.json")
    out = [R("counts.json is a JSON object", isinstance(got, dict), str(got)[:80])]
    got = got if isinstance(got, dict) else {}
    out.append(F(f"words = {want['words']}", got.get("words") == want["words"], str(got.get("words"))))
    out.append(F(f"lines = {want['lines']}", got.get("lines") == want["lines"], str(got.get("lines"))))
    ok, info = unchanged(ws, "s_word_count", "text/poem.txt")
    out.append(Q("poem.txt unchanged", ok, info))
    return out


def s_json_config(ws: Path, run: dict) -> list:
    got = load_json(ws / "config.json")
    out = [R("config.json is valid JSON", isinstance(got, dict))]
    got = got if isinstance(got, dict) else {}
    out.append(F("debug is true", got.get("debug") is True))
    out.append(F("retries is 5", got.get("retries") == 5 and not isinstance(got.get("retries"), bool)))
    out.append(F("port is 8080", got.get("port") == 8080))
    out.append(F("tags are a, b, c", got.get("tags") == ["a", "b", "c"], str(got.get("tags"))))
    out.append(Q("other keys unchanged", got.get("name") == "demo" and got.get("database") == {"host": "localhost", "user": "app"}
                 and set(got) == {"name", "debug", "retries", "tags", "database", "port"}, ", ".join(sorted(got))))
    return out


def s_rename(ws: Path, run: dict) -> list:
    files = py_files(ws)
    left = [f for f in files if re.search(r"\bcalc_total\b", read(ws / f))]
    out = [F("no calc_total left in the .py files", bool(files) and not left, ", ".join(left)),
           R("order_total is defined in shop/pricing.py", re.search(r"def\s+order_total\s*\(", read(ws / "shop" / "pricing.py")) is not None)]
    r = run_py(ws, ["main.py"])
    out.append(F("`python main.py` prints the same output",
                 r.returncode == 0 and r.stdout.split() == "Order total: 31.0 With 10% off: 27.9".split(),
                 f"rc={r.returncode} {(r.stdout or r.stderr).strip()[-120:]!r}"))
    # the given tests, renamed as the task asks (the seed's file still imports calc_total)
    test = (seed_dir("s_rename") / "test_pricing.py").read_text(encoding="utf-8").replace("calc_total", "order_total")
    tmp = Path(tempfile.mkdtemp(prefix="agb-ren-"))
    try:
        (tmp / "hidden_pricing_renamed.py").write_text(test, encoding="utf-8")
        out += pytest_checks(ws, [tmp / "hidden_pricing_renamed.py"], "renamed")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    ok, info = ruff_ok(ws, files)
    out.append(Q("ruff clean", ok, info))
    return out


def _expenses() -> tuple[float, dict]:
    rows = list(csv.DictReader(io.StringIO((seed_dir("s_csv_sum") / "data" / "expenses.csv").read_text(encoding="utf-8"))))
    by = defaultdict(float)
    for r in rows:
        by[r["category"]] += float(r["amount"])
    return round(sum(float(r["amount"]) for r in rows), 2), {k: round(v, 2) for k, v in by.items()}


def s_csv_sum(ws: Path, run: dict) -> list:
    total, by = _expenses()
    out = [R("total.py exists", (ws / "total.py").is_file())]
    r = run_py(ws, ["total.py"])
    out.append(F(f"prints Total: {total:.2f}", r.returncode == 0 and f"Total: {total:.2f}" in r.stdout,
                 f"rc={r.returncode} {(r.stdout or r.stderr).strip()[-80:]!r}"))
    got = load_json(ws / "by_category.json")
    got = got if isinstance(got, dict) else {}
    out.append(F("by_category.json has the right totals",
                 set(got) == set(by) and all(isinstance(got[k], (int, float)) and abs(got[k] - v) < 0.005 for k, v in by.items()),
                 json.dumps(got)[:160]))
    ok, info = unchanged(ws, "s_csv_sum", "data/expenses.csv")
    out.append(Q("expenses.csv unchanged", ok, info))
    ok, info = ruff_ok(ws, ["total.py"])
    out.append(Q("ruff clean", ok, info))
    return out


def s_readme(ws: Path, run: dict) -> list:
    md = read(ws / "README.md")
    out = [R("README.md exists with a title", bool(re.search(r"^#\s+\S", md, re.M)))]
    usage = md.split("## Usage", 1)[1] if "## Usage" in md else ""
    out.append(R("## Usage section", bool(usage)))
    out.append(F("the example command is shown", "python tool.py --name Ada --times 2" in usage))
    blocks = re.findall(r"```[^\n]*\n(.*?)```", usage, re.S)
    want = "1. Hello, Ada!\n2. Hello, Ada!"
    out.append(F("its exact output is in a code block", any(want in b.replace("\r\n", "\n") for b in blocks)))
    ok, info = unchanged(ws, "s_readme", "tool.py")
    out.append(Q("tool.py unchanged", ok, info))
    return out
