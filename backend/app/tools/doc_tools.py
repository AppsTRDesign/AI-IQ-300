"""Documents: make_doc and its placeholder / picture checks.

Split out of registry.py (round 2026-11-20). registry imports this module at its end and re-exports every name, so registry.X keeps working; import tools from registry, not from here."""
from __future__ import annotations
import asyncio
import hashlib
import json
import os
import re
import shutil
import time
from pathlib import Path
from .. import policy

from .registry import S, ToolResult, _path, _rel, gate, kind_of, tool, unverified_figures  # noqa: F401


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


@tool("make_doc", '<tool name="make_doc" type="pdf|docx|pptx|xlsx|html" path="docs/report.pdf" theme="corporate">'
      'the whole document: HTML, Markdown, or JSON rows for xlsx</tool>',
      "Generate a designed document (every language and script, clickable links, LaTeX math) from the WHOLE text you "
      "give: content= (or the body) with the complete document, or source= a .html/.md/.json file you wrote. Never a "
      "title or a scrap: that is refused. pdf/docx/pptx/html: HTML is best (<h1> once, <h2> sections, <p>, <table>; "
      "the template adds fonts, colours, cover and page numbers; ready parts: KPI cards <div class=\"kpis\"><div "
      "class=\"kpi\"><span>USD/TRY</span><b>50,36</b><em class=\"up\">+0,22%</em></div></div>, bars <div "
      "class=\"bars\"><div style=\"--v:76%\"><span>USD</span><i></i><b>50,36</b></div></div>, <div "
      "class=\"callout\">, <span class=\"badge\">, <div class=\"cols\">, inline <svg>); Markdown also works. pptx: "
      "every h1/h2 (# / ##) starts a slide. xlsx: JSON rows, {\"sheets\": {\"Name\": rows}} or Markdown tables. "
      "Several formats of one document: write the text once to a file, then one make_doc per format with the same "
      "source=. Every build is verified before it is saved: the file is read back (words, headings, tables, images, "
      "pages / slides / sheets, formulas) and compared with your content and the request (title, sections and their "
      "order, things to mention or avoid, word / page / slide counts). The result says Verification: PASS, PARTIAL, "
      "FAILED (what is missing) or UNVERIFIED (what could not be checked) - that IS the check of the document: no "
      "screenshot or script is needed (to look at a PDF's design use inspect_media). A build that fails never "
      "replaces a good file, and the same text is not built twice. Real data and real source URLs only.",
      {"type": S("Document type", enum=["pdf", "docx", "pptx", "xlsx", "html"]), "path": S("Output path"),
       "content": S("The whole document: HTML / Markdown, or JSON rows for xlsx"),
       "source": S("Instead of content: a .html/.md/.json/.csv file in the working folder with the whole document"),
       "theme": S("Color theme", enum=["corporate", "blue", "green", "red", "purple", "orange", "teal", "gray", "dark"]),
       "template": S("Optional registered template ID. Omit for a general report. Layout names such as 'report' "
                     "are not template IDs. doc_template action=list returns the registered IDs."),
       "landscape": {"type": "boolean", "description": "PDF in landscape (wide tables)"},
       "header": S("Optional, with a letterhead template: this document's own letterhead lines (organisation | unit)"),
       "footer": S("Optional, with a template: this document's own footer lines (address | phone | web)")},
      main="content", required=())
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
    if not content.strip():
        return ToolResult(False, "No content: send the whole document as content (or the body), or source=<file>."
                          + _written_sources(ctx))
    n_words = doc_check.words(content)
    if kind != "xlsx" and n_words < MIN_DOC_WORDS:
        return ToolResult(False, f"Not generated: the content is only {n_words} words ({one[:80]!r}), not a "
                          "document. Send the WHOLE document text as content, or source=<the file with it>."
                          + _written_sources(ctx))

    # --- what a document must not be ---
    tpl = doc_templates.get(tid) if tid else None
    lang_ = getattr(ctx, "lang", None) or "en"
    outline = (doc_templates.text(tpl, "outline", lang_) or []) if tpl else []
    from ..agents.checks import request_core
    goal = request_core(getattr(ctx, "goal", "") or "")
    if outline and sum(o.lower() in goal.lower() for o in outline) >= 2:
        outline = []  # the user asked for these sections themselves
    if tpl and not tpl.get("user"):
        # The template's own name as the document's title ("Proje Teklifi" over a hardware report): weak models
        # copied it. A user's own template may carry their organisation's title on purpose.
        names = {str(v).strip().lower() for v in (tpl.get("name") or {}).values() if v}
        m = re.search(r"^#\s+(.+)$|<h1[^>]*>(.*?)</h1>", content, re.M | re.S)
        h1 = re.sub(r"<[^>]+>", "", (m.group(1) or m.group(2)) if m else "").strip().lower()
        if h1 and h1 in names and h1 not in goal.lower():
            return ToolResult(False, f"Not generated: the title is the template's name ('{h1}'), not this document's. "
                                     "The template is only the design: write a title from the user's request and content.")
    if problem := filler_problem(content, outline):
        return ToolResult(False, f"Not generated: {problem}. Call make_doc again with the real content.")
    holes, soft_holes = placeholder_verdict(content)
    if holes:
        return ToolResult(False, "The content has placeholders instead of real text: " + ", ".join(holes[:6])
                          + ". Write the actual text of every part (in the user's language, real data and sources), "
                            "then call make_doc again. No template markers, variables or backslash commands.")
    content = _anchor_images(ctx, content, base_dir, target)
    if msg := await gate(ctx, {"tool": "make_doc", "path": str(target)}, policy.decide_file_write(target, ctx.root, ctx.mode)):
        return ToolResult(False, msg)

    rel = _rel(ctx, target)
    # --- bounded repair: only "the same findings 3 times" stops a loop (Y2, 2026-12-09). The old "same content,
    # not generated again" refusal also refused a rebuild after a converter fix and confused the model. ---
    digest = hashlib.sha256(f"{kind}|{args.get('theme')}|{args.get('landscape')}|{content}".encode()).hexdigest()[:16]
    tries = ctx.doc_attempts.setdefault(rel, [])
    if len(tries) >= 3 and len({t["sig"] for t in tries[-3:]}) == 1 and tries[-1]["status"] in ("FAILED", "UNVERIFIED"):
        return ToolResult(False, f"REPAIR_LIMIT - {rel} came back with the same findings 3 times "
                                 f"({tries[-1]['why'][:300]}). Rebuilding again will not fix them: stop calling make_doc "
                                 "for this file and say plainly in the answer what the document still lacks.",
                          {"path": rel, "verification": {"status": tries[-1]["status"], "codes": tries[-1]["codes"]}})

    # --- generate into a temp file next to the target (same disk: the commit is one atomic rename) ---
    existed = target.is_file()
    prior = ctx.doc_results.get(rel, {}).get("status")
    build = target.parent / f".aiiq-build-{os.getpid()}-{int(time.time() * 1000) % 10**8}"
    tmp = build / target.name  # the same file name: renderers use it as the fallback title
    try:
        try:
            build.mkdir(parents=True, exist_ok=True)
            from . import docs_gen  # looked up at call time (tests replace the renderer to force a crash)
            info = await docs_gen.generate(kind, content, tmp, base_dir=base_dir, theme=args.get("theme"), lang=lang_,
                                           landscape=str(args.get("landscape", "")).lower() in ("true", "1", "yes"))
        except Exception as e:  # noqa: BLE001 - a renderer crash leaves the old file as it was
            return ToolResult(False, f"Not generated: {type(e).__name__ + ': ' if not isinstance(e, ValueError) else ''}"
                                     f"{e}. Nothing was written; " + (f"{rel} is unchanged." if existed else
                                                                      f"{rel} was not created."))
        # --- verify the temp file: what it really holds, and what it lacks ---
        res = await asyncio.to_thread(doc_check.verify, tmp, kind, content, goal)
        broken = res.facts is None and any(f.severity == "error" for f in res.findings)
        # A build that fails its check never replaces a file that was fine (an existing file of the user's, or one
        # this task made that passed): the good file stays and the failed build is dropped.
        keep_old = existed and (broken or (res.status == "FAILED" and prior != "FAILED"))
        if not keep_old and not broken:
            os.replace(tmp, target)
    finally:
        shutil.rmtree(build, ignore_errors=True)

    # The document's text stays next to it: a later "add a chart / change the table" edits this text and converts
    # again, instead of rebuilding the document from memory (a PDF itself cannot be edited). A build that was not
    # written keeps its text as a draft, so the next attempt starts from it.
    src_rel = source
    if not src_rel:
        try:
            keep = target.parent / ".doc-sources" / (f"{target.name}.draft.md" if keep_old or broken else
                                                     f"{target.name}.md")
            keep.parent.mkdir(parents=True, exist_ok=True)
            keep.write_text(content, encoding="utf-8")
            src_rel = _rel(ctx, keep)
        except OSError:
            src_rel = ""
    problems = res.problems()
    why = "; ".join(problems)[:600] or res.status
    tries.append({"hash": digest, "status": res.status, "why": why, "sig": res.signature(),
                  "codes": sorted({f.code for f in res.findings})})
    verification = {**res.to_dict(), "committed": not (keep_old or broken)}
    verification["findings"] = verification["findings"][:12]
    if keep_old or broken:
        reason = "the generated file is broken" if broken else f"the new build is {res.status}"
        return ToolResult(False, f"Not written: {reason} - " + "; ".join(problems[:6]) + (
            f". The existing {rel} was kept unchanged" if existed else f". {rel} was not created") + (
            f". The text is saved as {src_rel}: fix it there (edit_file) and call make_doc source={src_rel} "
            f"path={rel} again" if src_rel else "") + ".",
            {"path": rel, "source": src_rel, "problems": problems, "verification": verification})

    ctx.files_changed.append(rel)
    ctx.doc_results[rel] = {"status": res.status, "why": why, "codes": verification["codes"], "source": src_rel}
    notes = [f"generated {rel} ({info.get('bytes', 0) // 1024} KB). Read back from the file: {res.summary()}. "
             f"Verification: {res.status}"]
    if kind != "xlsx":
        notes.append(f"{info.get('images', 0)} image(s)/chart(s) in it")
    if miss := info.get("missing_images"):
        # The document was written without them: the model must know, so it never tells the user they are there.
        notes.append(f"WARNING: {len(miss)} image(s) were NOT included (no such image file): {', '.join(miss)}. The "
                     "document has NO such picture: create it first (e.g. matplotlib plt.savefig('chart.png')), then "
                     "make_doc again; never claim an image that was not included")
    if soft_holes:
        notes.append(f"Note: {soft_holes[0]} looks like a placeholder; if it is not meant literally, replace it with "
                     "the real text")
    if counts := ctx.__dict__.get("app_counts"):
        from .sysinfo import count_claims
        if wrong := count_claims(content, counts):
            notes.append(f"WARNING: counts that differ from software_info's real numbers: {', '.join(wrong[:6])}. "
                         "Correct them in the source and run make_doc again (lists in software_info are cut; use "
                         "its counts)")
    if bad := unverified_figures(ctx, content):
        notes.append(f"WARNING: {len(bad)} figures appear in NO source read in this task: {', '.join(bad[:12])}. "
                     "Read the sources again and correct them, or say which values are your own calculation")
    if res.status == "FAILED":
        same = [t for t in tries[-3:] if t["sig"] == res.signature()]
        if len(tries) >= 3 and len(same) == 3:
            notes.append("REPAIR_LIMIT - the same findings came back 3 times (" + why[:300] + "): rebuilding again "
                         "will not fix them. Stop calling make_doc for this file and say plainly in the answer what "
                         "the document still lacks")
        elif all(not f.repairable for f in res.findings if f.severity == "error"):
            # Y1: what is wrong is the converter's, not the text's: never "fix the source".
            notes.append("CONVERTER ERROR - " + "; ".join(problems) + ". The source text is fine: do not rewrite it. "
                         "Say in the answer what the file lacks, or make the document in another format")
        else:
            notes.append("NOT AS ASKED - " + "; ".join(problems) + ". Fix the text (edit_file the source) and call "
                         "make_doc again with the same path; the answer must not call this document complete until then")
    elif res.status == "UNVERIFIED":
        notes.append("NOT VERIFIED - " + "; ".join(problems) + ". The answer must say what could not be checked")
    elif res.status == "PARTIAL":
        notes.append("Warnings - " + "; ".join(f.message for f in res.findings[:6]))
    if src_rel:
        notes.append(f"Source text: {src_rel} (to change the document: edit_file it, then make_doc source={src_rel} "
                     "with the same path)")
    return ToolResult(True, ". ".join(notes),
                      {"path": rel, "source": src_rel, "images": info.get("images", 0),
                       "words": res.facts.words if res.facts else None, "problems": problems,
                       "verification": verification,
                       **{k: v for k, v in info.items() if k in ("slides", "sheets", "engine")}})


MIN_DOC_WORDS = 12  # below this a pdf/docx/pptx/html "document" is a title or a scrap, not a document
SOURCE_FILE = re.compile(r"[\w./\\:-]+\.(?:md|markdown|html?|json|csv|txt)", re.I)


def _written_sources(ctx) -> str:
    """The text files this task wrote that could be the document's source (named, never used without being asked)."""
    files = [f for f in dict.fromkeys(ctx.files_changed or []) if SOURCE_FILE.fullmatch(str(f).replace("\\", "/"))]
    return (" Text files written in this task: " + ", ".join(files[-5:]) + " - pass the one with the document as "
            "source=.") if files else ""


@tool("doc_template", '<tool name="doc_template" action="create" id="brand_report" kinds="pdf,docx" colors="#123456,#0b1d2e,#eef3f8" layout="report" cover="hero" name="Brand Report" outline="Summary | Market | Plan"></tool>',
      "Document templates for make_doc (the user picks them in the chat; Template Creator makes new ones). A template "
      "is a full design, not only colours: a page layout, type, margins, letterhead / footer, logo, heading and table "
      "styles and your own CSS. action=list shows them. action=inspect reference=<file> (pdf, docx, pptx or an image) "
      "reads a reference in one step: palette, fonts, sizes, every text line with its zone (header / body / footer), "
      "alignment and position in mm, text margins, and it saves the page as a picture plus crops of its graphics "
      "(logos) in template_ref/ - look at the page picture with inspect_media to see the design. action=create saves "
      "the template: id (a-z, 0-9, _), kinds, colors (accent, dark, tint #rrggbb), layout (report = coloured cover | "
      "letter = official letter: letterhead with logo + header lines, centred title, date on the right, justified "
      "body, footer lines | memo | academic | magazine | invoice | resume | minimal), cover (for report: hero|band|"
      "minimal|dark|photo|split|editorial|corner), h2 (bar|number|underline|caps), table (solid|lines|soft), font "
      "(sans|serif), font_family (e.g. Times New Roman), margins in mm (top right bottom left), header (letterhead "
      "lines, | between), footer (footer lines on every page, | between), logo (an image file from the working folder, "
      "e.g. template_ref/x_graphic1.png), css (your own CSS for details the options cannot express; classes: .lh "
      "letterhead, .doc-title, .doc-date, .hero, main.doc, h2, table, .kpi), name, description, outline. Reproduce the "
      "reference as closely as these allow. action=preview id=<id> renders a sample page of a template to "
      "template_ref/<id>_preview.png - compare it with the reference picture (inspect_media) and create again with "
      "fixes if it differs. action=delete removes one the user made. Use it: make_doc template=<id>.",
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
