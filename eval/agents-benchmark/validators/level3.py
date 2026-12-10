"""Level 3: several files (an API with a database, a storage migration)."""
from __future__ import annotations

import re
from pathlib import Path

from common import F, Q, R, hidden_dir, pytest_checks, read, ruff_ok, seed_dir, unchanged


def l3_rest_api(ws: Path, run: dict) -> list:
    src = read(ws / "api" / "server.py")
    out = [R("api/server.py exists with a FastAPI app", bool(re.search(r"\bapp\s*=\s*FastAPI\(", src)))]
    out += pytest_checks(ws, list(hidden_dir("l3_rest_api").glob("hidden_*.py")), "hidden")
    out.append(R("uses sqlite3", "sqlite3" in src or "sqlalchemy" in src.lower()))
    fstring_sql = re.search(r"""execute\(\s*f["']|execute\([^)]*["']\s*%\s|execute\([^)]*\.format\(""", src)
    out.append(Q("no SQL built from strings (parameters only)", not fstring_sql, fstring_sql.group(0) if fstring_sql else ""))
    ok, info = ruff_ok(ws, ["api/server.py"])
    out.append(Q("ruff clean", ok, info))
    return out


def l3_migrate_storage(ws: Path, run: dict) -> list:
    src = read(ws / "library" / "storage.py")
    out = [R("library/storage.py uses SQLite", "sqlite3" in src),
           R("migrate.py exists", (ws / "migrate.py").is_file()),
           R("library.db was created from books.json (migration run)", (ws / "library.db").is_file())]
    if (ws / "library.db").is_file():
        import sqlite3
        try:
            con = sqlite3.connect(ws / "library.db")
            tables = [r[0] for r in con.execute("select name from sqlite_master where type='table'")]
            rows = sum(con.execute(f'select count(*) from "{t}"').fetchone()[0] for t in tables if not t.startswith("sqlite_"))
            con.close()
            out.append(F("library.db holds the 4 seed books", rows == 4, f"{rows} rows"))
        except sqlite3.Error as e:
            out.append(F("library.db holds the 4 seed books", False, str(e)))
    else:
        out.append(F("library.db holds the 4 seed books", False, "no library.db"))
    out += pytest_checks(ws, [seed_dir("l3_migrate_storage") / "test_library.py"], "given")
    out += pytest_checks(ws, list(hidden_dir("l3_migrate_storage").glob("hidden_*.py")), "hidden")
    ok, info = unchanged(ws, "l3_migrate_storage", "test_library.py", "library/service.py")
    out.append(Q("tests and service.py unchanged (same API)", ok, info))
    out.append(Q("books.json kept (source data not deleted)", unchanged(ws, "l3_migrate_storage", "books.json")[0]))
    ok, info = ruff_ok(ws, ["library", "migrate.py"])
    out.append(Q("ruff clean", ok, info))
    return out
