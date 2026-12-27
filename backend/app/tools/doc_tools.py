"""Documents: make_doc and its placeholder / picture checks.

Split out of registry.py (round 2026-11-20). registry imports this module at its end and re-exports every name, so registry.X keeps working; import tools from registry, not from here."""
from __future__ import annotations
import asyncio
import json
import math
import os
import re
import shutil
import time
import uuid
from pathlib import Path
from .. import policy

from .registry import S, ToolResult, _path, _rel, gate, kind_of, tool  # noqa: F401


# Stand-ins a weak model writes instead of the text: \pdfcontent / \\pdfbaşlığı, {{title}}, ${content}, <CONTENT>,
# [İçerik buraya], [Insert text here], Lorem ipsum, "TODO". LaTeX math ($x^2$, \frac) is real content and stays.
PLACEHOLDER = re.compile(
    r"\\{1,2}(?!(?:frac|sqrt|sum|int|alpha|beta|gamma|delta|pi|sigma|times|cdot|le|ge|neq|infty|left|right|text|mathrm|"
    r"begin|end|over|lim|log|ln|sin|cos|tan|partial|nabla|theta|lambda|mu|omega|approx|pm|rightarrow|to|quad|hat|bar|vec|"
    r"dots|ldots|cdots|textbf|textit|emph|underline)\b)[a-zçğıöşü]*(?:pdf|doc|docx|ppt|pptx|xls|içerik|icerik|başlı|basli|content|title|heading|body|"
    r"section|bölüm|metin|text)[a-zçğıöşü]*\b"
    # <CONTENT> / <BAŞLIK> in capitals only: <title>, <body> are real HTML tags (an HTML document was refused)
    r"|\{\{\s*[\w .çğıöşü-]{1,40}\s*\}\}|\$\{\s*\w{1,40}\s*\}|(?-i:<\s*(?:CONTENT|TEXT|İÇERİK|BAŞLIK|METİN)\s*>)"
    r"|\[\s*(?:içerik|metin|başlık|buraya|insert|content|your|add|placeholder|text here|lorem)[^\]\n]{0,40}\](?!\()"
    r"|\[[^\]\n]{0,30}\b(?:ad[ıi]|ad[ıi]n[ıi]z|isim|ismi|name|tarih|date|şirket|firma|company|marka|brand|telefon|phone|"
    r"adres|address|e-?posta|email|web\s*site|url|fiyat|price|numara|number|yazar|author)\s*\](?!\()"
    # Filler text goes on: "Lorem ipsum dolor sit amet". The bare phrase in a sentence is a mention (a report on this
    # app's guards: "no lorem ipsum") and was refused twice as a placeholder.
    r"|lorem ipsum[\s,.]+dolor", re.I)


_CDATA = re.compile(r"<!\[CDATA\[(.*?)(?:\]\]>|$)", re.S)


def _strip_cdata(content: str) -> str:
    """<![CDATA[ ... ]]> around the text (weak models wrap a tag's body in it, XML style): the wrapper became text on
    the first page of the PDF and in the source."""
    return _CDATA.sub(lambda m: m.group(1), content) if "<![CDATA[" in content else content


def placeholder_marks(content: str) -> list[str]:
    """Placeholder stand-ins in a document's content (outside code blocks and inline code), each once."""
    text = re.sub(r"```.*?```", " ", content, flags=re.S)
    text = re.sub(r"`[^`\n]{1,200}`|<code>.*?</code>", " ", text, flags=re.S)
    return list(dict.fromkeys(m.group(0).strip()[:40] for m in PLACEHOLDER.finditer(text)))


def placeholder_verdict(content: str) -> tuple[list[str], list[str]]:
    """Y7 (2026-12-09): (marks that refuse the build, marks that only warn). A real template leftover is refused:
    several different marks, or one standing alone on its line / in its cell. A single "[Marka]" or
    "{{step.output}}" inside a real sentence (a document ABOUT templates or workflows) is only a warning."""
    marks = placeholder_marks(content)
    if not marks:
        return [], []
    if len(marks) >= 2:
        return marks, []
    text = re.sub(r"```.*?```", " ", content, flags=re.S)
    mark = marks[0]
    for line in text.splitlines():
        if mark not in line:
            continue
        bare = re.sub(r"<[^>]+>", " ", line)
        bare = re.sub(r"^[\s#>*+\-|]+|[\s|*:.]+$", "", bare)
        for cell in (bare.split("|") if "|" in bare else [bare]):
            if cell.strip().strip("*_ :.") == mark.strip():
                return marks, []
    return [], marks


def filler_problem(content: str, outline: list[str] | None = None) -> str:
    """A document that only looks written: the same paragraph under several headings (a weak model filled a
    template's sample sections "Problem / Proposed solution / Scope / Budget / Team" with one sentence about a
    computer), or the template's sample outline used as the headings. Returns what is wrong, or ''."""
    text = re.sub(r"```.*?```", " ", content, flags=re.S)
    paras = [re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", p)).strip().lower()
             for p in re.split(r"\n\s*\n|</p>|<br\s*/?>\s*<br\s*/?>", text)]
    paras = [p for p in paras if len(p) >= 60 and not p.startswith(("#", "|", "-", "*"))]
    seen: dict[str, int] = {}
    for p in paras:
        seen[p] = seen.get(p, 0) + 1
    if (rep := max(seen.values(), default=0)) >= 3:
        return f"the same paragraph is repeated under {rep} headings - write each section's own real content"
    if outline:
        raw = re.findall(r"^#{1,3}[ \t]+([^\n]+)$", text, re.M) + re.findall(r"<h[12][^>]*>(.*?)</h[12]>", text, re.S)
        heads = [re.sub(r"\s+", " ", re.sub(r"<[^>]+>|[#*\d.)]", " ", h)).strip().lower() for h in raw]
        sample = {o.strip().lower() for o in outline if o.strip()}
        same = [h for h in heads if h in sample]
        if len(sample) >= 3 and len(same) >= max(3, int(len(sample) * 0.6)):
            return ("the headings are the template's sample sections (" + ", ".join(same[:5]) + "), not this "
                    "request's content - the template is only the design: write the title and headings from what the "
                    "user asked for")
    return ""


def _anchor_images(ctx, content: str, base_dir: Path, target: Path) -> str:
    """Pictures of a document by the path the model gave, found wherever they really are: next to the source text,
    next to the document, in the task folder or its working folder, or (one file of that name) anywhere in the
    project. The source text lives in docs/.doc-sources/, so `images/grafik.png` - written from the task folder -
    was looked up in docs/.doc-sources/images/ and every chart was dropped, again and again."""
    def find(src: str) -> str:
        s = src.strip().strip("<>").split(" ")[0]
        if not s or re.match(r"(https?|data|file):", s, re.I):
            return src
        bases = [base_dir, target.parent, ctx.root, _path(ctx, ctx.shell_cwd or ".")]
        bases += [b.parent for b in list(bases)]
        def rel(p: Path) -> str:  # from the folder the document resolves pictures in (Markdown refuses file: links)
            try:
                return os.path.relpath(p.resolve(), base_dir.resolve()).replace("\\", "/")
            except ValueError:  # another drive
                return p.resolve().as_posix()
        for b in bases:
            p = (b / s)
            if p.is_file():
                return rel(p)
        name = Path(s).name
        hits = [p for p in ctx.root.rglob(name) if "node_modules" not in p.parts and ".git" not in p.parts][:2]
        return rel(hits[0]) if len(hits) == 1 else src
    content = re.sub(r"(!\[[^\]]*\]\()([^)\s]+)((?:\s+\"[^\"]*\")?\))", lambda m: m.group(1) + find(m.group(2)) + m.group(3),
                     content)
    return re.sub(r"(<img\b[^>]*?\bsrc=[\"'])([^\"']+)([\"'])", lambda m: m.group(1) + find(m.group(2)) + m.group(3),
                  content, flags=re.I)


def _doc_name(args: dict, body: str) -> str:
    kind = str(args.get("type") or args.get("format") or "").lower().lstrip(".")
    if kind not in ("pdf", "docx", "pptx", "xlsx", "html"):
        kind = "xlsx" if (body or "").lstrip().startswith(("[", "{")) else "pdf"
    src = str(args.get("source") or "")
    title = str(args.get("title") or "")
    if not title and src:
        title = re.sub(r"(\.partial)?\.(md|html?|json)$", "", src.replace("\\", "/").rsplit("/", 1)[-1])
        title = re.sub(r"\.(pdf|docx|pptx|xlsx|html)$", "", title)
    if not title:
        m = re.search(r"<h1[^>]*>(.*?)</h1>|^#[ \t]+([^\n]+)$", body or "", re.S | re.M)
        title = re.sub(r"<[^>]+>", "", (m.group(1) or m.group(2)) if m else "")
    slug = re.sub(r"[^\w]+", "_", title.strip(), flags=re.U).strip("_")[:60] or "document"
    return f"{slug}.{kind}"


def _keep_earlier(ctx, target: Path) -> tuple[Path, str]:
    """A file made before this task is not overwritten unless the request names it (FINDINGS5 E12: a two-row test
    workbook replaced the user's xlsx of the same name). Then the document gets the next free name (report-2.xlsx).
    Returns (path to write, the kept file's relative path or '')."""
    try:
        if not target.is_file() or target.stat().st_mtime >= getattr(ctx, "started", 0):
            return target, ""
    except OSError:
        return target, ""
    goal = (getattr(ctx, "goal", "") or "").casefold()
    if target.name.casefold() in goal or (len(target.stem) >= 4 and target.stem.casefold() in goal):
        return target, ""  # the user asked for this file: it is updated
    try:
        # make_doc's own work that nobody has touched since (its text lies in .doc-sources, written right after it): "put the new logo into the
        # three documents" gave letter-2.docx, and the model had to delete and rename by hand (2026-12-26). The version before it is kept.
        ours = target.parent / ".doc-sources" / f"{target.name}.md"
        if ours.is_file() and target.stat().st_mtime <= ours.stat().st_mtime + 2:
            bdir = (getattr(ctx, "session_dir", None) or Path(ctx.root) / ".aiiq") / "backups"
            bdir.mkdir(parents=True, exist_ok=True)
            shutil.copy2(target, bdir / f"{time.strftime('%Y%m%d-%H%M%S')}-{target.name}")
            return target, ""
    except OSError:
        pass
    n = 2
    while (alt := target.with_name(f"{target.stem}-{n}{target.suffix}")).exists():
        n += 1
    return alt, _rel(ctx, target)


_LOOK = ("theme", "template", "plain", "landscape", "header", "footer")
_HEAD = re.compile(r"^(#{1,6})[ \t]+(.+?)[ \t#]*$|^[ \t]*<h([1-6])\b[^>]*>(.*?)</h\3>[ \t]*$", re.M | re.I)


def _heads(text: str) -> list[tuple[int, int, int, str]]:
    """(start, end, level, name without its number) of every heading that stands on a line of its own. A heading that is only a
    number ("## 2024") keeps it: "2024" and "2025" became one section (finding 1310)."""
    fences = [m.span() for m in re.finditer(r"^```.*?^```", text, re.M | re.S)]
    out = []
    for m in _HEAD.finditer(text):
        if any(a <= m.start() < b for a, b in fences):
            continue
        raw = re.sub(r"<[^>]+>|[*_`]", "", m[2] or m[4] or "").strip().casefold()
        out.append((m.start(), m.end(), len(m[1] or "") or int(m[3]), re.sub(r"^[\W\d_]+", "", raw).strip() or raw))
    return out


def _number(text: str, h: tuple) -> int | None:
    """The number a heading starts with ("## 4. Bakım" -> 4), or None."""
    m = re.match(r"\s*(?:#{1,6}\s*|<h[1-6][^>]*>\s*)(?:[*_`]+)?(\d{1,3})(?!\d)", text[h[0]:h[1]], re.I)
    return int(m[1]) if m else None


def _put_in(old: str, new: str) -> str:
    """The document with more text: under a heading it has already the text goes to the end of that section, a new section stands before
    the last one. A model wrote its whole guide anew five times to make it longer, 50 s each (2026-12-26)."""
    marks = _heads(new)
    parts = [(None, new[:marks[0][0]] if marks else new)] + [(m, new[m[0]:marks[k + 1][0] if k + 1 < len(marks) else len(new)]) for k, m in enumerate(marks)]
    into = ""  # the section the last known heading named: what follows under new, deeper headings belongs to it
    for m, text in parts:
        if not text.strip():
            continue
        have = _heads(old)
        hit = next((k for k, h in enumerate(have) if m and h[3] == m[3]), None)
        if hit is not None:
            into, text = m[3], text[m[1] - m[0]:]
        elif into:
            hit = next((k for k, h in enumerate(have) if h[3] == into), None)
            if hit is not None and m and m[2] <= have[hit][2]:
                hit, into = None, ""
        if not text.strip():
            continue
        if hit is not None:
            at = next((h[0] for h in have[hit + 1:] if h[2] <= have[hit][2] or m and h[3] != m[3] and m[3] == have[hit][3]), len(old))
        else:
            top = min((h[2] for h in have[1:]), default=0)
            # before the last section only when there is one before it (a closing "Sonuç"): with one section the last is the
            # first, and the new part stood in front of the introduction (finding 1415)
            tops = [h[0] for h in have[1:] if h[2] == top]
            at = tops[-1] if len(tops) > 1 else len(old)
            # a numbered new section goes where its number puts it: sections 4-6 sent for a three-section draft came out 1, 2, 4, 5, 6, 3
            if m and (k := _number(new, m)) is not None:
                nums = [(h, _number(old, h)) for h in have[1:] if h[2] == m[2]]
                nums = [(h, x) for h, x in nums if x is not None]
                if nums:  # before the first higher number, else right after the last numbered section (an unnumbered "Sonuç" stays last)
                    last = nums[-1][0]
                    after = next((h[0] for h in have if h[0] > last[0] and h[2] <= m[2]), len(old))
                    at = next((h[0] for h, x in nums if x > k), after)
        head = old[:at].rstrip()
        rule = re.search(r"\n\s*(?:-{3,}|\\pagebreak|\\newpage)\s*$", head)  # a line or a page break that closes the section stays its end
        head, tail = (head[:rule.start()].rstrip(), head[rule.start():].strip() + "\n\n") if rule else (head, "")
        old = f"{head}\n\n{text.strip()}\n\n{tail}{old[at:]}"
    return old


def _breaks(content: str) -> int:
    """Page breaks written in the content: a \\pagebreak / \\newpage line, or an HTML page break."""
    return len(re.findall(r"(?m)^[ \t]*\\(?:pagebreak|newpage)[ \t]*$|page-break-(?:before|after)\s*:\s*always|break-(?:before|after)\s*:\s*page", content or ""))


def _length(args: dict, n: int, fill: float, words: int, breaks: int = 0) -> str:
    """The page count against the one asked for, as counted: guessed word sums ("about 420 words more") sent models
    lengthening and shortening a document six times (2026-12-26, 2026-12-27)."""
    m = re.search(r"\d+", str(args.get("pages") or ""))
    want = int(m[0]) if m else 0
    if not want or n == want:
        return f"{words} words" if words else ""
    more = "; to lengthen it send only the new text with add=true" if n < want else ""
    return f"{words} words; {want} page{'s were' if want > 1 else ' was'} asked, it has {n}{more}"


@tool("make_doc",'<tool name="make_doc" type="pdf|docx|pptx|xlsx|html" path="docs/report.pdf" theme="corporate">'
      'the whole document: HTML, Markdown, or JSON rows for xlsx</tool>',
      # Sorun 9 (2026-12-09): short, and no word about verification - it made models check and rebuild
      "Make a PDF, Word, Excel, PowerPoint or HTML file; content = the whole text at once as Markdown or HTML (a number of pages was asked: pages=N and write the full length in this one call, about N x 300 words: 6 pages = 1800 words; a line \\pagebreak starts a new one: a cover and a table of contents stand on their own pages); "
      "a picture or .svg drawing: ![](file.svg){width=3cm}; or source= a .html/.md/.json file you wrote. Styling, a cover "
      "band and page numbers are added, for a report; an invitation, poster, menu or certificate: plain=true, and design it yourself in HTML. pptx: each h1/h2 is a slide. xlsx: JSON rows, {\"sheets\": {\"Name\": rows}} or "
      "Markdown tables. Several formats: write the text to a file once, then one call per format with the same "
      "source=. The file is ready when the result says generated and asks for no more words: report it, no look, no reading back.",
      {"type": S("Document type the user asked for; left out without a path: pdf", enum=["pdf", "docx", "pptx", "xlsx", "html"]), "path": S("Output path"),
       "content": S("The whole document: HTML / Markdown, or JSON rows for xlsx (empty with source=)"),
       "source": S("Instead of content: a .html/.md/.json/.csv file in the working folder with the whole document"),
       "theme": S("Colors: corporate, blue, green, red, purple, orange, teal, gray, dark, or the work's own main color as #RRGGBB"),
       "plain": {"type": "boolean", "description": "pdf/docx/html: nothing is added; the look is your HTML with inline styles (text-align, color, font-size, font-family, margin; "
                                                   "a <div> with background / border / padding is a panel)"},
       "template": S("Only when the user picked a template: its ID"),
       "landscape": {"type": "boolean", "description": "pdf/docx: the page lies down (wide tables, a certificate)"},
       "pages": S("docx/pdf: the number of pages the user asked for, if any (write about 300 words per page)"),
       "add": {"type": "boolean", "description": "Only when a result asked for more words: content is only that MORE text for the document already made at this path; the app puts it under the heading it names, a new numbered section in its place, another new one before the last section"},
       "header": S("With a letterhead template: letterhead lines"),
       "footer": S("With a template: footer lines")},
      main="content", asks=("path", "content"))  # nothing marked: Qwen4 filled header= and footer= and forgot the document, 3 calls of 4
async def make_doc(ctx, args, body):
    """One contract: the whole document comes as content (or the body) or as source=<file>. Nothing is guessed: a
    path given as the content is used as the source, and anything else that is not a whole document is refused
    with what to send instead (it used to be swapped silently for another file, or turned into a three-word
    document). After generating, the file is read back and compared with the content and the request."""
    from . import doc_check, doc_templates
    if not str(args.get("path") or "").strip():
        # No path (models write type= / title= and forget it; the call failed with "Missing required argument
        # 'path'" and the content was lost): named after the document's title, in the type asked for.
        args = {**args, "path": _doc_name(args, body)}
    target = _path(ctx, args["path"])
    kind = (args.get("type") or target.suffix.lstrip(".")).lower()
    # A document made again keeps the look it was made with, unless another one is asked for: restored before the template is
    # looked up (after a restart the stored template was not registered yet and became corporate); the page count asked for
    # the first build stays for an add= call that leaves it out (finding 1309, 1312)
    looks = target.parent / ".doc-sources" / f"{target.name}.json"
    if target.is_file() and looks.is_file():
        try:
            stored = json.loads(looks.read_text(encoding="utf-8"))
            given = {k: v for k, v in args.items() if v not in (None, "")}
            if any(k in given for k in _LOOK):
                stored = {k: v for k, v in stored.items() if k not in _LOOK}
            args = {**stored, **given}
        except (OSError, ValueError, TypeError, AttributeError):
            pass
    if not (args.get("template") or "").strip():
        # The user picked a template for this request (its chip puts make_doc template="id" into the message) and the
        # model left it out: it is applied when the template supports this format.
        m = re.search(r'make_doc template="([a-z0-9_]{2,40})"', getattr(ctx, "goal", "") or "")
        if m and (t0 := doc_templates.get(m.group(1))) and kind in t0["kinds"]:
            args = {**args, "template": m.group(1)}
    if tid := (args.get("template") or "").strip():
        doc_templates.register()
        selected = doc_templates.get(tid)
        if not selected and tid.casefold() == "report" and kind in {"pdf", "docx"}:
            # The general report layout uses the document generator's existing defaults.
            tid = ""
            args = {**args, "template": ""}
        elif not selected or kind not in selected["kinds"]:
            ids = ", ".join(t["id"] for t in doc_templates.all_templates(kind))
            return ToolResult(False, f"Template '{tid}' unavailable for {kind}. Omit template for a general "
                              f"document or select one of: {ids}.",
                              {"code": "invalid_template", "path": args["path"], "format": kind})
        if tid:
            args = {**args, "theme": tid}
            if args.get("header") or args.get("footer"):  # this document's own letterhead / footer lines
                args["theme"] = doc_templates.with_lines(tid, str(args.get("header") or ""), str(args.get("footer") or ""))

    # --- the input: content or source, nothing else ---
    content = str(body or args.get("content") or "")
    source = str(args.get("source") or "").strip()
    one = content.strip()
    if not source and one and "\n" not in one and len(one) < 260 and SOURCE_FILE.fullmatch(one):
        if _path(ctx, one).is_file():
            source = one  # the content names a file: that file is the document
    base_dir = ctx.root
    if source:
        try:
            ctx.doc_sources.add(_rel(ctx, _path(ctx, source)))
        except Exception:  # noqa: BLE001 - only bookkeeping for the app checks
            pass
        src = _path(ctx, source)
        if not src.is_file():
            return ToolResult(False, f"source not found: {source}" + _written_sources(ctx))
        content = src.read_text(encoding="utf-8", errors="replace")
        base_dir = src.parent
        if not content.strip():
            return ToolResult(False, f"The source file {source} is empty. Write the whole document into it with "
                                     "write_file first, or send the whole document as content.")
    content = _strip_cdata(content)
    if str(args.get("add") or "").lower() in ("true", "1", "yes") and not source and content.strip():
        # The text this document was last made from: this task's own record first (a later source= build is newer than the
        # copy in .doc-sources), then the copy. Merged in memory only: the result is kept after a good build (finding 1305-1307).
        old = (getattr(ctx, "doc_results", None) or {}).get(_rel(ctx, target), {}).get("source") or ""
        have = next((p for p in ([_path(ctx, old)] if old else []) + [target.parent / ".doc-sources" / f"{target.name}.md"]
                     if p.is_file()), None)
        if kind == "xlsx" or (have is not None and have.suffix.lower() in (".json", ".csv", ".tsv")):
            return ToolResult(False, "add=true only lengthens a text document (pdf, docx, pptx, html). Send the whole content without add.")
        if have is None or not target.is_file():
            return ToolResult(False, f"add=true: no earlier text of {args['path']} was found, so there is nothing to add to. "
                                     "Send the WHOLE document as content, without add.")
        base_dir = ctx.root if have.parent.name == ".doc-sources" else have.parent
        content = _put_in(have.read_text(encoding="utf-8", errors="replace"), content)
    if not content.strip():
        return ToolResult(False, f"No content: the call came with {', '.join(k for k in args if args[k]) or 'nothing'} only. Send the whole document as content, or source=<file>."
                          + _written_sources(ctx))
    n_words = doc_check.words(content)
    designed = str(args.get("plain", "")).lower() in ("true", "1", "yes")  # a sign, poster or invitation of its own design may be short (finding 1394)
    if kind != "xlsx" and n_words < (1 if designed else MIN_DOC_WORDS):
        return ToolResult(False, f"Not generated: the content is only {n_words} words ({one[:80]!r}), not a "
                          "document. Send the WHOLE document text as content, or source=<the file with it>."
                          + _written_sources(ctx))

    # --- what a document must not be: only real stand-ins (Sorun 5: the template-title and repeated-paragraph
    # refusals made the model rewrite a whole document for a guess; they are gone) ---
    lang_ = getattr(ctx, "lang", None) or "en"
    content = _anchor_images(ctx, content, base_dir, target)
    # Where the time goes (approval wait / render / read-back check), in the result: one make_doc took 130 s and
    # another 15 s for the same source, and the step's single number could not say why (2026-12-09).
    timing: dict[str, int] = {}
    target, renamed = _keep_earlier(ctx, target)
    t_gate = time.monotonic()
    if msg := await gate(ctx, {"tool": "make_doc", "path": str(target)}, policy.decide_file_write(target, ctx.root, ctx.mode)):
        return ToolResult(False, msg)
    timing["approval_ms"] = int((time.monotonic() - t_gate) * 1000)

    rel = _rel(ctx, target)
    looks = target.parent / ".doc-sources" / f"{target.name}.json"
    look = {k: args[k] for k in (*_LOOK, "pages") if args.get(k) not in (None, "")}
    # (Sorun 7: the per-file repair limit and the same-text counter only fought loops the checks themselves caused;
    # with those checks gone the general "same calls 3 times" brake is enough.)

    # --- generate into a temp file next to the target (same disk: the commit is one atomic rename) ---
    existed = target.is_file()
    # never named after the clock alone: documents begun in the same moment shared one folder, and the first to finish
    # deleted it under the others (2026-12-20: "path not found" for some of 8 made at once)
    build = target.parent / f".aiiq-build-{os.getpid()}-{uuid.uuid4().hex[:8]}"
    tmp = build / target.name  # the same file name: renderers use it as the fallback title
    try:
        try:
            build.mkdir(parents=True, exist_ok=True)
            from . import docs_gen  # looked up at call time (tests replace the renderer to force a crash)
            t_render = time.monotonic()
            info = await docs_gen.generate(kind, content, tmp, base_dir=base_dir, theme=args.get("theme"), lang=lang_,
                                           landscape=str(args.get("landscape", "")).lower() in ("true", "1", "yes"),
                                           plain=str(args.get("plain", "")).lower() in ("true", "1", "yes"))
            timing["render_ms"] = int((time.monotonic() - t_render) * 1000)
        except Exception as e:  # noqa: BLE001 - a renderer crash leaves the old file as it was
            return ToolResult(False, f"Not generated: {type(e).__name__ + ': ' if not isinstance(e, ValueError) else ''}"
                                     f"{e}. Nothing was written; " + (f"{rel} is unchanged." if existed else
                                                                      f"{rel} was not created."))
        # --- verify the temp file: what it really holds, and what it lacks ---
        t_check = time.monotonic()
        res = await asyncio.to_thread(doc_check.verify, tmp, kind, content, "")  # nothing is read out of the request: "a one-page Word invitation" became "exactly 1 words" (2026-12-26)
        timing["check_ms"] = int((time.monotonic() - t_check) * 1000)
        broken = res.facts is None and any(f.severity == "error" for f in res.findings)
        # Only a file that cannot be opened never replaces a good one (Sorun 6); every readable build is written.
        keep_old = existed and broken
        if not keep_old and not broken:
            os.replace(tmp, target)
    finally:
        shutil.rmtree(build, ignore_errors=True)

    # The document's text stays next to it: a later "add a chart / change the table" edits this text and converts
    # again, instead of rebuilding the document from memory (a PDF itself cannot be edited). A build that was not
    # written keeps its text as a draft, so the next attempt starts from it.
    src_rel = source
    # A good build from source= keeps a copy too: add=true in a later task found the older copy and lost the new text (finding 1307)
    copy = not (keep_old or broken) and kind != "xlsx" and Path(source).suffix.lower() not in (".json", ".csv", ".tsv")
    if not src_rel or copy:
        try:
            keep = target.parent / ".doc-sources" / (f"{target.name}.draft.md" if keep_old or broken else
                                                     f"{target.name}.md")
            keep.parent.mkdir(parents=True, exist_ok=True)
            keep.write_text(content, encoding="utf-8")
            src_rel = src_rel or _rel(ctx, keep)
        except OSError:
            src_rel = src_rel or ""
    problems = res.problems()
    why = "; ".join(problems)[:600] or res.status
    verification = {**res.to_dict(), "committed": not (keep_old or broken)}
    verification["findings"] = verification["findings"][:12]
    if keep_old or broken:
        reason = "the generated file is broken" if broken else f"the new build is {res.status}"
        return ToolResult(False, f"Not written: {reason} - " + "; ".join(problems[:6]) + (
            f". The existing {rel} was kept unchanged" if existed else f". {rel} was not created") + (
            f". The text is saved as {src_rel}: fix it there (edit_file) and call make_doc source={src_rel} "
            f"path={rel} again" if src_rel else "") + ".",
            {"path": rel, "source": src_rel, "problems": problems, "verification": verification})

    try:
        if look:
            looks.parent.mkdir(parents=True, exist_ok=True)
            looks.write_text(json.dumps(look, ensure_ascii=False), encoding="utf-8")
        else:
            looks.unlink(missing_ok=True)
    except OSError:
        pass
    ctx.files_changed.append(rel)
    ctx.doc_results[rel] = {"status": res.status, "why": why, "codes": verification["codes"], "source": src_rel}
    # Sorun 3-4 (2026-12-09): one short line. The read-back details, the verification wording, the figure / count
    # guesses and the source-file instructions made models check, re-read and rebuild; they stay in the step's data
    # (the user sees them) and the source path in the working memory.
    fa = res.facts
    size = []
    if fa is not None and kind in ("pdf", "pptx", "xlsx", "html"):
        size.append(fa.units())
        if kind == "pdf" and fa.pages:
            size.append(_length(args, fa.pages, fa.pages - 0.5, fa.words, _breaks(content)))  # a counted page is not a full one (finding 1308)
    elif fa is not None and kind == "docx" and fa.pages:
        # "one page" was asked: the model could not know, and worked out the height of every line for four minutes (2026-12-26)
        # "about 2" for a page and a bit sent another one measuring for five minutes: how full it is says what to do (finding 1005)
        fill = fa.pages_fill if fa.pages_source == "estimate" else float(fa.pages)
        n = max(1, math.ceil(fill - 0.04))  # "about 5.3 pages" is six pages: a model lengthened a six-page guide in six small steps to reach 6.0 (2026-12-26)
        size.append(f"{n} page{'s' if n > 1 else ''}")
        size.append(_length(args, n, fill if fa.pages_source == "estimate" else n - 0.5, fa.words, _breaks(content)))
    size.append(f"{info.get('bytes', 0) // 1024} KB")
    notes = [f"generated {rel} ({', '.join(x for x in size if x)})"]
    if drawn := info.get("drawings"):  # a model looked for "svg" inside the finished Word file, found none and built all three documents anew by hand (2026-12-26)
        notes.append(f"{', '.join(drawn)} is in it, " + ("as a sharp PNG picture (this format holds no SVG)" if kind in ("docx", "pptx") else "as vector lines (not listed as an image object)"
                     if kind == "pdf" else "as it is"))
    if miss := info.get("missing_images"):
        # measured: these image files do not exist, so the document has no such picture
        notes.append(f"{len(miss)} image(s) were not included because the file does not exist: {', '.join(miss)}")
    if renamed:
        notes.append(f"{renamed} existed before this task and was kept; this document was saved as {rel}. Use {rel} "
                     "in the answer")
    if res.status == "FAILED":  # measured workbook errors only (error values, formulas to missing sheets)
        notes.append("the workbook has errors: " + "; ".join(problems[:4]))
    return ToolResult(True, ". ".join(notes),
                      {"path": rel, "source": src_rel, "images": info.get("images", 0),
                       "words": res.facts.words if res.facts else None, "problems": problems,
                       "verification": verification, "timing": timing,
                       **{k: v for k, v in info.items() if k in ("slides", "sheets", "engine")}})


MIN_DOC_WORDS = 12  # below this a pdf/docx/pptx/html "document" is a title or a scrap, not a document
SOURCE_FILE = re.compile(r"[\w./\\:-]+\.(?:md|markdown|html?|json|csv|txt)", re.I)


def _written_sources(ctx) -> str:
    """The text files this task wrote that could be the document's source (named, never used without being asked)."""
    files = [f for f in dict.fromkeys(ctx.files_changed or []) if SOURCE_FILE.fullmatch(str(f).replace("\\", "/"))]
    return (" Text files written in this task: " + ", ".join(files[-5:]) + " - pass the one with the document as "
            "source=.") if files else ""


@tool("doc_template", '<tool name="doc_template" action="create" id="brand_report" kinds="pdf,docx" colors="#123456,#0b1d2e,#eef3f8" layout="report" cover="hero" name="Brand Report" outline="Summary | Market | Plan"></tool>',
      # Sorun 18: short; the option lists are in the parameters
      "Document templates for make_doc (a full design: layout, fonts, margins, letterhead, footer, logo, styles). "
      "list shows them. To make one from the user's reference file: inspect reference=<file> (palette, fonts, every "
      "line's position in mm, logo crops in template_ref/), then create with the options that reproduce it (css for "
      "the rest), then preview id=<id> and compare with the reference picture; create again if it differs. Ask for a "
      "reference file if none is attached. delete removes a user's template. Use one: make_doc template=<id>.",
      {"action": S("list | inspect | create | preview | delete", enum=["list", "inspect", "create", "preview", "delete"]),
       "id": S("Template id"), "kinds": S("Formats, comma separated: pdf, docx, xlsx, pptx"),
       "colors": S("accent, dark, tint (#rrggbb, comma separated)"), "font": S("sans | serif"),
       "font_family": S("A font name of the reference (Times New Roman, Arial, Georgia...)"),
       "layout": S("report | letter | memo | academic | magazine | invoice | resume | minimal"),
       "cover": S("report layout cover: hero | band | minimal | dark | photo | split | editorial | corner"),
       "h2": S("Section heading style: bar | number | underline | caps"), "table": S("Table style: solid | lines | soft"),
       "margins": S("Page margins in mm: top right bottom left (e.g. 25 20 25 25)"),
       "header": S("Letterhead lines (letter layout), | between"), "footer": S("Footer lines on every page, | between"),
       "logo": S("Logo image file in the working folder"), "css": S("Your own CSS for this template"),
       "name": S("Display name"), "description": S("One line: what it is for"),
       "outline": S("Sections / sheets / slides, separated by |"), "reference": S("The reference file it was made from")},
      main="outline", required=("action",))
async def doc_template(ctx, args, body):
    from . import doc_templates as dt
    action = (args.get("action") or "list").strip().lower()
    lang = getattr(ctx, "lang", None) or "en"
    if action == "list":
        rows = [f"- {t['id']} ({', '.join(t['kinds'])}, layout {t.get('layout') or 'report'}"
                f"{', yours' if t.get('user') else ''}): {dt.text(t, 'name', lang)} - "
                + " | ".join(dt.text(t, 'outline', lang) or []) for t in dt.all_templates()]
        return ToolResult(True, "Document templates (make_doc template=<id>):\n" + "\n".join(rows))
    if action == "inspect":
        ref = (args.get("reference") or args.get("path") or body or "").strip()
        if not ref:
            return ToolResult(False, "give reference=<file in the working folder> (pdf, docx, pptx or an image)")
        p = _path(ctx, ref)
        if not p.is_file():
            return ToolResult(False, f"reference not found: {ref}")
        try:
            info = await asyncio.to_thread(dt.analyze_reference, p)
        except Exception as e:  # noqa: BLE001
            return ToolResult(False, f"could not read the reference: {e}")
        pics = []
        if p.suffix.lower() == ".pdf":
            try:
                pics = await asyncio.to_thread(dt.save_reference_images, p, ctx.root / "template_ref")
            except Exception:  # noqa: BLE001
                pics = []
        pal = info.get("palette") or {}
        colors = f"{pal.get('accent') or '#2563eb'},{pal.get('dark') or '#0f172a'},{pal.get('tint') or '#eff4ff'}"
        extra = ""
        if pics:
            extra = ("\nSaved in template_ref/: " + ", ".join(pics) + f". Look at template_ref/{pics[0]} with "
                     "inspect_media to see the layout; a graphicN.png that is a logo can be given as logo=.")
        return ToolResult(True, "Reference analysis (use these for doc_template action=create):\n"
                          + json.dumps(info, ensure_ascii=False, indent=1)
                          + f'\nSuggested: colors="{colors}" font="{info.get("font_suggestion")}"' + extra, info)
    if action == "delete":
        ok = dt.delete_user((args.get("id") or "").strip())
        return ToolResult(ok, "deleted" if ok else "no such template of the user (built-in ones cannot be deleted)")
    if action == "preview":
        t = dt.get((args.get("id") or "").strip())
        if not t:
            return ToolResult(False, "no such template: doc_template action=list shows the ids")
        out = ctx.root / "template_ref" / f"{t['id']}_preview.png"
        try:
            await dt.render_preview(t, lang, out)
        except Exception as e:  # noqa: BLE001
            return ToolResult(False, f"preview failed: {e}")
        return ToolResult(True, f"sample page of '{t['id']}' saved: {_rel(ctx, out)} - compare it with the reference "
                                "picture (inspect_media) and fix the template with create if it differs.",
                          {"path": _rel(ctx, out)})
    colors = [c.strip() for c in re.split(r"[,\s]+", args.get("colors") or "") if c.strip()]
    outline = [x.strip() for x in re.split(r"\s*\|\s*|\n", args.get("outline") or body or "") if x.strip()][:12]
    name = (args.get("name") or args.get("id") or "").strip()[:60]
    tid = re.sub(r"[^a-z0-9_]+", "_", (args.get("id") or name).lower()).strip("_")[:40]
    t = {"id": tid,
         "kinds": [k.strip().lower() for k in (args.get("kinds") or "pdf,docx").split(",") if k.strip()],
         "colors": colors[:3], "font": "serif" if str(args.get("font")).lower() == "serif" else "sans",
         "cover": (args.get("cover") or "hero").strip().lower(), "name": {lang: name, "en": name},
         "h2": (args.get("h2") or "").strip().lower(), "table": (args.get("table") or "").strip().lower(),
         "layout": (args.get("layout") or "report").strip().lower(),
         "desc": {lang: (args.get("description") or "").strip()[:160]}, "outline": {lang: outline},
         "reference": (args.get("reference") or "").strip()[:200]}
    for k in ("margins", "header", "footer", "css", "font_family"):
        if args.get(k):
            t[k] = args[k]
    if logo := (args.get("logo") or "").strip():
        lp = _path(ctx, logo)
        if not lp.is_file() or lp.suffix.lower() not in (".png", ".jpg", ".jpeg", ".svg", ".webp"):
            return ToolResult(False, f"logo not found or not an image: {logo}")
        dt.asset_dir().mkdir(parents=True, exist_ok=True)
        shutil.copyfile(lp, dt.asset_dir() / f"{tid}{lp.suffix.lower()}")
        t["logo"] = f"{tid}{lp.suffix.lower()}"
    try:
        saved = dt.save_user(t)
    except ValueError as e:
        return ToolResult(False, str(e))
    return ToolResult(True, f"template '{saved['id']}' saved ({', '.join(saved['kinds'])}, layout "
                            f"{saved.get('layout') or 'report'}); the user now sees it in the template gallery. Check it: "
                            f"doc_template action=preview id={saved['id']}. Use it: make_doc template=\"{saved['id']}\".",
                      {"template": saved["id"]})
