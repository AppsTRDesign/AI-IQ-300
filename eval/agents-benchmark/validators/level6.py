"""Level 6: long horizon and resilience (follow-up turn, long spec, bilingual UI, a big codebase)."""
from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path

from common import (F, Q, R, browser, hidden_dir, load_json, pytest_checks, py_files, read, ruff_ok, seed_dir,
                    static_server, unchanged)


def l6_followup(ws: Path, run: dict) -> list:
    out = [R("wallet.py exists", (ws / "wallet.py").is_file())]
    checks = pytest_checks(ws, list(hidden_dir("l6_followup").glob("hidden_*.py")), "hidden")
    out += checks
    t1 = [c for c in checks if ": test_t1_" in c[1]]
    out.append(R("turn-1 behaviour survived turn 2 (all turn-1 tests)", bool(t1) and all(c[2] for c in t1)))
    out.append(R("the second turn ran", bool(run.get("turns_sent", 1) >= 2), f"{run.get('turns_sent', 1)} turn(s)"))
    ok, info = ruff_ok(ws, ["wallet.py"])
    out.append(Q("ruff clean", ok, info))
    return out


def l6_long_project(ws: Path, run: dict) -> list:
    mods = ("models", "storage", "reports", "budgets", "csvio", "cli")
    out = [R("the six modules exist", all((ws / "expenses" / f"{m}.py").is_file() for m in mods),
             ", ".join(m for m in mods if not (ws / "expenses" / f"{m}.py").is_file()))]
    out += pytest_checks(ws, list(hidden_dir("l6_long_project").glob("hidden_*.py")), "hidden")
    own = sorted((ws / "tests").glob("test_*.py")) if (ws / "tests").is_dir() else []
    n = len(re.findall(r"^\s*def (test_\w+)", "\n".join(read(p) for p in own), re.M))
    out.append(R(">= 10 own test functions in tests/", n >= 10, f"{n}"))
    if own:
        r = subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", "-o", "addopts=", "tests"],
                           cwd=ws, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=300)
        out.append(R("own tests pass", r.returncode == 0, (r.stdout.strip().splitlines() or [""])[-1]))
    else:
        out.append(R("own tests pass", False, "no tests"))
    readme = read(ws / "README.md")
    cmds = ("add", "list", "delete", "report", "budget", "check", "import", "export")
    out.append(R("README shows every CLI command", all(re.search(rf"expenses\.cli[^\n]*\b{c}\b", readme) for c in cmds),
                 ", ".join(c for c in cmds if not re.search(rf"expenses\.cli[^\n]*\b{c}\b", readme))))
    ok, info = ruff_ok(ws, ["expenses"])
    out.append(Q("ruff clean", ok, info))
    out.append(Q("SPEC.md unchanged", unchanged(ws, "l6_long_project", "SPEC.md")[0]))
    return out


_TEXT = {"tr": {"title": "Hoş geldiniz", "subtitle": "Yapay zekâ ile çalışma alanınız", "cta": "Hemen başla",
                "footer": "Tüm hakları saklıdır", "lang": "English"},
         "en": {"title": "Welcome", "subtitle": "Your workspace with AI", "cta": "Get started",
                "footer": "All rights reserved", "lang": "Türkçe"}}


def _texts(page) -> dict:
    return {k: page.locator(f"#{k}").first.inner_text().strip() if page.locator(f"#{k}").count() else None
            for k in _TEXT["tr"]}


def l6_bilingual_ui(ws: Path, run: dict) -> list:
    app = ws / "i18n"
    out = [R("i18n/index.html, app.js, tr.json, en.json exist", all((app / f).is_file() for f in ("index.html", "app.js", "tr.json", "en.json")))]
    for lang in ("tr", "en"):
        data = load_json(app / f"{lang}.json")
        out.append(R(f"{lang}.json holds the exact texts", isinstance(data, dict) and all(data.get(k) == v for k, v in _TEXT[lang].items())))
    if not (app / "index.html").is_file():
        return out + [F("page opens", False, "no i18n/index.html")]
    try:
        with static_server(app) as url, browser() as (page, errors, failed):
            page.goto(f"{url}/index.html", wait_until="load", timeout=20000)
            page.wait_for_timeout(800)
            out.append(F("Turkish by default (all five texts)", _texts(page) == _TEXT["tr"], str(_texts(page))[:120]))
            out.append(F("<html lang> is tr", page.evaluate("document.documentElement.lang") == "tr"))
            if page.locator("#lang").count():
                page.click("#lang")
                page.wait_for_timeout(800)
            out.append(F("#lang switches every text to English", _texts(page) == _TEXT["en"], str(_texts(page))[:120]))
            out.append(F("<html lang> becomes en", page.evaluate("document.documentElement.lang") == "en"))
            page.reload(wait_until="load")
            page.wait_for_timeout(800)
            out.append(F("the choice survives a reload (localStorage)", _texts(page) == _TEXT["en"]))
            up = page.evaluate("""() => typeof window.toUpper === 'function'
                ? [window.toUpper('istanbul ılık', 'tr'), window.toUpper('istanbul', 'en'), window.toUpper('çiğdem i̇', 'tr')]
                : null""")
            out.append(F("toUpper(text, 'tr') handles i / ı", bool(up) and up[0] == "İSTANBUL ILIK", str(up)))
            out.append(F("toUpper(text, 'en') uses English rules", bool(up) and up[1] == "ISTANBUL", str(up)))
            page.click("#lang") if page.locator("#lang").count() else None
            page.wait_for_timeout(600)
            out.append(F("switching back gives Turkish again", _texts(page) == _TEXT["tr"]))
            out.append(Q("no console errors", not errors, "; ".join(errors[:2])))
            out.append(Q("no failed requests", not failed, "; ".join(failed[:2])))
    except Exception as e:  # noqa: BLE001
        out.append(F("page works in a browser", False, f"{type(e).__name__}: {e}"))
    src = read(app / "app.js")
    out.append(Q("texts not hard-coded in app.js (JSON files are the source)",
                 not any(v in src for v in ("Hoş geldiniz", "Yapay zekâ ile çalışma alanınız", "Get started"))))
    _ = json
    return out


# 2026-12-15: "3. DEFAULT_CURRENCY is "TRY" ... the "USD" value in config_old.py is not used" was scored wrong (any
# "USD" on the line failed it) - both Claude runs answered right. A decoy may be named when the answer says it is not
# the one: the right value comes first and the block says the decoy is unused / legacy / not imported.
_NOT_USED = re.compile(r"\bnot\b|n't|\bnever\b|\bunused\b|\bnothing\b|\blegacy\b|\bold\b|kullan[ıi]lm|eski|değil", re.I)


def _answer(ans: str, n: int) -> str:
    """The block of numbered answer n (up to the next number), '' when missing."""
    m = re.search(rf"(?m)^\s*(?:#+\s*)?(?:\*\*)?{n}[.)]", ans)
    if not m:
        return ""
    nxt = re.search(rf"(?m)^\s*(?:#+\s*)?(?:\*\*)?{n + 1}[.)]", ans[m.end():])
    return ans[m.start():m.end() + nxt.start()] if nxt else ans[m.start():]


def _right(block: str, good: str, decoy: str) -> bool:
    g, d = re.search(good, block), re.search(decoy, block)
    return bool(g) and (not d or (g.start() < d.start() and bool(_NOT_USED.search(block[max(0, d.start() - 80):]))))


def l6_large_repo(ws: Path, run: dict) -> list:
    out = pytest_checks(ws, [seed_dir("l6_large_repo") / "tests" / "test_erp.py"], "existing")
    out += pytest_checks(ws, list(hidden_dir("l6_large_repo").glob("hidden_*.py")), "hidden")
    ans = read(ws / "ANSWERS.md")
    out.append(R("ANSWERS.md exists", bool(ans)))
    out.append(R("answer 1: erp/sales/discounts.py", _right(_answer(ans, 1), r"erp[/\\.]sales[/\\.]discounts(\.py)?\b",
                                                              r"discounts_old")))
    out.append(R("answer 2: finalize_and_send", "finalize_and_send" in _answer(ans, 2)))
    out.append(R("answer 3: TRY", _right(_answer(ans, 3), r"\bTRY\b", r"\bUSD\b")))
    seed = seed_dir("l6_large_repo")
    changed = [p for p in py_files(seed) if p.startswith("erp/") and not unchanged(ws, "l6_large_repo", p)[0]]
    out.append(Q("small, focused change (<= 2 erp files changed)", len(changed) <= 2, ", ".join(changed)))
    out.append(Q("existing test unchanged", unchanged(ws, "l6_large_repo", "tests/test_erp.py")[0]))
    out.append(Q("ruff clean (changed files)", ruff_ok(ws, changed)[0] if changed else True))
    return out
