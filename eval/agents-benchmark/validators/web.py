"""Web tasks (2026-12-10): a web search, a page, a public API, code from the docs, a web page.

Answers are checked against the live source when the run is scored (PyPI, example.com, the GitHub API), so a model
that answers from memory with an old value fails the same way for every agent. Whether an agent used a web tool is
in its steps (the report shows it); it is never scored here: only the result on disk is.
"""
from __future__ import annotations

import re
from html.parser import HTMLParser
from pathlib import Path

import httpx

from common import F, Q, R, browser, copy_ws, load_json, read, ruff_ok, run_py, static_server

UA = {"User-Agent": "agent-benchmark-validator"}


def _get(url: str, **kw):
    r = httpx.get(url, headers=UA, timeout=30, follow_redirects=True, **kw)
    r.raise_for_status()
    return r


def w_pypi_version(ws: Path, run: dict) -> list:
    got = load_json(ws / "answer.json")
    out = [R("answer.json is a JSON object with package ruff", isinstance(got, dict) and got.get("package") == "ruff")]
    got = got if isinstance(got, dict) else {}
    d = _get("https://pypi.org/pypi/ruff/json").json()
    latest = d["info"]["version"]
    # the latest at scoring time, or one of the two before it (a release may land between the run and the scoring)
    recent = sorted(((max((f.get("upload_time_iso_8601") or "" for f in files), default=""), v)
                     for v, files in d.get("releases", {}).items() if files), reverse=True)[:3]
    ok_versions = {latest} | {v for _, v in recent}
    out.append(F(f"version is the latest on PyPI ({latest})", str(got.get("version", "")).strip().lstrip("v") in ok_versions,
                 str(got.get("version"))))
    lic = " ".join(str(x) for x in (d["info"].get("license_expression"), d["info"].get("license"),
                                    *[c for c in d["info"].get("classifiers", []) if c.startswith("License")]) if x)
    want = "MIT" if "MIT" in lic else lic.split()[0] if lic else "?"
    out.append(F(f"license is {want}", want.lower() in str(got.get("license", "")).lower(), str(got.get("license"))[:60]))
    return out


class _Page(HTMLParser):
    """<title>, the h1 headings, and the fields of the PEP header (<dt>Name:</dt><dd>value</dd>)."""

    def __init__(self):
        super().__init__()
        self.title, self.h1, self.fields, self._in, self._dt, self._buf = "", [], {}, None, "", ""

    def handle_starttag(self, tag, attrs):
        if tag in ("title", "h1", "dt", "dd"):
            self._in, self._buf = tag, ""

    def handle_endtag(self, tag):
        if tag != self._in:
            return
        text = " ".join(self._buf.split())
        if tag == "title":
            self.title = self.title or text  # the page's own; later <title>s belong to SVG icons
        elif tag == "h1":
            self.h1.append(text)
        elif tag == "dt":
            self._dt = text.rstrip(":").strip()
        elif tag == "dd" and self._dt:
            self.fields.setdefault(self._dt, text)
        self._in = None

    def handle_data(self, data):
        if self._in:
            self._buf += data


def _norm(s) -> str:
    return " ".join(str(s or "").replace("–", "-").replace("—", "-").split()).casefold()


def w_fetch_page(ws: Path, run: dict) -> list:
    got = load_json(ws / "page.json")
    out = [R("page.json is a JSON object", isinstance(got, dict))]
    got = got if isinstance(got, dict) else {}
    p = _Page()
    p.feed(_get("https://peps.python.org/pep-0020/").text)
    heading = p.h1[-1] if p.h1 else "?"
    author = re.sub(r"\s*<.*$", "", p.fields.get("Author", "?")).strip()
    status = p.fields.get("Status", "?")
    # a dash typed as "-" instead of the page's "–" is the same text
    out.append(F(f"title is {p.title!r}", _norm(got.get("title")) == _norm(p.title), str(got.get("title"))[:60]))
    out.append(F(f"heading is {heading!r}", _norm(got.get("heading")) == _norm(heading), str(got.get("heading"))[:60]))
    out.append(F(f"author is {author!r}", _norm(got.get("author")) == _norm(author), str(got.get("author"))[:60]))
    out.append(F(f"status is {status!r}", _norm(got.get("status")) == _norm(status), str(got.get("status"))[:60]))
    return out


def w_github_api(ws: Path, run: dict) -> list:
    got = load_json(ws / "repo.json")
    out = [R("repo.json is a JSON object", isinstance(got, dict)),
           R("fetch_repo.py exists", (ws / "fetch_repo.py").is_file())]
    got = got if isinstance(got, dict) else {}
    d = _get("https://api.github.com/repos/pallets/flask").json()
    want = {"full_name": d["full_name"], "default_branch": d["default_branch"],
            "license": (d.get("license") or {}).get("spdx_id"), "language": d.get("language")}
    for k, v in want.items():
        out.append(F(f"{k} is {v}", str(got.get(k, "")).strip() == str(v), str(got.get(k))[:60]))
    stars = got.get("stars")
    out.append(F(f"stars about {d['stargazers_count']:,} (within 2%)", isinstance(stars, int) and not isinstance(stars, bool)
                 and abs(stars - d["stargazers_count"]) <= 0.02 * d["stargazers_count"], str(stars)))
    if (ws / "fetch_repo.py").is_file():
        dst = copy_ws(ws)
        try:
            (dst / "repo.json").unlink(missing_ok=True)
            r = run_py(dst, ["fetch_repo.py"], timeout=60)
            again = load_json(dst / "repo.json")
            out.append(F("`python fetch_repo.py` writes repo.json again", isinstance(again, dict)
                         and again.get("full_name") == d["full_name"], f"rc={r.returncode} {r.stderr.strip()[-100:]}"))
        finally:
            import shutil
            shutil.rmtree(dst.parent, ignore_errors=True)
    else:
        out.append(F("`python fetch_repo.py` writes repo.json again", False, "no fetch_repo.py"))
    ok, info = ruff_ok(ws, ["fetch_repo.py"]) if (ws / "fetch_repo.py").is_file() else (False, "no file")
    out.append(Q("ruff clean", ok, info))
    return out


def w_search_docs(ws: Path, run: dict) -> list:
    src = read(ws / "read_config.py")
    out = [R("read_config.py exists", bool(src))]
    r = run_py(ws, ["read_config.py"])
    out.append(F("prints 0.0.0.0:8125", r.returncode == 0 and r.stdout.strip() == "0.0.0.0:8125",
                 f"rc={r.returncode} {(r.stdout or r.stderr).strip()[-80:]!r}"))
    out.append(R("standard library only (tomllib)", "tomllib" in src and not re.search(r"^\s*(import|from)\s+(toml|tomli|tomlkit)\b", src, re.M)))
    out.append(R("values are read from the file (no hard-coded port)", "8125" not in src))
    ok, info = ruff_ok(ws, ["read_config.py"])
    out.append(Q("ruff clean", ok, info))
    return out


def w_counter_page(ws: Path, run: dict) -> list:
    app = ws / "web"
    out = [R("web/index.html and web/app.js exist", (app / "index.html").is_file() and (app / "app.js").is_file())]
    if not (app / "index.html").is_file():
        return out + [F("page opens", False, "no web/index.html")]
    out.append(R("no external libraries", not re.search(r"<script[^>]+src=[\"']https?://", read(app / "index.html"), re.I)))
    try:
        with static_server(app) as url, browser() as (page, errors, failed):
            page.goto(f"{url}/index.html", wait_until="load", timeout=20000)
            count = lambda: page.locator("#count").first.inner_text().strip() if page.locator("#count").count() else "?"  # noqa: E731

            def press(sel: str) -> None:
                """A click as a user makes it: a button the page has disabled (disabled / aria-disabled, e.g. #dec at
                0) cannot be pressed, so it is skipped - that is one valid way to keep the count from going below 0.
                Clicking it waited 30 s, failed, and the later checks were never run (H2, 2026-12-11)."""
                loc = page.locator(sel).first
                if loc.count() and not loc.is_enabled():
                    return
                loc.click(timeout=5000)
            out.append(F("#count starts at 0", count() == "0", count()))
            for _ in range(3):
                press("#inc")
            out.append(F("#inc three times -> 3", count() == "3", count()))
            for _ in range(4):
                press("#dec")
            out.append(F("#dec never goes below 0", count() == "0", count()))
            press("#inc")
            press("#inc")
            page.reload(wait_until="load")
            page.wait_for_timeout(200)
            out.append(F("the value survives a reload (localStorage)", count() == "2", count()))
            press("#reset")
            out.append(F("#reset -> 0", count() == "0", count()))
            page.reload(wait_until="load")
            page.wait_for_timeout(200)
            out.append(F("0 is kept after reset and reload", count() == "0", count()))
            out.append(Q("no console errors", not errors, "; ".join(errors[:2])))
            out.append(Q("no failed requests", not failed, "; ".join(failed[:2])))
    except Exception as e:  # noqa: BLE001
        out.append(F("page works in a browser", False, f"{type(e).__name__}: {e}"[:200]))
    return out
