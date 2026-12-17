"""App Factory: one request -> a runnable, tested, packaged application, built in eight fixed stages.

The composer's (+) menu turns it on for one message (factory_mode). The task starts with the eight stages as its
to-do list (in the active language) and an instruction that says what each stage delivers; the model works through
them in order as each specialist (with the team tool for parallel parts when a model pool exists). The chat shows
the list as the factory board (FactoryBoard.jsx) with quick links to the running site, its logs, the database and
the package (info())."""
from __future__ import annotations

import json
import os
import re
import time
from pathlib import Path

STAGES = ["architect", "backend", "frontend", "database", "server", "qa", "security", "release"]

# Shown in the to-do list in the active language (languages/*.json ai_factory_* keys); English fallback here.
FALLBACK = {
    "architect": "System architect: project and database design",
    "backend": "Backend agent: server code and API",
    "frontend": "Frontend agent: interface and mobile layout",
    "database": "Database agent: SQL and migrations",
    "server": "Server agent: run it (WSL2 for PHP / MySQL)",
    "qa": "QA agent: function and browser tests",
    "security": "Security agent: security review and fixes",
    "release": "Release agent: ZIP, SQL, README and setup",
}

NOTE = """
[App Factory mode: build this request as a complete, runnable, tested and shippable application. The to-do list \
already holds the 8 factory stages in order; do each stage's real work as that specialist, then mark it with todo \
advance=true (never retype the list, never skip a stage, never mark a stage done without its deliverable). When a \
multi-model pool exists you may use the team tool for independent parts of a stage.
1 System architect: pick the stack from the request (PHP + MySQL -> plain PHP 8 with PDO unless a framework is asked; \
otherwise what fits), the folder layout and the data model; write docs/ARCHITECTURE.md with the tables and pages.
2 Backend: the server code / API: input validation, prepared statements, sessions, auth if needed; every language \
the request names (a lang/ folder or an i18n layer, a switch, no hard-coded UI strings).
3 Frontend: every page working and responsive (mobile first, no horizontal scroll), real content, no placeholders.
4 Database: database/schema.sql and database/seed.sql (realistic demo rows); create the database and import both \
(PHP / MySQL: wsl_env action=db, then action=sql - the WSL MariaDB is set up for this; never download or start \
a database server in the project folder).
5 Server: run it for real (PHP: wsl_env action=site path=<project>; Node / Python: start) and keep the URL.
6 QA: test every page, form and API for real (wsl_env action=test, browser_check / the browser tools, the project's \
tests); fix what fails and test again.
7 Security: check SQL injection, XSS, CSRF, password hashing, sessions, file uploads, error output and secrets in \
code; fix every finding; write docs/SECURITY.md (checked / fixed).
8 Release: README.md (what it is, requirements, install, run, demo login; in each language the request names), \
.env.example / config sample, the SQL files, and a package dist/<name>-<version>.zip without dist/, release/, \
vendor/, node_modules/, .git/, other .zip files and secrets. Make it with run shell=python and exactly this code (fill \
NAME): import os, zipfile; out = "dist/NAME.zip"; os.makedirs("dist", exist_ok=True); skip = {"dist", "release", \
"vendor", "node_modules", ".git", "__pycache__"}; z = zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED); \
[z.write(os.path.join(r, f)) for r, d, fs in os.walk(".") if not d.__setitem__(slice(None), [x for x in d if x not in \
skip]) for f in fs if not f.endswith(".zip") and f != ".env"]; z.close(). Never walk "." without skipping dist/: \
the archive would pack itself until the disk is full.
End with a short report: the URL, demo logins, the package path, what was tested.]"""
# The tools the note names: their groups are opened with the factory (orchestrator), so every call it asks for exists.
NOTE_TOOLS = {"wsl_env", "team", "browser_check", "start", "run"}


# What each stage is to the evidence checks (tooling.item_kind): set here, never guessed from the stage's words, so
# the checks read the board the same way in every language (2026-12-08 audit: QA was not seen as a browser test and
# Release as a plain build when the labels were in a third language).
STAGE_META = {
    "architect": {"kind": "doc", "paths": ["docs/ARCHITECTURE.md"]},
    "backend": {"kind": "build"},
    "frontend": {"kind": "build"},
    "database": {"kind": "build", "paths": ["database/schema.sql", "database/seed.sql"]},
    "server": {"kind": "run"},
    "qa": {"kind": "test", "check": "browser"},
    "security": {"kind": "doc", "paths": ["docs/SECURITY.md"]},  # "fix" would be ticked by any passing test run
    "release": {"kind": "build", "paths": ["README.md"]},
}


def todos(lang_label) -> list[dict]:
    """The eight stages as the task's to-do list; lang_label(key, fallback) gives the active language's text."""
    return [{"content": lang_label(f"ai_factory_{k}", FALLBACK[k]), "status": "in_progress" if i == 0 else "pending",
             "stage": k, **{m: (list(v) if isinstance(v, list) else v) for m, v in STAGE_META[k].items()}}
            for i, k in enumerate(STAGES)]


def _site_for(root: Path) -> str:
    """The WSL site serving this folder (wsl_env action=site), if any."""
    try:
        from ..tools import wsl
        st = wsl.load()
    except Exception:  # noqa: BLE001 - WSL not set up
        return ""
    best = ""
    for site in (st.get("sites") or {}).values():
        src = str(site.get("windows_path") or "")
        try:
            ok = src and (Path(src).resolve() == root.resolve() or root.resolve() in Path(src).resolve().parents)
        except OSError:
            ok = False
        if ok and site.get("port"):
            best = site.get("url") or f"http://localhost:{site['port']}/"
    return best


# The ledger keeps copied text inside ⟦ ⟧: the URL ended at the closing bracket's edge, so "http://127.0.0.1:4180⟧"
# became the live preview (a blank pane, "about:blank#blocked" in a new window; 2026-12-16).
URL_RX = re.compile(r"https?://(?:localhost|127\.0\.0\.1|\[::1\])(?::\d+)?(?:/[^\s\"'<>()\[\]⟦⟧`]*)?")
SQLITE_EXT = (".sqlite", ".sqlite3", ".db")
SKIP_DIRS = {"node_modules", "vendor", ".git", "dist", "__pycache__", ".aiiq", ".session", ".venv", "venv"}


def _mysql_name(root: Path) -> str:
    """The MySQL / MariaDB database the project's config names (DB_NAME=, DB_DATABASE=, dbname=), if any."""
    for name in (".env", ".env.example", "config.php", "config/config.php", "config/database.php", "includes/config.php",
                 "app/config.php", "db.php", "includes/db.php"):
        p = root / name
        try:
            text = p.read_text(encoding="utf-8", errors="replace")[:20000] if p.is_file() else ""
        except OSError:
            continue
        if not re.search(r"mysql|mariadb|DB_HOST|PDO", text, re.I):
            continue
        if m := re.search(r"(?:DB_NAME|DB_DATABASE|MYSQL_DATABASE)['\"]?\s*[=,:]\s*['\"]?([A-Za-z0-9_]+)|dbname=([A-Za-z0-9_]+)", text):
            return m.group(1) or m.group(2)
    return ""


def _sqlite_file(root: Path) -> str:
    """The project's SQLite file (newest), skipping dependency and output folders."""
    best = None
    seen = 0
    for d, dirs, names in os.walk(root):
        dirs[:] = [x for x in dirs if x not in SKIP_DIRS]
        for n in names:
            seen += 1
            if n.lower().endswith(SQLITE_EXT):
                p = Path(d) / n
                try:
                    with p.open("rb") as f:
                        if f.read(16) != b"SQLite format 3\x00":
                            continue
                    if best is None or p.stat().st_mtime > best.stat().st_mtime:
                        best = p
                except OSError:
                    continue
        if seen > 5000:
            break
    return str(best) if best else ""


RUN_LINE = re.compile(r"^\s*(?:\$\s*|>\s*)?((?:npm (?:start|run (?:dev|start|serve))|node \S+\.m?js(?: --?[\w-]+)*|"
                      r"python3? (?:\S+\.py)(?: (?:runserver|--?[\w-]+))*|php -S \S+(?: -t \S+)?|flask run|"
                      r"uvicorn \S+(?: --?[\w-]+(?: \S+)?)*))\s*$", re.M)


def start_command(root: Path) -> str:
    """How the built app is started: the README's own run line first (it knows the demo flag, e.g. `node server.js
    --demo`), else the project's files (package.json scripts, server.js, run.py / app.py / manage.py, PHP)."""
    for name in ("README.md", "readme.md", "README.txt"):
        p = root / name
        try:
            text = p.read_text(encoding="utf-8", errors="replace") if p.is_file() else ""
        except OSError:
            text = ""
        if m := RUN_LINE.search(text):
            return m.group(1).strip()
    try:
        pkg = json.loads((root / "package.json").read_text(encoding="utf-8")) if (root / "package.json").is_file() else {}
    except (OSError, ValueError):
        pkg = {}
    scripts = pkg.get("scripts") or {}
    if "start" in scripts:
        return "npm start"
    if "dev" in scripts:
        return "npm run dev"
    for js in ("server.js", "app.js", "index.js", "server.mjs"):
        if (root / js).is_file():
            return f"node {js}"
    for py in ("run.py", "app.py", "main.py", "server.py"):
        if (root / py).is_file():
            return f"python {py}"
    if (root / "manage.py").is_file():
        return "python manage.py runserver"
    for d in ("public", "."):
        if (root / d / "index.php").is_file():
            return f"php -S 127.0.0.1:8090 -t {d}"
    return ""


def _answered_url(session_id: str) -> str:
    import socket
    from urllib.parse import urlsplit
    try:
        from .. import db as _db
        rows = _db.query("SELECT content FROM messages WHERE session_id=? AND role='assistant' ORDER BY id DESC LIMIT 3",
                         (session_id,))
    except Exception:  # noqa: BLE001
        return ""
    for r in rows:
        for url in URL_RX.findall(r["content"] or ""):
            url = url.rstrip(".,;:")
            u = urlsplit(url)
            try:
                with socket.create_connection((u.hostname or "127.0.0.1", u.port or 80), timeout=0.4):
                    return url
            except OSError:
                continue
    return ""


def info(session_id: str, root: Path) -> dict:
    """Quick links of the factory board: the running site, the project's database (MySQL in WSL: phpMyAdmin with the
    login it needs; SQLite: the file), the newest package."""
    preview = _site_for(root)
    if not preview:
        from . import ledger
        for line in ledger.live_servers(session_id):
            if m := URL_RX.search(line):
                preview = m.group(0).rstrip(".,;:")
                break
    if not preview:  # a server the app no longer tracks (the app restarted; a CLI started it): the answer's local
        # address, when something listens there
        preview = _answered_url(session_id)
    db, db_login, sqlite = "", None, ""
    mysql = _mysql_name(root)
    try:
        from ..tools import wsl
        st = wsl.load()
        if mysql and st.get("installed") and st.get("db_password"):
            db = f"http://localhost:{wsl.PORT}/phpmyadmin/"
            login = wsl.db_info(st)
            db_login = {"user": login["user"], "password": login["password"], "database": mysql,
                        "host": login["host"], "port": login["port"]}
    except Exception:  # noqa: BLE001
        pass
    if not db:
        sqlite = _sqlite_file(root)
    pkg = ""
    try:
        zips = [p for d in (root / "dist", root / "release", root) if d.is_dir() for p in d.glob("*.zip")]
        if zips:
            pkg = str(max(zips, key=lambda p: p.stat().st_mtime))
    except OSError:
        pass
    sql = next((str(p) for p in (root / "database" / "schema.sql", root / "schema.sql", root / "database.sql") if p.is_file()), "")
    return {"preview": preview, "db": db, "db_login": db_login, "sqlite": sqlite, "package": pkg, "sql": sql,
            "start": "" if preview else start_command(root), "checked": time.time()}
