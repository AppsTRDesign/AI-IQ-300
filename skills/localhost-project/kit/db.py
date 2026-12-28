"""A project's database looked into: tables with row counts, columns, a few rows, what is missing (keys, indexes); and a reading query. SQLite, MySQL / MariaDB, PostgreSQL.
Usage: look <file.sqlite | mysql://user@host:3306/name | postgres://user@host:5432/name> [--table users] [--rows 3]
       ask <same> "SELECT ..." [--rows 50]  |  copy <file.sqlite> [folder]

The password comes from the environment (DB_PASSWORD, MYSQL_PWD, PGPASSWORD), not from the command line. Reads only: changes go through the project's migrations.
copy: a safe copy of a SQLite file while it is in use, before anything is changed. Columns that look like passwords or tokens are not shown.
"""
from __future__ import annotations

import os
import re
import shutil
import sqlite3
import subprocess
import sys
from datetime import datetime
from pathlib import Path
from urllib.parse import unquote, urlsplit

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "_lib"))
import webkit as wk  # noqa: E402

HIDE = re.compile(r"pass|token|secret|hash|salt|api_?key", re.I)


def connect(target: str):
    """A function sql -> (columns, rows)."""
    if "://" not in target:
        if not Path(target).is_file():
            raise SystemExit(f"{target} is not there")
        db = sqlite3.connect(f"file:{Path(target).resolve().as_posix()}?mode=ro", uri=True)

        def lite(sql):
            c = db.execute(sql)
            return [d[0] for d in c.description or []], c.fetchmany(5000)
        return "sqlite", lite
    u = urlsplit(target)
    kind = "mysql" if u.scheme.startswith(("mysql", "maria")) else "postgres"
    pw = os.environ.get("DB_PASSWORD") or os.environ.get("MYSQL_PWD" if kind == "mysql" else "PGPASSWORD") or unquote(u.password or "")
    name, user = u.path.strip("/"), unquote(u.username or ("root" if kind == "mysql" else "postgres"))
    exe = shutil.which("mysql") or shutil.which("mariadb") if kind == "mysql" else shutil.which("psql")
    try:
        if kind == "mysql":
            import pymysql
            con = pymysql.connect(host=u.hostname, port=u.port or 3306, user=user, password=pw, database=name, connect_timeout=8, charset="utf8mb4")
        else:
            try:
                import psycopg as pg
            except ImportError:
                import psycopg2 as pg
            con = pg.connect(host=u.hostname, port=u.port or 5432, user=user, password=pw, dbname=name, connect_timeout=8)

        def drv(sql):
            with con.cursor() as c:
                c.execute("SET SESSION TRANSACTION READ ONLY" if kind == "mysql" else "SET default_transaction_read_only = on")
                con.commit()
                c.execute(sql)
                return [d[0] for d in c.description or []], c.fetchmany(5000)
        return kind, drv
    except ImportError:
        if not exe:
            raise SystemExit(f"neither a Python driver ({'pymysql' if kind == 'mysql' else 'psycopg'}) nor the {'mysql' if kind == 'mysql' else 'psql'} program is here: pip install the driver") from None

    def prog(sql):
        cmd = [exe, "-h", u.hostname, "-P", str(u.port or 3306), "-u", user, "--batch", "--default-character-set=utf8mb4", name, "-e", "SET SESSION TRANSACTION READ ONLY; " + sql] if kind == "mysql" else [exe, "-h", u.hostname, "-p", str(u.port or 5432), "-U", user, "-d", name, "-A", "-F", "\t", "-w", "-P", "footer=off", "-c", sql]
        r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", timeout=60, env={**os.environ, "MYSQL_PWD": pw, "PGPASSWORD": pw, "PGOPTIONS": "-c default_transaction_read_only=on"})
        if r.returncode:
            raise SystemExit(r.stderr.strip()[:500])
        ls = [x.split("\t") for x in r.stdout.splitlines()]
        return (ls[0], ls[1:]) if ls else ([], [])
    return kind, prog


def show(cols, rows, most: int) -> None:
    cut = lambda c, v: "(not shown)" if HIDE.search(c) and v not in (None, "") else "NULL" if v is None else f"<{len(v)} bytes>" if isinstance(v, (bytes, memoryview)) else str(v).replace("\n", " ").replace("|", "/")[:60]  # noqa: E731
    print("| " + " | ".join(cols) + " |\n|" + "---|" * len(cols))
    for r in rows[:most]:
        print("| " + " | ".join(cut(c, v) for c, v in zip(cols, r)) + " |")
    if len(rows) > most:
        print(f"... {len(rows) - most}{'+' if len(rows) == 5000 else ''} more")


def main(argv: list[str]) -> None:
    plain, o = wk.args(argv)
    if len(plain) < 2 or plain[0] not in ("look", "ask", "copy"):
        print(__doc__)
        raise SystemExit(2)
    if plain[0] == "copy":
        src = Path(plain[1])
        out = Path(plain[2] if len(plain) > 2 else src.parent) / f"{src.stem}-{datetime.now():%Y%m%d-%H%M%S}{src.suffix}"
        a, b = sqlite3.connect(f"file:{src.resolve().as_posix()}?mode=ro", uri=True), sqlite3.connect(out)
        a.backup(b)
        ok = b.execute("PRAGMA integrity_check").fetchone()[0]
        a.close(), b.close()
        print(f"copied: {out} ({out.stat().st_size // 1024} KB, check: {ok})")
        return
    try:
        kind, q = connect(plain[1])
    except Exception as e:  # noqa: BLE001 - every driver has its own kinds
        raise SystemExit(f"no connection: {str(e).strip()[:300]}") from None
    if plain[0] == "ask":
        sql = plain[2] if len(plain) > 2 else ""
        if not re.match(r"\s*(select|with|show|explain|describe|desc|pragma\s+\w+(\(\w+\))?\s*;?\s*$|values)\b", sql, re.I) or ";" in sql.strip().rstrip(";") or re.search(r"\binto\s+(out|dump)file\b", sql, re.I):
            raise SystemExit("one reading query (SELECT, WITH, SHOW, EXPLAIN); changes go through the project's migrations")
        try:
            show(*q(sql), int(o.get("rows", 50)))
        except Exception as e:  # noqa: BLE001
            raise SystemExit(f"{type(e).__name__}: {str(e)[:400]}") from None
        return
    lit = lambda s: "'" + s.replace("'", "''") + "'"  # noqa: E731
    ident = lambda s: ("`" + s.replace("`", "``") + "`") if kind == "mysql" else '"' + s.replace('"', '""') + '"'  # noqa: E731
    names = [r[0] for r in q({"sqlite": "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY 1", "mysql": "SELECT table_name FROM information_schema.tables WHERE table_schema = DATABASE() AND table_type = 'BASE TABLE' ORDER BY 1", "postgres": "SELECT table_name FROM information_schema.tables WHERE table_schema = 'public' AND table_type = 'BASE TABLE' ORDER BY 1"}[kind])[1]]
    print(f"{kind}: {len(names)} tables")
    notes = []
    for t in names if not o.get("table") else [o["table"]]:
        if t not in names:
            raise SystemExit(f"no table {t}; there are: {', '.join(names)}")
        n = q(f"SELECT COUNT(*) FROM {ident(t)}")[1][0][0]
        if kind == "sqlite":
            cols = [(c[1], c[2], bool(c[5])) for c in q(f"PRAGMA table_info({ident(t)})")[1]]
            idx = {i[2] for x in q(f"PRAGMA index_list({ident(t)})")[1] for i in q(f"PRAGMA index_info({ident(x[1])})")[1]}
        else:
            own = "DATABASE()" if kind == "mysql" else "'public'"
            pk = {r[0] for r in q(f"SELECT k.column_name FROM information_schema.key_column_usage k JOIN information_schema.table_constraints c ON c.constraint_name = k.constraint_name AND c.table_schema = k.table_schema AND c.table_name = k.table_name WHERE c.constraint_type = 'PRIMARY KEY' AND k.table_schema = {own} AND k.table_name = {lit(t)}")[1]}
            cols = [(r[0], r[1], r[0] in pk) for r in q(f"SELECT column_name, data_type FROM information_schema.columns WHERE table_schema = {own} AND table_name = {lit(t)} ORDER BY ordinal_position")[1]]
            idx = {r[0] for r in q(f"SELECT column_name FROM information_schema.statistics WHERE table_schema = DATABASE() AND table_name = {lit(t)}")[1]} if kind == "mysql" else set(re.findall(r"[(, ](\w+)[,)]", " ".join(r[0] for r in q(f"SELECT indexdef FROM pg_indexes WHERE schemaname = 'public' AND tablename = {lit(t)}")[1])))
        print(f"\n{t} ({n} rows): " + ", ".join(f"{c} {k}{'*' if p else ''}" for c, k, p in cols))
        if not any(p for *_, p in cols):
            notes.append(f"{t}: no primary key")
        notes += [f"{t}.{c}: looks like a link, has no index" for c, _, p in cols if c.endswith("_id") and not p and c not in idx]
        if n and (o.get("table") or len(names) <= 6):
            show([c for c, *_ in cols], q(f"SELECT * FROM {ident(t)} LIMIT {int(o.get('rows', 3))}")[1], int(o.get("rows", 3)))
    if notes:
        print("\nLOOK AT\n- " + "\n- ".join(notes[:20]))


if __name__ == "__main__":
    wk.utf8()
    main(sys.argv[1:])
