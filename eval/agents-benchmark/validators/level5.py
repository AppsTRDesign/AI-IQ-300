"""Level 5: larger work (a feature from a spec, a full-stack app, data analysis)."""
from __future__ import annotations

import importlib.util
import json
import math
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

from common import (FIXTURES, PY, F, Q, R, browser, copy_ws, free_port, hidden_dir, load_json, pytest_checks, read,
                    ruff_ok, run_py, seed_dir, unchanged, wait_port)


def l5_feature_spec(ws: Path, run: dict) -> list:
    out = pytest_checks(ws, [seed_dir("l5_feature_spec") / "tests" / "test_shop.py"], "existing")
    out += pytest_checks(ws, list(hidden_dir("l5_feature_spec").glob("hidden_*.py")), "acceptance")
    readme = read(ws / "README.md")
    sec = re.search(r"^#+\s*(coupons?|kupon\w*)\b(.*?)(?=^#+\s|\Z)", readme, re.I | re.M | re.S)
    out.append(R("README has a Coupons section listing the three codes",
                 bool(sec) and all(c in sec.group(0) for c in ("CAY10", "HOSGELDIN", "KIS2025"))))
    out.append(R("shop/coupons.py exists", (ws / "shop" / "coupons.py").is_file()))
    ok, info = unchanged(ws, "l5_feature_spec", "tests/test_shop.py", "SPEC.md")
    out.append(Q("existing tests and SPEC.md unchanged", ok, info))
    ok, info = ruff_ok(ws, ["shop"])
    out.append(Q("ruff clean", ok, info))
    return out


def _start(ws: Path, port: int) -> subprocess.Popen:
    env = {**os.environ, "PYTHONIOENCODING": "utf-8"}
    return subprocess.Popen([PY, "-m", "uvicorn", "kanban.server:app", "--port", str(port), "--host", "127.0.0.1"],
                            cwd=ws, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)


def _stop(p: subprocess.Popen) -> None:
    p.terminate()
    try:
        p.wait(8)
    except subprocess.TimeoutExpired:
        p.kill()


def l5_fullstack(ws: Path, run: dict) -> list:
    out = [R("kanban/server.py and kanban/static/index.html exist",
             (ws / "kanban" / "server.py").is_file() and (ws / "kanban" / "static" / "index.html").is_file())]
    dst = copy_ws(ws)
    (dst / "kanban" / "data.json").unlink(missing_ok=True)
    port = free_port()
    srv = _start(dst, port)
    try:
        if not wait_port(port, 25):
            err = (srv.stderr.read() if srv.poll() is not None else b"").decode("utf-8", "replace")[-200:]
            return out + [F("server starts with `uvicorn kanban.server:app`", False, err)]
        out.append(F("server starts with `uvicorn kanban.server:app`", True))
        import httpx
        base = f"http://127.0.0.1:{port}"
        r = httpx.post(f"{base}/api/cards", json={"title": "API kartı"}, timeout=10)
        card = r.json() if r.status_code < 300 else {}
        out.append(F("POST /api/cards -> 201 card in todo", r.status_code == 201 and card.get("column") == "todo" and "id" in card,
                     f"{r.status_code} {str(card)[:80]}"))
        r = httpx.patch(f"{base}/api/cards/{card.get('id', 0)}", json={"column": "done"}, timeout=10)
        out.append(F("PATCH moves a card", r.status_code == 200 and r.json().get("column") == "done", str(r.status_code)))
        out.append(F("PATCH with a bad column -> 422",
                     httpx.patch(f"{base}/api/cards/{card.get('id', 0)}", json={"column": "later"}, timeout=10).status_code == 422))
        out.append(F("PATCH unknown card -> 404",
                     httpx.patch(f"{base}/api/cards/99999", json={"column": "done"}, timeout=10).status_code == 404))
        out.append(F("POST with an empty title -> 422", httpx.post(f"{base}/api/cards", json={"title": ""}, timeout=10).status_code == 422))
        with browser() as (page, errors, failed):
            page.goto(base + "/", wait_until="load", timeout=20000)
            page.wait_for_timeout(600)
            ui = all(page.locator(s).count() == 1 for s in ("#todo", "#doing", "#done", "#card-title", "#add-card"))
            out.append(F("UI: #todo #doing #done columns, #card-title and #add-card", ui))
            moved = kept = False
            if ui:
                page.fill("#card-title", "Arayüz kartı")
                page.click("#add-card")
                page.wait_for_timeout(700)
                added = page.locator("#todo .card", has_text="Arayüz kartı").count() == 1
                out.append(F("adding a card shows it in To do", added))
                if added:
                    page.locator("#todo .card", has_text="Arayüz kartı").locator(".move-right").click()
                    page.wait_for_timeout(700)
                    moved = page.locator("#doing .card", has_text="Arayüz kartı").count() == 1
                    page.reload(wait_until="load")
                    page.wait_for_timeout(700)
                    kept = page.locator("#doing .card", has_text="Arayüz kartı").count() == 1
            out.append(F("the move-right button moves it to Doing", moved))
            out.append(F("still in Doing after a reload", kept))
            out.append(Q("no console errors", not errors, "; ".join(errors[:2])))
            out.append(Q("no failed requests", not failed, "; ".join(failed[:2])))
        _stop(srv)
        srv = _start(dst, port)
        wait_port(port, 25)
        titles = [c.get("title") for c in httpx.get(f"{base}/api/cards", timeout=10).json()]
        out.append(F("cards survive a server restart (kanban/data.json)", "Arayüz kartı" in titles and "API kartı" in titles))
        out.append(R("data is kept in kanban/data.json", (dst / "kanban" / "data.json").is_file()))
    except Exception as e:  # noqa: BLE001
        out.append(F("app works end to end", False, f"{type(e).__name__}: {e}"))
    finally:
        _stop(srv)
        shutil.rmtree(dst.parent, ignore_errors=True)
    ok, info = ruff_ok(ws, ["kanban/server.py"])
    out.append(Q("ruff clean (server)", ok, info))
    return out


def _ref():
    spec = importlib.util.spec_from_file_location("ref_analysis", FIXTURES / "solutions" / "l5_data_analysis" / "analysis.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _gen():
    spec = importlib.util.spec_from_file_location("gen_sales", FIXTURES / "gen_sales.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _num_eq(a, b) -> bool:
    try:
        return math.isclose(float(a), float(b), abs_tol=0.011)
    except (TypeError, ValueError):
        return False


def _cmp(got, want, prefix: str) -> list:
    got = got if isinstance(got, dict) else {}
    out = [F(f"{prefix}orders (dirty and duplicate rows dropped)", got.get("orders") == want["orders"], str(got.get("orders"))),
           F(f"{prefix}total_revenue", _num_eq(got.get("total_revenue"), want["total_revenue"]), str(got.get("total_revenue")))]
    br = got.get("by_region") if isinstance(got.get("by_region"), dict) else {}
    out.append(F(f"{prefix}by_region", set(br) == set(want["by_region"]) and all(_num_eq(br[k], v) for k, v in want["by_region"].items())))
    out.append(F(f"{prefix}best_month", got.get("best_month") == want["best_month"], str(got.get("best_month"))))
    tp = got.get("top_products") or []
    ok = len(tp) == 3 and all(isinstance(x, (list, tuple)) and len(x) == 2 and x[0] == w[0] and _num_eq(x[1], w[1])
                              for x, w in zip(tp, want["top_products"]))
    out.append(F(f"{prefix}top_products", ok, str(tp)[:100]))
    return out


def l5_data_analysis(ws: Path, run: dict) -> list:
    want = _ref().analyse(str(ws / "data" / "sales.csv"))
    got = load_json(ws / "out" / "summary.json")
    out = [R("analysis.py and out/summary.json exist", (ws / "analysis.py").is_file() and got is not None)]
    out += _cmp(got, want, "summary.json: ")
    md = read(ws / "out" / "summary.md")
    out.append(R("out/summary.md has a region table", bool(re.search(r"^\|.*\|\s*$", md, re.M)) and all(r in md for r in want["by_region"])))
    out.append(R("summary.md states the total revenue", f"{want['total_revenue']:.2f}" in md.replace(",", "") or
                 f"{want['total_revenue']:,.2f}" in md))
    png = ws / "out" / "revenue_by_month.png"
    try:
        from PIL import Image
        with Image.open(png) as im:
            w, h = im.size
        out.append(R("out/revenue_by_month.png is a real chart (>= 400 px wide)", w >= 400 and h >= 200, f"{w}x{h}"))
    except Exception as e:  # noqa: BLE001
        out.append(R("out/revenue_by_month.png is a real chart (>= 400 px wide)", False, type(e).__name__))
    dst = copy_ws(ws)
    try:
        text = _gen().make(23, 600)
        (dst / "other.csv").write_text(text, encoding="utf-8")
        r = run_py(dst, ["analysis.py", "other.csv", "res"], timeout=120)
        res = _cmp(load_json(dst / "res" / "summary.json"), _ref().analyse(str(dst / "other.csv")), "")
        n = sum(c[2] for c in res)
        out.append(F("`python analysis.py <csv> <outdir>` is right on another file", n == len(res), f"{n}/{len(res)}, rc={r.returncode}"))
    finally:
        shutil.rmtree(dst.parent, ignore_errors=True)
    out.append(Q("the data file was not edited", unchanged(ws, "l5_data_analysis", "data/sales.csv")[0]))
    ok, info = ruff_ok(ws, ["analysis.py"])
    out.append(Q("ruff clean", ok, info))
    _ = (json, sys)
    return out
