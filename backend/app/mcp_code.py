"""Text files as the cards and the download page show them: coloured code with line numbers, and a rendered look of Markdown,
web pages, SVG and tables. Nothing of a file runs: its text is escaped, Markdown may hold no HTML, a web page is drawn in
a frame without scripts."""
from __future__ import annotations

import hashlib
import html
from functools import lru_cache
from pathlib import Path

LINES_CHARS = 45_000  # characters of one part sent to the card; a longer file is fetched part by part
COLOR_MAX = 400_000  # longer files come without colours
TEXT_MAX = 4_000_000
NAMES = {"dockerfile", "makefile", "license", "readme", "procfile", "gemfile", ".gitignore", ".gitattributes", ".htaccess",
         ".editorconfig", ".dockerignore"}
BINARY = {".pdf", ".docx", ".xlsx", ".pptx", ".doc", ".xls", ".ppt", ".zip", ".7z", ".rar", ".gz", ".tar", ".exe", ".msi", ".apk",
          ".aab", ".ipa", ".dmg", ".deb", ".rpm", ".iso", ".dll", ".so", ".db", ".sqlite", ".sqlite3", ".mdb", ".png", ".jpg",
          ".jpeg", ".webp", ".gif", ".bmp", ".ico", ".avif", ".tif", ".tiff", ".psd", ".mp4", ".webm", ".mov", ".mkv", ".avi",
          ".mp3", ".wav", ".ogg", ".m4a", ".flac", ".aac", ".opus", ".ttf", ".otf", ".woff", ".woff2", ".eot", ".glb", ".stl",
          ".fbx", ".blend", ".pyc", ".class", ".jar", ".odt", ".ods", ".odp", ".epub"}
PREVIEW = {".md": "md", ".markdown": "md", ".html": "html", ".htm": "html", ".svg": "svg", ".csv": "table", ".tsv": "table"}


def is_text(p: Path) -> bool:
    """By what is inside, not by a list of endings: every kind of source file opens in the code view."""
    if p.suffix.lower() in BINARY:
        return False
    try:
        with p.open("rb") as f:
            head = f.read(4096)
    except OSError:
        return False
    if b"\0" in head:
        return False
    try:
        head.decode("utf-8")
    except UnicodeDecodeError as e:
        return e.start > len(head) - 4 or p.name.lower() in NAMES or sum(b < 9 or 13 < b < 32 for b in head) == 0
    return True


def read(p: Path) -> tuple[str, dict]:
    """(text with \\n line ends, how the file writes it) - editable only when saving gives the same bytes back."""
    raw = p.read_bytes()[:TEXT_MAX]
    info = {"bom": raw.startswith(b"\xef\xbb\xbf"), "sha": hashlib.sha256(raw).hexdigest()[:24], "enc": "UTF-8"}
    try:
        s, exact = raw.decode("utf-8-sig"), True
    except UnicodeDecodeError:
        s, exact = raw.decode("cp1254", "replace"), False
        info["enc"] = "ANSI"
    crlf = s.count("\r\n")
    info["eol"] = "CRLF" if crlf and crlf == s.count("\n") else "LF"
    info["exact"] = exact and (info["eol"] == "CRLF" or "\r" not in s) and len(raw) < TEXT_MAX
    return s.replace("\r\n", "\n").replace("\r", "\n"), info


def save(p: Path, text: str, sha: str) -> str:
    """"" when written, else why not: "changed" (someone wrote the file meanwhile) or "type"."""
    _old, info = read(p)
    if info["sha"] != sha:
        return "changed"
    if not info["exact"] or not is_text(p):
        return "type"
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    out = (b"\xef\xbb\xbf" if info["bom"] else b"") + (text.replace("\n", "\r\n") if info["eol"] == "CRLF" else text).encode("utf-8")
    tmp = p.with_name(p.name + ".aiiq-part")
    tmp.write_bytes(out)
    tmp.replace(p)
    return ""


def _class(tok) -> str:
    from pygments.token import Comment, Generic, Keyword, Literal, Name, Number, Operator, String
    for kind, c in ((Comment, "c"), (Keyword.Type, "t"), (Keyword, "k"), (Operator.Word, "k"), (String.Escape, "e"), (String.Regex, "r"),
                    (String, "s"), (Number, "n"), (Name.Function, "f"), (Name.Class, "t"), (Name.Namespace, "t"), (Name.Builtin, "t"),
                    (Name.Decorator, "f"), (Name.Tag, "g"), (Name.Attribute, "v"), (Name.Variable, "v"), (Name.Constant, "n"),
                    (Name.Property, "v"), (Name.Label, "v"), (Generic.Heading, "h"), (Generic.Subheading, "h"), (Generic.Strong, "b"),
                    (Generic.Emph, "i"), (Generic.Deleted, "r"), (Generic.Inserted, "n"), (Literal, "n")):
        if tok in kind:
            return c
    return "_"


def _lexer(name: str, text: str):
    from pygments.lexers import get_lexer_for_filename
    from pygments.lexers.special import TextLexer
    from pygments.util import ClassNotFound
    opts = {"stripnl": False, "ensurenl": False}
    if len(text) > COLOR_MAX:
        return TextLexer(**opts)
    try:
        return get_lexer_for_filename(name, text[:2000], **opts)
    except ClassNotFound:
        return TextLexer(**opts)


def colored(name: str, text: str) -> tuple[str, list[list[tuple[str, str]]]]:
    """(language, for every line its pieces (text, class))."""
    lx = _lexer(name, text)
    lines: list[list[tuple[str, str]]] = [[]]
    for tok, v in lx.get_tokens(text):
        c = _class(tok)
        for i, part in enumerate(v.split("\n")):
            if i:
                lines.append([])
            if part:
                if lines[-1] and lines[-1][-1][1] == c:
                    lines[-1][-1] = (lines[-1][-1][0] + part, c)
                else:
                    lines[-1].append((part, c))
    return ("Text" if lx.name == "Text only" else lx.name), lines


@lru_cache(maxsize=6)
def _cached(path: str, _mtime: int, _size: int):
    p = Path(path)
    text, info = read(p)
    return text, info, *colored(p.name, text)


def line_count(p: Path) -> int:
    """As the status bar counts: the empty line after the last line end is none."""
    text = read(p)[0]
    return text.count("\n") + (not text.endswith("\n"))


def _runs(lines: list[list[tuple[str, str]]]) -> str:
    """The colours beside the text, short: "3k12_" = 3 characters keyword, 12 plain (counted as JavaScript counts)."""
    out, n, cur = [], 0, "_"
    for i, line in enumerate(lines):
        for v, c in [*([("\n", "_")] if i else []), *line]:
            if c != cur and n:
                out.append(f"{n}{cur}")
                n = 0
            cur = c
            n += len(v) + sum(ch > "\uffff" for ch in v)
    if n:
        out.append(f"{n}{cur}")
    return "".join(out)


def _parts(lines: list) -> list[tuple[int, int]]:
    out, start, n = [], 0, 0
    for i, line in enumerate(lines):
        size = sum(len(v) for v, _ in line) + 1
        if n and n + size > LINES_CHARS:
            out.append((start, i))
            start, n = i, 0
        n += size
    return [*out, (start, len(lines))]


def code(p: Path, page: int = 0) -> dict:
    """One part of a file for the code view of the card."""
    st = p.stat()
    _text, info, lang, lines = _cached(str(p), st.st_mtime_ns, st.st_size)
    parts = _parts(lines)
    if page >= len(parts):
        return {"text": "", "runs": "", "pages": len(parts)}
    a, b = parts[page]
    piece = [[(v[:20_000], c) for v, c in line] for line in lines[a:b]]
    return {"text": "\n".join("".join(v for v, _ in line) for line in piece), "runs": _runs(piece), "pages": len(parts), "from": a + 1,
            "lines": len(lines) - (len(lines) > 1 and not lines[-1]), "lang": lang, "eol": info["eol"], "enc": info["enc"], "sha": info["sha"],
            "edit": info["exact"] and len(parts) <= 2 and max((len(v) for ln in piece for v, _ in ln), default=0) < 20_000}


def recolor(name: str, text: str) -> str:
    return _runs(colored(name, text)[1])


def code_html(p: Path, limit: int = 120_000) -> tuple[str, bool]:
    """The same view as finished HTML, for the page a link opens (no script there)."""
    st = p.stat()
    _t, _i, _lang, lines = _cached(str(p), st.st_mtime_ns, st.st_size)
    return _html_lines(lines, limit)


def _html_lines(lines: list, limit: int) -> tuple[str, bool]:
    out, n = [], 0
    for line in lines:
        n += sum(len(v) for v, _ in line) + 1
        if n > limit and out:
            break
        out.append('<div class="ln">' + ("".join(html.escape(v) if c == "_" else f'<i class="{c}">{html.escape(v)}</i>'
                                                 for v, c in line) or "\u200b") + "</div>")
    return f'<div class="code" dir="ltr">{"".join(out)}</div>', len(out) < len(lines)


@lru_cache(maxsize=1)
def _md():
    from markdown_it import MarkdownIt
    md = MarkdownIt("commonmark", {"html": False, "linkify": False}).enable(["table", "strikethrough"])

    def fence(tokens, i, _o, _e):
        t = tokens[i]
        lang = (t.info or "").split()[0] if (t.info or "").strip() else ""
        return _html_lines(colored(f"x.{ {'python': 'py', 'javascript': 'js', 'typescript': 'ts', 'bash': 'sh', 'shell': 'sh', 'powershell': 'ps1', 'csharp': 'cs', 'kotlin': 'kt', 'rust': 'rs', 'markdown': 'md', 'yml': 'yaml'}.get(lang.lower(), lang.lower()) or 'txt'}",
                                   t.content.rstrip("\n"))[1], 40_000)[0]

    def image(tokens, i, _o, _e):  # nothing is loaded from the network: the picture's words stay
        return f'<span class="mut">[{html.escape(tokens[i].content or "image")}]</span>'

    def link(tokens, i, options, env):
        tokens[i].attrSet("target", "_blank")
        tokens[i].attrSet("rel", "noopener noreferrer")
        return md.renderer.renderToken(tokens, i, options, env)
    md.renderer.rules.update({"fence": fence, "code_block": fence, "image": image, "link_open": link})
    return md


def preview(p: Path, limit: int = 60_000) -> dict:
    """How the file looks when it is used: {html}, {src} or {page} (a web page for a frame without scripts)."""
    kind = PREVIEW.get(p.suffix.lower(), "")
    if kind == "svg" and p.stat().st_size < 90_000:
        import base64
        return {"src": "data:image/svg+xml;base64," + base64.b64encode(p.read_bytes()).decode()}
    if kind not in ("md", "html"):
        return {}
    text, _ = read(p)
    if kind == "html":
        return {"page": text} if len(text) <= 90_000 else {}
    more = len(text) > limit
    cut = text if not more else text[:max(text.rfind("\n\n", 0, limit), limit // 2)]
    if cut.startswith("---\n") and (end := cut.find("\n---\n", 4)) > 0:  # front matter is data, not text of the page
        cut = cut[end + 5:]
    out = _md().render(cut).replace("<table>", '<div class="sheet"><table>').replace("</table>", "</table></div>")
    return {"html": f'<div class="doc md">{out}</div>', "more": more}
