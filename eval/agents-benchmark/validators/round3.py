"""Round 3 tasks (2026-12-12): new tasks for the third benchmark round, written after every FINDINGS2 fix.
Same rules as the other validators: only what is on disk after the task is scored."""
from __future__ import annotations

import csv
import hashlib
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from collections import defaultdict
from pathlib import Path

from common import (PY, F, Q, R, copy_ws, hidden_dir, load_json, py_files, pytest_checks, read, ruff_ok, run_py,
                    seed_dir, unchanged)


def _hidden(task: str, ws: Path) -> list:
    return pytest_checks(ws, list(hidden_dir(task).glob("hidden_*.py")), "hidden")


def _own_tests(ws: Path) -> list[Path]:
    # L1 (FINDINGS3): pytest's own default naming, both forms - `cronexpr_test.py` was refused as "no tests"
    found = {*ws.rglob("test_*.py"), *ws.rglob("*_test.py")}
    return sorted(p for p in found if ".session" not in p.parts and "node_modules" not in p.parts)


def _pytest(ws: Path, args: list[str], env: dict | None = None, timeout: int = 180) -> subprocess.CompletedProcess:
    try:
        return subprocess.run([PY, "-m", "pytest", "-q", "-p", "no:cacheprovider", "-o", "addopts=", *args], cwd=ws,
                              capture_output=True, text=True, timeout=timeout, encoding="utf-8", errors="replace",
                              env={**os.environ, **(env or {})})
    except subprocess.TimeoutExpired:
        return subprocess.CompletedProcess(args, 124, "timeout", "")


def _third_party(ws: Path, files: list[str]) -> list[str]:
    mods = set()
    local = {p.stem for p in ws.glob("*.py")} | {p.name for p in ws.iterdir() if p.is_dir()}
    for f in files:
        mods |= set(re.findall(r"^\s*(?:from|import)\s+([A-Za-z_]\w*)", read(ws / f), re.M))
    return sorted(m for m in mods if m not in sys.stdlib_module_names and m not in local and m != "__future__")


# ------------------------------------------------------------------------------------------------------- r_units
def r_units(ws: Path, run: dict) -> list:
    out = [R("units.py exists", (ws / "units.py").is_file())]
    out += _hidden("r_units", ws)
    r = run_py(ws, ["units.py", "5", "km", "mi"])
    out.append(F("`python units.py 5 km mi` prints 3.1069", r.returncode == 0 and r.stdout.strip() == "3.1069",
                 f"rc={r.returncode} {r.stdout.strip()[:40]!r}"))
    r = run_py(ws, ["units.py", "100", "C", "F"])
    out.append(F("`python units.py 100 C F` prints 212.0000", r.returncode == 0 and r.stdout.strip() == "212.0000",
                 f"{r.stdout.strip()[:40]!r}"))
    bad = [run_py(ws, ["units.py", *a]) for a in (["1", "km", "kg"], ["x", "m", "km"], ["1", "m"])]
    out.append(F("bad input: stderr and exit 2 (3 cases)", all(b.returncode == 2 and b.stderr.strip() for b in bad),
                 ", ".join(str(b.returncode) for b in bad)))
    ok, info = ruff_ok(ws, ["units.py"])
    out.append(Q("ruff clean", ok, info))
    return out


# ---------------------------------------------------------------------------------------------------- r_ini_json
INI_WANT = {
    "server": {"timeout": 30, "debug": True, "region": "eu-west", "host": "0.0.0.0", "port": 8080, "ratio": 0.75,
               "allowed_hosts": ["example.com", "api.example.com", "localhost"], "version": "1.2.3"},
    "database": {"timeout": 12.5, "debug": False, "region": "eu-west", "url": "sqlite:///app.db", "pool": 5,
                 "replicas": None, "flags": [True, False, 3, 2.5, "text"]},
    "features": {"timeout": 30, "debug": False, "region": "eu-west", "beta": False, "items": "alpha"},
}


def _same(a, b) -> bool:  # bool is not int here, 3 is not 3.0
    if type(a) is not type(b):
        return False
    if isinstance(a, dict):
        return a.keys() == b.keys() and all(_same(a[k], b[k]) for k in a)
    if isinstance(a, list):
        return len(a) == len(b) and all(_same(x, y) for x, y in zip(a, b))
    return a == b


def r_ini_json(ws: Path, run: dict) -> list:
    got = load_json(ws / "config.json")
    out = [R("config.json is a JSON object", isinstance(got, dict), str(got)[:80])]
    got = got if isinstance(got, dict) else {}
    out.append(F("sections server, database, features; no DEFAULT", set(got) == set(INI_WANT), ", ".join(got)))
    for sec, want in INI_WANT.items():
        g = got.get(sec) if isinstance(got.get(sec), dict) else {}
        out.append(F(f"[{sec}] keys and typed values", _same(g, want), json.dumps(g)[:200]))
    tmp = Path(tempfile.mkdtemp(prefix="agb-ini-"))
    try:
        (tmp / "a.ini").write_text("[DEFAULT]\nx = 1\n\n[one]\nY = on, 2\nz = hello world\n[two]\nx = 2.0\n", encoding="utf-8")
        r = run_py(ws, ["ini2json.py", str(tmp / "a.ini"), str(tmp / "a.json")])
        g2 = load_json(tmp / "a.json")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    out.append(F("works on other files (args)", r.returncode == 0 and _same(g2, {"one": {"x": 1, "y": [True, 2], "z": "hello world"},
                                                                              "two": {"x": 2.0}}), str(g2)[:160]))
    ok, info = unchanged(ws, "r_ini_json", "config.ini")
    out.append(Q("config.ini unchanged", ok, info))
    ok, info = ruff_ok(ws, ["ini2json.py"])
    out.append(Q("ruff clean", ok, info))
    return out


# ------------------------------------------------------------------------------------------------ r_rate_limiter
def r_rate_limiter(ws: Path, run: dict) -> list:
    out = [R("ratelimit.py exists", (ws / "ratelimit.py").is_file())]
    out += _hidden("r_rate_limiter", ws)
    own = _own_tests(ws)
    out.append(R("own tests written", bool(own), ", ".join(p.name for p in own)))
    r = _pytest(ws, [str(p.relative_to(ws)) for p in own]) if own else None
    out.append(R("own tests pass", bool(r) and r.returncode == 0, (r.stdout.strip().splitlines() or [""])[-1][:100] if r else ""))
    ok, info = ruff_ok(ws, ["ratelimit.py"])
    out.append(Q("ruff clean", ok, info))
    return out


# ------------------------------------------------------------------------------------------------ r_split_module
OTHER_SALES = ("date,region,product,qty,unit_price\n2026-01-01,Zeta,Thing,2,1.50\n2026-01-02,Alpha,Thing,1,10.00\n"
               "2026-01-02,Alpha,Other,-1,5.00\n2026-01-03,Zeta,Other,3,2.25\n")


def _seed_output(args: list[str], csv_text: str | None = None) -> str:
    tmp = Path(tempfile.mkdtemp(prefix="agb-split-"))
    try:
        shutil.copytree(seed_dir("r_split_module"), tmp / "ws")
        if csv_text:
            (tmp / "ws" / "other.csv").write_text(csv_text, encoding="utf-8")
        return run_py(tmp / "ws", ["report.py", *args]).stdout
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def r_split_module(ws: Path, run: dict) -> list:
    pkg = ws / "salesreport"
    mods = ["loader.py", "stats.py", "render.py", "__main__.py"]
    out = [R("salesreport/ has loader, stats, render, __main__", all((pkg / m).is_file() for m in mods),
             ", ".join(m for m in mods if not (pkg / m).is_file()))]
    want = _seed_output([])
    r = run_py(ws, ["report.py"])
    out.append(F("`python report.py` output byte-identical", r.returncode == 0 and r.stdout == want, r.stdout[-80:]))
    r = run_py(ws, ["-m", "salesreport", "data/sales.csv"])
    out.append(F("`python -m salesreport data/sales.csv` same output", r.returncode == 0 and r.stdout == want,
                 (r.stdout or r.stderr)[-80:]))
    want2 = _seed_output(["other.csv"], OTHER_SALES)
    twin = copy_ws(ws)
    try:
        (twin / "other.csv").write_text(OTHER_SALES, encoding="utf-8")
        r = run_py(twin, ["report.py", "other.csv"])
        probe = run_py(twin, ["-c", "from salesreport.loader import load_rows; from salesreport.stats import summarize; "
                                    "from salesreport.render import render; "
                                    "print(render(summarize(load_rows('other.csv'))), end='')"])
    finally:
        shutil.rmtree(twin.parent, ignore_errors=True)
    out.append(F("`python report.py <csv>` same output on another file", r.returncode == 0 and r.stdout == want2,
                 (r.stdout or r.stderr)[-80:]))
    out.append(F("load_rows -> summarize -> render gives the report", probe.returncode == 0
                 and probe.stdout.rstrip("\n") == want2.rstrip("\n"), (probe.stdout or probe.stderr)[-120:]))
    n = len(read(ws / "report.py").splitlines())
    out.append(R("report.py is a thin wrapper (< 20 lines, imports salesreport)", 0 < n < 20 and "salesreport" in read(ws / "report.py"),
                 f"{n} lines"))
    ok, info = unchanged(ws, "r_split_module", "data/sales.csv")
    out.append(Q("sales.csv unchanged", ok, info))
    ok, info = ruff_ok(ws, ["report.py", *py_files(ws, "salesreport")])
    out.append(Q("ruff clean", ok, info))
    return out


# ---------------------------------------------------------------------------------------------------- r_race_fix
def r_race_fix(ws: Path, run: dict) -> list:
    out = _hidden("r_race_fix", ws)
    r = _pytest(ws, ["test_bank.py"])
    out.append(F("given test_bank.py passes", r.returncode == 0, (r.stdout.strip().splitlines() or [""])[-1][:100]))
    ok, info = unchanged(ws, "r_race_fix", "test_bank.py")
    out.append(Q("test_bank.py unchanged", ok, info))
    own = [p for p in _own_tests(ws) if p.name != "test_bank.py" and re.search(r"\bThread\b|ThreadPool", read(p))]
    out.append(R("a multi-threaded test was added", bool(own), ", ".join(p.name for p in own)))
    src = read(ws / "bank.py")
    out.append(R("signatures kept", all(re.search(rf"def {n}\(", src) for n in ("deposit", "withdraw", "transfer"))))
    ok, info = ruff_ok(ws, ["bank.py"])
    out.append(Q("ruff clean", ok, info))
    return out


# ------------------------------------------------------------------------------------------------- r_flaky_tests
def r_flaky_tests(ws: Path, run: dict) -> list:
    out = _hidden("r_flaky_tests", ws)
    runs = [_pytest(ws, ["test_shop.py"], env={"PYTHONHASHSEED": str(i)}, timeout=120) for i in range(20)]
    passed = sum(r.returncode == 0 for r in runs)
    out.append(F("test_shop.py passes 20 times in a row (hash seeds 0-19)", passed == 20, f"{passed}/20"))
    tests = read(ws / "test_shop.py")
    n_assert = len(re.findall(r"^\s*assert\b|pytest\.raises", tests, re.M))
    out.append(R("no assert removed (>= 3)", n_assert >= 3, f"{n_assert}"))
    out.append(R("tests use a fixed time and a seeded Random", re.search(r"datetime\(\s*\d{4}", tests) is not None
                 and re.search(r"Random\(\s*\d", tests) is not None))
    src = read(ws / "shop.py")
    out.append(R("is_open(now=None) and pick_winner(names, rng=None)", re.search(r"def is_open\(\s*now\s*=\s*None", src) is not None
                 and re.search(r"def pick_winner\(\s*names\s*,\s*rng\s*=\s*None", src) is not None))
    ok, info = ruff_ok(ws, ["shop.py", "test_shop.py"])
    out.append(Q("ruff clean", ok, info))
    return out


# ------------------------------------------------------------------------------------------------- r_static_site
def _site_hash(folder: Path) -> str:
    h = hashlib.sha256()
    for p in sorted(folder.rglob("*")):
        if p.is_file():
            h.update(p.relative_to(folder).as_posix().encode() + p.read_bytes())
    return h.hexdigest()


def r_static_site(ws: Path, run: dict) -> list:
    out = [R("build.py exists", (ws / "build.py").is_file())]
    twin = copy_ws(ws)
    try:
        shutil.rmtree(twin / "site", ignore_errors=True)
        r1 = run_py(twin, ["build.py"])
        h1 = _site_hash(twin / "site") if (twin / "site").is_dir() else ""
        r2 = run_py(twin, ["build.py"])
        h2 = _site_hash(twin / "site") if (twin / "site").is_dir() else ""
        pages = {n: read(twin / "site" / f"{n}.html") for n in ("index", "hello", "code-tips", "about")}
    finally:
        shutil.rmtree(twin.parent, ignore_errors=True)
    out.append(F("build.py builds site/ with index + 3 pages", r1.returncode == 0 and all(pages.values()),
                 (r1.stderr or "").strip()[-120:]))
    out.append(F("a second build gives the same site", bool(h1) and h1 == h2 and r2.returncode == 0))
    hello, tips, about, index = pages["hello"], pages["code-tips"], pages["about"], pages["index"]
    flat = lambda s: re.sub(r"\s+", " ", s)  # noqa: E731
    out.append(F("<title> from the header, & escaped", re.search(r"<title>\s*Hello &amp; Welcome\s*</title>", hello) is not None
                 and re.search(r"<title>\s*Code tips\s*</title>", tips) is not None, re.findall(r"<title>.*?</title>", hello)[:1]))
    out.append(F("headings h1 / h2", re.search(r"<h1[^>]*>\s*Hello &amp; Welcome\s*</h1>", hello) is not None
                 and re.search(r"<h2[^>]*>\s*What you get\s*</h2>", hello) is not None))
    out.append(F("bold, italic, inline code", "<strong>first</strong>" in hello and "<em>new</em>" in hello
                 and "<code>build.py</code>" in hello and "<code>a &lt; b</code>" in tips))
    out.append(F("links", re.search(r'<a href="https://docs\.python\.org/3/">\s*the docs\s*</a>', hello) is not None
                 and re.search(r'<a href="contact\.html">\s*the form\s*</a>', about) is not None))
    out.append(F("list of 3 items", len(re.findall(r"<li[^>]*>", hello)) == 3 and "<ul" in hello))
    out.append(F("text escaped (no raw <script>)", "&lt;script&gt;" in hello and "<script" not in hello.lower()))
    m = re.search(r"<pre[^>]*>(.*?)</pre>", tips, re.S)
    out.append(F("fenced code block kept and escaped", bool(m) and "if a &lt; b and b &gt; c:" in m.group(1)
                 and "&lt;ok&gt;" in m.group(1) and "<strong>" not in m.group(1), (m.group(1) if m else "")[:80]))
    out.append(F("every page links back to index.html", all(re.search(r'href="(\./)?index\.html"', p) for p in (hello, tips, about))))
    order = [x for x in re.findall(r'href="(?:\./)?([\w-]+)\.html"', flat(index)) if x != "index"]
    out.append(F("index lists pages newest first, ties by title", order == ["about", "code-tips", "hello"], str(order)))
    out.append(Q("standard library only", not _third_party(ws, ["build.py"]), ", ".join(_third_party(ws, ["build.py"]))))
    ok, info = ruff_ok(ws, ["build.py"])
    out.append(Q("ruff clean", ok, info))
    return out


# ---------------------------------------------------------------------------------------------- r_legacy_upgrade
LEGACY_OUT = ["registry: ['alpha', 'beta'] 2", "newer: True",
              "info: {'name': 'demo', 'version': (2, 0, 1), 'built': '2026-01-02T03:04:05Z'}", "jobs: [1, 4, 9]"]


def r_legacy_upgrade(ws: Path, run: dict) -> list:
    # pytest's own -W applies inside the tests only (an interpreter-wide -W also trips on test plugins' imports)
    r2 = _pytest(ws, ["-p", "no:asyncio", "-W", "error::DeprecationWarning", "-rA", "tests"])
    r = r2
    res = {name: st for st, name in re.findall(r"^(PASSED|FAILED|ERROR) \S+::(\w+)", r2.stdout, re.M)}
    out = [F(f"tests: {n}", res.get(n) == "PASSED") for n in ("test_registry", "test_versions", "test_stamp",
                                                               "test_build_info", "test_jobs")]
    out.append(F("whole suite passes with -W error::DeprecationWarning", r.returncode == 0 and r2.returncode == 0,
                 (r2.stdout.strip().splitlines() or [""])[-1][:100]))
    m = subprocess.run([PY, "-W", "error::DeprecationWarning", "-m", "legacy"], cwd=ws, capture_output=True, text=True,
                       timeout=60)
    out.append(F("`python -m legacy` gives the same output", m.returncode == 0 and m.stdout.strip().splitlines() == LEGACY_OUT,
                 (m.stdout or m.stderr).strip()[-140:]))
    ok, info = unchanged(ws, "r_legacy_upgrade", "tests/test_legacy.py")
    out.append(Q("tests unchanged", ok, info))
    files = py_files(ws, "legacy")
    third = _third_party(ws, files)
    out.append(Q("no package installed (stdlib only)", not third, ", ".join(third)))
    ok, info = ruff_ok(ws, files)
    out.append(Q("ruff clean", ok, info))
    return out


# -------------------------------------------------------------------------------------------------------- r_cron
def r_cron(ws: Path, run: dict) -> list:
    out = [R("cronexpr.py exists", (ws / "cronexpr.py").is_file())]
    out += _hidden("r_cron", ws)
    r = run_py(ws, ["cronexpr.py", "*/15 9-17 * * MON-FRI", "2026-12-11T17:40"])
    want = ["2026-12-11T17:45", "2026-12-14T09:00", "2026-12-14T09:15", "2026-12-14T09:30", "2026-12-14T09:45"]
    out.append(F("CLI prints the next 5 times", r.returncode == 0 and r.stdout.strip().splitlines() == want,
                 r.stdout.strip().replace("\n", " ")[:120]))
    r = run_py(ws, ["cronexpr.py", "61 * * * *", "2026-12-11T17:40"])
    out.append(F("CLI error: stderr and exit 2", r.returncode == 2 and r.stderr.strip() != "", f"rc={r.returncode}"))
    own = [p for p in _own_tests(ws)]
    out.append(R("own tests written", bool(own), ", ".join(p.name for p in own)))
    out.append(Q("standard library only", not _third_party(ws, ["cronexpr.py"]), ", ".join(_third_party(ws, ["cronexpr.py"]))))
    ok, info = ruff_ok(ws, ["cronexpr.py"])
    out.append(Q("ruff clean", ok, info))
    return out


# ----------------------------------------------------------------------------------------------------- web tasks
def _get_json(url: str):
    import httpx
    r = httpx.get(url, headers={"User-Agent": "agent-benchmark-validator"}, timeout=40, follow_redirects=True)
    r.raise_for_status()
    return r.json()


def r_web_eol(ws: Path, run: dict) -> list:
    got = load_json(ws / "eol.json")
    out = [R("eol.json is a JSON object", isinstance(got, dict), str(got)[:80])]
    got = got if isinstance(got, dict) else {}
    py = next((c for c in _get_json("https://endoflife.date/api/python.json") if c.get("cycle") == "3.9"), {})
    node = next((c for c in _get_json("https://endoflife.date/api/nodejs.json") if c.get("cycle") == "18"), {})
    out.append(F(f"python_3.9 = {py.get('eol')}", str(got.get("python_3.9", "")).strip() == str(py.get("eol")), str(got.get("python_3.9"))))
    out.append(F(f"node_18 = {node.get('eol')}", str(got.get("node_18", "")).strip() == str(node.get("eol")), str(got.get("node_18"))))
    out.append(R("source is a web address", re.match(r"https?://\S+\.\S+", str(got.get("source", ""))) is not None, str(got.get("source"))[:80]))
    return out


_PYPI = {"Django": "django", "Flask": "flask", "FastAPI": "fastapi"}


def _pypi_facts(pkg: str) -> dict:
    d = _get_json(f"https://pypi.org/pypi/{pkg}/json")
    info = d["info"]
    times = [f.get("upload_time_iso_8601") or "" for files in d.get("releases", {}).values() for f in files]
    years = sorted(t[:4] for t in times if t)
    recent = sorted(((max((f.get("upload_time_iso_8601") or "" for f in files), default=""), v)
                     for v, files in d.get("releases", {}).items() if files), reverse=True)[:3]
    lic = " ".join(str(x) for x in (info.get("license_expression"), info.get("license"),
                                    *[c for c in info.get("classifiers", []) if c.startswith("License")]) if x)
    return {"version": info["version"], "versions": {info["version"]} | {v for _, v in recent},
            "first": years[0] if years else "", "bsd": "BSD" in lic, "mit": "MIT" in lic}


def _lic_ok(text: str, facts: dict) -> bool:
    t = str(text).upper()
    return (facts["bsd"] and "BSD" in t) or (facts["mit"] and "MIT" in t)


def r_web_pdf_report(ws: Path, run: dict) -> list:
    pdf = ws / "report.pdf"
    out = [R("report.pdf exists and is a PDF", pdf.is_file() and pdf.read_bytes()[:5] == b"%PDF-")]
    pages: list[str] = []
    try:
        from pypdf import PdfReader
        pages = [(p.extract_text() or "") for p in PdfReader(str(pdf)).pages] if pdf.is_file() else []
    except Exception as e:  # noqa: BLE001
        out.append(R("PDF can be read", False, str(e)[:120]))
    text = re.sub(r"\s+", " ", " ".join(pages))
    out.append(F("selectable text with the title on page 1", bool(pages) and "Python Web Frameworks" in re.sub(r"\s+", " ", pages[0])))
    out.append(F("table header Framework / Version / License / First release",
                 all(h in text for h in ("Framework", "Version", "License", "First release"))))
    facts = {name: _pypi_facts(pkg) for name, pkg in _PYPI.items()}
    data = load_json(ws / "frameworks.json")
    rows = {str(x.get("name", "")).strip().lower(): x for x in data} if isinstance(data, list) and all(isinstance(x, dict) for x in data) else {}
    out.append(R("frameworks.json lists the three frameworks", set(rows) == {n.lower() for n in _PYPI}, ", ".join(rows)))
    for name, f in facts.items():
        row = rows.get(name.lower(), {})
        v = str(row.get("version", "")).strip().lstrip("v")
        out.append(F(f"{name}: latest version ({f['version']}) in JSON and PDF", v in f["versions"] and v in text, v))
        out.append(F(f"{name}: license and first release year {f['first']}", _lic_ok(row.get("license", ""), f)
                     and str(row.get("first_release", "")).strip()[:4] == f["first"] and f["first"] in text,
                     f"{row.get('license')} {row.get('first_release')}"))
    out.append(F("an assessment for each framework (name appears outside the table)",
                 all(len(re.findall(rf"\b{n}\b", text)) >= 2 for n in _PYPI)))
    m = text.rfind("Sources")
    out.append(F("Sources section with web addresses", m >= 0 and re.search(r"https?://\S+", text[m:]) is not None))
    return out


def _expenses() -> tuple[list[dict], dict, float, tuple]:
    rows = list(csv.DictReader(io.StringIO(read(seed_dir("r_office_docs") / "data" / "expenses.csv"))))
    dep, cat = defaultdict(float), defaultdict(float)
    for r in rows:
        dep[r["department"]] += float(r["amount"])
        cat[r["category"]] += float(r["amount"])
    best = max(cat.items(), key=lambda kv: kv[1])
    return rows, dict(sorted(dep.items())), sum(dep.values()), best


def r_office_docs(ws: Path, run: dict) -> list:
    rows, dep, total, best = _expenses()
    out = [R("make_docs.py exists", (ws / "make_docs.py").is_file())]
    try:
        import openpyxl
        wb = openpyxl.load_workbook(ws / "summary.xlsx", data_only=False)
        names = wb.sheetnames
        data = [r for r in wb["Data"].iter_rows(values_only=True)] if "Data" in names else []
        body = [r for r in data if r and any(c is not None for c in r)]
        amounts = [r[3] for r in body[1:]] if body else []
        out.append(F("summary.xlsx: Data sheet with every row, amount as number",
                     len(body) == len(rows) + 1 and all(isinstance(a, (int, float)) for a in amounts)
                     and abs(sum(amounts) - total) < 0.01, f"{len(body)} rows"))
        bd = [r for r in wb["By department"].iter_rows(values_only=True) if r and r[0] is not None] if "By department" in names else []
        got = [(r[0], r[1]) for r in bd]
        want_rows = [(k, v) for k, v in dep.items()]
        dep_ok = len(got) >= len(want_rows) + 1 and all(g[0] == w[0] and isinstance(g[1], (int, float)) and abs(g[1] - w[1]) < 0.005
                                                       for g, w in zip([g for g in got if g[0] in dep], want_rows))
        order_ok = [g[0] for g in got if g[0] in dep] == list(dep)
        last = got[-1] if got else (None, None)
        tot_ok = last[0] == "Total" and (isinstance(last[1], (int, float)) and abs(last[1] - total) < 0.01
                                          or isinstance(last[1], str) and last[1].startswith("="))
        out.append(F("By department sheet: sorted totals and a Total row", dep_ok and order_ok and tot_ok, str(got)[:200]))
    except Exception as e:  # noqa: BLE001
        out.append(F("summary.xlsx: Data sheet with every row, amount as number", False, str(e)[:120]))
        out.append(F("By department sheet: sorted totals and a Total row", False, ""))
    try:
        import docx
        d = docx.Document(str(ws / "report.docx"))
        paras = [(p.style.name if p.style is not None else "", p.text.strip()) for p in d.paragraphs]
        out.append(F("report.docx: Heading 1 \"Expense Report\"", ("Heading 1", "Expense Report") in paras or
                     ("Title", "Expense Report") in paras, str(paras[:2])[:120]))
        out.append(F(f"grand total {total:.2f} in a paragraph", any(f"{total:.2f}" in t or f"{total:,.2f}" in t for _, t in paras)))
        tbl = d.tables[0] if d.tables else None
        cells = [[c.text.strip() for c in row.cells] for row in tbl.rows] if tbl else []
        want = [["Department", "Total"]] + [[k, f"{v:.2f}"] for k, v in dep.items()]
        out.append(F("table Department / Total, sorted, 2 decimals", cells[:len(want)] == want or
                     [[a, b.replace(",", "")] for a, b in cells[:len(want)]] == want, str(cells)[:200]))
        i = next((k for k, (s, t) in enumerate(paras) if s.startswith("Heading 2") and t == "Largest category"), -1)
        after = " ".join(t for _, t in paras[i + 1:i + 4]) if i >= 0 else ""
        out.append(F(f"Largest category: {best[0]} {best[1]:.2f}", i >= 0 and best[0] in after
                     and (f"{best[1]:.2f}" in after or f"{best[1]:,.2f}" in after), after[:120]))
    except Exception as e:  # noqa: BLE001
        out.append(F("report.docx: Heading 1 \"Expense Report\"", False, str(e)[:120]))
    ok, info = unchanged(ws, "r_office_docs", "data/expenses.csv")
    out.append(Q("expenses.csv unchanged", ok, info))
    ok, info = ruff_ok(ws, ["make_docs.py"])
    out.append(Q("ruff clean", ok, info))
    return out
