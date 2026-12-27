"""Changing the structure of an SQLite database from the database window: tables, columns and indexes.

Every change takes a copy of the database first, runs in one transaction and is checked before it is kept, so a change
that fails leaves the file as it was and the last one can be undone. What SQLite cannot do with ALTER TABLE (a column's
type, "must not be empty", its default value) is done the way its documentation describes: a new table, the rows copied,
the old one dropped, the new one renamed. The rest of the table's definition (CHECK, UNIQUE, links) is kept word for word."""
from __future__ import annotations

import re
import sqlite3
import time
from pathlib import Path

KEYWORD = re.compile(r"(?i)^(constraint|primary|not|null|unique|check|default|collate|references|generated|as)$")
TOKEN = re.compile(r"""\s+|--[^\n]*|/\*.*?\*/|"(?:[^"]|"")*"|`(?:[^`]|``)*`|\[[^\]]*\]|'(?:[^']|'')*'|[A-Za-z_\u0080-\uffff][\w$\u0080-\uffff]*|\d+(?:\.\d+)?|.""", re.S)
UNDO: dict[str, tuple[Path, float]] = {}  # database -> (its copy from before the last change, its mtime after it)


class StructureError(ValueError):
    def __init__(self, code: str, text: str):
        super().__init__(text)
        self.code = code


def q(name: str) -> str:
    return '"' + name.replace('"', '""') + '"'


def _name(text: str) -> str:
    name = str(text or "").strip()
    if not name or len(name) > 120 or name.lower().startswith("sqlite_") or re.search(r'[\x00-\x1f"]', name):
        raise StructureError("invalid_value", f"Not a usable name: {name[:60]}")
    return name


def _plain(token: str) -> str:
    if token[:1] in "\"`[" and len(token) > 1:
        inner = token[1:-1]
        return inner.replace('""', '"') if token[0] == '"' else inner.replace("``", "`") if token[0] == "`" else inner
    return token


def _default(value) -> str:
    """A default value as SQL: numbers, NULL, CURRENT_* and (expressions) as they are, any other text quoted."""
    v = str(value).strip()
    if re.fullmatch(r"[+-]?\d+(\.\d+)?|(?i:null|true|false|current_timestamp|current_date|current_time)|'(?:[^']|'')*'|\(.*\)", v, re.S):
        return v
    if re.fullmatch(r"[A-Za-z_]\w*\(.*\)", v, re.S):  # datetime('now')
        return f"({v})"
    return "'" + v.replace("'", "''") + "'"


def _type(text: str) -> str:
    kind = re.sub(r"\s+", " ", str(text or "").strip())
    if kind and not re.fullmatch(r"[A-Za-z][\w ]{0,40}(\(\s*\d+\s*(,\s*\d+\s*)?\))?", kind) or any(
            KEYWORD.match(w) for w in kind.split()):
        raise StructureError("invalid_value", f"Not a column type: {kind[:60]}")
    return kind


def column_sql(c: dict, alone_pk: bool = False) -> str:
    kind = _type(c.get("type"))
    parts = [q(_name(c.get("name"))), kind]
    if c.get("pk") and alone_pk:
        parts.append("PRIMARY KEY AUTOINCREMENT" if kind.upper() == "INTEGER" else "PRIMARY KEY")
    if c.get("notnull") and not (c.get("pk") and alone_pk):
        parts.append("NOT NULL")
    if c.get("unique") and not c.get("pk"):
        parts.append("UNIQUE")
    if str(c.get("default") if c.get("default") is not None else "").strip():
        parts.append("DEFAULT " + _default(c["default"]))
    return " ".join(p for p in parts if p)


def split_definition(ddl: str) -> tuple[str, list[str], str]:
    """CREATE TABLE text -> (up to and with the opening bracket, its parts, from the closing bracket on)."""
    depth, parts, cur, head_end = 0, [], [], -1
    for m in TOKEN.finditer(ddl):
        t = m[0]
        if t == "(":
            depth += 1
            if depth == 1 and head_end < 0:
                head_end = m.end()
                continue
        elif t == ")":
            depth -= 1
            if depth == 0:
                parts.append("".join(cur))
                return ddl[:head_end], parts, ddl[m.start():]
        elif t == "," and depth == 1:
            parts.append("".join(cur))
            cur = []
            continue
        if head_end >= 0:
            cur.append(t)
    raise StructureError("sqlite_error", "The table's definition could not be read")


def changed_column(part: str, new: dict) -> str:
    """One column's definition with its type, "must not be empty" and default replaced; everything else word for word."""
    toks = TOKEN.findall(part)
    i = next(n for n, t in enumerate(toks) if t.strip() and not t.startswith(("--", "/*")))
    head, rest = "".join(toks[:i + 1]), toks[i + 1:]
    n = depth = 0
    while n < len(rest):  # the old type ends at the first word of a rule
        t = rest[n]
        depth += (t == "(") - (t == ")")
        if depth == 0 and KEYWORD.match(t):
            break
        n += 1
    rules, out, k = rest[n:], [], 0

    def skip(j: int) -> int:
        while j < len(rules) and (not rules[j].strip() or rules[j].startswith(("--", "/*"))):
            j += 1
        return j
    while k < len(rules):
        word, nxt = rules[k].lower(), skip(k + 1)
        if word == "not" and nxt < len(rules) and rules[nxt].lower() == "null":
            k = nxt + 1
        elif word == "default" and nxt < len(rules):
            k = nxt
            if rules[k] == "(":
                depth = 0
                while k < len(rules):
                    depth += (rules[k] == "(") - (rules[k] == ")")
                    k += 1
                    if depth == 0:
                        break
            else:
                k += 2 if rules[k] in "+-" else 1
        elif word == "(":  # a CHECK or REFERENCES list: untouched, also a "not null" in it
            depth = 0
            while k < len(rules):
                depth += (rules[k] == "(") - (rules[k] == ")")
                out.append(rules[k])
                k += 1
                if depth == 0:
                    break
        else:
            out.append(rules[k])
            k += 1
    add = [_type(new.get("type"))]
    if new.get("notnull"):
        add.append("NOT NULL")
    if str(new.get("default") if new.get("default") is not None else "").strip():
        add.append("DEFAULT " + _default(new["default"]))
    return " ".join(x for x in (head, *add, re.sub(r"[ \t]+", " ", "".join(out)).strip()) if x)


def _table(con, name: str) -> str:
    row = con.execute("SELECT sql FROM sqlite_master WHERE type='table' AND name=? AND name NOT LIKE 'sqlite_%'", (name,)).fetchone()
    if not row:
        raise StructureError("sqlite_not_table", f"No table {name}")
    return row[0]


def _columns(con, table: str) -> list[str]:
    return [r[1] for r in con.execute(f"PRAGMA table_info({q(table)})").fetchall()]


def _rebuild(con, table: str, column: str, new: dict) -> None:
    ddl = _table(con, table)
    head, parts, tail = split_definition(ddl)
    hit = [n for n, p in enumerate(parts) if (t := next((x for x in TOKEN.findall(p) if x.strip() and not x.startswith(("--", "/*"))), ""))
           and _plain(t).lower() == column.lower()]
    if not hit:
        raise StructureError("sqlite_bad_edit", f"No column {column}")
    lead = re.match(r"\s*", parts[hit[0]])[0]
    parts[hit[0]] = lead + changed_column(parts[hit[0]], new).strip()
    temp = "__aiiq_new_" + str(int(time.time() * 1000))
    head = re.sub(r'(?is)^(\s*CREATE\s+TABLE\s+(?:IF\s+NOT\s+EXISTS\s+)?).*?\($', lambda m: f"{m[1]}{q(temp)} (", head)
    extra = [r[0] for r in con.execute("SELECT sql FROM sqlite_master WHERE tbl_name=? AND type IN ('index','trigger') AND sql IS NOT NULL",
                                       (table,)).fetchall()]
    con.execute(head + ",".join(parts) + tail)
    # generated columns are computed, never copied
    cols = ", ".join(q(r[1]) for r in con.execute(f"PRAGMA table_xinfo({q(table)})").fetchall() if r[6] == 0)
    fill = cols
    if new.get("notnull") and str(new.get("default") or "").strip():  # empty cells take the new default
        fill = ", ".join(f"COALESCE({c}, {_default(new['default'])})" if c == q(column) else c for c in cols.split(", "))
    con.execute(f"INSERT INTO {q(temp)} ({cols}) SELECT {fill} FROM {q(table)}")
    counts = con.execute("SELECT 1 FROM sqlite_master WHERE name='sqlite_sequence'").fetchone()
    last = con.execute("SELECT seq FROM sqlite_sequence WHERE name=?", (table,)).fetchone() if counts else None
    con.execute(f"DROP TABLE {q(table)}")
    con.execute("PRAGMA legacy_alter_table=ON")  # views and links that name the table are left as they are
    con.execute(f"ALTER TABLE {q(temp)} RENAME TO {q(table)}")
    con.execute("PRAGMA legacy_alter_table=OFF")
    if last:  # a number that was once given is not given again
        con.execute("UPDATE sqlite_sequence SET seq=max(seq,?) WHERE name=?", (last[0], table))
    for sql in extra:
        con.execute(sql)


def _keep_copy(db: Path, folder: Path) -> Path:
    folder.mkdir(parents=True, exist_ok=True)
    for old in sorted(folder.glob("*.before.db"), key=lambda f: f.stat().st_mtime)[:-4]:
        old.unlink(missing_ok=True)
    out = folder / f"{db.stem[:40]}-{int(time.time() * 1000)}.before.db"
    src, dst = sqlite3.connect(db, timeout=8), sqlite3.connect(out)
    try:
        src.backup(dst)
    finally:
        src.close()
        dst.close()
    return out


def _stamp(db: Path) -> float:
    wal = db.with_name(db.name + "-wal")
    return max(db.stat().st_mtime, wal.stat().st_mtime if wal.exists() and wal.stat().st_size else 0)


def can_undo(db: Path) -> bool:
    kept = UNDO.get(str(db.resolve()))
    return bool(kept and kept[0].exists() and abs(_stamp(db) - kept[1]) < 0.001)


def undo(db: Path) -> dict:
    key = str(db.resolve())
    if not can_undo(db):
        UNDO.pop(key, None)
        raise StructureError("sqlite_undo_gone", "The database changed since the last structure change")
    copy, _ = UNDO.pop(key)
    src, dst = sqlite3.connect(copy), sqlite3.connect(db, timeout=8)
    try:
        src.backup(dst)
    finally:
        src.close()
        dst.close()
    copy.unlink(missing_ok=True)
    return {"ok": True}


def change(db: Path, folder: Path, op: str, table: str = "", name: str = "", column: str = "", spec: dict | None = None,
           columns: list | None = None, unique: bool = False) -> dict:
    """One change of the structure. Returns {ok, table}: the table to show next."""
    spec, columns, show = spec or {}, columns or [], table
    copy = _keep_copy(db, folder)
    con = sqlite3.connect(db, timeout=8, isolation_level=None)
    try:
        con.execute("PRAGMA foreign_keys=OFF")
        broken = len(con.execute("PRAGMA foreign_key_check").fetchall())
        con.execute("BEGIN IMMEDIATE")
        if op != "create_table":
            _table(con, table)
        if op == "create_table":
            show = _name(name)
            if not columns:
                raise StructureError("invalid_value", "A table needs a column")
            keys = [c for c in columns if c.get("pk")]
            rows = [column_sql(c, alone_pk=len(keys) == 1) for c in columns]
            if len(keys) > 1:
                rows.append("PRIMARY KEY (" + ", ".join(q(_name(c["name"])) for c in keys) + ")")
            con.execute(f"CREATE TABLE {q(show)} (\n    " + ",\n    ".join(rows) + "\n)")
        elif op == "rename_table":
            show = _name(name)
            con.execute(f"ALTER TABLE {q(table)} RENAME TO {q(show)}")
        elif op == "drop_table":
            con.execute(f"DROP TABLE {q(table)}")
            show = ""
        elif op == "add_column":
            sql = column_sql({**spec, "pk": False, "unique": False})
            expr = str(spec.get("default") or "").strip()
            con.execute(f"ALTER TABLE {q(table)} ADD COLUMN " + (column_sql({**spec, "pk": False, "unique": False, "default": None,
                        "notnull": False}) if _default(expr).startswith("(") and expr else sql))
            if expr and _default(expr).startswith("("):  # ADD COLUMN takes no expression as default: set it by a rebuild
                con.execute(f"UPDATE {q(table)} SET {q(_name(spec['name']))} = {_default(expr)}")
                _rebuild(con, table, _name(spec["name"]), spec)
            if spec.get("unique"):
                con.execute(f"CREATE UNIQUE INDEX {q(f'{table}_{spec['name']}_tek')} ON {q(table)} ({q(spec['name'])})")
        elif op == "edit_column":
            if column not in _columns(con, table):
                raise StructureError("sqlite_bad_edit", f"No column {column}")
            old = next(r for r in con.execute(f"PRAGMA table_info({q(table)})").fetchall() if r[1] == column)
            if (_type(spec.get("type")).upper(), bool(spec.get("notnull")), str(spec.get("default") or "").strip()) != (
                    (old[2] or "").upper(), bool(old[3]), str(old[4] or "").strip()):
                _rebuild(con, table, column, spec)
            if (new := _name(spec.get("name") or column)) != column:
                con.execute(f"ALTER TABLE {q(table)} RENAME COLUMN {q(column)} TO {q(new)}")
        elif op == "drop_column":
            if column not in _columns(con, table):
                raise StructureError("sqlite_bad_edit", f"No column {column}")
            # a view that still names the column would read its quoted name as a plain text from now on
            con.setconfig(sqlite3.SQLITE_DBCONFIG_DQS_DDL, False)
            con.setconfig(sqlite3.SQLITE_DBCONFIG_DQS_DML, False)
            con.execute(f"ALTER TABLE {q(table)} DROP COLUMN {q(column)}")
        elif op == "create_index":
            cols = [c for c in _columns(con, table) if c in columns]
            if not cols:
                raise StructureError("invalid_value", "An index needs a column")
            idx = _name(name or f"idx_{table}_{'_'.join(cols)}"[:100])
            con.execute(f"CREATE {'UNIQUE ' if unique else ''}INDEX {q(idx)} ON {q(table)} ({', '.join(q(c) for c in cols)})")
        elif op == "drop_index":
            con.execute(f"DROP INDEX {q(name)}")
        else:
            raise StructureError("sqlite_bad_edit", f"Unknown operation {op}")
        if len(con.execute("PRAGMA foreign_key_check").fetchall()) > broken:
            raise sqlite3.IntegrityError("FOREIGN KEY constraint failed")
        for (view,) in con.execute("SELECT name FROM sqlite_master WHERE type='view'").fetchall():
            con.execute(f"SELECT * FROM {q(view)} LIMIT 0")  # a view that would break stops the change
        con.execute("COMMIT")
    except BaseException:
        if con.in_transaction:
            con.execute("ROLLBACK")
        con.close()
        copy.unlink(missing_ok=True)
        raise
    con.close()
    UNDO[str(db.resolve())] = (copy, _stamp(db))
    return {"ok": True, "table": show}
