"""Tree-sitter syntax trees: exact definitions (functions, classes, methods) and real references (identifiers in
code, never in comments or strings), and the impact of a change: which files use what a file or symbol defines.

Grammars come from tree-sitter-language-pack (downloaded once on first use, then cached). Without the package or
a grammar (offline) callers fall back to the regex symbol rules in symbols.py.
"""
from __future__ import annotations

import logging
import re
import subprocess
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from .editing import _walk

log = logging.getLogger("aiiq.syntax")

LANG = {".py": "python", ".js": "javascript", ".jsx": "javascript", ".mjs": "javascript", ".cjs": "javascript",
        ".ts": "typescript", ".tsx": "tsx", ".php": "php", ".java": "java", ".go": "go", ".rs": "rust",
        ".rb": "ruby", ".c": "c", ".h": "c", ".cpp": "cpp", ".cc": "cpp", ".hpp": "cpp", ".cs": "csharp",
        ".kt": "kotlin", ".swift": "swift", ".dart": "dart", ".lua": "lua", ".sh": "bash"}
MAX_BYTES = 400_000
MAX_FILES = 4000
# Languages whose grammar may call a file broken. Measured on shipped files (2026-12-20): .jsx 0 of 66, .tsx 0 of 64,
# .php 0 of 286, .kt 0 of 21, .lua 0 of 22, .java 0 of 926; .ts 37 of 1501, so Node has the last word
# there. C / C++ is wrong for most files (macros: .h 7620 of 7773) and .sh for 1 of 48; the others had no files to
# measure. Those are used for definitions and references only. Measured 2026-12-26: .go 0 of 62, .rb 0 of 36, .rs 0 of 5,
# .dart 1 of 400 (Dart itself has the last word there), .swift 9 of 400 (left out).
TELLS_ERRORS = {".jsx", ".ts", ".tsx", ".php", ".kt", ".lua", ".java", ".go", ".rs"}
PAGES = {".html", ".htm", ".php", ".phtml", ".vue", ".svelte", ".twig", ".ejs", ".hbs"}  # can call code of another language
FAMILIES = ({".js", ".jsx", ".mjs", ".cjs", ".ts", ".tsx"}, {".c", ".h", ".cpp", ".cc", ".hpp"}, {".java", ".kt"},
            *({e} for e in (".py", ".php", ".go", ".rs", ".rb", ".cs", ".swift", ".lua", ".sh", ".dart")))

# node type -> kind; methods are classes' functions
DEF_KINDS = {
    "function_definition": "def", "function_declaration": "function", "generator_function_declaration": "function",
    "method_definition": "method", "method_declaration": "method", "function_item": "fn", "method": "def",
    "singleton_method": "def", "constructor_declaration": "method", "function_signature_item": "fn",
    "class_definition": "class", "class_declaration": "class", "class_specifier": "class", "class": "class",
    "interface_declaration": "interface", "trait_declaration": "trait", "trait_item": "trait", "enum_declaration": "enum",
    "enum_item": "enum", "struct_item": "struct", "struct_specifier": "struct", "type_alias_declaration": "type",
    "type_spec": "type", "module": "module", "object_declaration": "object", "protocol_declaration": "protocol",
    "function_signature": "function", "getter_signature": "method", "mixin_declaration": "class", "extension_declaration": "object",
    "record_declaration": "class", "abstract_class_declaration": "class", "struct_declaration": "struct",
    "record_struct_declaration": "struct",
}
# Node kinds that never contain definitions worth listing (saves walking every expression in Python).
SKIP_INTO = ("expression", "call", "argument", "string", "comment", "literal", "parameters", "return", "binary",
             "assignment", "condition", "subscript", "attribute", "member", "arguments")
CLASSY = {"class", "interface", "trait", "struct", "object", "protocol", "enum", "module"}
IDENT = {"identifier", "property_identifier", "type_identifier", "field_identifier", "shorthand_property_identifier",
         "name", "constant", "simple_identifier", "word"}

_parsers: dict[str, object] = {}
_failed: dict[str, float] = {}  # language -> when its grammar could not be loaded
RETRY_AFTER = 600  # seconds: a grammar that failed (offline at start) is tried again, not given up until a restart
_loading: dict[str, threading.Thread] = {}
_lock = threading.Lock()


def _new_parser(lang: str):
    """A parser of one's own. get_language is in every version of the pack; its get_parser is gone since 2.x, and
    with it every check here had been off without a word (2026-12-20)."""
    from tree_sitter import Parser
    from tree_sitter_language_pack import get_language
    return Parser(get_language(lang))


def _load(lang: str) -> None:
    try:
        _parsers[lang] = _new_parser(lang)
        _failed.pop(lang, None)
    except Exception as e:  # package missing or changed, grammar not downloadable (offline)...
        if lang not in _failed:
            log.warning("no %s grammar: %s: %s", lang, type(e).__name__, str(e)[:200])
        _failed[lang] = time.monotonic()
    finally:
        _loading.pop(lang, None)


def parser(ext: str, wait: float = 0):
    """The parser for a file extension, or None. A grammar that is not loaded yet loads in the background (the
    first use downloads it): wait=0 never blocks (prompt building), tools wait a little for it."""
    lang = LANG.get(ext.lower())
    if not lang:
        return None
    if lang in _parsers:
        return _parsers[lang]
    if time.monotonic() - _failed.get(lang, -RETRY_AFTER) < RETRY_AFTER:
        return None
    with _lock:
        t = _loading.get(lang)
        if t is None and lang not in _parsers:
            t = _loading[lang] = threading.Thread(target=_load, args=(lang,), daemon=True)
            t.start()
    if wait and t is not None:
        t.join(wait)
    return _parsers.get(lang)


def warm(exts=(".py", ".js", ".ts", ".tsx", ".php")) -> None:
    for e in exts:
        parser(e)


def available() -> bool:
    try:
        import tree_sitter_language_pack  # noqa: F401
        return True
    except ImportError:
        return False


def syntax_errors(path: Path, wait: float = 3.0, limit: int = 3) -> list[tuple[int, str]]:
    """[(line, text of that line)] where the file does not parse: an unescaped quote ('6'li Paket'), a missing
    bracket. Empty when the file parses or cannot be checked; check_syntax tells these two apart."""
    return check_syntax(path, wait, limit) or []


def check_syntax(path: Path, wait: float = 3.0, limit: int = 3) -> list[tuple[int, str]] | None:
    """syntax_errors, or None when the file was not checked (no grammar offline, too big, no such language). Python is
    checked by Python itself (exact); other languages by their tree-sitter grammar."""
    src = _read(path)
    if src is None:
        return None
    lines = src.splitlines()

    def line_text(n: int) -> str:
        return lines[n - 1].decode(errors="replace").strip()[:160] if 0 < n <= len(lines) else ""
    if path.suffix.lower() == ".py":
        try:
            compile(src, str(path), "exec")
            return []
        except SyntaxError as e:
            return [(e.lineno or 0, f"{e.msg}: {line_text(e.lineno or 0)}")]
        except ValueError:  # null bytes
            return None
    if path.suffix.lower() == ".php" and (said := _php_lint(path)) is not None:
        return [(n, f"{why}{_at_token(lines, n, why)}: {line_text(n)}") for n, why in said]
    # JavaScript - a .js file or a page's inline <script> blocks - is compiled by Node (exact, with the line), see
    # jscheck: the grammar below let `x?.y = 1` through.
    from .jscheck import JS_EXT, file_errors
    js = file_errors(path, src.decode("utf-8", errors="replace"))
    if js is not None and (js or path.suffix.lower() in JS_EXT):
        return js[:limit]
    if path.suffix.lower() == ".dart":
        return _dart_parses(path, limit)
    lang = LANG.get(path.suffix.lower())
    if not lang:
        return js  # a page without a grammar: its inline scripts were compiled (or there is no Node: None)
    if path.suffix.lower() not in TELLS_ERRORS or parser(path.suffix, wait) is None:
        return None
    try:  # a parser of its own: the shared ones are used by the symbol index (parsers are not thread-safe)
        tree = _new_parser(lang).parse(src)
    except Exception:  # noqa: BLE001
        return None
    if not tree.root_node.has_error:
        return []
    if path.suffix.lower() == ".ts":
        from .jscheck import ts_parses
        if (ok := ts_parses(src.decode("utf-8", errors="replace"))) is not False:
            return [] if ok else None
    out: list[tuple[int, str]] = []
    stack = [tree.root_node]
    while stack and len(out) < limit:
        n = stack.pop()
        if n.type == "ERROR" or n.is_missing:
            ln = n.start_point[0] + 1
            if not out or out[-1][0] != ln:
                out.append((ln, (f"missing {n.type!r} - " if n.is_missing else "") + line_text(ln)))
            continue
        if n.has_error:
            stack.extend(reversed(n.children))
    return out


def _dart_parses(path: Path, limit: int) -> list[tuple[int, str]] | None:
    """Dart's formatter reads a file in a tenth of a second and names each place it cannot read."""
    from .langserver import dart_bin
    st = _stamp(path)
    if (hit := _LINTED.get(str(path))) and hit[0] == st:
        return hit[1]
    if not (dart := dart_bin()):
        return None
    try:
        p = subprocess.run([dart, "--suppress-analytics", "format", "--output=none", str(path)], capture_output=True, timeout=20,
                           creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    except (OSError, subprocess.TimeoutExpired):
        return None
    out: list[tuple[int, str]] = []
    if p.returncode:
        for m in re.finditer(r"(?m)^line (\d+), column \d+ of .*?: (.+)\n(?:[^\n]*\n)?[ \d]*[\u2502|] ?(.*)$", p.stdout.decode("utf-8", "replace").replace("\r", "") + p.stderr.decode("utf-8", "replace").replace("\r", "")):
            out.append((int(m[1]), f"{m[2].rstrip('.')}: {m[3].strip()[:160]}"))
        if not out:
            return None
    _LINTED[str(path)] = (st, out[:limit])
    return out[:limit]


def _at_token(lines: list[bytes], n: int, why: str) -> str:
    """The place of the token PHP did not expect, outside the strings of its line: a model looked at
    ['t'=>'hata','m':'...'] for five turns and did not see the colon (2026-12-24)."""
    m = re.search(r'unexpected (?:token |identifier |variable )"([^"]+)"', why)
    row = lines[n - 1].decode("utf-8", errors="replace") if 0 < n <= len(lines) else ""
    if not m or not row:
        return ""
    bare = re.sub(r"""'(?:[^'\\]|\\.)*'|"(?:[^"\\]|\\.)*\"""", lambda s: "\0" * len(s[0]), row)
    spots = [x.start() for x in re.finditer(re.escape(m[1]) + (r"(?!:)(?<!::)" if m[1] == ":" else ""), bare)]
    if len(spots) != 1:
        return ""
    at = spots[0]
    return f" [here: {row[max(0, at - 18):at].lstrip()}>>>{m[1]}<<<{row[at + len(m[1]):at + len(m[1]) + 14]}]"


_LINTED: dict[str, tuple] = {}


_ARGS = r"\((?:[^()]|\((?:[^()]|\((?:[^()]|\([^()]*\))*\))*\))*\)"
_CHAIN = re.compile(r"->\s*prepare\s*" + _ARGS + r"\s*->\s*execute\s*" + _ARGS + r"\s*->\s*(\w+)")


def _php_chain(path: Path) -> list[tuple[int, str]]:
    """$db->prepare(...)->execute(...)->fetch(): execute() gives true or false, so the page stops there each time. A model wrote it in five places in
    two runs, and a teammate had to tell it (2026-12-26)."""
    from .code_links import _php_code
    raw = _read(path)
    if not raw or b"execute" not in raw:
        return []
    code = _php_code(raw.decode("utf-8", errors="replace"))
    return [(code.count("\n", 0, m.start(1)) + 1, f"execute() returns true or false, not the statement: ->{m[1]}() on it stops the page. "
             f"Write $s = $db->prepare(...); $s->execute(...); then $s->{m[1]}()") for m in _CHAIN.finditer(code)][:20]


def _php_lint(path: Path) -> list[tuple[int, str]] | None:
    """PHP's own word on a PHP file ([] = parses), None without PHP. The grammar below only knew that something is wrong
    somewhere: a page with one bad line was reported as "line 1: <?php" and written again (120B, 2026-12-24)."""
    import shutil
    php, stamp = shutil.which("php"), _stamp(path)
    if not php or not stamp:
        return None
    if (hit := _LINTED.get(str(path))) and hit[0] == stamp:
        return hit[1]
    try:
        r = subprocess.run([php, "-n", "-d", "display_errors=1", "-d", "log_errors=0", "-d", "short_open_tag=1", "-l", str(path)], capture_output=True, timeout=10,
                           stdin=subprocess.DEVNULL, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    except (OSError, subprocess.SubprocessError):
        return None
    out = (r.stdout + r.stderr).decode("utf-8", errors="replace")
    m = re.search(r"(?:Parse|Fatal) error:\s*(.+?) in .+? on line (\d+)", out, re.S)
    if r.returncode and not m:
        return None  # PHP itself has a problem
    found = [(int(m[2]), re.sub(r"\s+", " ", m[1])[:200])] if m and r.returncode else _php_chain(path)
    if len(_LINTED) > 500:
        _LINTED.clear()
    _LINTED[str(path)] = (stamp, found)
    return found


def _read(path: Path) -> bytes | None:
    try:
        if path.stat().st_size > MAX_BYTES:
            return None
        return path.read_bytes()
    except OSError:
        return None


def _name(node, src: bytes) -> str | None:
    n = node.child_by_field_name("name")
    if n is None and node.type == "type_spec":
        n = node.child_by_field_name("name")
    if n is None:  # C/C++ functions: declarator -> function_declarator -> declarator
        d = node.child_by_field_name("declarator")
        while d is not None and d.child_by_field_name("declarator") is not None and d.type != "identifier":
            d = d.child_by_field_name("declarator")
        n = d
    if n is None:  # Kotlin: no name field; the definition's own identifier is a direct child
        n = next((c for c in node.children if c.type in ("simple_identifier", "type_identifier")), None)
    if n is None:
        return None
    text = src[n.start_byte:n.end_byte].decode(errors="replace")
    return text if len(text) <= 120 and "\n" not in text else None


_DEFS: dict[str, tuple[tuple[int, int], list]] = {}  # path -> ((mtime_ns, size), definitions)


def _stamp(path: Path) -> tuple[int, int] | None:
    try:
        st = path.stat()
        return st.st_mtime_ns, st.st_size
    except OSError:
        return None


def read_many(paths: list[Path]) -> list[bytes | None]:
    """File contents read in parallel: on Windows opening a file costs milliseconds (antivirus scan on open),
    which overlaps across threads; parsing stays on one thread (parsers are not thread-safe)."""
    if len(paths) < 8:
        return [_read(p) for p in paths]
    with ThreadPoolExecutor(8) as ex:
        return list(ex.map(_read, paths))


def prefetch(paths: list[Path]) -> None:
    """Fill the definitions cache for files whose cached version is stale (one parallel read)."""
    stale = [p for p in paths if p.suffix.lower() in LANG and parser(p.suffix) is not None
             and not ((hit := _DEFS.get(str(p))) and hit[0] == _stamp(p))]
    for p, src in zip(stale, read_many(stale)):
        if src is not None:
            definitions(p, src=src)


def definitions(path: Path, wait: float = 0, src: bytes | None = None) -> list[tuple[int, int, str, str]] | None:
    """[(start line, end line, kind, name)] or None when the file has no (loaded) tree-sitter grammar.
    Cached per file version (mtime + size), so unchanged files are never parsed twice."""
    if parser(path.suffix, wait) is None:
        return None
    key, stamp = str(path), _stamp(path)
    if stamp and (hit := _DEFS.get(key)) and hit[0] == stamp:
        return hit[1]
    src = src if src is not None else _read(path)
    if src is None:
        return []
    out = definitions_of(path, src) or []
    if stamp:
        if len(_DEFS) > 20_000:
            _DEFS.clear()
        _DEFS[key] = (stamp, out)
    return out


def definitions_of(path: Path, src: bytes) -> list[tuple[int, int, str, str]] | None:
    """definitions of this text, which need not be what the file holds now (nothing is cached)."""
    p = parser(path.suffix, 15)
    if p is None:
        return None
    out: list[tuple[int, int, str, str]] = []

    def walk(node, in_class: bool, depth: int):
        if depth > 60:
            return
        for ch in node.children:
            kind = DEF_KINDS.get(ch.type)
            if ch.type == "variable_declarator":  # const f = () => {} / function expressions
                val = ch.child_by_field_name("value")
                if val is not None and val.type in ("arrow_function", "function_expression", "function"):
                    kind = "function"
            if kind:
                name = _name(ch, src)
                if name:
                    k = "method" if in_class and kind in ("def", "function", "fn") else kind
                    out.append((ch.start_point[0] + 1, ch.end_point[0] + 1, k, name))
                if kind in CLASSY:  # functions' bodies are not walked: the map lists top-level and class members
                    walk(ch, True, depth + 1)
            elif not any(k in ch.type for k in SKIP_INTO):
                walk(ch, in_class or ch.type in ("impl_item", "class_body", "declaration_list"), depth + 1)

    walk(p.parse(src).root_node, False, 0)
    return out


NON_CODE = ("comment", "string", "template", "heredoc", "char_literal", "regex")


def _idents(root, src: bytes, name: bytes, out: list[int]) -> None:
    """Lines where `name` occurs as an identifier: only the byte offsets where the text occurs are looked up in
    the tree (descendant_for_byte_range), and an occurrence inside a comment or string is skipped."""
    start = 0
    while (i := src.find(name, start)) >= 0:
        start = i + len(name)
        node = root.descendant_for_byte_range(i, i + len(name))
        if node is None or node.start_byte != i or node.end_byte != i + len(name) or node.type not in IDENT:
            continue
        n, code = node.parent, True
        while n is not None:
            if any(k in n.type for k in NON_CODE):
                code = False
                break
            n = n.parent
        if code:
            out.append(node.start_point[0] + 1)


def _text_lines(src: bytes, name: str) -> list[int]:
    """Lines where `name` stands as a whole word, code or not."""
    rx = re.compile(rb"(?<![\w$])" + re.escape(name.encode()) + rb"(?![\w$])")
    return sorted({src.count(b"\n", 0, m.start()) + 1 for m in rx.finditer(src)})


def usages(root: Path, names: list[str], skip: Path | None = None, like: str = "") -> tuple[dict, dict, bool]:
    """Where the names are used, in one pass over the project: (code, text, all files seen). code: {name: {relative
    path: [lines]}} of real identifiers; text: the same for places only the text shows (a page's onclick, a string, a
    comment, a file without a grammar). like: a file extension; the code of other languages is left out (a PHP price()
    is not the JavaScript one), except pages, which can call it."""
    family = next((f for f in FAMILIES if like.lower() in f), None) if like else None
    code: dict[str, dict[str, list[int]]] = {}
    text: dict[str, dict[str, list[int]]] = {}
    paths, whole = [], True
    for i, path in enumerate(_walk(root)):
        if i > MAX_FILES:
            whole = False
            break
        ext = path.suffix.lower()
        if (ext in LANG or ext in PAGES) and not (skip and path == skip) and (not family or ext in family or ext in PAGES):
            paths.append(path)
    for path, src in zip(paths, read_many(paths)):
        here = [n for n in names if n.encode() in src] if src else []  # cheap pre-filter: parse only these files
        if not here:
            continue
        ext = path.suffix.lower()
        p = parser(ext, 15) if not family or ext in family else None
        tree = p.parse(src) if p is not None else None
        rel = path.relative_to(root).as_posix()
        for n in here:
            lines: list[int] = []
            if tree is not None:
                _idents(tree.root_node, src, n.encode(), lines)
            if lines:
                code.setdefault(n, {})[rel] = sorted(set(lines))
            elif lines := _text_lines(src, n):
                text.setdefault(n, {})[rel] = lines
    return code, text, whole


def references(root: Path, name: str, skip: Path | None = None) -> dict[str, list[int]]:
    """{relative path: [lines]} where `name` is used as an identifier in code."""
    return usages(root, [name], skip)[0].get(name, {})


def _defs(path: Path) -> list[tuple[int, int, str, str]]:
    """definitions, or the regex rules' when the grammar is not there."""
    from .symbols import file_symbols
    defs = definitions(path, 15)
    return defs if defs is not None else [(ln, ln, k, n) for ln, k, n in file_symbols(path) if k not in ("selector", "id")]


def impact_spots(root: Path, target: str) -> tuple[list[tuple[str, int, str]], list[str]]:
    """What langserver.real_users needs for this target: (its definitions (relative path, line, name), the files that
    hold one of the names)."""
    f = root / target
    if f.is_file():
        names = [(target, s, n) for s, _, k, n in _defs(f) if len(n) > (3 if k == "method" else 2) and not n.startswith("__")]
        code = usages(root, sorted({n for *_, n in names}), skip=f, like=f.suffix)[0]
        return names, sorted({rel for hits in code.values() for rel in hits})
    code = usages(root, [target])[0].get(target, {})
    return [(rel, s, n) for rel in code for s, _, _, n in _defs(root / rel) if n == target], list(code)


def impact(root: Path, target: str, real: dict | None = None) -> str:
    """What a change would touch. target: a file (its definitions -> files using them) or a symbol name. real: the uses
    the language server found ({(path, line, name): {path: [lines]}}); without it names alone decide."""
    f = (root / target)
    part = f"\n(Only the first {MAX_FILES} files of the project were searched.)"
    if f.is_file():
        ext = f.suffix.lower()
        if ext not in LANG:
            return f"No syntax grammar for {target}; use search_code instead."
        names = sorted({n for _, _, k, n in _defs(f) if len(n) > (3 if k == "method" else 2) and not n.startswith("__")})
        if not names:
            return f"{target} defines nothing other files could use."
        code, text, whole = usages(root, names[:60], skip=f, like=ext)
        users: dict[str, set[str]] = {}
        maybe: dict[str, set[str]] = {}
        sure = {(n, rel) for (_, _, n), hits in (real or {}).items() for rel in hits}
        pages: dict[str, set[str]] = {}
        for n in names[:60]:
            for rel in code.get(n, {}):
                (users if real is None or (n, rel) in sure else maybe).setdefault(rel, set()).add(n)
            for rel in text.get(n, {}) if len(n) > 3 else ():
                if Path(rel).suffix.lower() in PAGES or parser(Path(rel).suffix) is None:
                    pages.setdefault(rel, set()).add(n)

        def rows(d: dict[str, set[str]], top: int) -> str:
            return "\n".join(f"- {rel}: uses {', '.join(sorted(ns)[:12])}"
                             for rel, ns in sorted(d.items(), key=lambda kv: -len(kv[1]))[:top])
        out = f"{target} defines {len(names)} symbols: {', '.join(names[:40])}"
        if users:
            out += f"\nAffected files ({len(users)}), check them after changing {target}:\n{rows(users, 80)}"
        if maybe:
            out += f"\nThe same name there, most likely of something else:\n{rows(maybe, 12)}"
        if pages:
            out += f"\nAlso named in these pages / templates (text match, look before relying on it):\n{rows(pages, 20)}"
        if not users and not pages and not maybe:
            out += "\nNo other file uses them: a change here affects only this file."
        return out + ("" if whole else part)
    code, text, whole = usages(root, [target])
    refs, mentions = code.get(target, {}), text.get(target, {})
    if not refs and not mentions:
        return f"'{target}' is neither a file nor a symbol used in the project's code." + ("" if whole else part)
    defs_at = [f"{rel}:{s}-{e} ({k})" for rel in [*refs, *mentions] if Path(rel).suffix.lower() in LANG
               for s, e, k, n in _defs(root / rel) if n == target]

    def places(d: dict[str, list[int]], top: int) -> list[str]:
        return [f"- {rel}: lines {', '.join(map(str, ls[:20]))}{' ...' if len(ls) > 20 else ''}"
                for rel, ls in list(d.items())[:top]]
    lines = [f"Defined at: {', '.join(defs_at) or 'not found (external or dynamic)'}"]
    if real:
        for (rel, line, _), hits in real.items():
            hits = {r: ls for r, ls in hits.items() if ls}
            lines += [f"Really used, the one of {rel}:{line}: " + ("" if hits else "nowhere the checker can see"), *places(hits, 40)]
        seen = {(r, ln) for hits in real.values() for r, ls in hits.items() for ln in ls}
        own = {(rel, line) for rel, line, _ in real}
        rest = {r: left for r, ls in refs.items() if (left := [ln for ln in ls if (r, ln) not in seen | own])}
        if rest:
            lines += ["The same name, not known which one (or something else):", *places(rest, 40)]
    else:
        lines += [f"Used in {len(refs)} files ({sum(map(len, refs.values()))} places):", *places(refs, 80)]
    if mentions:
        lines += ["Also named in (a page, a string or a comment; look before relying on it):", *places(mentions, 20)]
    return "\n".join(lines) + ("" if whole else part)
