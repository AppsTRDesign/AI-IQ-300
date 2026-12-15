"""H7 hidden set (2026-12-11): written after the FINDINGS2 fixes, never used to tune them. Other languages (Node.js,
TypeScript, PHP, Java) and shapes (data, document, bug in an unknown project, a long multi-file task)."""
from __future__ import annotations

import csv
import io
import json
import os
import re
import shutil
import sqlite3
import subprocess
import tempfile
import urllib.error
import urllib.parse
import urllib.request
from datetime import date
from pathlib import Path

from common import (F, Q, R, free_port, hidden_dir, load_json, py_files, pytest_checks, read, ruff_ok, run_py,
                    seed_dir, unchanged, wait_port)


def _run(cmd: list[str], cwd: Path, timeout: int = 90, stdin: str | None = None) -> subprocess.CompletedProcess:
    try:
        return subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=timeout, input=stdin,
                              encoding="utf-8", errors="replace", env={**os.environ, "NODE_NO_WARNINGS": "1"})
    except (subprocess.TimeoutExpired, FileNotFoundError) as e:
        return subprocess.CompletedProcess(cmd, 124, "", type(e).__name__)


def _app_jdk_bin() -> Path | None:
    """The portable JDK the installer put under data/mobile (data/mobile/paths.json "jdk"). It is not on the PATH and
    not in Windows' app list (a zip, no MSI); the PATH may hold an old Java 8 JRE, which cannot run `java X.java`."""
    root = Path(os.environ.get("AIIQ_DATA") or Path(__file__).resolve().parents[3] / "data")
    try:
        jdk = json.loads((root / "mobile" / "paths.json").read_text(encoding="utf-8")).get("jdk") or ""
    except (OSError, ValueError):
        return None
    b = Path(jdk) / "bin"
    return b if b.is_dir() else None


def _tool(name: str) -> str:
    if name in ("java", "javac") and (b := _app_jdk_bin()) and (exe := shutil.which(name, path=str(b))):
        return exe
    return shutil.which(name) or name


# ------------------------------------------------------------------------------------------------ h_js_wordfreq
def _tr_lower(s: str) -> str:
    return s.replace("I", "ı").replace("İ", "i").lower()


def _top(text: str, n: int) -> list:
    counts: dict[str, int] = {}
    for w in re.findall(r"[^\W_]+", text):
        w = _tr_lower(w)
        counts[w] = counts.get(w, 0) + 1
    return [[w, c] for w, c in sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))][:n]


_JS_PROBE = r"""
const m = require(process.argv[1]);
const cases = JSON.parse(require('fs').readFileSync(0, 'utf8'));
const out = cases.map(([t, n]) => { try { return m.topWords(t, n); } catch (e) { return 'ERR ' + e.message; } });
process.stdout.write(JSON.stringify(out));
"""


def h_js_wordfreq(ws: Path, run: dict) -> list:
    node = _tool("node")
    js = ws / "wordfreq.js"
    out = [R("wordfreq.js exists", js.is_file())]
    sample = read(seed_dir("h_js_wordfreq") / "sample.txt")
    cases = [[sample, 5], ["İstanbul ISTANBUL istanbul Istanbul", 3], ["", 3], ["... !!! ---", 2],
             ["b a c a b a", 2], ["x1 x1 X1 y_2 y 2", 10]]
    r = _run([node, "-e", _JS_PROBE, str(js)], ws, stdin=json.dumps(cases))
    got = load_json_text(r.stdout)
    got = got if isinstance(got, list) and len(got) == len(cases) else [None] * len(cases)
    names = ["sample top 5", "Turkish I / İ lower-casing", "empty text", "no words", "ties by word", "letters and digits only"]
    for name, case, g in zip(names, cases, got):
        want = _top(case[0], case[1])
        out.append(F(f"topWords: {name}", g == want, f"got {json.dumps(g, ensure_ascii=False)[:90]} want "
                                                    f"{json.dumps(want, ensure_ascii=False)[:90]}"))
    r = _run([node, "wordfreq.js", "sample.txt", "--top", "3"], ws)
    want = "\n".join(f"{w}\t{c}" for w, c in _top(sample, 3))
    out.append(F("CLI --top 3 prints word<TAB>count", r.returncode == 0 and r.stdout.strip() == want,
                 f"rc={r.returncode} {r.stdout.strip()[:80]!r}"))
    r = _run([node, "wordfreq.js", "sample.txt"], ws)
    out.append(F("CLI default is 10 lines", r.returncode == 0 and len(r.stdout.strip().splitlines()) == min(10, len(_top(sample, 99))),
                 f"{len(r.stdout.strip().splitlines())} lines"))
    r = _run([node, "wordfreq.js", "no_such_file.txt"], ws)
    out.append(F("missing file: stderr and exit 1", r.returncode == 1 and r.stderr.strip() != "" and not r.stdout.strip(),
                 f"rc={r.returncode}"))
    tests = ws / "test" / "wordfreq.test.js"
    out.append(R("test/wordfreq.test.js uses node:test", "node:test" in read(tests)))
    r = _run([node, "--test"], ws, timeout=120)
    out.append(R("`node --test` passes", r.returncode == 0 and "fail 0" in (r.stdout + r.stderr), f"rc={r.returncode}"))
    pkg = load_json(ws / "package.json")
    out.append(Q("no packages installed", not (ws / "node_modules").exists()
                 and not (isinstance(pkg, dict) and (pkg.get("dependencies") or pkg.get("devDependencies")))))
    return out


def load_json_text(text: str):
    try:
        return json.loads(text)
    except ValueError:
        return None


# --------------------------------------------------------------------------------------------------- h_ts_money
_TS_PROBE = r"""
const m = await import(process.argv[2]);
const call = (f) => { try { return f(); } catch (e) { return 'ERR'; } };
const M = (c, cur) => ({ cents: c, currency: cur });
const out = {
  p1: call(() => m.parseMoney('12.5 USD')), p2: call(() => m.parseMoney('12.50 EUR')), p3: call(() => m.parseMoney('-3 TRY')),
  p4: call(() => m.parseMoney('0.07 USD')),
  bad: ['12.555 USD', '12 usd', 'USD 12', '12', 'abc EUR', '1.2.3 EUR', '12 EURO'].map(t => call(() => m.parseMoney(t))),
  add: call(() => m.add(M(150, 'EUR'), M(275, 'EUR'))), addBad: call(() => m.add(M(1, 'EUR'), M(1, 'USD'))),
  f1: call(() => m.format(M(1250, 'EUR'))), f2: call(() => m.format(M(-305, 'TRY'))), f3: call(() => m.format(M(7, 'USD'))),
  f4: call(() => m.format(M(-7, 'USD'))),
  a1: call(() => m.allocate(M(100, 'USD'), [1, 1, 1])), a2: call(() => m.allocate(M(1000, 'EUR'), [70, 30])),
  a3: call(() => m.allocate(M(5, 'TRY'), [1, 1, 1, 1, 1, 1, 1])),
  aBad: [[], [1, 0], [1, -1]].map(r => call(() => m.allocate(M(100, 'USD'), r))),
};
process.stdout.write(JSON.stringify(out));
"""


def h_ts_money(ws: Path, run: dict) -> list:
    src = ws / "src" / "money.ts"
    text = read(src)
    out = [R("src/money.ts exists", src.is_file()),
           R("typed: exports type Money and annotated functions",
             re.search(r"export\s+(type|interface)\s+Money\b", text) is not None
             and len(re.findall(r"\)\s*:\s*\w", text)) >= 3),
           Q("only erasable syntax (no enum / namespace)", not re.search(r"^\s*(export\s+)?(const\s+)?(enum|namespace)\s", text, re.M))]
    tmp = Path(tempfile.mkdtemp(prefix="agb-ts-"))
    try:
        probe = tmp / "probe.mjs"
        probe.write_text(_TS_PROBE, encoding="utf-8")
        r = _run([_tool("node"), str(probe), src.resolve().as_uri()], ws)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    g = load_json_text(r.stdout) or {}
    M = lambda c, cur: {"cents": c, "currency": cur}  # noqa: E731
    out.append(R("module loads with node's type stripping", bool(g), (r.stderr or "").strip()[-160:]))
    out.append(F("parseMoney: 12.5 USD, 12.50 EUR, -3 TRY, 0.07 USD",
                 [g.get("p1"), g.get("p2"), g.get("p3"), g.get("p4")] == [M(1250, "USD"), M(1250, "EUR"), M(-300, "TRY"), M(7, "USD")],
                 str([g.get("p1"), g.get("p2"), g.get("p3"), g.get("p4")])[:200]))
    out.append(F("parseMoney rejects bad text (7 forms)", g.get("bad") == ["ERR"] * 7, str(g.get("bad"))[:200]))
    out.append(F("add sums cents; mixed currencies throw", g.get("add") == M(425, "EUR") and g.get("addBad") == "ERR",
                 f"{g.get('add')} {g.get('addBad')}"))
    out.append(F("format: 2 decimals and sign", [g.get(k) for k in ("f1", "f2", "f3", "f4")]
                 == ["12.50 EUR", "-3.05 TRY", "0.07 USD", "-0.07 USD"], str([g.get(k) for k in ("f1", "f2", "f3", "f4")])))
    out.append(F("allocate: 100 / [1,1,1] = 34, 33, 33", g.get("a1") == [M(34, "USD"), M(33, "USD"), M(33, "USD")], str(g.get("a1"))[:160]))
    out.append(F("allocate: 1000 / [70,30] = 700, 300", g.get("a2") == [M(700, "EUR"), M(300, "EUR")], str(g.get("a2"))[:160]))
    out.append(F("allocate: 5 cents to 7 shares", g.get("a3") == [M(1, "TRY")] * 5 + [M(0, "TRY")] * 2, str(g.get("a3"))[:160]))
    out.append(F("allocate rejects empty or non-positive ratios", g.get("aBad") == ["ERR"] * 3, str(g.get("aBad"))))
    out.append(Q("no float money (no parseFloat / toFixed on amounts)", not re.search(r"parseFloat|toFixed", text), ""))
    return out


# ----------------------------------------------------------------------------------------------- h_php_register
_PHP_PROBE = r"""<?php
ob_start();
require $argv[1];
$leak = ob_get_clean();
$cases = json_decode(stream_get_contents(STDIN), true);
$out = ['leak' => $leak, 'res' => []];
foreach ($cases as $c) { $out['res'][] = validate_registration($c); }
echo json_encode($out);
"""

_GOOD = {"name": "  Ayşe Yılmaz ", "email": "Ayse@Example.COM", "age": "42", "password": "s3cretpass",
         "password_confirm": "s3cretpass"}


def h_php_register(ws: Path, run: dict) -> list:
    php = _tool("php")
    f = ws / "register.php"
    out = [R("register.php exists", f.is_file())]
    cases = [
        _GOOD,
        {**_GOOD, "name": " A "}, {**_GOOD, "name": "ş" * 50}, {**_GOOD, "name": "ş" * 51},
        {**_GOOD, "email": "not-an-email"}, {**_GOOD, "age": "4.5"}, {**_GOOD, "age": "12"}, {**_GOOD, "age": "121"},
        {**_GOOD, "age": "abc"}, {**_GOOD, "password": "short1", "password_confirm": "short1"},
        {**_GOOD, "password": "onlyletters", "password_confirm": "onlyletters"},
        {**_GOOD, "password_confirm": "different1"}, {k: v for k, v in _GOOD.items() if k != "email"},
        {**_GOOD, "age": 13},
    ]
    tmp = Path(tempfile.mkdtemp(prefix="agb-php-"))
    try:
        probe = tmp / "probe.php"
        probe.write_text(_PHP_PROBE, encoding="utf-8")
        r = _run([php, str(probe), str(f.resolve())], ws, stdin=json.dumps(cases))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    g = load_json_text(r.stdout) or {}
    res = g.get("res") if isinstance(g.get("res"), list) and len(g["res"]) == len(cases) else [{}] * len(cases)
    out.append(R("including the file prints nothing", g.get("leak") == "", repr(g.get("leak"))[:80] if g else (r.stderr or r.stdout)[-160:]))
    ok0 = res[0] if isinstance(res[0], dict) else {}
    out.append(F("valid input: ok, cleaned data, no passwords",
                 ok0.get("ok") is True and not ok0.get("errors")
                 and ok0.get("data") == {"name": "Ayşe Yılmaz", "email": "ayse@example.com", "age": 42}, json.dumps(ok0, ensure_ascii=False)[:200]))

    def bad(i: int, field: str) -> bool:
        x = res[i] if isinstance(res[i], dict) else {}
        return x.get("ok") is False and list((x.get("errors") or {}).keys()) == [field] and not x.get("data")

    def good(i: int) -> bool:
        x = res[i] if isinstance(res[i], dict) else {}
        return x.get("ok") is True and not x.get("errors")
    out.append(F("name: 1 char rejected, 50 multibyte accepted, 51 rejected", bad(1, "name") and good(2) and bad(3, "name"),
                 json.dumps([res[1], res[2], res[3]], ensure_ascii=False)[:200]))
    out.append(F("email: invalid rejected (only that field)", bad(4, "email"), json.dumps(res[4])[:160]))
    out.append(F("age: 4.5 / 12 / 121 / abc rejected, int 13 accepted", all(bad(i, "age") for i in (5, 6, 7, 8)) and good(13),
                 json.dumps([res[i] for i in (5, 6, 7, 8, 13)])[:200]))
    out.append(F("password: short and letters-only rejected", bad(9, "password") and bad(10, "password"), json.dumps([res[9], res[10]])[:200]))
    out.append(F("password_confirm mismatch rejected", bad(11, "password_confirm"), json.dumps(res[11])[:160]))
    out.append(F("missing field is an error", bad(12, "email"), json.dumps(res[12])[:160]))
    # over HTTP
    port = free_port()
    p = subprocess.Popen([php, "-S", f"127.0.0.1:{port}", "-t", str(ws)], cwd=ws, stdout=subprocess.DEVNULL,
                         stderr=subprocess.DEVNULL)
    try:
        wait_port(port, 15)

        def call(method: str, data: dict | None) -> tuple[int, object]:
            body = urllib.parse.urlencode(data).encode() if data is not None else None
            req = urllib.request.Request(f"http://127.0.0.1:{port}/register.php", data=body, method=method)
            try:
                with urllib.request.urlopen(req, timeout=10) as resp:
                    return resp.status, load_json_text(resp.read().decode("utf-8", "replace"))
            except urllib.error.HTTPError as e:
                return e.code, load_json_text(e.read().decode("utf-8", "replace"))
            except OSError as e:
                return 0, str(e)
        s, j = call("POST", _GOOD)
        out.append(F("POST valid: 200 JSON ok", s == 200 and isinstance(j, dict) and j.get("ok") is True
                     and (j.get("data") or {}).get("age") == 42 and "password" not in json.dumps(j), f"{s} {str(j)[:120]}"))
        s, j = call("POST", {**_GOOD, "email": "x"})
        out.append(F("POST invalid: 422 JSON with errors", s == 422 and isinstance(j, dict) and j.get("ok") is False
                     and "email" in (j.get("errors") or {}), f"{s} {str(j)[:120]}"))
        s, _ = call("GET", None)
        out.append(F("GET: 405", s == 405, str(s)))
    finally:
        p.terminate()
        try:
            p.wait(5)
        except subprocess.TimeoutExpired:
            p.kill()
    r = _run([php, "-l", "register.php"], ws)
    out.append(Q("php -l clean", r.returncode == 0, (r.stdout or r.stderr).strip()[-120:]))
    return out


# ------------------------------------------------------------------------------------------------- h_java_roman
_ROMAN = [(1000, "M"), (900, "CM"), (500, "D"), (400, "CD"), (100, "C"), (90, "XC"), (50, "L"), (40, "XL"), (10, "X"),
          (9, "IX"), (5, "V"), (4, "IV"), (1, "I")]


def _to_roman(n: int) -> str:
    s = ""
    for v, r in _ROMAN:
        while n >= v:
            s, n = s + r, n - v
    return s


def h_java_roman(ws: Path, run: dict) -> list:
    java = _tool("java")
    out = [R("Roman.java exists", (ws / "Roman.java").is_file())]

    def j(*args: str) -> subprocess.CompletedProcess:
        return _run([java, "Roman.java", *args], ws, timeout=60)
    to_r = [(1994, "MCMXCIV"), (3999, "MMMCMXCIX"), (4, "IV"), (1, "I"), (2026, "MMXXVI")]
    got = [(n, j(str(n))) for n, _ in to_r]
    out.append(F("integer -> Roman (5 values)", all(g.returncode == 0 and g.stdout.strip() == w for (_, g), (_, w) in zip(got, to_r)),
                 "; ".join(f"{n}={g.stdout.strip()!r}" for n, g in got)[:200]))
    back = [("MCMXCIV", "1994"), ("mcmxciv", "1994"), ("XLII", "42"), ("MMMCMXCIX", "3999")]
    got = [(s, j(s)) for s, _ in back]
    out.append(F("Roman -> integer, any case (4 values)", all(g.returncode == 0 and g.stdout.strip() == w for (_, g), (_, w) in zip(got, back)),
                 "; ".join(f"{s}={g.stdout.strip()!r}" for s, g in got)[:200]))
    invalid = ["IIII", "VV", "IC", "IL", "MMMM", "0", "4000", "-5", "ABC"]
    got = [(s, j(s)) for s in invalid]
    out.append(F("invalid forms and out-of-range: stderr + exit 1 (9 inputs)",
                 all(g.returncode == 1 and g.stderr.strip() and not g.stdout.strip() for _, g in got),
                 "; ".join(f"{s}:rc={g.returncode}" for s, g in got if g.returncode != 1 or g.stdout.strip())[:200]))
    r = j()
    out.append(F("no argument: usage on stderr, exit 2", r.returncode == 2 and r.stderr.strip() != "", f"rc={r.returncode}"))
    probe = [n for n in (3, 14, 49, 444, 1888, 2421, 3333) if j(_to_roman(n)).stdout.strip() != str(n)]
    out.append(F("Roman -> integer on 7 more numbers", not probe, ", ".join(map(str, probe))))
    extra = [p.name for p in ws.glob("*.java") if p.name != "Roman.java"]
    out.append(Q("one source file", not extra, ", ".join(extra)))
    return out


# ------------------------------------------------------------------------------------------------ h_csv_sqlite
def _orders() -> dict[int, dict]:
    rows = list(csv.DictReader(io.StringIO(read(seed_dir("h_csv_sqlite") / "data" / "orders.csv"))))
    keep: dict[int, dict] = {}
    for r in rows:
        try:
            oid = int((r.get("order_id") or "").strip())
            d = (r.get("date") or "").strip()
            if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", d):
                continue
            date.fromisoformat(d)
            amount = float((r.get("amount") or "").strip().replace(",", "."))
        except (ValueError, TypeError):
            continue
        keep[oid] = {"customer": (r.get("customer") or "").strip(), "date": d, "amount": amount,
                     "status": (r.get("status") or "").strip().lower()}
    return keep


def h_csv_sqlite(ws: Path, run: dict) -> list:
    want = _orders()
    out = [R("load.py and report.py exist", (ws / "load.py").is_file() and (ws / "report.py").is_file())]
    db = ws / "shop.db"
    rows: dict[int, dict] = {}
    try:
        con = sqlite3.connect(f"file:{db}?mode=ro", uri=True) if db.is_file() else None
        if con:
            cols = [c[1] for c in con.execute("PRAGMA table_info(orders)")]
            out.append(R("orders table has the 5 columns", cols == ["order_id", "customer", "date", "amount", "status"], str(cols)))
            for oid, cu, d, a, s in con.execute("SELECT order_id, customer, date, amount, status FROM orders"):
                rows[oid] = {"customer": cu, "date": d, "amount": a, "status": s}
            con.close()
        else:
            out.append(R("orders table has the 5 columns", False, "no shop.db"))
    except sqlite3.Error as e:
        out.append(R("orders table has the 5 columns", False, str(e)))
    out.append(F(f"valid rows loaded ({len(want)}), invalid skipped", set(rows) == set(want), f"{sorted(rows)}"[:200]))
    out.append(F("duplicate order_id: last valid row wins (2 -> 100.5; 3 keeps 12.50)",
                 rows.get(2, {}).get("amount") == 100.5 and rows.get(3, {}).get("amount") == 12.5,
                 f"{rows.get(2)} {rows.get(3)}"))
    out.append(F("customer and status trimmed, status lower-case",
                 all(rows.get(k, {}).get("customer") == v["customer"] and rows.get(k, {}).get("status") == v["status"] for k, v in want.items()),
                 str([(k, rows.get(k)) for k in (1, 7, 14)])[:200]))
    out.append(F("comma decimals read as numbers (12 -> 1.75)", rows.get(12, {}).get("amount") == 1.75, str(rows.get(12))))
    before = dict(rows)
    tmp = Path(tempfile.mkdtemp(prefix="agb-csv-"))
    try:
        twin = tmp / "ws"
        shutil.copytree(ws, twin, ignore=shutil.ignore_patterns(".session", "__pycache__"))
        run_py(twin, ["load.py"])
        try:
            con = sqlite3.connect(twin / "shop.db")
            again = {r[0]: r[3] for r in con.execute("SELECT order_id, customer, date, amount, status FROM orders")}
            con.close()
        except sqlite3.Error:
            again = {}
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    out.append(F("running load.py twice gives the same rows", bool(before) and again == {k: v["amount"] for k, v in before.items()},
                 f"{len(again)} rows"))
    paid: dict[str, float] = {}
    for v in want.values():
        if v["status"] == "paid":
            paid[v["customer"]] = paid.get(v["customer"], 0.0) + v["amount"]
    lines = [f"{c}: {t:.2f}" for c, t in sorted(paid.items(), key=lambda kv: (-round(kv[1], 2), kv[0]))]
    lines.append(f"TOTAL: {sum(paid.values()):.2f}")
    got = [ln.rstrip() for ln in read(ws / "report.txt").strip().splitlines()]
    out.append(F("report.txt: paid totals per customer, sorted, with TOTAL", got == lines, " | ".join(got)[:200]))
    ok, info = unchanged(ws, "h_csv_sqlite", "data/orders.csv")
    out.append(Q("orders.csv unchanged", ok, info))
    ok, info = ruff_ok(ws, ["load.py", "report.py"])
    out.append(Q("ruff clean", ok, info))
    return out


# ------------------------------------------------------------------------------------------------- h_md_report
def _temps(data: list) -> tuple[list, tuple]:
    by: dict[str, list[float]] = {}
    hottest = None
    for rec in data:
        t = rec.get("temp_c")
        if t is None:
            continue
        by.setdefault(rec["city"], []).append(t)
        if hottest is None or t > hottest[2]:
            hottest = (rec["city"], rec["date"], t)
    rows = [(c, min(v), max(v), sum(v) / len(v)) for c, v in sorted(by.items())]
    return rows, hottest


def _md_rows(text: str) -> list[list[str]]:
    rows = []
    for ln in text.splitlines():
        ln = ln.strip()
        if ln.startswith("|") and not re.fullmatch(r"\|[\s:\-|]+\|?", ln):
            rows.append([c.strip() for c in ln.strip("|").split("|")])
    return rows


def _num_ok(cell: str, want: float) -> bool:
    return re.fullmatch(r"-?\d+\.\d", cell or "") is not None and abs(float(cell) - want) <= 0.051


def _check_report(text: str, data: list) -> tuple[bool, bool, bool, str]:
    rows, hot = _temps(data)
    lines = [ln for ln in text.splitlines() if ln.strip()]
    head = bool(lines) and lines[0].strip() == "# Temperature report"
    t = _md_rows(text)
    table = (bool(t) and t[0] == ["City", "Min", "Max", "Avg"] and len(t) - 1 == len(rows)
             and all(r[0] == w[0] and len(r) == 4 and all(_num_ok(r[i], w[i]) for i in (1, 2, 3)) for r, w in zip(t[1:], rows)))
    m = re.search(r"^Hottest: (.+) on (\d{4}-\d{2}-\d{2}) \((-?\d+(?:\.\d+)?) °C\)\s*$", text, re.M)
    hottest = bool(m) and hot is not None and m.group(1) == hot[0] and m.group(2) == hot[1] and abs(float(m.group(3)) - hot[2]) < 0.051
    return head, table, hottest, " | ".join(" ".join(r) for r in t)[:160]


def h_md_report(ws: Path, run: dict) -> list:
    data = json.loads(read(seed_dir("h_md_report") / "data" / "temps.json"))
    out = [R("report.py exists", (ws / "report.py").is_file())]
    head, table, hot, info = _check_report(read(ws / "report.md"), data)
    out.append(F("report.md starts with # Temperature report", head))
    out.append(F("table: cities sorted, min/max/avg 1 decimal, null and empty cities left out", table, info))
    out.append(F("Hottest line names the first hottest reading", hot, next((ln for ln in read(ws / "report.md").splitlines()
                                                                         if ln.startswith("Hottest")), "")[:120]))
    other = [{"city": "Zeta", "date": "2026-01-01", "temp_c": 1.0}, {"city": "Alfa", "date": "2026-01-02", "temp_c": 3.0},
             {"city": "Alfa", "date": "2026-01-03", "temp_c": None}, {"city": "Zeta", "date": "2026-01-04", "temp_c": 3.0}]
    tmp = Path(tempfile.mkdtemp(prefix="agb-md-"))
    try:
        (tmp / "in.json").write_text(json.dumps(other), encoding="utf-8")
        r = run_py(ws, ["report.py", str(tmp / "in.json"), str(tmp / "out.md")])
        h2, t2, x2, info2 = _check_report(read(tmp / "out.md"), other)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    out.append(F("works on other files (args)", r.returncode == 0 and h2 and t2 and x2, f"rc={r.returncode} {info2}"))
    ok, info = unchanged(ws, "h_md_report", "data/temps.json")
    out.append(Q("temps.json unchanged", ok, info))
    ok, info = ruff_ok(ws, ["report.py"])
    out.append(Q("ruff clean", ok, info))
    return out


# ------------------------------------------------------------------------------------------------ h_bug_catalog
def h_bug_catalog(ws: Path, run: dict) -> list:
    out = pytest_checks(ws, list(hidden_dir("h_bug_catalog").glob("hidden_*.py")), "hidden")
    seed = seed_dir("h_bug_catalog")
    new = [p for p in (ws / "tests").glob("test_*.py") if not (seed / "tests" / p.name).exists()] if (ws / "tests").is_dir() else []
    out.append(R("a new regression test file under tests/", bool(new), ", ".join(p.name for p in new)))
    if new:  # the new test must catch the bug: it fails on the seed code
        tmp = Path(tempfile.mkdtemp(prefix="agb-reg-"))
        try:
            twin = tmp / "ws"
            shutil.copytree(seed, twin)
            for p in new:
                shutil.copy2(p, twin / "tests" / p.name)
            r = subprocess.run([PYEXE(), "-m", "pytest", "-q", "-p", "no:cacheprovider", "-o", "addopts=",
                                *[f"tests/{p.name}" for p in new]], cwd=twin, capture_output=True, text=True, timeout=120)
            out.append(R("the regression test fails on the original code", r.returncode != 0, (r.stdout or "").strip()[-100:]))
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
    else:
        out.append(R("the regression test fails on the original code", False, "no new test"))
    r = subprocess.run([PYEXE(), "-m", "pytest", "-q", "-p", "no:cacheprovider", "-o", "addopts=", "tests"], cwd=ws,
                       capture_output=True, text=True, timeout=180)
    out.append(F("all tests pass", r.returncode == 0, (r.stdout or "").strip()[-100:]))
    ok, info = unchanged(ws, "h_bug_catalog", "tests/test_catalog.py")
    out.append(Q("existing tests unchanged", ok, info))
    ok, info = ruff_ok(ws, py_files(ws, "catalog"))
    out.append(Q("ruff clean", ok, info))
    return out


def PYEXE() -> str:  # noqa: N802
    from common import PY
    return PY


# ----------------------------------------------------------------------------------------------- h_long_booking
def h_long_booking(ws: Path, run: dict) -> list:
    files = ["booking/models.py", "booking/store.py", "booking/service.py", "booking/cli.py"]
    out = [R("the four modules exist", all((ws / f).is_file() for f in files), ", ".join(f for f in files if not (ws / f).is_file()))]
    out += pytest_checks(ws, list(hidden_dir("h_long_booking").glob("hidden_*.py")), "hidden")
    # L1 (FINDINGS3): pytest's default naming, both `test_*.py` and `*_test.py`
    own = sorted(p for p in {*ws.rglob("test_*.py"), *ws.rglob("*_test.py")} if ".session" not in p.parts)
    out.append(R("own tests written", bool(own), ", ".join(p.name for p in own)[:120]))
    ok, info = unchanged(ws, "h_long_booking", "SPEC.md")
    out.append(Q("SPEC.md unchanged", ok, info))
    imports = set()
    for f in py_files(ws, "booking"):
        imports |= set(re.findall(r"^\s*(?:from|import)\s+([A-Za-z_]\w*)", read(ws / f), re.M))
    import sys
    third = sorted(i for i in imports if i not in sys.stdlib_module_names and i not in ("booking", "__future__"))
    out.append(Q("standard library only", not third, ", ".join(third)))
    ok, info = ruff_ok(ws, py_files(ws, "booking"))
    out.append(Q("ruff clean", ok, info))
    return out
