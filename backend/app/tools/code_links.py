"""What no language checker sees: whether the pieces of a project fit each other across languages.

SQL against the project's own tables (the CREATE TABLE statements in its code and its SQLite files, prepared by SQLite
itself), page ids a script looks for, packages a script imports but package.json does not name, pages and files a page
links. A PHP page that asked for a column its own db.php never made was "created" without a word (2026-12-24: 17 of 31
planted faults in six languages went unsaid)."""
from __future__ import annotations

import functools
import json
import os
import re
import sqlite3
import time
from pathlib import Path

from . import syntax

CODE = {".php", ".py", ".js", ".mjs", ".cjs", ".jsx", ".ts", ".tsx", ".java", ".kt", ".sql", ".html", ".htm", ".vue", ".svelte"}
PAGES = {".html", ".htm", ".php"}
SCRIPTS = {".js", ".mjs", ".cjs", ".jsx", ".ts", ".tsx"}
MAX_FILES = 1500
NODE = set("assert buffer child_process cluster console constants crypto dgram diagnostics_channel dns domain events fs http http2 https "
           "inspector module net os path perf_hooks process punycode querystring readline repl stream string_decoder sys timers tls "
           "trace_events tty url util v8 vm wasi worker_threads zlib test async_hooks module sqlite sea assert/strict fs/promises".split())
SQL_TEXT = re.compile(r'''"""\s*(?P<a>(?:SELECT|INSERT|UPDATE|DELETE|WITH|REPLACE)\b.*?)"""|\'\'\'\s*(?P<b>(?:SELECT|INSERT|UPDATE|DELETE|WITH|REPLACE)\b.*?)\'\'\''''
                      r'''|"\s*(?P<c>(?:SELECT|INSERT|UPDATE|DELETE|WITH|REPLACE)\b(?:[^"\\]|\\.)*)"|'\s*(?P<d>(?:SELECT|INSERT|UPDATE|DELETE|WITH|REPLACE)\b(?:[^'\\]|\\.)*)\''''
                      r'''|`\s*(?P<e>(?:SELECT|INSERT|UPDATE|DELETE|WITH|REPLACE)\b(?:[^`\\]|\\.)*)`|<<<["']?(?P<tag>\w+)["']?\r?\n\s*(?P<f>(?:SELECT|INSERT|UPDATE|DELETE|WITH|REPLACE)\b.*?)\n\s*(?P=tag)\b''',
                      re.S | re.I)
SQL_SHAPE = re.compile(r"\s*(?:(?:SELECT|select)\b.*\b(?:FROM|from)\b|(?:INSERT|insert|REPLACE|replace)\b.*\b(?:INTO|into)\b|(?:UPDATE|update)\b.*\b(?:SET|set)\b"
                       r"|(?:DELETE|delete)\s+(?:FROM|from)\b|(?:WITH|with)\b.*\b(?:AS|as)\b)", re.S)
CREATE = re.compile(r"(?is)\bCREATE\s+(?:TEMP(?:ORARY)?\s+)?(TABLE|VIEW)\s+(?:IF\s+NOT\s+EXISTS\s+)?([`\"\[]?[\w$.{}]+[`\"\]]?)\s*(\(|AS\b)?")
NOT_A_COLUMN = re.compile(r"(?i)^(primary|foreign|unique|key|index|constraint|check|fulltext|spatial|exclude|like)\b")
# tables made by a tool or a framework: which there are is not in the text
OTHER_TABLES = re.compile(rb"Schema::create|declarative_base|DeclarativeBase|models\.Model\b|sequelize|createTable\(|prisma|@Entity|mongoose|"
                          rb"(?i:create\s+table\s+(?:if\s+not\s+exists\s+)?[\"'`]?\s*(?:\$|\{|%s|\"\s*[.+]|'\s*[.+]))")


def _files(root: Path) -> list[Path]:
    from .editing import _walk
    out = []
    for i, p in enumerate(_walk(root)):
        if i > MAX_FILES * 4 or len(out) > MAX_FILES:
            return []
        if p.suffix.lower() in CODE:
            out.append(p)
    return out


_SQL_NOTE = re.compile(r"""(?s)('(?:[^'\\\n]|\\.|'')*'|"(?:[^"\\\n]|\\.)*")|--(?:(?!\\n)[^\n"'])*|/\*.*?\*/|\#(?:(?!\\n)[^\n"'])*""")


_LINE_NOTE = re.compile(r"(?m)^([^\n]*?)(--(?:(?!\\n)[^\n])*)")


def _no_line_notes(text: str) -> str:
    """`-- ...` to the end of its line made blank, its length kept, also with quotes in it: "bitis TEXT,  -- 'YYYY-MM-DD'" hid the next
    column, and right SQL was reported (2026-12-26). In a string of one line the closing quote is not part of the comment: left to _SQL_NOTE."""
    def blank(m):
        inside = any(m[1].count(q) % 2 for q in "\"'`")
        return m[0] if inside else m[1] + " " * len(m[2])
    return _LINE_NOTE.sub(blank, text)


def _parts(text: str, at: int) -> list[str] | None:
    """The comma separated parts of the bracket that opens at `at`."""
    depth, cur, out, quote = 0, "", [], ""
    # a comment inside the list is no part of it ("-- first, last name" gave a column "last"); its length stays
    for c in _SQL_NOTE.sub(lambda m: m[0] if m[1] else " " * len(m[0]), _no_line_notes(text[at:at + 20000])):
        if quote:
            quote = "" if c == quote else quote
        elif c in "'\"`" and depth:
            quote = c
        elif c == "(":
            depth += 1
            if depth == 1:
                continue
        elif c == ")":
            depth -= 1
            if depth == 0:
                return out + [cur]
        elif c == "," and depth == 1:
            out.append(cur)
            cur = ""
            continue
        cur += c
    return None


def tables(root: Path, texts: dict[Path, str]) -> dict[str, list[str] | None] | None:
    """{table: its columns, None = not known} of the project, None when its tables are made elsewhere."""
    out: dict[str, list[str] | None] = {}
    for text in texts.values():
        for m in CREATE.finditer(text):
            name = m[2].strip("`\"[]").split(".")[-1].lower()
            if not re.fullmatch(r"[\w$]+", name):
                return None
            parts = _parts(text, m.end() - 1) if m[1].upper() == "TABLE" and m[3] == "(" else None
            cols = []
            for p in parts or []:
                p = re.sub(r"--[^\n]*|/\*.*?\*/|#[^\n]*", " ", p, flags=re.S)
                p = re.sub(r"^(?:\\[nrt]|\s)+|(?:\\[nrt]|\s)+$", "", p)  # strip("\\n ") took the first letter of every "name" and "note": columns "ame" and "ote" were reported, and a model built them (2026-12-25)
                if p and not NOT_A_COLUMN.match(p) and (c := re.match(r"[`\"\[]?([^\W\d][\w$]*)", p)):
                    cols.append(c[1])
            known = out.get(name, [])
            out[name] = None if not cols or known is None else list(dict.fromkeys([*known, *cols]))
    for text in texts.values():
        for m in re.finditer(r"(?i)\bALTER\s+TABLE\s+[`\"\[]?([\w$]+)[`\"\]]?\s+(ADD|RENAME|CHANGE|MODIFY)?\s*(?:COLUMN\s+)?(?:IF\s+NOT\s+EXISTS\s+)?[`\"\[]?([\w$]*)", text):
            t = m[1].lower()
            if (m[2] or "").upper() == "ADD" and m[3] and out.get(t) is not None:
                out[t].append(m[3])
            elif (m[2] or "").upper() in ("RENAME", "CHANGE") or not m[3]:
                out[t] = None
    dbs = [p for pat in ("*.db", "*.sqlite", "*.sqlite3", "*/*.db", "*/*.sqlite", "*/*.sqlite3") for p in root.glob(pat)][:4]
    for p in dbs:
        try:
            con = sqlite3.connect(f"file:{p.as_posix()}?mode=ro", uri=True, timeout=0.3)
            try:
                for (name,) in con.execute("SELECT name FROM sqlite_master WHERE type IN ('table','view')").fetchall():
                    cols = [r[1] for r in con.execute('PRAGMA table_info("' + name.replace('"', '""') + '")').fetchall()]
                    had = out.get(name.lower(), [])
                    out[name.lower()] = None if had is None else list(dict.fromkeys([*had, *cols]))
            finally:
                con.close()
        except sqlite3.Error:
            continue
    return {t: c for t, c in out.items() if not t.startswith("sqlite_")} or None


_FILLED = re.compile(r"(?i)\bDEFAULT\b|\bPRIMARY\s+KEY\b|\bAUTO_?INCREMENT\b|\b(?:SMALL|BIG)?SERIAL\b|\bIDENTITY\b|\bGENERATED\b|\bROWVERSION\b|\bAS\s*\(|\bON\s+UPDATE\b")


def needed(texts: dict[Path, str]) -> dict[str, set[str]]:
    """{table: its columns a new row must be given: NOT NULL and nothing fills them}, as every CREATE TABLE of it says."""
    out: dict[str, set[str]] = {}
    every = "\n".join(texts.values())
    for m in CREATE.finditer(every):
        name = m[2].strip("`\"[]").split(".")[-1].lower()
        parts = _parts(every, m.end() - 1) if m[1].upper() == "TABLE" and m[3] == "(" else None
        must, keys = set(), set()
        for p in parts or []:
            p = re.sub(r"--[^\n]*|/\*.*?\*/|#[^\n]*", " ", p, flags=re.S)
            p = re.sub(r"^(?:\\[nrt]|\s)+", "", p)
            if k := re.match(r"(?is)(?:CONSTRAINT\s+\S+\s+)?PRIMARY\s+KEY\s*\(([^)]*)\)", p):
                keys |= {x.strip(" `\"[]\n\t").lower() for x in k[1].split(",")}
            elif not NOT_A_COLUMN.match(p) and (c := re.match(r"[`\"\[]?([^\W\d][\w$]*)", p)) and re.search(r"(?i)\bNOT\s+NULL\b", p) and not _FILLED.search(p):
                must.add(c[1].lower())
        must -= keys
        out[name] = out[name] & must if name in out else must
    for m in re.finditer(r"(?i)\bALTER\s+TABLE\s+[`\"\[]?([\w$]+)|\bCREATE\s+TRIGGER\b[^;]*?\bINSERT\s+ON\s+[`\"\[]?([\w$]+)", every):
        out.pop((m[1] or m[2]).lower(), None)
    return {t: c for t, c in out.items() if c}


_INSERT = re.compile(r"(?is)\b(?:INSERT(?:\s+(?:OR\s+\w+|IGNORE))?|REPLACE)\s+INTO\s+[`\"\[]?([\w$]+)[`\"\]]?\s*\(")


def _left_out(text: str, must: dict[str, set[str]]) -> list[tuple[int, str]]:
    """An INSERT that names its columns and leaves out one that has to have a value: the database refuses the row (a site
    showed "NOT NULL constraint failed: services.created_at" instead of its first page, 2026-12-26)."""
    out = []
    for m in _INSERT.finditer(text):
        want = must.get(m[1].lower())
        cols = _parts(text, m.end() - 1) if want else None
        if not cols:
            continue
        cols = [c.strip(" `\"[]\n\r\t") for c in cols]
        after = text[text.find(")", m.end()):][:40]
        if all(re.fullmatch(r"[\w$]+", c) and not c.startswith("$") for c in cols) and re.match(r"\)\s*(?:\\n\s*)*(?:VALUES|SELECT|OUTPUT)\b", after, re.I) \
                and (gone := sorted(want - {c.lower() for c in cols})):
            out.append((text.count("\n", 0, m.start()) + 1, f"SQL: this INSERT INTO {m[1]} gives no value for {', '.join(gone)} (NOT NULL without a DEFAULT in its CREATE TABLE): the database refuses the row"))
    return out


_LOAD = re.compile(r"(?m)^(?:<\?php\s+)?(require|include)(_once)?\s*\(?\s*(?:(__DIR__)|dirname\(\s*(__DIR__|__FILE__)\s*\))?\s*\.?\s*(['\"])([^'\"$\n]+)\5\s*\)?\s*;")
_DECLARES = re.compile(r"(?m)^(?:(?:abstract|final|readonly)\s+)*(?:function\s+&?|class\s+|interface\s+|trait\s+|enum\s+)(\w+)")


@functools.lru_cache(maxsize=1500)
def _blocks(code: str) -> tuple[tuple[int, int], ...]:
    """Everything in { } or between if: and endif;. It runs only sometimes or later."""
    out, open_at = [], []
    for m in re.finditer(r"[{}]", code):
        if m[0] == "{":
            open_at.append(m.start())
        elif open_at:
            at = open_at.pop()
            if not open_at:
                out.append((at, m.end()))
    out += [(at, len(code)) for at in open_at[:1]]
    deep = 0
    for m in re.finditer(r"(?i)\b(?:if|foreach|for|while|switch)\b\s*\((?:[^()]|\((?:[^()]|\((?:[^()]|\([^()]*\))*\))*\))*\)\s*:(?!:)|\bend(?:if|foreach|for|while|switch)\b", code):
        if m[0][:3].lower() != "end":
            at = m.start() if not deep else at
            deep += 1
        elif deep:
            deep -= 1
            if not deep:
                out.append((at, m.end()))
    return tuple(out)


def _always(code: str, at: int) -> bool:
    return not any(s <= at < e for s, e in _blocks(code))


def _loaded_twice(texts: dict[Path, str], targets: list[Path]) -> list[tuple[Path, int, str]]:
    """PHP pages that load a file with functions a second time (require where require_once belongs), or two files that
    declare the same name: PHP stops with "Cannot redeclare". Only loads at the outermost level count, which always run."""
    loads: dict[Path, list[tuple[int, bool, Path]]] = {}
    names: dict[Path, set[str]] = {}
    kind: dict[str, str] = {}
    if any(re.search(r"(?m)^\s*namespace\s+\w", _php_code(t)) for p, t in texts.items() if p.suffix.lower() == ".php"):
        return []  # App\\Model\\User and App\\Dto\\User are two different names
    for p, text in texts.items():
        if p.suffix.lower() != ".php":
            continue
        rows, php = [], _php_code(text)
        for m in _LOAD.finditer(text):
            if not _always(php, m.start(1)):
                continue
            ref, base = m[6], p.parent.parent if m[4] == "__DIR__" else p.parent
            rows.append((text.count("\n", 0, m.start(1)) + 1, bool(m[2]), Path(os.path.normpath(str(base) + "/" + ref.lstrip("/") if m[3] or m[4] else base / ref))))
        loads[p] = rows
        found = [m for m in _DECLARES.finditer(php) if _always(php, m.start())]
        names[p] = {m[1].lower() for m in found}
        kind.update({m[1].lower(): f"{m[1]}()" if "function" in m[0] else m[0].strip() for m in found})
    out: dict[tuple, tuple[Path, int, str]] = {}
    want = set(targets)
    for entry in loads:
        have: dict[Path, tuple[Path, int]] = {entry: (entry, 1)}
        owner: dict[str, Path] = {n: entry for n in names[entry]}

        def go(p: Path, depth: int) -> None:
            for ln, once, to in loads.get(p, []):
                if to not in loads or depth > 20:
                    continue
                if to in have:
                    if once or to == entry:
                        continue
                    if names[to] and {p, to, entry} & want:
                        first, at = have[to]
                        out.setdefault((p, ln), (p, ln, f"{to.name} is loaded a second time here (first by {first.name} line {at}, when {entry.name} is opened): its functions are declared twice and PHP stops with \"Cannot redeclare\". Use require_once for it everywhere"))
                    continue
                have[to] = (p, ln)
                for n in sorted(names[to]):
                    if n in owner and owner[n] != to and {to, owner[n], entry} & want:
                        out.setdefault((to, n), (to, 1, f"{kind.get(n, n)} is declared here and in {owner[n].name}, and {entry.name} loads both: PHP stops with \"Cannot redeclare\". Keep one of them"))
                    owner.setdefault(n, to)
                go(to, depth + 1)
        go(entry, 0)
    return list(out.values())


_ANY_LOAD = re.compile(r"(?i)(?<![\w$>])(?<!::)(?:require|include)(?:_once)?\b([^;?]*)[;?]")
_LITERAL = re.compile(r"\s*\(?\s*(?:(__DIR__)|dirname\(\s*(__DIR__|__FILE__)\s*\))?\s*\.?\s*(['\"])([^'\"$\n]+)\3\s*\)?\s*$")
_CALL = re.compile(r"(?<![\w$>:\\])([A-Za-z_]\w*)\s*\(")


_RELATIVE = re.compile(r"""(?i)\b(?:href|src|action)\s*=\s*["']((?![a-z]+:|/|#)[^"'<>$?#]+\.(?:css|js|mjs|png|jpe?g|webp|svg|gif|ico|php))(?=["'?#])""")


_PHP_TOKEN = re.compile(r"""(?s)(?P<end>\?>)|(?P<note>/\*.*?(?:\*/|\Z)|(?://|\#(?!\[))(?:(?!\?>)[^\n])*)|<<<[ \t]*['"]?(?P<tag>\w+)['"]?.*?\n[ \t]*(?P=tag)\b|"""
                        r"""(?P<text>'(?:[^'\\]|\\.)*'|"(?:[^"\\]|\\.)*")|[^?/#<'"]+|.""")


@functools.lru_cache(maxsize=1500)
def _php_code(text: str) -> str:
    """The PHP of a file with everything else (HTML, comments, strings but for those of a require) blanked; places stay. A ?> in
    a comment or a string ends nothing."""
    blank = lambda s: re.sub(r"[^\n]", " ", s)  # noqa: E731
    out, at = [], 0
    while m := re.compile(r"<\?(?:php\b|=)").search(text, at):
        out.append(blank(text[at:m.end()]))
        at = m.end()
        while at < len(text) and (t := _PHP_TOKEN.match(text, at)):
            at = t.end()
            keep = t["text"] and re.search(r"(?i)(?:require|include)(?:_once)?\b[^;'\"]*$", text[max(0, t.start() - 90):t.start()])
            out.append(t[0] if keep or not (t["end"] or t["note"] or t["tag"] or t["text"]) else blank(t[0]))
            if t["end"]:
                break
    return "".join([*out, blank(text[at:])])


def _html_at(text: str, code: str) -> list[int]:
    """Where HTML of the file's own begins to be printed."""
    out, at = [], 0
    for m in re.finditer(r"<\?(?:php\b|=)", text):
        if m.start() >= at and code[m.start():m.start() + 1] == " ":
            if re.search(r"\S", text[at:m.start()]):
                out.append(at + re.search(r"\S", text[at:m.start()]).start())
            at = m.end()
            while at < len(text) and (t := _PHP_TOKEN.match(text, at)):
                at = t.end()
                if t["end"]:
                    break
    return out + ([at + m.start()] if (m := re.search(r"\S", text[at:])) else [])


@functools.lru_cache(maxsize=1500)
def _bodies(code: str) -> list[tuple[int, int]]:
    """The insides of functions and classes: what stands there runs later than its line."""
    out, ends, open_at = [], {}, []
    for m in re.finditer(r"[{}]", code):
        if m[0] == "{":
            open_at.append(m.end())
        elif open_at:
            ends[open_at.pop()] = m.end()
    for m in re.finditer(r"(?<!::)\b(?:function|class|trait|interface|enum)\b[^;{]*\{", code):
        out.append((m.end(), ends.get(m.end(), len(code))))
    return out


def _not_loaded(texts: dict[Path, str], targets: list[Path]) -> list[tuple[Path, int, str]]:
    """PHP: a function of the project that the page calls without loading its file, or before the line that loads it. The
    checker knows every file of the project and so finds nothing wrong; the page stops with "Call to undefined function
    csrf_check()" - only when its form is sent, so opening it shows nothing either (2026-12-26)."""
    code = {p: _php_code(t) for p, t in texts.items() if p.suffix.lower() == ".php"}
    if any(re.search(r"(?m)^\s*namespace\s+\w", c) for c in code.values()):
        return []
    loads: dict[Path, list[tuple[int, Path]] | None] = {}
    where: dict[str, set[Path]] = {}
    for p, c in code.items():
        rows: list[tuple[int, Path]] | None = []
        for m in _ANY_LOAD.finditer(c):
            lit = _LITERAL.match(m[1])
            to = Path(os.path.normpath(str(p.parent.parent if lit[2] == "__DIR__" else p.parent) + "/" + lit[4].lstrip("/"))) if lit else None
            if to is None or to not in code:
                rows = None  # a name put together while it runs, or a file that is not there: nothing can be said
                break
            rows.append((m.start(), to))
        loads[p] = rows
    inner = {p: _bodies(c) for p, c in code.items()}
    classes = {p: [(m.end(), e) for m in re.finditer(r"(?<!::)\b(?:class|trait|interface|enum)\b[^;{]*\{", c) for s, e in inner[p] if s == m.end()] for p, c in code.items()}
    for p, c in code.items():
        for m in re.finditer(r"(?i)(?<![\w$>])function\s+&?(\w+)\s*\(", c):
            if not any(s <= m.start() < e for s, e in classes[p]):  # methods are called on something and are not meant
                where.setdefault(m[1].lower(), set()).add(p)
    calls = {p: [m for m in _CALL.finditer(c) if m[1].lower() in where or m[1].lower() == "header"] for p, c in code.items()}
    guarded = {m[1].lower() for t in texts.values() for m in re.finditer(r"function_exists\(\s*['\"](\w+)", t)}

    asks = {p: [m for m in ms if m[1].lower() in where and p not in where[m[1].lower()]] for p, ms in calls.items()}  # what a file needs from others
    until = time.monotonic() + 2.0  # a large site does not hold up every write

    def reach(p: Path, seen: set[Path]) -> bool:
        if p in seen:
            return True
        seen.add(p)
        return loads[p] is not None and all(reach(to, seen) for _, to in loads[p])
    unknown = any(rows is None for rows in loads.values())  # index.php may load any of them by a name from the address
    loaded_by_others = {to for rows in loads.values() for _, to in rows or []}
    out, want = [], set(targets)
    # A redirect after the page has begun to print: "headers already sent", the visitor stays where he is. Each member page
    # and each admin page of a run had it (2026-12-26)
    buffered = any("ob_start" in c for c in code.values())
    prints: dict[Path, int | None] = {}
    sends: set[str] = set()
    for p, c in code.items():
        spots = _html_at(texts[p], c)
        prints[p] = min((x for x in spots if _always(c, x)), default=None)  # "if (!$id) { show the header; exit; }" prints only when it ends there
        for s, e in inner[p]:
            if (s, e) not in classes[p] and re.search(r"(?i)\bheader\s*\(\s*['\"]\s*Location", texts[p][s:e]) and (f := re.search(r"(?i)function\s+&?(\w+)\s*\([^{]*\{$", c[:s])):
                sends.add(f[1].lower())
    astray: dict[tuple, list[Path]] = {}
    for page in code:
        if page in loaded_by_others or unknown and not loads[page]:
            continue
        if time.monotonic() > until:
            break
        have: set[Path] = set()
        if not reach(page, have) or not (have & want):
            continue
        begins = [(at, to.name) for at, to in loads[page] if prints.get(to) is not None and _always(code[page], at)]
        begins += [(prints[page], "")] if prints[page] is not None else []
        if begins and not buffered and page in want:
            at, by = min(begins)
            for m in calls[page]:
                if m.start() < at:
                    continue
                own = m[1].lower() == "header" and re.match(r"(?i)\(\s*['\"]\s*Location", texts[page][m.end() - 1:])
                if (own or m[1].lower() in sends) and not any(s <= m.start() < e for s, e in inner[page]):
                    ln = lambda x: code[page].count("\n", 0, x) + 1  # noqa: E731
                    out.append((page, ln(m.start()), f"{m[1]}() sends the visitor on after the page has begun to print ({by + ' is loaded' if by else 'HTML stands'} in line {ln(at)}): \"headers already sent\", nobody is sent on. Do all checks, form handling and redirects first, then load {by or 'the HTML'}"))
                    break
        # header.php of the main folder, shown by admin/login.php: its style.css means admin/style.css there. The admin pages
        # stood without a style and only the first signed-in look showed it (2026-12-26)
        if not any(re.search(r"(?i)<base\s", texts[p]) for p in have):
            for p in sorted(have - {page}):
                lost = [(m[1], texts[p].count("\n", 0, m.start()) + 1) for m in _RELATIVE.finditer(texts[p])
                        if p.parent != page.parent and not any(s <= m.start() < e for s, e in inner[p]) and not (page.parent / m[1]).exists() and (p.parent / m[1]).is_file()]
                if lost:
                    astray.setdefault((p, tuple(dict.fromkeys(lost))), []).append(page)
        never: dict[Path, list[tuple[str, Path, int]]] = {}
        late: dict[tuple[Path, int], list[tuple[str, int]]] = {}
        for p in [page, *sorted(have - {page})]:
            told = set()
            for m in calls[p] if p == page else asks[p]:
                name = m[1].lower()
                homes = where.get(name)
                if not homes or name in told or name in guarded or re.search(r"(?i)(?:\bfunction\s+&?|\bnew\s+)$", code[p][max(0, m.start() - 14):m.start()]):
                    continue
                line = code[p].count("\n", 0, m.start()) + 1
                home = min(homes, key=lambda x: len(x.parts))
                if not homes & have:
                    told.add(name)
                    if not loads[page] and not homes & loaded_by_others:
                        continue  # nobody loads this file by hand: a framework does (functions.php of a WordPress theme)
                    never.setdefault(home, []).append((m[1], p, line))
                elif p == page and not homes & {page} and not any(s <= m.start() < e for s, e in inner[p]):
                    early: set[Path] = set()
                    for at, to in loads[page]:
                        if at < m.start():
                            reach(to, early)
                    if not homes & early:
                        told.add(name)
                        at = next(a for a, to in loads[page] if a > m.start() and homes & (lambda s: (reach(to, s), s)[1])(set()))
                        late.setdefault((home, code[p].count("\n", 0, at) + 1), []).append((m[1], line))
        names = lambda ns: ", ".join(f"{n}()" for n in list(dict.fromkeys(ns))[:5]) + (" ..." if len(set(ns)) > 5 else "")  # noqa: E731
        for home, rows in never.items():
            say = f"{names([n for n, *_ in rows])} {'come' if len(rows) > 1 else 'comes'} from {home.name}, "
            out.append((page, rows[0][2] if rows[0][1] == page else 1, say + ("which this page never loads, so PHP stops with \"Call to undefined function\"" if loads[page] else "but this file loads nothing")
                        + ("" if rows[0][1] == page else f" (used in {rows[0][1].name}, which it loads)")))
        for (home, at), rows in late.items():
            out.append((page, rows[0][1], f"{names([n for n, _ in rows])} {'are' if len(rows) > 1 else 'is'} used here, but {home.name} is loaded only in line {at}: \"Call to undefined function\" as soon as this line runs. Load it at the top"))
    for (p, lost), pages in astray.items():
        at = pages[0].parent
        out.append((p, lost[0][1], f"{', '.join(dict.fromkeys(r for r, _ in lost[:6]))}{' ...' if len(lost) > 6 else ''}: a visitor of {at.name}/{pages[0].name} (which shows this file too) gets {at.name}/{lost[0][0]}, "
                    "which does not exist there. Put the way to the main folder in front of these addresses"))
    return out


def _items(text: str, at: int) -> list[str] | None:
    """The parts of the list that opens at `at`, with (, [ or {."""
    depth, cur, out, quote, i = 0, "", [], "", at
    while i < min(len(text), at + 8000):
        c = text[i]
        if quote:
            if c == "\\":
                cur, i = cur + text[i:i + 2], i + 2
                continue
            quote = "" if c == quote else quote
        elif c in "'\"`":
            quote = c
        elif c in "([{":
            depth += 1
            if depth == 1:
                i += 1
                continue
        elif c in ")]}":
            depth -= 1
            if depth == 0:
                return [x for x in [*out, cur] if x.strip()]
        elif c == "," and depth == 1:
            out.append(cur)
            cur, i = "", i + 1
            continue
        cur, i = cur + c, i + 1
    return None


_LIST = r"(?=[\[(])"
_BOUND = re.compile(r"""(?s)(?:prepare|execute|query|run|all|get)\s*\(\s*(?P<q>\"{3}|'{3}|["'`])(?P<sql>\s*(?:SELECT|INSERT|UPDATE|DELETE|REPLACE)\b(?:(?!(?P=q)).)*)(?P=q)\s*(?:\)\s*->\s*execute\s*\(\s*|,\s*)""" + _LIST)


def _count_wrong(text: str) -> list[tuple[int, str]]:
    """A row with more or fewer values than columns, a statement given more or fewer values than it has ? in it."""
    out = []
    plain = re.compile(r"(?is)^\s*(?:\?|:\w+|-?[\d.]+|'[^']*'|NULL|TRUE|FALSE|CURRENT_\w+|\w+\((?:[^()$]|\([^()$]*\))*\))\s*$")
    for m in _INSERT.finditer(text):
        cols = _parts(text, m.end() - 1)
        v = re.compile(r"(?is)\)\s*(?:\\n\s*)*VALUES\s*\(").match(text, m.end() + len(",".join(cols or [])))
        if not cols or not v or not all(re.fullmatch(r"[\w$]+", c.strip(" `\"[]\n\r\t")) and "$" not in c for c in cols):
            continue
        vals = _parts(text, v.end() - 1)
        if vals and all(plain.match(x) for x in vals) and len(vals) != len(cols):
            out.append((text.count("\n", 0, m.start()) + 1, f"SQL: this INSERT INTO {m[1]} names {len(cols)} columns and gives {len(vals)} values"))
    for m in _BOUND.finditer(text):
        sql = re.sub(r"'(?:[^']|'')*'", "''", m["sql"])
        if re.search(r"[$]|\{|:[a-z]|\?\?|\?\d", sql) or not (asks := sql.count("?")):
            continue
        given = _items(text, m.end())
        if given is None or any(re.match(r"\s*(?:\.\.\.|\*|\[|\(|/[/*]|#)", x) or "=>" in x or re.search(r"\bfor\b", x) for x in given):
            continue
        if text[m.end()] == "(" and len(given) == 1 and not re.search(r",\s*$", text[m.end():].split(")")[0]):
            continue  # (x) is x, whatever that holds
        if len(given) != asks:
            out.append((text.count("\n", 0, m.start()) + 1, f"SQL: this statement has {asks} ? and is given {len(given)} values"))
    return out


def stops(say: str) -> bool:
    """Is this wrong whatever is written next?"""
    return say.startswith(("SQL: there is no column", "SQL: this INSERT", "SQL: this statement")) or "Call to undefined function" in say or "which does not exist there" in say or "headers already sent" in say or "Cannot redeclare" in say or "was never run" in say


def _wrong_sql(text: str, schema: dict[str, list[str] | None], path: Path) -> list[tuple[int, str]]:
    con = sqlite3.connect(":memory:")
    if re.search(r"(?i)\b(information_schema|sqlite_master|sqlite_schema|pg_catalog)\b", text):
        schema = {**schema, **{t: None for t in ("information_schema", "sqlite_master", "sqlite_schema", "pg_catalog")}}
    try:
        for t, cols in schema.items():
            if t.startswith("sqlite_"):
                continue
            seen, own = set(), []
            for c in cols or ["x"]:
                if c.lower() not in seen:
                    seen.add(c.lower())
                    own.append(f'"{c}"')
            con.execute(f'CREATE TABLE "{t}" ({", ".join(own)})')
        out = []
        found = [(m.start(), next(g for g in (m["a"], m["b"], m["c"], m["d"], m["e"], m["f"]) if g)) for m in SQL_TEXT.finditer(text)] \
            if path.suffix.lower() != ".sql" else [(m.start(), m[0]) for m in re.finditer(r"(?is)(?<![\w])(?:SELECT|INSERT|UPDATE|DELETE)\b[^;]*", text)]
        for at, sql in found[:120]:
            if not SQL_SHAPE.match(sql):
                continue  # class="select js-send", "Update your profile": words that are no statement (2026-12-26)
            plain = sql.replace("\\'", "'").replace('\\"', '"').replace("\\n", " ").strip().rstrip(";")
            plain = re.sub(r"\{\$[^}]*\}|\$\{[^}]*\}|\{[^}]*\}|\$\w+(?:->\w+|\[[^\]]*\])*|%\(\w+\)s|%[sd]|(?<![:\w]):[A-Za-z_]\w*|\?\d*", " NULL ", plain)
            if any(schema.get(w.lower(), ()) is None for w in re.findall(r"[\w$]+", plain)):
                continue  # a table whose columns are not known
            try:
                con.execute("EXPLAIN " + plain)
            except (sqlite3.Error, sqlite3.Warning, ValueError) as e:
                say = str(e)
                m = re.match(r"no such (column|table): ([\w$.]+)|table (\w+) has no column named ([\w$]+)", say)
                if not m:
                    continue  # another database's way of writing it: not judged here
                name = (m[2] or m[4]).split(".")[-1]
                if not re.search(rf"(?<![\w$]){re.escape(name)}(?![\w$])", sql):
                    continue
                line = text.count("\n", 0, at) + 1 + sql[:max(0, sql.find(name))].count("\n")
                if m[1] == "table":
                    out.append((line, f'SQL: no table "{name}" is made anywhere in the project (it has: {", ".join(sorted(schema))[:200]})'))
                else:
                    near = [t for t in schema if re.search(rf"(?i)(?<![\w$]){re.escape(t)}(?![\w$])", sql)]
                    have = "; ".join(f"{t}: {', '.join(schema[t] or [])}" for t in near[:3])
                    out.append((line, f'SQL: there is no column "{name}" ({have[:300]})'))
        return out
    finally:
        con.close()


def _ids(texts: dict[Path, str]) -> tuple[set[str], list[str]]:
    """(ids that appear somewhere, the fixed beginnings of ids made while the program runs)."""
    ids, heads = set(), []
    for text in texts.values():
        for m in re.finditer(r"""\b(?:id|htmlFor)\s*[=:]\s*\{?\s*\\?(["'`])(.*?)\\?\1""", text):
            v = m[2]
            cut = re.search(r"<\?|\$\{|\{|\$|\"\s*\+|'\s*\+", v)
            if cut:
                heads.append(v[:cut.start()])
            else:
                ids.add(v.strip().rstrip("\\"))
        ids.update(re.findall(r"\bid=([\w-]+)", text))
        ids.update(re.findall(r"""setAttribute\(\s*["']id["']\s*,\s*["']([\w-]+)["']""", text))
        if re.search(r"""\bid\s*=\s*[`"']?\s*\+|\.id\s*=\s*(?![=\s"'`])""", text):
            heads.append("")
    return ids, heads


def _wanted_ids(text: str) -> list[tuple[int, str]]:
    return [(text.count("\n", 0, m.start()) + 1, m[1] or m[2]) for m in re.finditer(
        r"""getElementById\(\s*["'`]([\w-]+)["'`]\s*\)|querySelector\(\s*["'`]#([\w-]+)["'`]\s*\)""", text)]


def _packages(root: Path, path: Path, text: str, texts: dict[Path, str]) -> list[tuple[int, str]]:
    have, at = set(), path.parent
    found = False
    while True:
        if (f := at / "package.json").is_file():
            try:
                data = json.loads(f.read_text(encoding="utf-8", errors="replace"))
            except (OSError, ValueError):
                return []
            found = True
            have.add(str(data.get("name") or ""))
            for k in ("dependencies", "devDependencies", "peerDependencies", "optionalDependencies", "imports"):
                have |= set(data.get(k) or {})
            if data.get("workspaces"):
                return []
        if at == root or at.parent == at:
            break
        at = at.parent
    if not found or any("importmap" in t for p, t in texts.items() if p.suffix.lower() in PAGES):
        return []
    aliases = [f for n in ("tsconfig.json", "jsconfig.json", "vite.config.js", "vite.config.ts", "webpack.config.js") for f in (root / n,) if f.is_file()]
    alias = " ".join((syntax._read(f) or b"").decode("utf-8", errors="replace") for f in aliases)
    out = []
    for m in re.finditer(r"""(?m)^\s*(?:import|export)\b[^'"\n;]*?from\s*["']([^"'\n]+)["']|^\s*import\s*["']([^"'\n]+)["']|(?<![\w.])(?:require|import)\(\s*["']([^"'\n]+)["']\s*\)""", text):
        spec = m[1] or m[2] or m[3]
        if spec[0] in "./#~$" or ":" in spec or spec.startswith("@/"):
            continue
        name = "/".join(spec.split("/")[:2 if spec.startswith("@") else 1])
        if name in have or f"@types/{name}" in have or name in NODE or f'"{name}' in alias or f"'{name}" in alias or \
                (root / "node_modules" / name).is_dir() or (path.parent / name).exists():
            continue
        out.append((text.count("\n", 0, m.start(1) if m[1] else m.start()) + 1, f'the package "{name}" is not in package.json (npm install {name})'))
    return out


def _links(root: Path, path: Path, text: str) -> list[tuple[int, str]]:
    out = []
    for m in re.finditer(r"""<(a|link|script|img|form|iframe)\b[^<>]*?\s(?:href|src|action)\s*=\s*(["'])([^"'<>?#{$\n]+?\.(?:php|html?|css|js|mjs))(?:[?#][^"']*)?\2""", text, re.I):
        ref = m[3].strip()
        if re.match(r"(?i)[a-z][a-z0-9+.-]*:|//|/?(?:socket\.io|@vite|_next|browser-sync)/", ref):  # the library's own server gives it
            continue
        rel = ref.lstrip("/")
        spots = [root / rel, path.parent / rel, root / "public" / rel]
        if not any(s.is_file() for s in spots) and not list(root.glob("*/" + rel))[:1]:
            out.append((text.count("\n", 0, m.start()) + 1, ref))
    return out


_PREPARED = re.compile(r"(\$\w+)\s*=\s*[^;=]*?->\s*prepare\s*\(")
_FETCHED = re.compile(r"->\s*(fetch(?:All|Column|Object|Array|_\w+)?|get_result)\s*\(")


def _never_run(text: str) -> list[tuple[int, str]]:
    """A prepared query whose result is read although it was never executed: it answers false, not the count. A site asked
    "is the table empty?" this way and put its eight sample recipes in again with every page (120B, 2026-12-25: 313 rows)."""
    out = []
    for m in _PREPARED.finditer(text):
        end = re.search(r"\bfunction\b", text[m.end():])
        for use in re.finditer(re.escape(m[1]) + r"(?!\w)\s*", text[m.end():m.end() + (end.start() if end else 6000)]):
            at = m.end() + use.end()
            if re.match(r"->\s*(bind\w*|setFetchMode)\s*\(", text[at:at + 40]):
                continue
            if f := _FETCHED.match(text, at):
                out.append((text.count("\n", 0, at) + 1, f"{m[1]}->{f[1]}() reads a prepared query that was never run: {m[1]}->execute() is missing before it, so it gives false and not the data"))
            break
    return out


_STYLE = re.compile(r"<style\b([^>]*)>(.*?)</style>", re.I | re.S)


def _dead_css(text: str) -> list[tuple[int, str]]:
    """@apply in an ordinary <style>: the browser drops it, so .btn-primary and .input stood there without padding or colour through
    a whole site, and three rounds went into what it looked like (Nemotron, 2026-12-26)."""
    for m in _STYLE.finditer(text):
        if "tailwind" not in m[1].lower() and (at := re.search(r"@apply\b", m[2])):
            return [(text.count("\n", 0, m.start(2) + at.start()) + 1, '@apply has no effect in an ordinary <style>, the browser drops it: with the Tailwind script of the '
                     'page the tag is <style type="text/tailwindcss"> (or write these rules as plain CSS)')]
    return []


def look(root: Path, targets: list[Path]) -> tuple[list[tuple[str, int, str]], list[tuple[str, int, str]]]:
    """(certain or open faults, links to files that do not exist yet) of these files: (relative path, line, what)."""
    targets = [p for p in targets if p.suffix.lower() in CODE and p.is_file()]
    if not targets or root == Path(root.anchor) or root == Path.home() or not (files := _files(root)):
        return [], []
    raw = {p: s for p, s in zip(files, syntax.read_many(files)) if s and len(s) < 600_000}
    texts = {p: s.decode("utf-8", errors="replace") for p, s in raw.items()}
    schema = None
    if not any(OTHER_TABLES.search(s) for s in raw.values()):
        schema = tables(root, texts)
    pages = [p for p in texts if p.suffix.lower() in PAGES]
    ids = heads = None
    out, links = [], []
    must = needed(texts) if schema else {}
    if any(p.suffix.lower() == ".php" for p in targets):
        out += [(p.relative_to(root).as_posix(), ln, say) for p, ln, say in _loaded_twice(texts, targets) + _not_loaded(texts, targets)]
    for p in targets:
        text = texts.get(p)
        if text is None:
            continue
        rel = p.relative_to(root).as_posix()
        if schema:
            out += [(rel, ln, say) for ln, say in _wrong_sql(text, schema, p)]
            out += [(rel, ln, say) for ln, say in _left_out(text, must)]
        if re.search(r"(?i)\bINSERT\b|\?", text) and p.suffix.lower() not in (".html", ".htm", ".sql", ".vue", ".svelte"):
            out += [(rel, ln, say) for ln, say in _count_wrong(text)]
        if p.suffix.lower() == ".php" and "prepare" in text:
            out += [(rel, ln, say) for ln, say in _never_run(text)]
        if p.suffix.lower() in SCRIPTS | PAGES and pages and (want := _wanted_ids(text)):
            if ids is None:
                ids, heads = _ids(texts)
            out += [(rel, ln, f'no page of the project has an element with id="{i}"') for ln, i in want
                    if i not in ids and not any(i.startswith(h) for h in heads)]
        if p.suffix.lower() in SCRIPTS:
            out += [(rel, ln, say) for ln, say in _packages(root, p, text, texts)]
        if p.suffix.lower() in PAGES - {".vue", ".svelte"} and "@apply" in text:
            out += [(rel, ln, say) for ln, say in _dead_css(text)]
        if p.suffix.lower() in PAGES:
            links += [(rel, ln, ref) for ln, ref in _links(root, p, text)]
    return list(dict.fromkeys(out)), list(dict.fromkeys(links))
