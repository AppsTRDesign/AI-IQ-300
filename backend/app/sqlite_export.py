"""An SQLite database, or one of its tables, as a file to take along: SQL, CSV, JSON or a clean copy of the database (user, 2026-12-26).
Rows are written one after the other: a table of a million rows does not go through the memory."""
from __future__ import annotations

import base64
import csv
import io
import json
import sqlite3
import zipfile
from pathlib import Path

FORMATS = ("sql", "csv", "json", "sqlite")


def q(name: str) -> str:
    return '"' + name.replace('"', '""') + '"'


def _tables(con, table: str) -> list[str]:
    names = [r[0] for r in con.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY rowid")]
    if not table:
        return names
    views = [r[0] for r in con.execute("SELECT name FROM sqlite_master WHERE type='view'")]
    if table not in names and table not in views:
        raise ValueError(f"No table {table}")
    return [table]


def _plain(v):  # bytes have no form of their own in CSV and JSON, an endless number none in JSON
    return base64.b64encode(v).decode() if isinstance(v, bytes) else str(v) if isinstance(v, float) and v in (float("inf"), float("-inf")) else v


def _literal(v) -> str:
    if v is None:
        return "NULL"
    if isinstance(v, bytes):
        return f"X'{v.hex()}'"
    if isinstance(v, float):
        return "NULL" if v != v else "9e999" if v == float("inf") else "-9e999" if v == float("-inf") else repr(v)
    if isinstance(v, int):
        return str(v)
    if "\x00" in v:  # a text literal ends at the first NUL
        return f"CAST(X'{v.encode('utf-8', 'surrogatepass').hex()}' AS TEXT)"
    return "'" + v.replace("'", "''") + "'"


def _csv(con, table: str, out) -> None:
    cur = con.execute(f"SELECT * FROM {q(table)}")
    w = csv.writer(out)
    w.writerow([d[0] for d in cur.description])
    for r in cur:
        w.writerow(["" if v is None else _plain(v) for v in r])


def _json(con, table: str, out, pad: str = "") -> None:
    cur = con.execute(f"SELECT * FROM {q(table)}")
    names = [d[0] for d in cur.description]
    out.write("[")
    for i, r in enumerate(cur):
        out.write((",\n" if i else "\n") + pad + "  " + json.dumps(dict(zip(names, map(_plain, r), strict=True)), ensure_ascii=False))
    out.write(f"\n{pad}]")


def _sql(con, table: str, out) -> None:
    """The tables with their rows, then what hangs on them. Generated columns are left out of the rows: they cannot be written."""
    wanted = _tables(con, table)
    out.write("PRAGMA foreign_keys=OFF;\nBEGIN TRANSACTION;\n")
    for name in wanted:
        kind, ddl = con.execute("SELECT type, sql FROM sqlite_master WHERE name=? AND type IN ('table','view')", (name,)).fetchone()
        out.write(f"{ddl};\n")
        if kind == "view" or ddl.lstrip().upper().startswith("CREATE VIRTUAL"):
            continue
        cols = [r[1] for r in con.execute(f"PRAGMA table_xinfo({q(name)})") if r[6] == 0]
        head = f"INSERT INTO {q(name)} ({', '.join(map(q, cols))}) VALUES ("
        for r in con.execute(f"SELECT {', '.join(map(q, cols))} FROM {q(name)}"):
            out.write(head + ", ".join(map(_literal, r)) + ");\n")
    rest = con.execute("SELECT sql FROM sqlite_master WHERE sql IS NOT NULL AND type IN ('index','trigger') AND tbl_name=?", (table,)) if table else \
        con.execute("SELECT sql FROM sqlite_master WHERE sql IS NOT NULL AND type IN ('index','view','trigger') ORDER BY CASE type WHEN 'index' THEN 0 WHEN 'view' THEN 1 ELSE 2 END, rowid")
    for (ddl,) in rest:
        out.write(f"{ddl};\n")
    if con.execute("SELECT 1 FROM sqlite_master WHERE name='sqlite_sequence'").fetchone():
        for name, seq in con.execute("SELECT name, seq FROM sqlite_sequence").fetchall():
            if name in wanted:
                out.write(f"DELETE FROM sqlite_sequence WHERE name={_literal(name)};\nINSERT INTO sqlite_sequence (name, seq) VALUES ({_literal(name)}, {_literal(seq)});\n")
    out.write("COMMIT;\n")


def export(con, stem: str, fmt: str, table: str, to: Path) -> str:
    """Writes the export to `to` and gives the name it is saved under. Raises ValueError for a table or format that is not there."""
    if fmt not in FORMATS:
        raise ValueError(f"Unknown format {fmt}")
    safe = "".join(c if c.isalnum() or c in "-_ ." else "_" for c in (f"{stem}-{table}" if table else stem))
    names = _tables(con, table)
    if fmt == "sqlite":  # what waits in the -wal file is in the copy too
        with sqlite3.connect(to) as copy:
            con.backup(copy)
        copy.close()
        return f"{stem}.sqlite"
    con.execute("BEGIN")  # one state of the data, also while the app that owns it goes on writing
    if fmt == "csv" and not table:
        with zipfile.ZipFile(to, "w", zipfile.ZIP_DEFLATED) as z:
            for name in names:
                with z.open("".join(c if c.isalnum() or c in "-_ ." else "_" for c in name) + ".csv", "w") as raw, io.TextIOWrapper(raw, "utf-8-sig", newline="") as out:
                    _csv(con, name, out)
        return f"{safe}-csv.zip"
    with open(to, "w", encoding="utf-8-sig" if fmt == "csv" else "utf-8", newline="") as out:  # with the mark Excel reads the letters right
        if fmt == "csv":
            _csv(con, table, out)
        elif fmt == "sql":
            _sql(con, table, out)
        elif table:
            _json(con, table, out)
        else:
            out.write("{")
            for i, name in enumerate(names):
                out.write(("," if i else "") + f"\n  {json.dumps(name, ensure_ascii=False)}: ")
                _json(con, name, out, "  ")
            out.write("\n}\n")
    return f"{safe}.{fmt}"
