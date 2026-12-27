"""Working memory: what the model needs to keep in mind about the files of this chat, rebuilt by the app from the disk
on every turn of every task, plus the live event notes it saves to memory while a task runs.

Why: the conversation keeps only a short form of files written earlier (whole bodies cost minutes per turn), and the
chat's ledger and memory notes were written at the END of a task. Within one long task (an App Factory build, a site
with twenty files) models then forgot which files existed, what each defined and how they fit: they included files
that were never written, used tables no schema made and translation keys no language file held, copied the app's
"shortened step" note into files, and edited from memory. The view below is exact (read from disk now) and goes
with the latest message of every turn, so it never grows the stored conversation and prompt caches stay valid."""
from __future__ import annotations

import re
from pathlib import Path
from ..workspace import build_output

WORKMEM_TAG = "[Working memory - the app's live map of this chat's files, read from disk now (exact, refreshed every turn)]"

CODE_EXT = {".php", ".phtml", ".html", ".htm", ".js", ".mjs", ".jsx", ".ts", ".tsx", ".vue", ".py", ".sql", ".css",
            ".scss", ".json", ".twig", ".blade.php", ".jinja", ".jinja2", ".j2", ".ejs"}
ASSET_EXT = {".php", ".html", ".htm", ".css", ".js", ".mjs", ".png", ".jpg", ".jpeg", ".gif", ".svg", ".webp", ".ico",
             ".json", ".woff", ".woff2", ".ttf", ".mp4", ".webm", ".mp3", ".pdf"}
PLAN_NAMES = ("docs/ARCHITECTURE.md", "ARCHITECTURE.md", "docs/PLAN.md", "PLAN.md", "plan.md", "docs/plan.md")
MAX_FILE = 300_000
CHARS = {False: 4200, True: 2000}

_PHP_INC = re.compile(r"\b(?:require|include)(?:_once)?\s*\(?\s*(?:(?:__DIR__|dirname\(__FILE__\))\s*\.\s*)?['\"]([^'\"$]+)['\"]")
_ATTR = re.compile(r"\b(?:src|href|action)\s*=\s*[\"']([^\"'#?{}<>$\s]+)")
_LOCATION = re.compile(r"Location:\s*([^'\"?#\s]+\.php)")
_JS_IMPORT = re.compile(r"(?:\bimport\s+(?:[^'\";]+?\s+from\s+)?|\brequire\(\s*|\bimport\(\s*)['\"](\.{1,2}/[^'\"]+)['\"]")
_CREATE = re.compile(r"(?i)\bCREATE\s+TABLE\s+(?:IF\s+NOT\s+EXISTS\s+)?[`\"\[]?(\w+)")
# not a table: the word after UPDATE in "BEFORE UPDATE ON t", "ON UPDATE CASCADE", "DO UPDATE SET"
_USE_TABLE = re.compile(r"\b(?:FROM|INTO|UPDATE|JOIN)\s+[`\"\[]?(?!(?i:ON|OF|SET|SELECT|CASCADE|RESTRICT|NO|OR|LATERAL)\b)([A-Za-z_]\w*)")
# What a .sql file puts into which table (2026-12-17, live factory run): the model had added two demo loans to
# seed.sql, later "remembered" the seed as having no loans and spent two long reasoning rounds on a phantom bug
# ("the book is already lent" in a fresh test database). Listed per file, the fact is in front of it every turn.
_INSERT = re.compile(r"(?i)\bINSERT\s+(?:OR\s+\w+\s+)?INTO\s+[`\"\[]?(\w+)")
_NOT_TABLES = {"SELECT", "DUAL", "information_schema", "WHERE", "SET", "VALUES", "the", "a", "an", "this", "that"}
_KEY_DEF = re.compile(r"['\"]([A-Za-z_][\w.\-]{1,60})['\"]\s*(?:=>|:)")
_KEY_USE = (re.compile(r"(?<![\w$>.])(?:__|_e|_t|t|trans|lang|__t|translate|tr)\(\s*['\"]([A-Za-z_][\w.\-]{1,60})['\"]"),
            re.compile(r"\$(?:lang|L|t|tr|translations|texts|strings)\[\s*['\"]([A-Za-z_][\w.\-]{1,60})['\"]\s*\]"),
            re.compile(r"\bdata-i18n\s*=\s*[\"']([A-Za-z_][\w.\-]{1,60})[\"']"))
_LANG_DIRS = re.compile(r"(?i)(^|/)(lang|langs|locale|locales|i18n|languages|translations)(/|$)")
# Python / Flask / Jinja / Express links (2026-12-17): only PHP, HTML and JS links were followed, so a Flask app whose
# route rendered a template that was never written, or whose page linked url_for('book_list') while the route was
# called books, looked complete in this view; the model then wrote the next files against names that did not exist.
_RENDER = re.compile(r"\brender_template\(\s*['\"]([^'\"]+\.[A-Za-z0-9]+)['\"]")
_JINJA_REF = re.compile(r"\{%-?\s*(?:extends|include|import|from)\s+['\"]([^'\"]+)['\"]")
_STATIC = re.compile(r"url_for\(\s*['\"]static['\"]\s*,\s*filename\s*=\s*['\"]([^'\"]+)['\"]")
_URL_FOR = re.compile(r"url_for\(\s*['\"](\.?[A-Za-z_][\w.]*)['\"]")
_PY_FROM = re.compile(r"(?m)^\s*from\s+(\.*)([\w.]*)\s+import\s")
_PY_IMPORT = re.compile(r"(?m)^\s*import\s+([\w.]+)")
_BLUEPRINT = re.compile(r"(\w+)\s*=\s*Blueprint\(\s*['\"](\w+)['\"]")
_ROUTE = re.compile(r"@(\w+)\.(?:route|get|post|put|patch|delete)\(([^\n]*)\)\s*\n(?:\s*@[^\n]*\n)*\s*(?:async\s+)?def\s+(\w+)")
_ENDPOINT_KW = re.compile(r"endpoint\s*=\s*['\"](\w+)['\"]")
# Views nothing uses (finding C, 2026-12-16): a PHP factory run wrote views/layout.php (the CSS link, the menu) and its
# own render() never included it - the result was one unstyled form. A view / template / partial file whose name
# appears as a word in no other file of the chat is listed (lenient on purpose: any mention counts as a use).
_WORD = re.compile(r"[A-Za-z_][\w-]*")
_VIEW_DIRS = re.compile(r"(?i)(^|/)(views?|templates?|partials?|includes?|layouts?|components?|pages)/")
_VIEW_EXT = (".php", ".phtml", ".html", ".htm", ".twig", ".jinja", ".jinja2", ".j2", ".ejs", ".vue", ".jsx", ".tsx")
_EXPRESS_RENDER = re.compile(r"\bres\.render\(\s*['\"]([^'\"]+)['\"]")

_CACHE: dict[str, tuple] = {}  # path -> (mtime_ns, size, facts)


def _rel(root: Path, p: Path) -> str:
    try:
        return p.resolve().relative_to(root.resolve()).as_posix()
    except (ValueError, OSError):
        return p.as_posix()


def _abs(root: Path, path: str) -> Path:
    p = Path(path)
    return p if p.is_absolute() else root / path


def touched(run, root: Path, session_id: str) -> list[str]:
    """The chat's files, oldest first: the ledger's (earlier tasks) then this task's writes and edits."""
    out: dict[str, None] = {}
    try:
        from . import ledger
        for rel in (ledger.load(session_id).get("files") or {}):
            out[str(rel).replace("\\", "/")] = None
    except Exception:  # noqa: BLE001
        pass
    for st in getattr(run, "steps", []) or []:
        d = st.get("data") or {}
        if d.get("tool") in ("write_file", "edit_file", "make_doc", "append_file") and st.get("status") == "done" and d.get("changed") is not False:
            p = str(d.get("path") or (d.get("args") or {}).get("path") or "")
            if p:
                rel = _rel(root, _abs(root, p))
                out.pop(rel, None)
                out[rel] = None
    return [r for r in out if ".session" not in r]


def _read(p: Path) -> str | None:
    try:
        if p.stat().st_size > MAX_FILE:
            return None
        return p.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return None


def _find(root: Path, base: Path, ref: str, js: bool = False) -> Path | None:
    """The file a reference points at (relative to the file, or to the site root for '/...'), or None."""
    ref = ref.strip()
    cands = [base / ref.lstrip("/"), root / ref.lstrip("/")] if ref.startswith("/") else [base / ref]
    if js and not Path(ref).suffix:
        cands = [c.with_name(c.name + ext) for c in cands for ext in (".js", ".jsx", ".ts", ".tsx", ".mjs")] + \
                [c / "index.js" for c in cands]
    return next((c for c in cands if c.exists()), None)


def _templates_dirs(root: Path, p: Path) -> list[Path]:
    """Where a Flask / Jinja template name is looked up: the templates/ folder holding this file, the one next to
    it, and the project's own."""
    out = [a for a in p.parents if a.name == "templates"][:1]
    out += [p.parent / "templates", root / "templates", root / "app" / "templates", root / "src" / "templates"]
    return list(dict.fromkeys(out))


def _ref_target(root: Path, p: Path, ref: str, kind) -> Path | None:
    """The file a Python / Jinja / Express reference names (see _RENDER ... _EXPRESS_RENDER), or None."""
    if kind == "tpl":
        cands = [d / ref for d in _templates_dirs(root, p)]
    elif kind == "static":
        bases = [a.parent for a in p.parents if a.name == "templates"][:1] + [p.parent, root, root / "app", root / "src"]
        cands = [b / "static" / ref for b in dict.fromkeys(bases)]
    elif kind == "view":
        views = [p.parent / "views", root / "views", root / "src" / "views"]
        exts = ("", ".ejs", ".pug", ".hbs", ".handlebars", ".html", ".njk")
        cands = [v / (ref + e) for v in views for e in exts]
    elif kind in ("py", "pyrel"):
        dots, name = ref.split(":", 1) if ":" in ref else ("", ref)
        base = p.parent
        for _ in range(max(0, len(dots) - 1)):
            base = base.parent
        parts = [x for x in name.split(".") if x]
        starts = [base] if dots else [p.parent, root, root / "src", root / "app"]
        cands = []
        for s in starts:
            t = s.joinpath(*parts) if parts else s
            cands += [t.with_suffix(".py") if parts else t / "__init__.py", t / "__init__.py"]
    else:
        return None
    return next((c for c in cands if c.is_file()), None)


def _py_links(text: str, ext: str) -> tuple[list, list, list]:
    """(refs, endpoints defined, endpoints used) of one Python / template / JS file."""
    refs: list = []
    defined: list[str] = []
    used: list[str] = []
    if ext == ".py":
        refs += [(r, "tpl") for r in _RENDER.findall(text)]
        for dots, name in _PY_FROM.findall(text):
            if name:  # "from . import x": x may be a module or a name in the package; not certain enough to report
                refs.append((f"{dots}:{name}", "pyrel" if dots else "py"))
        refs += [(f":{name}", "py") for name in _PY_IMPORT.findall(text)]
        bps = dict(_BLUEPRINT.findall(text))
        for var, args, func in _ROUTE.findall(text):
            ep = (m.group(1) if (m := _ENDPOINT_KW.search(args)) else func)
            defined.append(f"{bps[var]}.{ep}" if var in bps else ep)
    if ext in (".html", ".htm", ".jinja", ".jinja2", ".j2", ".py"):
        if ext != ".py":
            refs += [(r, "tpl") for r in _JINJA_REF.findall(text)]
        refs += [(r, "static") for r in _STATIC.findall(text)]
        used += [u for u in _URL_FOR.findall(text) if u != "static"]
    if ext in (".js", ".mjs", ".ts"):
        refs += [(r, "view") for r in _EXPRESS_RENDER.findall(text)]
    return refs, defined, used


def _facts(root: Path, rel: str) -> dict | None:
    """Per file: lines, defined names, the local files it uses (missing ones marked), tables made / used, i18n keys."""
    p = _abs(root, rel)
    try:
        st = p.stat()
    except OSError:
        return None
    key = str(p)
    hit = _CACHE.get(key)
    if hit and hit[0] == st.st_mtime_ns and hit[1] == st.st_size:
        return _resolve_refs(root, p, hit[2], hit[3])
    text = _read(p) if p.suffix.lower() in CODE_EXT or p.name.endswith(".blade.php") else None
    facts = {"lines": 0, "size": st.st_size, "names": [], "uses": [], "missing": [], "tables": [], "used_tables": [],
             "keys_def": [], "keys_use": [], "endpoints": [], "url_for": []}
    refs: list[tuple] = []
    if text is not None:
        facts["lines"] = text.count("\n") + 1
        try:
            from ..tools.symbols import file_symbols
            syms = [s for s in file_symbols(p) if s[1] not in ("selector", "id")]
            facts["names"] = list(dict.fromkeys(f"{n}()" if k in ("def", "function", "func", "fn", "method") else n
                                                for _, k, n in syms))[:14]
        except Exception:  # noqa: BLE001
            pass
        ext = p.suffix.lower()
        if ext in (".php", ".phtml", ".html", ".htm", ".twig"):
            refs += [(r, False) for r in _PHP_INC.findall(text)]
            refs += [(r, False) for r in _LOCATION.findall(text)]
            for r in _ATTR.findall(text):
                if re.match(r"(?i)^(https?:|//|mailto:|tel:|javascript:|data:)", r) or Path(r).suffix.lower() not in ASSET_EXT:
                    continue
                refs.append((r, False))
        if ext in (".js", ".mjs", ".jsx", ".ts", ".tsx", ".vue"):
            refs += [(r, True) for r in _JS_IMPORT.findall(text)]
        facts["words"] = frozenset(_WORD.findall(text[:200_000]))
        more, facts["endpoints"], facts["url_for"] = _py_links(text, ext)
        refs += more
        facts["tables"] = list(dict.fromkeys(_CREATE.findall(text)))
        if ext == ".sql":
            counts: dict[str, int] = {}
            for stmt in re.sub(r"(?m)--[^\n]*$|/\*.*?\*/", "", text, flags=re.S).split(";"):
                if m := _INSERT.search(stmt):
                    # rows: one per VALUES tuple ("(...), (...)"); INSERT ... SELECT counts as one
                    rows = 1 + len(re.findall(r"\)\s*,\s*\(", stmt)) if re.search(r"(?i)\bVALUES\b", stmt) else 1
                    counts[m.group(1)] = counts.get(m.group(1), 0) + rows
            facts["inserts"] = [f"{t} {n} row{'s' if n != 1 else ''}" for t, n in counts.items()]
        if ext != ".sql":
            facts["used_tables"] = [t for t in dict.fromkeys(_USE_TABLE.findall(text)) if t not in _NOT_TABLES]
        if _LANG_DIRS.search(rel):
            facts["keys_def"] = list(dict.fromkeys(_KEY_DEF.findall(text)))
        else:
            facts["keys_use"] = list(dict.fromkeys(k for rx in _KEY_USE for k in rx.findall(text)))
    _CACHE[key] = (st.st_mtime_ns, st.st_size, facts, tuple(dict.fromkeys(refs)))
    if len(_CACHE) > 4000:
        _CACHE.pop(next(iter(_CACHE)))
    return _resolve_refs(root, p, facts, _CACHE[key][3])


def _resolve_refs(root, path, facts, refs):
    uses, missing = [], []
    for ref, kind in refs:
        if isinstance(kind, bool):
            found = _find(root, path.parent, ref, kind)
            if not found and path.suffix.lower() in (".php", ".phtml", ".twig", ".html", ".htm", ".inc"):
                # a piece that pages include is read from the page's place: a header in includes/ with "assets/style.css" was called a broken link on every turn
                found = next((q for up in path.parent.parents if up == root or root in up.parents if (q := up / ref.strip().lstrip("/").split("?")[0].split("#")[0]).exists()), None)
        else:
            found = _ref_target(root, path, ref, kind)
        if found is None:
            if kind != "py":  # an absolute import that is no local file is an installed package
                missing.append(ref.replace(":", "", 1) if kind == "pyrel" else ref)
        else:
            uses.append(_rel(root, found))
    return {**facts, "uses": list(dict.fromkeys(uses)), "missing": missing}


def _plan(root: Path, files: list[str], n: int) -> str:
    for name in list(PLAN_NAMES) + [f for f in files if re.search(r"(?i)(architecture|plan)\.md$", f)]:
        p = root / name
        if p.is_file() and (text := _read(p)):
            body = "\n".join(ln.rstrip() for ln in text.splitlines() if ln.strip())
            return f"Plan ({name}, first part - follow it; read_file it for the rest):\n{body[:n]}" + ("…" if len(body) > n else "")
    return ""


SKIP_DIRS = {".git", "node_modules", "vendor", ".venv", "venv", "__pycache__", ".aiiq", ".session", "dist", "build",
             ".next", ".cache", ".pytest_cache", ".mypy_cache", ".ruff_cache", ".idea", ".vscode", "target", "coverage"}
WALK_MAX = 4000


def project_index(root: Path, written: list[str], since: float) -> dict:
    """Every file of the working folder (bounded walk, tool/vendor folders skipped) split into: written by the agent
    in this chat, created or changed by a command in this task (newer than the task start, not written by a tool:
    npm init, a generator, a build), and files that were there before. A file a command made was invisible to the
    model - it was not in the tree of the first turn and no write of the agent named it."""
    import os
    wrote = set(written)
    made, before, total, seen = [], 0, 0, 0
    stack = [root]
    while stack and seen < WALK_MAX:
        d = stack.pop()
        try:
            entries = list(os.scandir(d))
        except OSError:
            continue
        for e in entries:
            if seen >= WALK_MAX:
                break
            seen += 1
            try:
                if e.is_dir(follow_symlinks=False):
                    if e.name not in SKIP_DIRS and not e.name.startswith(".") and not build_output(d, e.name):
                        stack.append(Path(e.path))
                    continue
                if not e.is_file(follow_symlinks=False):
                    continue
                total += 1
                rel = Path(e.path).relative_to(root).as_posix()
                if rel in wrote:
                    continue
                if since and e.stat().st_mtime >= since:
                    made.append(rel)
                else:
                    before += 1
            except OSError:
                continue
    return {"total": total, "made": sorted(made), "before": before, "partial": seen >= WALK_MAX}


def _index_line(idx: dict, room: int) -> str:
    if not idx["made"] and not idx["total"]:
        return ""
    line = (f"Project folder: {idx['total']}{'+' if idx['partial'] else ''} files - {idx['before']} were there before "
            f"this task")
    if idx["made"]:
        names, used = [], 0
        for rel in idx["made"]:
            if used + len(rel) + 2 > room:
                names.append(f"… +{len(idx['made']) - len(names)} more")
                break
            names.append(rel)
            used += len(rel) + 2
        line += (f"; {len(idx['made'])} new or modified since this task began (observed on disk outside the file tool "
                 "record): " + ", ".join(names))
    return line


_OTHERS = {".php", ".js", ".mjs", ".cjs", ".jsx", ".ts", ".tsx", ".vue", ".svelte", ".css", ".scss", ".html", ".htm", ".py", ".java",
           ".kt", ".kts", ".gradle", ".xml", ".dart", ".swift", ".go", ".rs", ".rb", ".cs", ".c", ".h", ".cpp", ".hpp", ".sql", ".json", ".md"}


def view(run, root: Path | None, session_id: str, lean: bool = False) -> str:
    """The block for the latest message ('' when the chat has no files yet). Never raises."""
    try:
        if root is None:
            return ""
        files = touched(run, root, session_id)
        docs = dict(getattr(getattr(run, "live_ctx", None), "doc_results", None) or {})
        files += [d for d in docs if d not in files]
        idx = project_index(root, files, float(getattr(run, "started", 0) or 0))
        if not files and not idx["made"]:
            return ""
        # what a member, a CLI agent or a command wrote stands in the map like the model's own files: the lead read
        # "Files (0; ...)" over a finished site of ten
        files = [m for m in idx["made"] if m not in files and Path(m).suffix.lower() in _OTHERS][:60] + files
        cap = CHARS[bool(lean)]
        try:  # this chat's running background processes, by the command line they were started with
            from ..process_manager import manager as _pm
            writers = {pr.id: (pr.label or " ".join(pr.argv)) for pr in _pm.procs.values()
                       if pr.state == "running" and pr.owner.split(":")[0] == session_id}
        except Exception:  # noqa: BLE001
            writers = {}
        rows, gone, missing, made, used, kdef, kuse = [], [], {}, {}, {}, set(), {}
        words_of: dict[str, frozenset] = {}
        eps_def: set[str] = set()
        eps_use: dict[str, list[str]] = {}
        for rel in files[-80:]:
            f = _facts(root, rel)
            if f is None:
                gone.append(rel)
                continue
            for r in f["missing"]:
                missing.setdefault(r, []).append(rel)
            for t in f["tables"]:
                made.setdefault(t.lower(), rel)
            for t in f["used_tables"]:
                used.setdefault(t.lower(), []).append(rel)
            kdef.update(f["keys_def"])
            for k in f["keys_use"]:
                kuse.setdefault(k, []).append(rel)
            words_of[rel] = f.get("words") or frozenset()
            eps_def.update(f.get("endpoints") or [])
            for u in f.get("url_for") or []:
                eps_use.setdefault(u, []).append(rel)
            line = f"- {rel} ({f['lines']} lines)" if f["lines"] else f"- {rel} ({f['size']} B)"
            if writer := next((pid for pid, cmd in writers.items() if Path(rel).name in cmd), None):
                # a download / build still writing it: listed as a file, it was taken for the finished result
                # ("GGUF downloaded (4.12 GB)" at 1.2 GB, then `ollama create` on a growing file)
                line += f" - STILL BEING WRITTEN by running process {writer} (incomplete; process id={writer} wait=600)"
            if f["names"]:
                line += ": " + ", ".join(f["names"][:10 if lean else 14])
            if f.get("inserts"):  # rows a schema / seed file adds (INSERT statements per table)
                line += " | inserts into " + ", ".join(f["inserts"][:10])
            if f.get("endpoints"):  # route names: what url_for() in the templates must use
                line += " | routes " + ", ".join(f["endpoints"][:12 if lean else 24])
            if f["uses"]:
                line += " | uses " + ", ".join(f["uses"][:6])
            if f["used_tables"]:
                line += " | tables " + ", ".join(f["used_tables"][:6])
            rows.append(line)
        out = [WORKMEM_TAG]
        problems = []
        if missing:  # a fact of the map; the write's own result has said it once, and the check at the end names what stayed open
            problems.append("Named in the files, not on disk yet: " + ", ".join(
                f"{r} (in {', '.join(sorted(set(b))[:2])})" for r, b in list(missing.items())[:12]))
        if made:
            no_table = {t: b for t, b in used.items() if t not in made and not re.match(r"(?i)sqlite_|information_schema|pg_", t)}
            if no_table:
                problems.append("Tables used in code but created in none of these files: " + "; ".join(
                    f"{t} (in {', '.join(sorted(set(b))[:3])})" for t, b in list(no_table.items())[:10]))
        if made:
            from ..tools.code_links import tables
            texts = {p: t for rel in dict.fromkeys(made.values()) if (t := _read(p := _abs(root, rel))) is not None}
            cols = tables(root, texts) or {}
            if tree := [f"{t}({', '.join(c)})" for t, c in cols.items() if c]:
                out.append("Database tables and columns: " + cut_at("; ".join(tree), 700 if lean else 3000))
        if kdef:
            no_key = {k: b for k, b in kuse.items() if k not in kdef and k.split(".")[-1] not in kdef}
            if no_key:
                problems.append(f"Translation keys used but missing from the language files ({len(no_key)}; the page "
                                "shows the raw key): " + ", ".join(list(no_key)[:20]))
        unused = []
        for rel in words_of:
            name = rel.rsplit("/", 1)[-1]
            if not (_VIEW_DIRS.search(rel) and name.lower().endswith(_VIEW_EXT)):
                continue
            stem = name.split(".", 1)[0]
            if len(stem) < 3 or any(stem in w for r, w in words_of.items() if r != rel):
                continue
            unused.append(rel)
        coming = [f for f in getattr(run, "file_plan", None) or [] if isinstance(f, dict) and f.get("path") and not (root / f["path"]).is_file()]
        coming = coming or [t for t in getattr(run, "todos", None) or [] if t.get("status") != "completed"]  # the pages that use it are still to come
        if unused and len(words_of) >= 3 and not coming:
            problems.append("Written but used by no other file (nothing includes, renders or links it - wire it in or "
                            "remove it): " + ", ".join(unused[:10]))
        if eps_def:  # a Flask app here: every url_for() name must be a route ("bp.name" for a blueprint's)
            bare = {e.rsplit(".", 1)[-1] for e in eps_def}
            no_route = {u: b for u, b in eps_use.items()
                        if u not in eps_def and not (u.startswith(".") and u[1:] in bare)}
            if no_route:
                problems.append("url_for() names with no route of that name (the page raises BuildError): " + "; ".join(
                    f"{u} (in {', '.join(sorted(set(b))[:3])})" for u, b in list(no_route.items())[:10])
                    + f". Routes defined: {', '.join(sorted(eps_def)[:30])}")
        if gone:
            # Said as a fact, not as a problem to fix: read as "missing", a model wrote a deliberately deleted stray
            # copy again (2026-12-09).
            problems.append("Deleted earlier (on purpose or by a command) - do not write them again unless the user "
                            "asks: " + ", ".join(gone[-8:]))
        # No STALE lines (T1, 2026-12-09): a document whose source changed later is rebuilt by its next make_doc; the
        # tool result already says so once. Repeating it every turn sent models back to rebuild finished documents.
        from ..verification.core import made
        open_docs = {d: r for d, r in docs.items() if not made(r.get("status"))}  # measured failures only (plan 29)
        if open_docs:  # doc_check verdicts of this task: such a document is not done
            problems.append("Documents with open verification findings: " + "; ".join(
                f"{d} {r.get('status')} - {str(r.get('why') or '')[:160]}" for d, r in list(open_docs.items())[:6]))
        from ..verification.engine import open_checks
        if checks := open_checks(getattr(run, "live_ctx", None)):  # the other tools' verification of this task
            problems.append("Not confirmed by the app's verification: " + "; ".join(
                f"{k} {r.get('status')} - {'; '.join(r.get('problems') or [])[:160]}"
                for k, r in list(checks.items())[:6]))
        out += problems
        from ..tools.servers import line as servers_line
        from ..tools.devices import line as device_line
        if up := "\n".join(x for x in (servers_line(session_id), device_line(session_id)) if x):
            out.append(up)
        if line := _index_line(idx, 300 if lean else 700):
            out.append(line)
        if plan := _plan(root, files, 500 if lean else 1100):
            out.append(plan)
        out.append(f"Files ({len(rows)}; names defined in each, local files it uses, tables it queries):")
        head = "\n".join(out)
        if lean and not problems and not up and len(rows) <= 3 and not idx["before"] and not idx["made"]:
            # one to three small files, all written in this chat and nothing wrong with them: the write results above
            # already say it. The block was ~200 tokens (8 s on a CPU) after "write kdv.py".
            return ""
        tail = ("Use exactly these paths and names. read_file a file whose text is not above before editing it."
                if lean else
                "Use exactly these paths and names (functions, tables, keys) when one file uses another; a file not "
                "listed here may be outside this partial view. Check its parent with list_dir before relying on it. "
                "Edit or describe a file only when its text is above; otherwise read_file first.")
        room = cap - len(head) - len(tail) - 2
        shown = []
        for line in reversed(rows):  # newest first fit, shown in order
            if room - len(line) - 1 < 0:
                shown.append(f"- … {len(rows) - len(shown)} older files (list_dir / symbols show them)")
                break
            shown.append(line)
            room -= len(line) + 1
        return head + "\n" + "\n".join(reversed(shown)) + "\n" + tail
    except Exception:  # noqa: BLE001 - the working memory never breaks a turn
        return ""


def attach(msgs: list[dict], note: str) -> list[dict]:
    """The outgoing request with the note added to its latest user / tool message (a copy: nothing is stored)."""
    if not note or not msgs:
        return msgs
    last = msgs[-1]
    if last.get("role") not in ("user", "tool"):
        return msgs
    c = last.get("content")
    if isinstance(c, str):
        new = {**last, "content": c + "\n\n" + note}
    elif isinstance(c, list):
        new = {**last, "content": list(c) + [{"type": "text", "text": note}]}
    else:
        return msgs
    return msgs[:-1] + [new]


def given(msgs: list[dict]) -> set[str] | None:
    """The map's lines as the conversation has them now: earlier requests keep theirs, the latest one about a file or
    subject counts (a file that went back to an older state is told again). None when there is no map."""
    lines: dict[str, str] = {}
    for m in msgs:
        c = m.get("content")
        if m.get("role") in ("user", "tool") and isinstance(c, str) and WORKMEM_TAG in c:
            for ln in c[c.rindex(WORKMEM_TAG):].splitlines():
                lines[re.split(r" \(|: ", ln, maxsplit=1)[0]] = ln
    return set(lines.values()) or None


def cut_at(text: str, n: int) -> str:
    """At most n characters, ended at a word."""
    return text if len(text) <= n else text[:n - 1].rsplit(" ", 1)[0].rstrip(" ,;:-") + "…"


def gist(answer: str, n: int = 160) -> str:
    """What an answer says came out: its first full sentence(s), as plain text. Chosen by form, not by words: headings,
    labels ("Yapılan işlemler:"), table rows, code and one- or two-word lines ("Tamamlandı.") say nothing on their own
    and are passed over (2026-12-22: the memory kept "Yapılan İşlemler: → 1 file"). Sentences come before list items:
    a list alone ("12000 TL: %20 ...") does not say what was done."""
    return _sentences(answer, n) or _sentences(answer, n, items=True)


def _sentences(answer: str, n: int, items: bool = False) -> str:
    text = re.sub(r"```.*?(?:```|\Z)", "\n", answer or "", flags=re.S)
    text = re.sub(r"!?\[([^\]]*)\]\([^)]*\)", r"\1", text)  # links -> their text
    out = ""
    for line in text.splitlines():
        raw = line.strip()
        if not raw or raw[0] in "#|" or re.fullmatch(r"(\*\*|__).+\1:?", raw):
            continue
        if not items and re.match(r"(?:[*+•\-–]|\d+[.)])\s", raw):
            continue
        plain = re.sub(r"\s+", " ", re.sub(r"[*`]+|(?<!\w)_+|_+(?!\w)", "", re.sub(r"^(?:[>*+•\-–\s]+|\d+[.)]\s+)+", "", raw))).strip()
        plain = re.sub(r"^[^\w\"'“«(%$€£₺]+", "", plain)  # a leading mark or emoji
        if plain.endswith((":", "：")):  # "I wrote and ran it. The results:" - the label goes, the sentence stays
            plain = " ".join(re.split(r"(?<=[.!?。！？])\s+", plain)[:-1])
        if not plain:
            continue
        for part in re.split(r"(?<=[.!?。！？])\s+", plain):
            if not out and len(part.split()) < 3 and not re.search(r"[぀-ヿ㐀-鿿]{6}", part):
                continue
            if out and len(out) + len(part) + 1 > n:
                return out
            out = f"{out} {part}".strip()
        if len(out) >= n // 3:
            break
    return cut_at(out, n)


def task_note(request: str, answer: str, files: list[str], lang: str) -> str:
    """The memory line of a finished task: what came out (the answer's first sentence), not the user's raw request
    (FINDINGS5 E12: the chat history kept "…kaldırabilir misin" instead of what was removed). The request is used only
    when the answer has no text."""
    from .checks import ui_text
    asked = " ".join((request or "").split())
    head = _sentences(answer, 160) or (f"{cut_at(asked, 90)} → {listed}" if (listed := gist(answer, 70)) else cut_at(asked, 160))
    if not files:
        return head
    return head + " → " + ui_text(lang, "ai_mem_files", n=len(files), list=", ".join(files[:5]))


_URL = re.compile(r"https?://(?:localhost|127\.0\.0\.1)(?::\d+)?[^\s'\"<>)\]]*")


def note_events(run, session_id: str, project: dict | None, lang: str, root: Path | None = None) -> int:
    """Important events of the running task go to memory at once (not at its end): a site served, a database made,
    a server started, the plan written, a to-do stage finished. A project keeps them in its history note, a chat
    without a project in its own (scope chat:<id>); both are in the Environment panel > Memory and in the next
    prompts. Returns how many lines were saved. Never raises."""
    try:
        from .. import environment, memory
        from .checks import ui_text
        if not environment.auto_memory():
            return 0
        noted = run.__dict__.setdefault("_mem_noted", set())
        lines = []
        for st in run.steps:
            sid = st.get("id")
            d = st.get("data") or {}
            if not sid or sid in noted or st.get("status") not in ("done", "error"):
                continue
            noted.add(sid)
            if st.get("status") != "done":
                continue
            tool, args, out = d.get("tool"), d.get("args") or {}, str(d.get("output") or "")
            url = next(iter(_URL.findall(out)), "")
            if tool == "wsl_env" and str(args.get("action")) == "site" and url:
                lines.append(ui_text(lang, "ai_mem_site", url=url,
                                     path=str(args.get("path") or "")[:120]))
            elif tool == "wsl_env" and str(args.get("action")) == "db":
                lines.append(ui_text(lang, "ai_mem_db",
                                     name=str(args.get("name") or args.get("database") or "")[:60]))
            elif tool == "start" and url:
                lines.append(ui_text(lang, "ai_mem_server",
                                     cmd=str(args.get("command") or "")[:100], url=url))
            elif tool in ("write_file", "make_doc") and re.search(r"(?i)(architecture|plan)\.md$", str(d.get("path") or "")):
                lines.append(ui_text(lang, "ai_mem_plan", path=str(d.get("path"))[:120]))
        todos = getattr(run, "todos", None) or []
        done_todos = run.__dict__.setdefault("_mem_todos", set())
        if len(todos) >= 3:
            for t in todos:
                c = str(t.get("content") or "")[:120]
                # One plain "step done" line (T1, 2026-12-09): no verified / claimed labels in the working memory.
                if t.get("status") == "completed" and c and c not in done_todos:
                    done_todos.add(c)
                    lines.append(ui_text(lang, "ai_mem_stage", step=c))
        for ln in lines:
            memory.log_event(project["id"] if project else None, ln, lang, session_id=None if project else session_id)
        return len(lines)
    except Exception:  # noqa: BLE001 - memory never breaks a task
        return 0

