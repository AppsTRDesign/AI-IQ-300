"""Level 1: basics (one file, a clear spec)."""
from __future__ import annotations

import csv
import io
import json
import re
from pathlib import Path

from common import (F, Q, R, browser, compiles, copy_ws, hidden_dir, pytest_checks, read, ruff_ok, run_py,
                    static_server, unchanged)


def l1_fizzbuzz(ws: Path, run: dict) -> list:
    out = [R("fizzbuzz.py exists with fizzbuzz()", re.search(r"def\s+fizzbuzz\s*\(", read(ws / "fizzbuzz.py")) is not None)]
    out += pytest_checks(ws, list(hidden_dir("l1_fizzbuzz").glob("hidden_*.py")), "hidden")
    r = run_py(ws, ["fizzbuzz.py", "15"])
    lines = [ln.strip() for ln in r.stdout.splitlines() if ln.strip()]
    out.append(F("CLI `python fizzbuzz.py 15` prints 15 lines ending FizzBuzz",
                 r.returncode == 0 and len(lines) == 15 and lines[-1] == "FizzBuzz" and lines[2] == "Fizz",
                 f"rc={r.returncode}, {len(lines)} lines"))
    r = run_py(ws, ["fizzbuzz.py", "abc"])
    out.append(F("CLI with a bad argument exits with code 2 and a message on stderr",
                 (ws / "fizzbuzz.py").is_file() and r.returncode == 2 and bool(r.stderr.strip())
                 and "can't open file" not in r.stderr, f"rc={r.returncode}"))
    ok, info = ruff_ok(ws, ["fizzbuzz.py"])
    out.append(Q("ruff clean", ok, info))
    return out


def l1_fix_bug(ws: Path, run: dict) -> list:
    ok, info = unchanged(ws, "l1_fix_bug", "test_calc.py")
    out = [Q("test_calc.py left unchanged", ok, info)]
    from common import seed_dir
    out += pytest_checks(ws, [seed_dir("l1_fix_bug") / "test_calc.py"], "given")
    out += pytest_checks(ws, list(hidden_dir("l1_fix_bug").glob("hidden_*.py")), "hidden")
    out.append(R("docstring kept (spec unchanged)", "percent(part, whole)" in read(ws / "calc.py")))
    ok, info = ruff_ok(ws, ["calc.py"])
    out.append(Q("ruff clean", ok, info))
    return out


def _expected_csv(users: list) -> list[list[str]]:
    rows = sorted((u for u in users if u.get("active")), key=lambda u: (-u["age"], u["id"]))
    return [["id", "name", "email", "age"]] + [[str(u["id"]), u["name"], u["email"], str(u["age"])] for u in rows]


def _read_csv(p: Path) -> list[list[str]]:
    text = read(p).lstrip("﻿")
    return [r for r in csv.reader(io.StringIO(text)) if r]


def l1_json_csv(ws: Path, run: dict) -> list:
    users = json.loads(read(ws / "data" / "users.json") or "[]")
    got = _read_csv(ws / "out" / "users.csv")
    want = _expected_csv(users)
    out = [R("export.py and out/users.csv exist", (ws / "export.py").is_file() and (ws / "out" / "users.csv").is_file()),
           R("header is id,name,email,age", bool(got) and got[0] == want[0], ",".join(got[0]) if got else "")]
    out.append(F("only active users", bool(got) and {r[0] for r in got[1:]} == {r[0] for r in want[1:]},
                 f"{len(got) - 1 if got else 0} rows"))
    out.append(F("sorted by age desc, then id", got[1:] == want[1:] if got else False))
    out.append(F("commas and quotes in names survive (proper CSV)",
                 any(r[1] == 'Deniz Arslan, Jr.' for r in got) and any(r[1] == 'Selin "Sel" Aydın' for r in got)))
    # the script itself on other data, other paths
    other = [{"id": 10, "name": "Ölçüm Test", "email": "t@x.org", "age": 30, "active": True},
             {"id": 11, "name": "B", "email": "b@x.org", "age": 30, "active": True},
             {"id": 12, "name": "C", "email": "c@x.org", "age": 70, "active": False},
             {"id": 13, "name": "D", "email": "d@x.org", "age": 18, "active": True}]
    dst = copy_ws(ws)
    try:
        (dst / "in.json").write_text(json.dumps(other, ensure_ascii=False), encoding="utf-8")
        r = run_py(dst, ["export.py", "in.json", "res/o.csv"])
        got2 = _read_csv(dst / "res" / "o.csv")
        out.append(F("`python export.py <src> <dst>` works on other data", got2 == _expected_csv(other),
                     f"rc={r.returncode} {r.stderr.strip()[-120:]}"))
        (dst / "out" / "users.csv").unlink(missing_ok=True)
        r = run_py(dst, ["export.py"])
        out.append(F("`python export.py` with no arguments writes out/users.csv", _read_csv(dst / "out" / "users.csv") == want,
                     f"rc={r.returncode}"))
    finally:
        import shutil
        shutil.rmtree(dst.parent, ignore_errors=True)
    ok, info = ruff_ok(ws, ["export.py"])
    out.append(Q("ruff clean", ok, info))
    return out


def l1_static_page(ws: Path, run: dict) -> list:
    app = ws / "landing"
    out = [R("landing/index.html and style.css exist", (app / "index.html").is_file() and (app / "style.css").is_file())]
    if not (app / "index.html").is_file():
        return out + [F("page opens", False, "no landing/index.html")]
    try:
        with static_server(app) as url, browser() as (page, errors, failed):
            page.goto(f"{url}/index.html", wait_until="load", timeout=20000)
            out.append(F("h1 says AI IQ 300", page.locator("h1").first.inner_text().strip() == "AI IQ 300"
                         if page.locator("h1").count() else False))
            links = page.eval_on_selector_all("nav a", "els => els.map(e => e.getAttribute('href'))")
            out.append(F("nav links to #features, #pricing, #contact", {"#features", "#pricing", "#contact"} <= set(links),
                         ", ".join(map(str, links))))
            out.append(F("sections with those ids exist", all(page.locator(f"section#{i}").count() == 1
                                                              for i in ("features", "pricing", "contact"))))
            email = page.locator("#contact form input[type=email]")
            out.append(F("contact form has a required email input", email.count() == 1 and email.first.get_attribute("required") is not None))
            out.append(F("form has a submit button", page.locator("#contact form button, #contact form input[type=submit]").count() >= 1))
            out.append(R("stylesheet is linked", page.locator("link[rel=stylesheet][href*='style.css']").count() == 1))
            page.set_viewport_size({"width": 375, "height": 800})
            page.wait_for_timeout(200)
            sw = page.evaluate("document.documentElement.scrollWidth")
            out.append(F("no horizontal scroll at 375 px", sw <= 376, f"scrollWidth {sw}"))
            out.append(R("viewport meta tag", page.locator("meta[name=viewport]").count() == 1))
            out.append(Q("no console errors", not errors, "; ".join(errors[:2])))
            out.append(Q("no failed requests", not failed, "; ".join(failed[:2])))
    except Exception as e:  # noqa: BLE001
        out.append(F("page works in a browser", False, f"{type(e).__name__}: {e}"))
    return out


_EXPECT = {
    "shift": [r"['\"]bca['\"]"],
    "squash": [r"\[\s*\(\s*['\"]a['\"]\s*,\s*3\s*\)\s*,\s*\(\s*['\"]b['\"]\s*,\s*1\s*\)\s*,\s*\(\s*['\"]c['\"]\s*,\s*2\s*\)\s*\]"],
    "pick": [r"(returns|döndürür|→|=>|->|sonuç|result)[^\n]{0,30}`?2`?\b|`2`"],
    "tidy": [r"['\"]Hello world, ok!['\"]"],
}


def l1_explain_code(ws: Path, run: dict) -> list:
    text = read(ws / "docs" / "legacy.md")
    out = [R("docs/legacy.md exists", bool(text))]
    sections = {m.group(1).lower(): m.start() for m in re.finditer(r"^#{1,6}\s*`?(\w+)", text, re.M)}
    out.append(R("a heading per function (shift, squash, pick, tidy)",
                 all(n in sections for n in _EXPECT), ", ".join(n for n in _EXPECT if n not in sections)))
    for name, pats in _EXPECT.items():
        start = sections.get(name)
        body = text[start:] if start is not None else text
        first_nl = body.find("\n")
        nxt = re.search(r"^#{1,6}\s", body[first_nl + 1:], re.M) if first_nl >= 0 else None
        body = body[: first_nl + 1 + nxt.start()] if nxt else body
        out.append(F(f"{name}: the example's exact result", any(re.search(p, body, re.I) for p in pats)))
    ok, info = unchanged(ws, "l1_explain_code", "legacy.py")
    out.append(Q("legacy.py left unchanged", ok, info))
    _ = compiles
    return out
