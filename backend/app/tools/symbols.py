"""Symbol map: functions, classes, methods and other top-level definitions per file, found with light regexes
(no parser to install). Two uses:
- a short project map in the system prompt of project chats, so the model knows where things live without reading
  files one by one;
- the `symbols` tool: definitions of a file or folder with line numbers, to jump straight to read_file lines=..."""
from __future__ import annotations

import re
from pathlib import Path

from .editing import _walk

_PY = [(r"^\s*(?:async\s+)?def\s+(\w+)\s*\(", "def"), (r"^\s*class\s+(\w+)", "class")]
_JS = [(r"^\s*(?:export\s+)?(?:default\s+)?(?:async\s+)?function\s*\*?\s*(\w+)\s*\(", "function"),
       (r"^\s*(?:export\s+)?(?:default\s+)?class\s+(\w+)", "class"),
       (r"^\s*(?:export\s+)?(?:const|let|var)\s+(\w+)\s*=\s*(?:async\s*)?(?:\([^)]*\)|\w+)\s*=>", "function"),
       (r"^\s*(?:export\s+)?(?:const|let|var)\s+(\w+)\s*=\s*(?:async\s+)?function\b", "function"),
       (r"^\s*(?:export\s+)?(?:interface|type|enum)\s+(\w+)", "type"),
       (r"^\s{2,}(?:async\s+|static\s+|get\s+|set\s+)*(?!if\b|for\b|while\b|switch\b|catch\b|return\b)(\w+)\s*\([^)]*\)\s*\{\s*$",
        "method")]
_PHP = [(r"^\s*(?:public|private|protected|static|final|abstract|\s)*function\s+(\w+)\s*\(", "function"),
        (r"^\s*(?:abstract\s+|final\s+)?(?:class|interface|trait|enum)\s+(\w+)", "class")]
_GO = [(r"^func\s+(?:\([^)]*\)\s*)?(\w+)\s*\(", "func"), (r"^type\s+(\w+)\s+(?:struct|interface)", "type")]
_RS = [(r"^\s*(?:pub(?:\([^)]*\))?\s+)?(?:async\s+)?fn\s+(\w+)", "fn"),
       (r"^\s*(?:pub(?:\([^)]*\))?\s+)?(?:struct|enum|trait)\s+(\w+)", "type")]
_JAVA = [(r"^\s*(?:public|private|protected)?\s*(?:static\s+)?(?:final\s+)?(?:abstract\s+)?(?:class|interface|enum|record)\s+(\w+)", "class"),
         (r"^\s*(?:public|private|protected|internal)\s+(?:static\s+)?(?:async\s+)?(?:override\s+)?[\w<>\[\],\s]+\s+(\w+)\s*\(", "method")]
_RB = [(r"^\s*def\s+(?:self\.)?(\w+[?!]?)", "def"), (r"^\s*(?:class|module)\s+(\w+)", "class")]
_SQL = [(r"(?i)^\s*create\s+(?:or\s+replace\s+)?(?:table|view|function|procedure)\s+(?:if\s+not\s+exists\s+)?[`\"\[]?(\w+)", "table")]
_CSS = [(r"^\s*(?:@media[^{]*\{\s*)?([.#][\w-]+)[^{,]*\{", "selector")]
_HTML = [(r"\bid=[\"']([\w-]+)[\"']", "id")]

RULES = {".py": _PY, ".js": _JS, ".jsx": _JS, ".mjs": _JS, ".cjs": _JS, ".ts": _JS, ".tsx": _JS, ".vue": _JS,
         ".svelte": _JS, ".php": _PHP, ".go": _GO, ".rs": _RS, ".java": _JAVA, ".kt": _JAVA, ".cs": _JAVA,
         ".rb": _RB, ".sql": _SQL, ".css": _CSS, ".scss": _CSS, ".html": _HTML, ".htm": _HTML}
_COMPILED = {ext: [(re.compile(p), kind) for p, kind in rules] for ext, rules in RULES.items()}
MAX_BYTES = 400_000


def file_symbols(path: Path, wait: float = 0) -> list[tuple[int, str, str]]:
    """[(line, kind, name)] of one file: from the tree-sitter syntax tree when its grammar is loaded, else regex."""
    from .syntax import definitions
    defs = definitions(path, wait)
    if defs is not None:
        return [(start, kind, name) for start, _, kind, name in defs]
    rules = _COMPILED.get(path.suffix.lower())
    if not rules:
        return []
    try:
        if path.stat().st_size > MAX_BYTES:
            return []
        text = path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return []
    out, seen = [], set()
    for i, line in enumerate(text.split("\n"), 1):
        if len(line) > 400:
            continue
        for rx, kind in rules:
            for m in rx.finditer(line) if kind == "id" else filter(None, [rx.search(line)]):
                name = m.group(1)
                if (kind, name) in seen and kind in ("selector", "id"):
                    continue
                seen.add((kind, name))
                out.append((i, kind, name))
                break
    return out


def _files(base: Path):
    for p in _walk(base):
        if p.suffix.lower() in RULES and not p.name.endswith(".min.js"):
            yield p


def detail(root: Path, base: Path, limit: int = 400) -> str:
    """Symbols with line numbers, for the `symbols` tool."""
    lines, count = [], 0
    for p in _files(base):
        syms = file_symbols(p, 15)
        if not syms:
            continue
        try:
            rel = p.relative_to(root).as_posix()
        except ValueError:
            rel = str(p)
        lines.append(rel)
        for ln, kind, name in syms:
            lines.append(f"  {ln}: {kind} {name}")
            count += 1
            if count >= limit:
                lines.append(f"... more symbols (limit {limit}); ask for a sub-folder or a single file")
                return "\n".join(lines)
    return "\n".join(lines) if lines else "No functions, classes or definitions found."


_PARAMS = re.compile(r"([\w$]+)\s*(?:=\s*(?:async\s*)?(?:function\s*)?)?\(([^()]*(?:\([^()]*\)[^()]*)*)\)")
_USES = re.compile(r"""(?:\bfrom\s+|\bimport\s+|\brequire(?:_once)?\s*\(?\s*|\binclude(?:_once)?\s*\(?\s*|\b(?:src|href|action)=)["']"""
                   r"""((?:\.{0,2}/)?[\w./-]+\.(?:js|mjs|jsx|ts|tsx|css|php|html|py))["']""")
_PY_FROM = re.compile(r"(?m)^\s*from\s+(\.*[\w.]+)\s+import\b")
_IDS = re.compile(r"""\bid=["']([\w:-]+)["']""")


def _entry(p: Path, rel: str, text: str) -> str:
    """One line of the map: what the file offers (functions with their parameters, classes with their methods, a
    page's ids) and which project files it uses. Read from the file itself: never a guess."""
    from .syntax import definitions
    rows = text.split("\n")
    # the cache of this file's version (mtime + size): an uncached parse here parsed every file of the project again on
    # every message, though prefetch had just filled the cache (finding 1164)
    defs = definitions(p, 15, text.encode("utf-8", errors="replace")) or []
    items, cls, cls_end = [], None, 0
    for start, end, kind, name in defs:
        head = rows[start - 1].strip() if 0 < start <= len(rows) else name
        m = _PARAMS.search(head[head.find(name):] if name in head else head)
        args = re.sub(r"^(?:self|cls)\s*(?:,\s*|$)", "", re.sub(r"\s+", " ", m.group(2)).strip()) if m and m.group(1) == name else None
        sig = f"{name}({args[:60]})" if args is not None else name
        if kind in ("class", "struct", "interface", "trait", "enum", "impl"):
            cls, cls_end = [f"class {name}" if kind == "class" else f"{kind} {name}", []], end
            items.append(cls)
        elif cls is not None and start <= cls_end and kind == "method":
            cls[1].append(sig)
        else:
            cls = None
            items.append(sig)
    parts = [f"{c[0]} {{{', '.join(c[1][:12])}{' …' if len(c[1]) > 12 else ''}}}" if isinstance(c, list) and c[1]
             else (c[0] if isinstance(c, list) else c) for c in items]
    ext = p.suffix.lower()
    if ext in (".html", ".htm", ".php", ".vue", ".svelte", ".jsx", ".tsx"):
        if ids := list(dict.fromkeys(_IDS.findall(text))):
            parts.append(" ".join("#" + i for i in ids[:20]) + (" …" if len(ids) > 20 else ""))
    uses = list(dict.fromkeys(u for u in _USES.findall(text) if not u.startswith(("http", "//"))))
    if ext == ".py":
        uses += [u for u in dict.fromkeys(_PY_FROM.findall(text)) if not u.startswith("__")]
    line = f"{rel}: {'; '.join(parts)}" if parts else f"{rel}:"
    return line + (f"  [uses {', '.join(uses[:8])}]" if uses else "")


def project_map(root: Path, max_chars: int = 2500) -> str:
    """The project as it is on disk, one line per file: functions with parameters, classes with methods, page ids and
    the files each one uses. Sent with every message, so a model that wrote a file several messages ago still knows
    its names exactly (user, 2026-12-20: "it forgets everything it wrote") without the files themselves being sent."""
    from .syntax import prefetch, read_many
    files = []
    for i, p in enumerate(_files(root)):
        if i >= 1500:
            break
        if p.suffix.lower() not in (".scss", ".sql"):
            files.append(p)
    prefetch(files)  # parallel read + one parse per changed file (later maps come from the cache)
    out, used, rows = [], 0, 0
    texts = read_many(files)
    pages = [src for p, src in zip(files, texts) if src and p.suffix.lower() not in (".css", ".md", ".json")]
    # A bundler links the files of its project; everywhere else a style sheet or script no file names is never loaded.
    plain = not (root / "package.json").exists() and any(p.suffix.lower() in (".html", ".htm", ".php") for p in files)
    for p, src in zip(files, texts):
        if not src:
            continue
        lone = plain and p.suffix.lower() in (".css", ".js") and not any(
            p.name.encode() in s for s in pages if s is not src)
        try:
            rel = p.relative_to(root).as_posix()
            text = src.decode("utf-8", errors="replace")
            if p.suffix.lower() == ".css":
                names = list(dict.fromkeys(re.findall(r"(?m)^\s*([#.][\w-]+)", text)))
                line = f"{rel}: {' '.join(names[:24])}{' …' if len(names) > 24 else ''}"
            else:
                line = _entry(p, rel, text)
            if lone:
                line += "  [NOT LOADED: no file of the project links it]"
        except (ValueError, OSError):
            continue
        if line.endswith(":"):
            continue
        rows += 1
        if used + len(line) > max_chars:
            out.append("... more files (use the symbols tool for them)")
            break
        out.append(line)
        used += len(line) + 1
    return "\n".join(out)
