"""Where in the code a thing seen on a picture stands: `file:line` for each point of the look at pages and screens.

A model that sees names a fault by what it reads there ("İPTAL EDİLEN", .admin-table), a small model that has to repair it saw no
connection to a file and changed something else (the user, 2026-12-25: "they cannot tie the problem in the picture to the code").
The app looks it up: the rule of a class, the markup that uses it, the text itself, and for a text that lives in a language file
the place that asks for its key (Android strings.xml, Flutter .arb, i18n .json)."""
from __future__ import annotations

import os
import re
import unicodedata
from pathlib import Path

TESTS = {"test", "tests", "__tests__", "androidTest", "integration_test", "spec"}  # what a screen shows is written elsewhere
SKIP = {"node_modules", ".git", ".aiiq", "__pycache__", ".venv", "venv", "build", "dist", ".gradle", ".dart_tool", "vendor", ".next", "Pods", ".session"}
STYLE = {".css", ".scss", ".sass", ".less"}
MARKUP = {".php", ".html", ".htm", ".js", ".mjs", ".ts", ".tsx", ".jsx", ".vue", ".svelte", ".twig", ".blade", ".py", ".rb", ".cs", ".cshtml", ".razor"}
APP = {".kt", ".java", ".dart", ".swift", ".xml", ".arb", ".json", ".strings", ".xaml", ".cpp", ".qml", ".ui", ".go", ".rs"}
WORDS = re.compile(r"\"([^\"\n]{2,80})\"|“([^”\n]{2,80})”|„([^“”\n]{2,80})[“”]|«([^»\n]{2,80})»|「([^」\n]{1,60})」|(?<!\w)'([^'\n]{2,80})'(?!\w)")
CLASSES = re.compile(r"(?:^|(?<=[\s(,`>/+~:]))[a-z][a-z0-9]*((?:[.#][A-Za-z_][\w-]*)+)|(?:^|(?<=[\s(,`>/+~:]))((?:[.#][A-Za-z_][\w-]*)+)")
HAS_PLACE = re.compile(r"\w\.\w{1,8}:\d+")


def _plain(text: str) -> str:
    """Compared without case and marks: a style may show "İptal edilen" as "İPTAL EDİLEN"."""
    text = unicodedata.normalize("NFKD", text.replace("ı", "i").replace("I", "i")).casefold()
    return re.sub(r"\s+", " ", "".join(c for c in text if not unicodedata.combining(c))).strip(" .:…")


class Code:
    """The project's own source, read once for all points of one look."""

    def __init__(self, root):
        self.files: list[tuple[str, str, list[str]]] = []  # (name, suffix, lines)
        size, root = 0, Path(root)
        for d, dirs, names in os.walk(root):
            dirs[:] = [x for x in dirs if x not in SKIP and x not in TESTS and not x.startswith(".")]
            for n in names:
                p = Path(d) / n
                end = p.suffix.lower()
                if end not in STYLE | MARKUP | APP or n.endswith((".min.js", ".min.css", "-lock.json", "package.json", ".lock")):
                    continue
                try:
                    if p.stat().st_size > 400_000 or size > 12_000_000 or len(self.files) > 1500:
                        continue
                    text = p.read_text("utf-8", "replace")
                except OSError:
                    continue
                size += len(text)
                self.files.append((p.relative_to(root).as_posix(), end, text.splitlines()))
        self._flat: dict[str, list[str]] = {}

    def rule(self, name: str) -> list[str]:
        """Where a class or id gets its style (the rule itself, not one inside a narrower screen when there is another)."""
        want, out = re.compile(re.escape(name) + r"(?![\w-])[^{};]*(?:\{|,\s*$)"), []
        for file, end, lines in self.files:
            if end in STYLE or end in MARKUP:
                inside = end in STYLE
                for i, line in enumerate(lines, 1):
                    if not inside:
                        inside = "<style" in line
                    elif end not in STYLE and "</style" in line:
                        inside = False
                    if inside and name in line and want.search(line):
                        out.append(f"{file}:{i}")
        return out

    def used(self, name: str) -> list[str]:
        """Where the markup gives an element this class or id."""
        word = re.escape(name[1:])
        want = re.compile((r"class(?:Name)?\s*=\s*[\"'{`][^\"'`]*(?<![\w-])" if name[0] == "." else r"\bid\s*=\s*[\"']") + word + r"(?![\w-])")
        return [f"{file}:{i}" for file, end, lines in self.files if end in MARKUP for i, line in enumerate(lines, 1) if name[1:] in line and want.search(line)]

    def given(self, classes: str, page: str = "") -> list[str]:
        """Where the markup gives exactly these classes, the page's own file first; "" of them when they are put together in code."""
        hits = [f"{file}:{i}" for file, end, lines in self.files if end in MARKUP for i, line in enumerate(lines, 1) if classes in line]
        own = re.split(r"[?#]", page)[0].strip("/")
        own = own + "index." if not own or page.endswith("/") else own
        return sorted(hits, key=lambda at: not (at.startswith(own) or at.rpartition(":")[0].endswith("/" + own)))

    def text(self, words: str) -> list[str]:
        """Where a text of the screen is written; for one in a language file, where its key is asked for."""
        want = _plain(words)
        if len(want) < 2:
            return []
        out, keys = [], []
        for file, end, lines in self.files:
            if end in STYLE:
                continue
            for i, line in enumerate(self._flat.setdefault(file, [_plain(x) for x in lines]), 1):
                if want not in line or not re.search(r"(?<!\w)" + re.escape(want) + r"(?!\w)", line):
                    continue
                raw = lines[i - 1]
                if "l10n/" in file and end == ".dart":  # what Flutter generates from the .arb files
                    if m := re.search(r"\bget (\w+)", lines[i - 2] + raw if i > 1 else raw):
                        keys.append((m[1], f"{file}:{i}"))
                elif end in (".xml", ".arb", ".json", ".strings") and (m := re.search(r"name=\"([\w.]+)\"|^\s*\"([\w.-]+)\"\s*[:=]", raw)):
                    keys.append((m[1] or m[2], f"{file}:{i}"))
                elif not re.match(r"\s*(?://|#(?!\w+\s*\{)|\*|/\*|<!--)", raw):
                    out.append(f"{file}:{i}")
        for key, at in dict(keys[:4]).items():
            asks = re.compile(r"(?:string[./]|\bt\(\s*[\"'`]|\.|[\"'`])" + re.escape(key) + r"(?![\w-])")
            out += [f"{file}:{i}" for file, end, lines in self.files if end not in STYLE | {".arb", ".json", ".strings"} and "/values" not in file and "l10n/" not in file
                    for i, line in enumerate(lines, 1) if key in line and asks.search(line)][:2] + [at]
        return list(dict.fromkeys(out))

    def places(self, row: str, most: int = 3) -> list[str]:
        """The few places a point of the look belongs to, the page it names first."""
        page = re.split(r"[ (:,?]", row, maxsplit=1)[0].strip("/")
        seen: list[str] = []

        def near(found: list[str], n: int = 1) -> None:
            for x in sorted(found, key=lambda at: (not (page and at.rpartition(":")[0].endswith(page)), Path(at.rpartition(":")[0]).suffix.lower() not in STYLE))[:n]:
                if x not in seen:
                    seen.append(x)
        said = re.sub(r"https?://\S+", " ", row)
        words = [re.sub(r" \((?:left|right|bottom) edge\)$", "", next(g for g in m.groups() if g)) for m in WORDS.finditer(said)]
        for w in words[:4]:
            hits = self.text(w)
            if len(hits) > 6:  # a word that stands everywhere: only on the page that is named
                hits = [x for x in hits if page and x.rpartition(":")[0].endswith(page)]
            near(hits)
        names: list[str] = []
        for m in CLASSES.finditer(said):
            names += [x for x in re.findall(r"[.#][A-Za-z_][\w-]*", m[1] or m[2]) if "." + x[1:].lower() not in STYLE | MARKUP | APP and x not in names]
        for x in names[:4]:
            near(self.rule(x))
            if len(seen) < most:
                near(self.used(x))
        return seen[:most]


    def now(self, at: str) -> str:
        """What stands at a place now, a style's whole rule: whoever puts it right changes it at once instead of opening the file."""
        file, _, line = at.rpartition(":")
        lines = next((ls for f, _, ls in self.files if f == file or f.endswith("/" + file)), None)
        i = int(line) if line.isdigit() else 0
        if not lines or not 0 < i <= len(lines):
            return ""
        end = i
        if "{" in lines[i - 1] and Path(file).suffix.lower() in STYLE or lines[i - 1].rstrip().endswith((",", "{")) and re.match(r"\s*[.#@a-z*:\[]", lines[i - 1]) and "<" not in lines[i - 1]:
            while end < min(len(lines), i + 14) and "}" not in lines[end - 1]:
                end += 1
        return " ".join(" ".join(lines[i - 1:end]).split())[:360].replace("`", "'")


_PLACE = re.compile(r"(?<![\w/.-])((?:[\w.-]+/)*[\w-][\w.-]*\.\w{1,8}:\d+)")
_RULE = re.compile(r"((?:[.#][A-Za-z_][\w-]*)[^{}\n]*)\{([^{}]*)\}")


def already(root, rows: list[str]) -> list[str]:
    """The points whose whole wish stands in the code: ".table-wrap { overflow-x: auto; }" was asked for twice while it had been there
    from the start, and the model searched for what could be meant (2026-12-26)."""
    if not any(_RULE.search(r) for r in rows):
        return rows
    rules: dict[str, set[str]] = {}
    for file, end, lines in Code(root).files:
        if end in STYLE | MARKUP:
            for sel, body in re.findall(r"([^{}]+)\{([^{}]*)\}", "\n".join(lines)):
                for one in sel.split(","):
                    rules.setdefault(" ".join(one.split()), set()).update(_decls(body))
    out = []
    for r in rows:
        wish = r.rpartition("->")[2]
        asked = _RULE.findall(wish)
        said = re.sub(r"\W+", "", _RULE.sub("", wish))
        if asked and len(said) < 60 and all(want and want <= rules.get(" ".join(sel.split()), set()) for sel, body in asked for want in [_decls(body)]):
            continue
        out.append(r)
    return out


_QUOTED = re.compile(r'"([^"]{2,80})"')


def misread(root, rows: list[str]) -> list[str]:
    """Without the points that only correct the letters of a text that stands nowhere like that: the i of "yonetici@..." was read as an
    ı on the picture, and the maker was told to write the address with ö and i (2026-12-26)."""
    out, code = [], None
    for r in rows:
        left, _, right = r.rpartition("->")
        a, b = _QUOTED.findall(left), _QUOTED.findall(right)
        if a and b and a[-1] != b[0] and _plain(a[-1]) == _plain(b[0]):
            code = code or "\n".join("\n".join(lines) for _, _, lines in Code(root).files)
            if a[-1] not in code and not any(len(w) > 3 and w in code for w in a[-1].split() if w not in b[0].split()):
                continue
        out.append(r)
    return out


def _decls(body: str) -> set[str]:
    return {re.sub(r"\s+", "", d).lower() for d in body.split(";") if ":" in d}


def tie(root, rows: list[str]) -> list[str]:
    """Each point with the places in the code it belongs to; one that names its own place, or none that can be found, stays as it is."""
    if not rows:
        return rows
    try:
        code = Code(root)
        out = []
        for r in rows:
            at = list(dict.fromkeys(_PLACE.findall(r)))[:3] if HAS_PLACE.search(r) else code.places(r)
            out.append(r + (" [in the code: " + "; ".join(x + (f" `{is_}`" if (is_ := code.now(x)) else "") for x in at) + "]" if at else ""))
        return out
    except Exception:  # noqa: BLE001 - only a help
        return rows


# ---- the page's markup
PAIRS = {"a", "button", "div", "section", "main", "header", "footer", "nav", "article", "aside", "form", "table", "ul", "ol", "span", "label", "h1", "h2", "h3", "h4", "strong", "select", "fieldset", "dialog"}


def crooked(html: str, root, page: str = "") -> list[str]:
    """Tags of a served page that are never closed or closed without being open, with their place in the source. The browser repairs
    them in silence: one link left open (</a> forgotten) swallowed a page's table and its footer, and whoever looked at the picture
    asked for "width: 100%" (2026-12-25)."""
    from html.parser import HTMLParser
    rows: list[tuple[str, str, int]] = []

    class Walk(HTMLParser):
        def __init__(self):
            super().__init__(convert_charrefs=True)
            self.open: list[tuple[str, str, int]] = []
            self.raw = 0  # inside a textarea or a template the text is no part of the page

        def handle_starttag(self, tag, attrs):
            self.raw += tag in ("textarea", "template")
            if tag in PAIRS and not self.raw:
                if tag in ("a", "button", "form") and (old := next((o for o in self.open if o[0] == tag), None)):
                    rows.append((f"<{tag}> is never closed: the next <{tag}> begins inside it", old[1], old[2]))
                    self.open.remove(old)
                self.open.append((tag, self.get_starttag_text() or f"<{tag}>", self.getpos()[0]))

        def handle_endtag(self, tag):
            self.raw = max(0, self.raw - (tag in ("textarea", "template")))
            if tag not in PAIRS or self.raw:
                return
            at = next((i for i in range(len(self.open) - 1, -1, -1) if self.open[i][0] == tag), None)
            if at is None:
                last = self.open[-1][1] if self.open and self.open[-1][0] != "main" else ""
                rows.append((f"</{tag}> closes nothing that is open" + (f" (open there is {' '.join(last.split())[:80]})" if last else ""), f"</{tag}>", self.getpos()[0]))
                return
            for t, said, line in self.open[at + 1:]:
                rows.append((f"<{t}> is never closed", said, line))
            del self.open[at:]
    w = Walk()
    try:
        w.feed(html)
        w.close()
    except Exception:  # noqa: BLE001
        return []
    rows += [(f"<{t}> is never closed", said, line) for t, said, line in w.open]
    if not rows:
        return []
    code, served, out = Code(root), html.splitlines(), []
    for what, said, line in rows[:3]:
        here = served[line - 1].strip() if 0 < line <= len(served) else ""
        hits = []
        for want in (here, " ".join(said.split())):
            hits = hits or [f"{f}:{i}" for f, end, lines in code.files if end in MARKUP and len(want) > 5 for i, x in enumerate(lines, 1) if want in " ".join(x.split())]
        if not hits and (m := re.search(r"class=\"([^\"<]+)\"", said)):
            hits = [f"{f}:{i}" for f, end, lines in code.files if end in MARKUP for i, x in enumerate(lines, 1) if m[1] in x]
        # its own file first: the </section> of services.php was said to stand in index.php:13, 32 and 38 (2026-12-26)
        own = "/" + (page.strip("/") or "index")
        hits = [h for h in hits if own in ("/" + h.rpartition(":")[0], "/" + re.sub(r"\.\w+$", "", h.rpartition(":")[0]))][-3:] or hits
        out.append(f"broken markup: {what}: {' '.join(said.split())[:120]}" + (f" ({', '.join(hits[:3])})" if hits and len(hits) < 7 else f" (line {line} of the page as it is sent)")
                   + "; what follows it is drawn inside or outside the wrong box")
    return out
