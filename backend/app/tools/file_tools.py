"""File tools: write_file, edit_file, read_file, read_document, list_dir, search_code, delete_file.

Split out of registry.py (round 2026-11-20). registry imports this module at its end and re-exports every name, so registry.X keeps working; import tools from registry, not from here."""
from __future__ import annotations
import asyncio
import hashlib
import json
import os
import re
import time
from pathlib import Path
from .. import policy

from ..verification.file_check import text_sha
from .registry import EMPTY_OK, PREVIEW_LIMIT, S, TEMP_NAME, ToolResult, _current_file_note, _path, _rel, _syntax_note, _text_of, app_placeholder, broken_chars_note, change_preview, clean_file_content, clip, content_from_args, garbled_path, gate, page_check, tool, unwrap_content_tag, with_charset  # noqa: F401
from .shell_tools import _did_you_mean
from . import langserver, ports, safe_io, undo

DOC_START = re.compile(r"(?i)\s*(<!doctype|<html\b|<\?php|<\?xml)")


def starts_over(old: str, new: str) -> bool:
    """`new` is the file written from its beginning again, not its next part: the same document opening (<!DOCTYPE,
    <html, <?php), the same first line, or its first lines found at the start of the file. A model told to continue
    after a break that rewrote everything was appended to the saved part: two documents in one file."""
    o, n = old.lstrip(), new.lstrip()
    if not o or not n:
        return False
    if DOC_START.match(n) and DOC_START.match(o):
        return True
    first = lambda s: next((ln.strip() for ln in s.splitlines() if ln.strip()), "")  # noqa: E731
    fo, fn = first(o), first(n)
    if len(fo) >= 12 and fo == fn:
        return True
    head = re.sub(r"\s+", "", n[:500])[:160]
    return len(head) >= 80 and head in re.sub(r"\s+", "", o[:4000])


def live_restore(ctx, target: Path) -> bool:
    """The side copy of a file that streamed in (continuity._live_write) is dropped: the finished call (or the saved
    part after a break) is written to the real path once, by the usual rules. The real file was never touched."""
    live = getattr(ctx, "live_files", None)
    if not live:
        return False
    key = str(Path(target).resolve())
    if key not in live:
        return False
    side = live.pop(key)
    try:
        Path(side).unlink(missing_ok=True)
    except (OSError, TypeError):
        pass
    return True


def shrink_guard(ctx, target: Path, rel: str, content: str) -> str:
    """The file guard: a file this task wrote (or saved after a break) is never cut down by a plain rewrite without
    the model seeing what it would lose. Weak models forgot what they had written and "wrote it again" from the top
    after a break: 80K of a page became the few K of the new start. The first such write is refused with the file's
    real end shown; written again (the model has seen it and means it), it goes through and the old version is
    kept in .aiiq/backups."""
    old = _text_of(target) or ""
    ours = rel in (getattr(ctx, "files_changed", None) or []) or rel in (getattr(ctx, "salvaged", None) or {})
    if not ours or len(old) < 2000 or len(content) >= len(old) * 0.6:
        return ""
    seen = getattr(ctx, "shrink_seen", None)
    if seen is None:
        seen = ctx.shrink_seen = {}
    if seen.get(rel):
        seen.pop(rel)
        return ""  # asked once already: a deliberate smaller version
    seen[rel] = True
    lines = old.count("\n") + 1
    return (f"Not written (file guard): {rel} already has {len(old)} characters ({lines} lines) written in this task; "
            f"this write would replace it with {len(content)} characters and lose about {len(old) - len(content)}. "
            f"You may have forgotten what is already there. The file ends with:\n...{old[-1200:]}\n\n"
            "- To add what is missing: write_file append=true with ONLY the part after that end.\n"
            "- To change a part: edit_file with that part.\n"
            "- Only if a shorter file is really intended: send this same write_file again (the old version is kept "
            "in .aiiq/backups).")


def trim_overlap(old: str, new: str) -> tuple[str, int]:
    """A continuation that begins by repeating the end of the file (the model re-sent its last lines): the repeated
    part is dropped. Returns (new without the overlap, characters dropped)."""
    tail = old[-4000:]
    probe = new[:40]  # an overlap shorter than this is not worth guessing
    if len(probe) < 40:
        return repair_seam(old, new), 0
    idx = tail.rfind(probe)
    while idx != -1:
        ov = tail[idx:]
        if new.startswith(ov):
            return repair_seam(old, new[len(ov):].lstrip("\n") if ov.endswith("\n") else new[len(ov):]), len(ov)
        idx = tail.rfind(probe, 0, idx)
    return repair_seam(old, new), 0


_ORPHAN_CLOSE = re.compile(r"^[^<\n]{0,60}</([a-zA-Z][\w-]*)>[ \t]*\n?")
_BLOCK_START = re.compile(r"\s*<(h[1-6]|section|article|p|div)\b", re.I)


def repair_seam(old: str, new: str) -> str:
    """The joint of a markup file continued after a break. Seen live (a PDF report's source): the part after the
    break began with "content</h2>" - a fragment of a tag that was never opened - and started the next section while
    the table before it was still open, so the document rendered with a stray word and a broken table. The fragment
    is dropped and the open table / list is closed before the new section."""
    if "<" not in old[-4000:] or not new:
        return new
    last = old.rstrip("\n").rsplit("\n", 1)[-1].lower()
    m = _ORPHAN_CLOSE.match(new)
    window = old[-8000:].lower()
    tag = m.group(1).lower() if m else ""
    # Only a fragment of a tag never opened: "</body>" closing the <body> opened 300 lines earlier is the real end
    # of the page and was dropped (the page then had no </body></html>).
    if m and f"<{tag}" not in last and len(re.findall(rf"<{tag}\b", window)) <= window.count(f"</{tag}>"):
        new = new[m.end():]
    if _BLOCK_START.match(new):
        t = old[-8000:].lower()
        closing = ""
        for inner, outer in (("tbody", "table"), ("ul", None), ("ol", None)):
            if t.count(f"<{inner}") > t.count(f"</{inner}>"):
                closing += f"</{inner}>"
            if outer and t.count(f"<{outer}") > t.count(f"</{outer}>"):
                closing += f"</{outer}>"
        if closing:
            new = closing + "\n" + new
    return new


GIVEN_TEST = re.compile(r"(^|/)(tests?|spec|__tests__)/|(^|/)test_[^/]+$|_test\.\w+$|\.(test|spec)\.\w+$", re.I)


def _born_here(ctx, target: Path) -> bool:
    """The file came to be after this chat began: `flutter create` or another command of the chat made it. Its template test was called
    "a test that came with the project, put it back" when the model replaced it with real ones (2026-12-26)."""
    from .. import db
    try:
        st = target.stat()
        born = getattr(st, "st_birthtime", None) or (st.st_ctime if os.name == "nt" else st.st_mtime)
        row = db.query("SELECT created FROM sessions WHERE id=?", ((getattr(ctx, "owner", "") or "").split(":")[0],))
        return bool(row) and born > float(row[0]["created"] or 0) > 0
    except Exception:  # noqa: BLE001
        return False


def _given_test_before(ctx, args) -> str:
    """R4: the path of a test file that was in the project before this task (or "" for anything else)."""
    try:
        target = _path(ctx, args["path"])
    except Exception:  # noqa: BLE001
        return ""
    rel = _rel(ctx, target)
    known = ctx.__dict__.setdefault("given_tests_changed", [])
    if not GIVEN_TEST.search(rel) or not target.is_file():
        return ""
    if undo.made_here(ctx, target) or _born_here(ctx, target):  # written in an earlier task of this chat: the model's own test, not a given one
        return ""
    return rel if rel in known or rel not in ctx.files_changed else ""


def _given_test_note(ctx, rel: str, res) -> None:
    """R4 (FINDINGS2 §A, 2026-12-11): 120B changed the given tests/test_shop.py in l5_feature_spec (twice, one check
    lost each time) and EVREN the given test_library.py, then said the tests pass. Nothing is blocked - a rename or a
    requested behaviour change may need it - but the result says the file was given, and the task's end lists it."""
    if not rel or not res.ok or (res.data or {}).get("changed") is False:
        return
    known = ctx.given_tests_changed
    first = rel not in known
    if first:
        known.append(rel)
        res.output += (f"\nNote: {rel} is a test file that came with the project (it was here before this task). "
                       "Keep this change only if the request asks for it (a rename across the project, a behaviour "
                       "the request changes). Otherwise put the test back and fix the code: a pass after changing a "
                       "given test does not show the code works.")


@tool("write_file", '<tool name="write_file" path="REL/PATH">full file content</tool>',
      "Create a file (parent folders are created). Always write the COMPLETE file content in ONE call, however large: every "
      "extra call is a full model round trip. A file that exists is changed with edit_file, and renamed or moved with run "
      "(mv OLD NEW): never write it out again. append=true only continues a file that was cut off.",
      {"path": S("File path relative to the working directory"), "content": S("Complete file content (or the next part with append)"),
       "append": {"type": "boolean", "description": "Add content to the end of the existing file (large files in parts)"}},
      main="content", required=("path", "content"))
async def write_file(ctx, args, body):
    if args.get("path") and _path(ctx, args["path"]).is_dir():
        return ToolResult(False, "Expected a file path, got a folder.")
    given = _given_test_before(ctx, args) if str((args or {}).get("path") or "").strip() else ""
    before = _text_before(ctx, args)
    res = await _write_file_outer(ctx, args, body)
    _given_test_note(ctx, given, res)
    _bool_fields_note(ctx, args, before, res)
    if res.ok and getattr(ctx, "local_origin", False) and Path(str((res.data or {}).get("path") or "")).suffix.lower() in PROGRAMS:
        # A fact in the result, no extra turn: glm4.7-flash wrote kdv.py, ran nothing and reported "it was run" (2 of 3
        # runs, 2026-12-22).
        res.output += "\nIt has not been run."
    return res


PROGRAMS = {".py", ".js", ".mjs", ".cjs", ".ts", ".php", ".rb", ".pl", ".sh", ".ps1", ".bat"}


def _text_before(ctx, args) -> str | None:
    """The text of a Python file before a write/edit (None when it is not an existing .py file)."""
    try:
        target = _path(ctx, str((args or {}).get("path") or ""))
    except Exception:  # noqa: BLE001
        return None
    if target.suffix != ".py" or not target.is_file():
        return None
    return _text_of(target)


_BOOL_KEY = re.compile(r"""["'](\w+)["']\s*:\s*(?:True|False|bool\()""")


def _bool_fields_note(ctx, args, before: str | None, res) -> None:
    """M1 (FINDINGS2 §A, 2026-12-11): 550B moved library/storage.py from JSON to SQLite and returned `dict(row)`:
    `borrowed` came back as 0/1 instead of True/False in 5 of 7 runs, the API's type changed and a hidden test failed.
    General, certain rule: SQLite has no boolean type, so fields the old version returned as booleans come back as
    integers unless converted. Said once per file, only when the new version reads from sqlite3 and no longer
    converts those fields with bool()."""
    if not before or not res.ok or (res.data or {}).get("changed") is False:
        return
    try:
        after = _text_of(_path(ctx, str(args.get("path") or ""))) or ""
    except Exception:  # noqa: BLE001
        return
    if "sqlite3" not in after or "sqlite3" in before:
        return
    lost = [k for k in dict.fromkeys(_BOOL_KEY.findall(before))
            if not re.search(rf"""bool\([^)\n]*["']{k}["']|["']{k}["']\s*:\s*(?:bool\(|True|False)""", after)]
    noted = ctx.__dict__.setdefault("bool_field_notes", set())
    rel = str(args.get("path") or "")
    if not lost or rel in noted:
        return
    noted.add(rel)
    res.output += (f"\nNote: SQLite has no boolean type: {', '.join(lost)} came back as True/False from the old "
                   f"version of {rel}, and read from sqlite3 they are 0/1. Convert them with bool() where the rows "
                   "become the returned values, so callers get the same types as before.")


async def _write_file_outer(ctx, args, body):
    guessed = ""
    if not (body or "").strip():
        # The text came under another name (file_content, code, text, an attribute...): any model, any provider.
        args, body = content_from_args(args)
    body = unwrap_content_tag(body or "")
    from .runaway import degenerate
    if why := degenerate(body):  # a runaway that arrived whole (providers that do not stream arguments)
        return ToolResult(False, f"Not written: {why}. The file on disk is unchanged. Write it again without that "
                                 "part (or with append=true from the last good line).", {"path": args.get("path")})
    if not str(args.get("path") or "").strip() and str(args.get("append", "")).lower() in ("true", "1", "yes") \
            and ctx.files_changed and body.strip():
        # A weak model continued a file in parts and left out the path of the next part (seen live: minutes of
        # admin.js content refused for "missing path"). An append can only mean the file being written: the latest one.
        from .verify import is_binary_name
        candidates = {str(f) for f in ctx.files_changed if not is_binary_name(Path(str(f)))}
        if len(candidates) != 1:
            return ToolResult(False, "Several files changed. Supply the exact path to append to.")
        guessed = candidates.pop()
        if guessed:
            args = {**args, "path": guessed}
    try:
        lock = safe_io.lock_for(_path(ctx, args["path"]))
    except Exception:  # noqa: BLE001 - a bad path is reported by _write_file itself
        lock = None
    if lock is None:
        res = await _write_file(ctx, args, body)
    else:
        async with lock:  # one writer per file at a time (team members, parallel calls)
            try:
                res = await _write_file(ctx, args, body)
            except safe_io.WriteError as e:
                res = ToolResult(False, f"Not written: {e}. Try again.")
    if guessed and res.ok:
        res.output = (f"(path was missing; appended to {guessed}, the file you were writing - always give path) "
                      + res.output)
    if res.ok and (res.data or {}).get("changed") is not False:
        res.output += source_changed(ctx, (res.data or {}).get("path") or args.get("path") or "")
    return res


def source_changed(ctx, rel: str) -> str:
    """A document's source text was written or edited: the document no longer matches it until make_doc runs
    again. Its verdict becomes STALE (the status block and working memory show it) and the result says so - the
    model edited docs/.doc-sources/report.docx.md and reported the .docx changed, which it was not."""
    if not rel:
        return ""
    try:
        key = str(_path(ctx, rel).resolve()).lower()
    except Exception:  # noqa: BLE001
        return ""
    docs = []
    for doc, r in (getattr(ctx, "doc_results", None) or {}).items():
        src = r.get("source") or ""
        try:
            same = bool(src) and str(_path(ctx, src).resolve()).lower() == key
        except Exception:  # noqa: BLE001
            same = False
        if same:
            r["status"], r["why"] = "STALE", f"its source {src} changed after it was built"
            docs.append((doc, src))
    m = re.search(r"(?:^|[\\/])\.doc-sources[\\/](.+?\.(?:pdf|docx|pptx|xlsx|html))(?:\.draft)?\.md$", rel, re.I)
    if m and not docs:  # the source of a document from an earlier task
        doc = str(Path(rel).parent.parent / m.group(1)).replace("\\", "/")
        try:
            made = _path(ctx, doc).is_file()  # the text of a document that is still to be made is not out of date
        except Exception:  # noqa: BLE001
            made = False
        if made:
            docs.append((doc.lstrip("./") if doc.startswith("./") else doc, rel))
    if not docs:
        return ""
    return "\n[App note: " + "; ".join(f"{d} was built from this text and is now out of date - run make_doc "
                                       f"source={s} path={d} to rebuild it" for d, s in docs[:4]) + ".]"


async def _commit_stage(ctx, target: Path, rel: str, stage: dict, content: str, op: dict, existed: bool):
    """The continuation of a cut write (see tools/staging.py): the file becomes base + saved part + this part in one
    atomic, verified write. None = not a continuation (the model started the file over): the stage is dropped and the
    write goes on as usual."""
    from . import staging
    saved = stage.get("text") or ""
    if starts_over(saved, content) or (stage.get("mode") != "new" and existed
                                       and starts_over(_text_of(target) or "", content)):
        staging.drop(ctx.root, rel)  # a complete new version: the cut part is no longer needed
        return None
    if not staging.valid(stage, target):
        staging.drop(ctx.root, rel)
        return ToolResult(False, f"Not written: {rel} was changed after your cut-off part was saved, so joining them "
                                 f"would mix two versions. {rel} is as it is now on disk ({target.stat().st_size if existed else 0} "
                                 "bytes): read its end and add what is missing with write_file append=true, or change it "
                                 "with edit_file.", {"path": rel})
    if msg := await gate(ctx, op, policy.decide_file_write(target, ctx.root, ctx.mode)):
        return ToolResult(False, msg)
    head = saved
    if stage.get("mode") == "append" and existed:
        old = target.read_bytes().decode("utf-8", errors="replace")
        head = old + ("" if not old or old.endswith("\n") or not saved else "\n") + saved
    rest = trim_overlap(head, content)[0]  # the whole text before it is the context (tags opened in the base)
    joined = head + ("" if not head or head.endswith("\n") or rest.startswith("\n") else "\n") + rest
    async with langserver.watch(ctx, target, joined) as uses:
        undo.before(ctx, target)
        safe_io.wrote(ctx, target, safe_io.atomic_write_text(target, joined))
        undo.after(ctx, target)
    staging.drop(ctx.root, rel)
    ctx.files_changed.append(rel)
    note = await _syntax_note(target) + uses.note + broken_chars_note(rest)
    return ToolResult(True, f"{'updated' if existed else 'created'} {rel}: your saved part ({len(saved)} chars) and "
                            f"this continuation ({len(rest)} chars) were joined into the file, now {len(joined)} chars."
                            + note, {"path": rel, "language": target.suffix.lstrip("."), "created": not existed,
                                     "added": joined.count("\n") + 1, "removed": 0})


async def _write_file(ctx, args, body):
    target = _path(ctx, args["path"])
    live_restore(ctx, target)  # what streamed in live is replaced by this finished call
    from .verify import is_binary_name, text_into_binary
    if is_binary_name(target):  # an .mp4/.png/.pdf/.docx made of text is a fake file with the right name
        if target.suffix.lower() in (".jpg", ".jpeg", ".png", ".webp", ".gif", ".bmp"):
            # The system's rule (SYSTEM_CONTRACT 3): pictures come from the picture tools only. The exact call is
            # shown; nothing is guessed or written for the model.
            folder = str(Path(args["path"]).parent).replace("\\", "/")
            subject = " ".join(w for w in re.split(r"[^A-Za-z]+", target.stem) if len(w) > 1) or "the page's subject"
            return ToolResult(False, f"Refused: {args['path']} is an image and write_file only writes text. Draw it "
                                     f"yourself as an .svg file (write_file), or where a photo is wanted: stock_photo query=\"{subject}, ...\" folder=\""
                                     f"{folder if folder != '.' else 'images'}\" count=N (real photos, several subjects "
                                     "in ONE call), or generate_image for a new picture. Then use the paths it returns.")
        return ToolResult(False, text_into_binary(target))
    op = {"tool": "write_file", "path": str(target), "sha": hashlib.sha256(body.encode()).hexdigest()[:16]}
    from .editing import MARKER_LINE, collapse_repeats
    if (msg := app_placeholder(body, args["path"])) and target.is_file() and "\n" not in body.strip() \
            and len(body.strip()) < 400:
        # Only the note, nothing else, for a file that exists: the model meant "leave it as it is" (it re-sent its own
        # shortened earlier call). Nothing is written and nothing failed, so it does not loop on the refusal.
        size = target.stat().st_size
        return ToolResult(True, f"{args['path']} left unchanged ({size} bytes on disk): that line was the app's note "
                                "for your earlier write, not content. Change the file with edit_file if it needs it.", {"changed": False})
    if msg:
        # What is really there goes with the refusal (told only to "read_file it", weak models copied the note
        # again and again): the file as it is now, or - a new file - that there is nothing to copy from.
        if target.is_file():
            msg += _current_file_note(target.read_bytes().decode("utf-8", errors="replace"), args["path"]).replace(
                "copy SEARCH text exactly from here", "this is on disk now; keep what is right, change with edit_file")
        else:
            msg += (f"\n{args['path']} does not exist yet: there is no earlier text to copy. Write its complete real "
                    "content now (the working memory lists the names other files expect from it).")
        return ToolResult(False, msg)
    if msg := garbled_path(args["path"]):
        return ToolResult(False, msg)
    # F1 (benchmark 2026-12-10): a model's own call dialect left at the end of the content ('</parameter>' and
    # '<parameter>cwd ...</parameter>' blocks) - also through a native call's content field - is never written.
    from ..agents.stream_parser import strip_param_tail
    cleaned, tail = strip_param_tail(body)
    tag_note = ""
    if cleaned != body:
        body = cleaned
        tag_note = (" Note: call markup at the end of your content (" + (", ".join(sorted(tail)) or "</parameter>")
                    + ") was not written - it is not part of the file.")
    appending = str(args.get("append", "")).lower() in ("true", "1", "yes")
    if not body.strip() and not appending and target.name not in EMPTY_OK:
        # 0-byte placeholders (app-core-utils.txt, cart-icon-content.txt) were left in the project: a call whose
        # content went into an attribute or got lost. Nothing is created; the model sends the real content.
        # An existing file is never emptied this way either (benchmark: storage.py became 0 bytes, reported as done).
        kept = (f" {args['path']} was NOT changed (it still has {target.stat().st_size} bytes)."
                if target.is_file() else "")
        return ToolResult(False, f"Not written: the content for {args['path']} is empty.{kept} Put the complete file "
                                 "text in the content argument (native call: \"content\"; text call: between the tags "
                                 "<tool name=\"write_file\" path=\"...\">TEXT</tool>), not into an attribute; if the "
                                 "file is not needed, do not create it.")
    if len(MARKER_LINE.findall(body)) >= 2:
        return ToolResult(False, "Not written: the content holds SEARCH/REPLACE (=======) markers. To change part of "
                                 "an existing file use edit_file; write_file takes the final file text only.")
    content, looped = collapse_repeats(clean_file_content(body, str(args.get("path") or "").lower().endswith((".md", ".markdown", ".mdx"))))
    content = with_charset(target, content)
    loop_note = (f" Warning: your content repeated the same block {looped} more times (a generation loop); it was "
                 "written once. Read the end of the file and continue it properly - never repeat a block.") if looped else ""
    existed = target.exists()
    salvaged = getattr(ctx, "salvaged", None) or {}
    rel0 = _rel(ctx, target)
    from . import staging
    if (stage := staging.load(ctx.root, rel0)) is not None:
        done = await _commit_stage(ctx, target, rel0, stage, content, op, existed)
        salvaged.pop(rel0, None)
        if done is not None:
            return done
    restart_note = ""
    if rel0 in salvaged and existed and str(args.get("append", "")).lower() not in ("true", "1", "yes"):
        salvaged.pop(rel0)
        if not starts_over(_text_of(target) or "", content):
            # The continuation of a file whose first part was saved after a dropped connection, sent as a plain
            # write: it goes after the saved part instead of replacing it.
            args = {**args, "append": "true"}
    elif rel0 in salvaged:
        salvaged.pop(rel0)  # continued the right way (append=true): later plain writes are ordinary again
    if str(args.get("append", "")).lower() in ("true", "1", "yes") and existed:
        old = target.read_bytes().decode("utf-8", errors="replace")
        if starts_over(old, content):
            # "Continuing" with the whole file from its first line again: appended, it became two documents in one
            # (two <!DOCTYPE html>, a broken page). It replaces the file instead.
            args = {k: v for k, v in args.items() if k != "append"}
            restart_note = (" Note: this content started the file from its beginning again, so it REPLACED the file "
                            "instead of being appended (two copies would have broken it). If it is only the first "
                            "part, continue with write_file append=true from its end - never start over.")
    if existed and str(args.get("append", "")).lower() not in ("true", "1", "yes") and target.is_file() \
            and (_text_of(target) or "").replace("\r\n", "\n") == content.replace("\r\n", "\n"):
        # The same text again: nothing to write. Reported as "written" three times in a row, the model never saw it was
        # repeating itself (guidexy_raporu.html, 2026-12-09). Counted as a repeat of the same call.
        same = ctx.__dict__.setdefault("same_writes", {})
        same[rel0] = same.get(rel0, 0) + 1
        return ToolResult(True, f"{rel0} is unchanged: it already holds exactly this content (sent {same[rel0] + 1} "
                                "times). Do not write it again; go on with the next step or answer.",
                          {"path": rel0, "changed": False, "repeat": same[rel0]})
    if existed and str(args.get("append", "")).lower() not in ("true", "1", "yes") and rel0 not in ctx.files_changed \
            and rel0 not in getattr(ctx, "own_files", ()):  # own_files: written by an earlier MCP call of this conversation
        # R3 (FINDINGS2 §A, 2026-12-11): EVREN's first step in l3_migrate_storage was write_file library/storage.py
        # over the given file it never read; it invented another API, the given tests failed and it edited them to
        # fit. A file that was here before this task and whose content has not been read in it is refused once, with
        # its outline; the same write sent again goes through (a deliberate replacement is never blocked twice).
        old_text = _text_of(target) or ""
        key = str(target.resolve())
        seen = any(k.split("#")[0] == key for k in (getattr(ctx, "read_seen", None) or {}))
        # Written in an earlier task of this chat and still in front of the model as it is on disk: it knows the file.
        # (gemma4-26b rewrote its own 21 lines, was refused, and lost 70 s: 2026-12-22)
        seen = seen or bool((view := getattr(ctx, "in_view", None)) and view(old_text))
        tried = ctx.__dict__.setdefault("unread_refused", set())
        n = old_text.count("\n") + 1
        if old_text.strip() and not seen and safe_io.made_by_command(ctx, target):
            # index.js of a project the model had created with npx a minute before: refused, read, edited - three
            # requests and a red error for a file nobody had written (2026-12-25)
            loop_note += (f" It replaced the {n}-line version a command of this task had made"
                          + (f", which held:\n{old_text.strip()}" if len(old_text) <= 1500 else "."))
        elif old_text.strip() and not seen and rel0 not in tried:
            tried.add(rel0)
            # The app reads it for the model at once. "Read it first" cost a request of its own and showed the user an
            # error each time, for something the model could not know (the user, 2026-12-25).
            room = min(getattr(ctx, "read_limit", 20000) or 20000, 16000)
            why = ("was read earlier in this task, but its text is no longer in front of you"
                   if key in ctx.__dict__.get("read_gone", ()) else "was here before and you had not read it")
            if len(old_text) <= room:
                st = target.stat()
                ctx.read_seen[key] = (st.st_mtime_ns, st.st_size)
                safe_io.note_seen(ctx, target)
                now = f"This is what it holds now:\n{old_text}\n[end of {rel0}]\n"
            else:
                from .registry import file_outline
                now = (file_outline(old_text, rel0) or "") + "\nIts beginning:\n" + old_text[:room // 3] + "\n[...]\n"
            return ToolResult(False, f"{rel0} exists already ({n} lines) and {why}, so your version is not on the disk yet. {now}"
                              "Change what you need with edit_file, or send write_file again with everything that must stay in "
                              "it (names, functions, data the rest of the project uses): it will be written.",
                              {"path": rel0, "unread_refused": True, "content": old_text[:20000]})
    if existed and str(args.get("append", "")).lower() not in ("true", "1", "yes"):
        prior = getattr(ctx, "seen_sha", {}).get(safe_io.key(target))
        if prior and prior != safe_io.sha_file(target) and not safe_io.stale_overwrite(ctx, target):
            return ToolResult(False, "File changed after your last read. Read again or apply a narrow edit_file patch.")
        if msg := safe_io.stale_overwrite(ctx, target):
            # Refused until this agent reads the new version (read_file notes it). Never a dead end: a file too big to
            # read whole goes through on the third try (its earlier version is kept in the backups below).
            tries = getattr(ctx, "stale_tries", None)
            if tries is None:
                tries = ctx.stale_tries = {}
            tries[rel0] = tries.get(rel0, 0) + 1
            if tries[rel0] <= 2:
                return ToolResult(False, msg)
        if msg := shrink_guard(ctx, target, rel0, content):
            return ToolResult(False, msg)
    if str(args.get("append", "")).lower() in ("true", "1", "yes") and existed:
        if msg := await gate(ctx, {**op, "tool": "write_file"}, policy.decide_file_write(target, ctx.root, ctx.mode)):
            return ToolResult(False, msg)
        old = target.read_bytes().decode("utf-8", errors="replace")
        content, overlap = trim_overlap(old, content)
        if overlap:
            loop_note += (f" Note: the first {overlap} characters you sent repeated the end of the file; they were "
                          "added once.")
        joined = old + ("" if not old or old.endswith("\n") or content.startswith("\n") else "\n") + content
        # A loop across appends (the same block sent again and again after the file's end) is caught on the whole.
        joined, looped2 = collapse_repeats(joined)
        if looped2 and not looped:
            loop_note = (f" Warning: the appended part repeated a block already in the file ({looped2} times); it is "
                         "kept once. Read the end of the file and continue with what is really missing.")
        async with langserver.watch(ctx, target, joined) as uses:
            undo.before(ctx, target)
            safe_io.wrote(ctx, target, safe_io.atomic_write_text(target, joined))
            undo.after(ctx, target)
        rel = _rel(ctx, target)
        ctx.files_changed.append(rel)
        added = content.count("\n") + (0 if content.endswith("\n") else 1)
        diff = "@@ appended @@\n" + "\n".join("+" + line for line in content.splitlines()[:4000])
        loop_note += broken_chars_note(content) + uses.note
        # The joined file is checked too: appends skipped the check, so a file finished in parts with a broken
        # seam was reported done (and an earlier recorded error was cleared by the append).
        if syn := await _syntax_note(target):
            loop_note += syn.replace(
                "this file does not parse; fix it now with edit_file before anything else:",
                "after this append the whole file does not parse yet. If more parts follow, continue with append=true; "
                "otherwise fix it with edit_file:", 1)
        return ToolResult(True, f"appended {len(content)} chars to {rel} (now {len(joined)} chars).{loop_note}",
                          {"path": rel, "language": target.suffix.lstrip("."), "created": False,
                           "sha": text_sha(joined),
                           "added": added, "removed": 0, "diff": diff[:PREVIEW_LIMIT]})
    preview = lambda: change_preview("overwrite" if existed else "new", _text_of(target) if existed else None,  # noqa: E731
                                     content, _rel(ctx, target))
    rel = _rel(ctx, target)
    if existed and _text_of(target) == content:
        # The same file again with the same content (a model re-creating what it already wrote): nothing to do.
        return ToolResult(True, f"{rel} already has exactly this content; nothing was written. Do not write it again: "
                                "continue with the next step.", {"path": rel, "changed": False})
    again = existed and rel in ctx.files_changed
    if msg := await gate(ctx, op, policy.decide_file_write(target, ctx.root, ctx.mode), preview):
        return ToolResult(False, msg)
    # This write's own line changes (like an edit's), so the review card can add up every operation of the task.
    try:
        change = await asyncio.to_thread(change_preview, "overwrite" if existed else "new",
                                         _text_of(target) if existed else None, content, rel)
    except Exception:
        change = {}
    target.parent.mkdir(parents=True, exist_ok=True)
    unread_rewrite = ""
    if existed and again and len(old_again := _text_of(target) or "") > 1500:
        # A file of this task written again in full: its previous version is kept too (the guard lets a deliberate
        # shorter version through; nothing written is ever lost without a copy).
        try:
            bdir = (ctx.session_dir or ctx.root / ".aiiq") / "backups"
            bdir.mkdir(parents=True, exist_ok=True)
            (bdir / f"{rel.replace('/', '__')}.{time.strftime('%Y%m%d-%H%M%S')}").write_text(old_again, encoding="utf-8")
        except OSError:
            pass
    if existed and not again:
        old_text = _text_of(target) or ""
        was_read = any(k.split("#")[0] == str(target.resolve()) for k in getattr(ctx, "read_seen", {}))
        old_lines = old_text.count("\n") + 1
        gone = int(change.get("removed") or 0)
        if len(old_text) > 1500:
            # The earlier version of a file this task did not write is kept, so a full rewrite never loses work.
            try:
                bdir = (ctx.session_dir or ctx.root / ".aiiq") / "backups"
                bdir.mkdir(parents=True, exist_ok=True)
                bpath = bdir / f"{rel.replace('/', '__')}.{time.strftime('%Y%m%d-%H%M%S')}"
                bpath.write_text(old_text, encoding="utf-8")
            except OSError:
                bpath = None
            if not was_read and gone > old_lines * 0.5:
                unread_rewrite = (f" Note: {rel} was replaced without reading it in this task and {gone} of its "
                                  f"{old_lines} lines are gone. Check that no feature of the old version was lost "
                                  "(forms, routes, data, scripts)" + (f"; the old version is kept at {bpath}" if bpath
                                                                      else "") + ".")
    async with langserver.watch(ctx, target, content) as uses:
        undo.before(ctx, target)
        safe_io.wrote(ctx, target, safe_io.atomic_write_text(target, content))
        undo.after(ctx, target)
    ctx.files_changed.append(rel)
    note = restart_note or ("" if again else unread_rewrite)
    if js := await page_check(ctx, target):
        note += "\n" + js
    note += await _syntax_note(target) + uses.note + broken_chars_note(content)
    if not existed and TEMP_NAME.search(target.name):
        # AndroidManifest.xml.tmp, themes.xml.tmpbad, tmp2.txt were written and deleted again in one task: two extra
        # calls each, and a project with stray files when the task broke off.
        note += (f"\nNote: {rel} looks like a temporary copy. Write the real file directly (edit_file for a change) "
                 "and delete this one with delete_file when you no longer need it - never leave it in the project.")
    return ToolResult(True, f"{'updated' if existed else 'created'} {rel} ({len(content)} chars).{tag_note}{note}{loop_note}{ports.setting_note(content)}",
                      {"path": rel, "language": target.suffix.lstrip("."), "created": not existed,
                       "sha": text_sha(content),
                       **({"diff": change["diff"], "added": change["added"], "removed": change["removed"]}
                          if change.get("diff") is not None and "added" in change else {})})


def missing_divider_pair(body: str, text: str) -> list[tuple[str, str]]:
    """Y10 (2026-12-09): ONE SEARCH/REPLACE block whose '=======' line was left out. The old text is the longest
    run of its first lines that is really in the file; the lines after it are the new text. Models sent the same
    broken block again and again after "no ======= line"."""
    from .editing import _CLOSE, _DIV, _OPEN
    rows = body.replace("\r\n", "\n").split("\n")
    opens = [i for i, r in enumerate(rows) if _OPEN.match(r)]
    if len(opens) != 1 or any(_DIV.match(r) for r in rows):
        return []
    start = opens[0] + 1
    end = next((i for i in range(start, len(rows)) if _CLOSE.match(rows[i])), len(rows))
    lines = rows[start:end]
    while lines and not lines[-1].strip():
        lines = lines[:-1]
    if len(lines) < 2:
        return []
    if "\n".join(lines) in text:
        # F2 (benchmark 2026-12-10): every line of the block is in the file as it is - only the SEARCH half was sent.
        # Guessed as old + new it replaced N-1 lines with the last one ("+1 -5 lines", a def line gone, the file broken).
        return []
    from .editing import _defs
    for k in range(len(lines) - 1, 0, -1):
        old = "\n".join(lines[:k])
        if old.strip() and text.count(old) == 1:
            new = "\n".join(lines[k:])
            if "\n".join(lines[:k + 1]) in text and k + 1 < len(lines):
                continue  # the next line is in the file too: the split is further down
            if any(name not in _defs(new) for name in _defs(old)):
                # The guess would drop a definition the old text had (def find_user removed, l4_security_fix): the
                # block is not an old/new pair; nothing is guessed.
                return []
            return [(old, new)]
    return []


def _parse_error(suffix: str, text: str) -> tuple[int, str] | None:
    """(line, message) when text of this kind does not parse; None when it does or no in-memory checker exists."""
    suffix = suffix.lower()
    if suffix in (".py", ".pyw"):
        import warnings
        try:
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                compile(text, "<edit>", "exec", dont_inherit=True)
        except SyntaxError as e:
            return int(e.lineno or 1), str(e.msg or "syntax error")
        except (ValueError, MemoryError, RecursionError):
            return None
        return None
    if suffix == ".json":
        try:
            json.loads(text) if text.strip() else None
        except ValueError as e:
            return int(getattr(e, "lineno", 1) or 1), str(getattr(e, "msg", e))
    return None


def broken_files(root: Path, files) -> list[tuple[str, int, str]]:
    """F10: the Python files of this task that do not compile now: (path, line, message). Certain and actionable (an
    answer said "all tests pass" over a users.py that did not compile). Not JSON: tsconfig-style files hold comments."""
    out = []
    for f in dict.fromkeys(str(x) for x in (files or [])):
        p = Path(f) if Path(f).is_absolute() else root / f
        if p.suffix.lower() not in (".py", ".pyw") or not p.is_file():
            continue
        try:
            if (err := _parse_error(p.suffix, p.read_text(encoding="utf-8", errors="replace"))):
                out.append((f.replace("\\", "/"), *err))
        except OSError:
            continue
    return out


def breaks_syntax(suffix: str, before: str, after: str) -> tuple[int, str] | None:
    """The parse error an edit brings in: only when the file parsed before (a file already broken may be fixed in
    steps)."""
    if _parse_error(suffix, before) is not None:
        return None
    return _parse_error(suffix, after)


def one_open(body: str) -> bool:
    """One '<<<<<<< SEARCH' line and no '=======' anywhere: only the old half stands here."""
    from .editing import _DIV, _OPEN
    rows = body.replace("\r\n", "\n").split("\n")
    return sum(bool(_OPEN.match(r)) for r in rows) == 1 and not any(_DIV.match(r) for r in rows)


def half_block(body: str, text: str) -> bool:
    """A block with '<<<<<<< SEARCH' and old lines that are all in the file, and nothing else: the new text is missing."""
    from .editing import _CLOSE, _DIV, _OPEN
    rows = body.replace("\r\n", "\n").split("\n")
    opens = [i for i, r in enumerate(rows) if _OPEN.match(r)]
    if len(opens) != 1 or any(_DIV.match(r) for r in rows):
        return False
    lines = [r for r in rows[opens[0] + 1:] if not _CLOSE.match(r)]
    while lines and not lines[-1].strip():
        lines = lines[:-1]
    return bool(lines) and "\n".join(lines) in text


@tool("edit_file",'<tool name="edit_file" path="REL/PATH">\n<<<<<<< SEARCH\nexact lines from the file\n=======\nnew lines\n'
      '>>>>>>> REPLACE\n</tool>',
      "Change part of an existing file: replace an exact snippet (copied from the file, a few lines that occur "
      "once) with new text. All changes to one file go into ONE call: edits=[{old, new}, ...], or several SEARCH/REPLACE "
      "blocks one after another. write_file is only for new files or complete rewrites.",
      {"path": S("File path relative to the working directory"),
       "old": S("Exact text to replace, copied from the file (a few lines that occur once)"),
       "new": S("Replacement text (empty to delete the snippet)"),
       "replace_all": {"type": "boolean", "description": "Replace every occurrence instead of exactly one"},
       "edits": {"type": "array", "description": "Two or more changes in this file, instead of old and new: applied one after another",
                 "items": {"type": "object", "properties": {"old": S("Exact text to replace, copied from the file"), "new": S("Its replacement")}, "required": ["old", "new"]}}},
      main="edits", required=("path",))
async def edit_file(ctx, args, body):
    given = _given_test_before(ctx, args)
    before = _text_before(ctx, args)
    res = await _edit_file_outer(ctx, args, body)
    _given_test_note(ctx, given, res)
    _bool_fields_note(ctx, args, before, res)
    return res


async def _edit_file_outer(ctx, args, body):
    try:
        lock = safe_io.lock_for(_path(ctx, args["path"]))
    except Exception:  # noqa: BLE001
        return await _edit_file(ctx, args, body)
    async with lock:  # the SEARCH/REPLACE applies to the file as it is now, with no other writer in between
        try:
            res = await _edit_file(ctx, args, body)
        except safe_io.WriteError as e:
            return ToolResult(False, f"Not saved: {e}. Try again.")
    if res.ok and (res.data or {}).get("changed") is not False:
        res.output += source_changed(ctx, (res.data or {}).get("path") or args.get("path") or "")
    return res


def _regions(patch: str, text: str, rows_max: int = 70) -> str:
    """The changed parts of a file as they are now, with line numbers (Sorun 49: a 567-line file was read whole after
    each of ten small edits only to see the result)."""
    rows = text.split("\n")
    out, used = [], 0
    for m in re.finditer(r"^@@ -\d+(?:,\d+)? \+(\d+)(?:,(\d+))? @@", patch, re.M):
        a = max(1, int(m.group(1)))
        b = min(len(rows), a + max(1, int(m.group(2) or 1)) - 1)
        b = min(b, a + rows_max - used - 1)
        if b < a:
            out.append("... (more changed lines; read them by range if needed)")
            break
        used += b - a + 1
        shown = [f"{i:5d} | {rows[i - 1][:240]}" for i in range(a, b + 1)]
        if len(shown) > 20:  # a long new block is what the call just wrote: its seams are what may be wrong
            shown[8:-8] = [f"      ... ({len(shown) - 16} lines, as you wrote them)"]
        out.append(f"lines {a}-{b} now:\n" + "\n".join(shown))
    if not out:
        return ""
    return ("\n".join(out) + f"\n({len(rows)} lines in the file; the rest is unchanged - no need to read it again. The "
            "numbers and | are not part of the file.)")


def _left_over(pairs: list, text: str, limit: int = 6) -> str:
    """For an edit that changed nothing: the lines that still hold a name the edit meant to replace. A model renaming
    `p.price` sent the already-applied line five times while another line of the file still had the old name
    (night run 2026-12-08); pointing at the remaining lines breaks that loop. Names, not words: identifiers only."""
    ident = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")
    gone: list[str] = []
    for old, new in pairs:
        kept = set(ident.findall(new or ""))
        gone += [w for w in dict.fromkeys(ident.findall(old or "")) if w not in kept and len(w) > 2 and w not in gone]
    if not gone:
        return ""
    rx = re.compile(r"(?<![A-Za-z0-9_])(?:" + "|".join(map(re.escape, gone)) + r")(?![A-Za-z0-9_])")
    hits = [f"{i}: {line.strip()[:160]}" for i, line in enumerate(text.split("\n"), 1) if rx.search(line)]
    if not hits:
        return ""
    return (f"\nThe old name ({', '.join(gone[:4])}) is still used on these lines of this file - edit THESE, not the "
            "line already changed:\n" + "\n".join(hits[:limit]) + (f"\n... {len(hits) - limit} more" if len(hits) > limit else ""))


async def _edit_file(ctx, args, body):
    from . import ports
    from .editing import EditError, apply_edit, diff, parse_blocks
    target = _path(ctx, args["path"])
    if not target.is_file():
        if target.is_dir():
            return ToolResult(False, f"Cannot edit {args['path']}: it is a folder. Name the file inside it (list_dir shows them).")
        return ToolResult(False, f"Cannot edit {args['path']}: no file at that path"
                          + _did_you_mean(ctx, target.name),
                          {"code": "not_a_file", "path": args["path"], "changed": False})
    from .verify import is_binary_name, kind as file_kind
    if is_binary_name(target):
        # A .docx / .pdf / .xlsx / .pptx (or a picture, a video) is not text: a SEARCH/REPLACE on its bytes never
        # matches, and "the whole new text" written over it turned a Word file into plain text with a .docx name.
        src = target.parent / ".doc-sources" / f"{target.name}.md"
        how = (f"edit its source text {_rel(ctx, src)} with edit_file, then make_doc source={_rel(ctx, src)} "
               f"path={args['path']}" if src.is_file() else
               f"read it with read_document, write the whole new text, then make_doc path={args['path']}")
        return ToolResult(False, f"Not edited: {args['path']} is a binary file, not text - edit_file would only break "
                                 "it. " + (f"To change the document: {how}." if file_kind(target) == "office" else
                                           "Produce a new version with the tool for its format."),
                          {"path": args["path"]})
    if msg := app_placeholder(body + "\n" + json.dumps(args, ensure_ascii=False), args["path"], whole=False):
        # The real text goes with the refusal: told to "read_file it", a weak model read it and still copied the
        # shortened form from its memory, three times in a row.
        return ToolResult(False, msg + _current_file_note(target.read_bytes().decode("utf-8", errors="replace"), args["path"]))
    from .editing import LIST_KEYS, NEW_KEYS, OLD_KEYS, blocks_body, norm_key, pick
    # old/new under any of the names and spellings models use (old_string, oldText, search/replace, find/replace...)
    old_arg = pick(args, [k for k in OLD_KEYS if k != "content"])
    listed = next((v for k, v in args.items() if norm_key(k) in LIST_KEYS and v), None)
    # The blocks under another argument name (content, code, diff, patch...), double-escaped "\n" on one line, or
    # wrapped in an argument tag: read the same way for every model and provider.
    body = blocks_body(args, body, skip_args=bool(old_arg or listed))
    before = target.read_bytes().decode("utf-8", errors="replace")  # bytes: keep the file's own line endings
    from .editing import _DIV, block_chunks, line_blocks, tidy_blocks
    plain, unread = before.replace("\r\n", "\n"), []
    if body and not old_arg:
        body = tidy_blocks(body, plain)
    pairs = [(old_arg, pick(args, [k for k in NEW_KEYS if k != "content"]) or "")] if old_arg \
        else parse_blocks(body or listed or "")
    if body and not old_arg and len(chunks := block_chunks(body)) > 1 and pairs:
        # a block without its ======= line was dropped without a word while the others were saved
        for i, c in enumerate(chunks, 1):
            if not any(_DIV.match(r) for r in c.split("\n")) and c.strip().count("\n"):
                more = missing_divider_pair(c, plain)
                pairs += more
                unread += [] if more else [f"Block {i} was not applied: it has no ======= line between the old and the new text."]
    if body and not old_arg and not any(o.strip() for o, _ in pairs) and plain.strip() and (adds := [c for c in block_chunks(body) if (r := c.split("\n"))[1:2] and _DIV.match(r[1])]):
        # nothing to search for, only new lines: they go to the end, where the end is a place for them (not behind </html> or inside a last block)
        new = "\n".join(n for c in adds for _, n in line_blocks("\n".join(["<<<<<<< SEARCH", "x", *c.split("\n")[1:]])))
        if new.strip() and (target.suffix.lower() in (".css", ".scss", ".less", ".md", ".txt", ".csv", ".env", ".ini", ".sql", ".log", ".yml", ".yaml") or target.name.startswith(".")):
            pairs = [(plain, plain.rstrip("\n") + "\n" + new.strip("\n") + "\n")]
    whole = (body or args.get("content") or "").strip("\n")
    if not pairs and whole and not (target.suffix.lower() != ".json" and re.match(r"\s*(\[\s*)?\{\s*\"", whole)) and not re.search(r"<{3,}|>{3,}|^@@ ", whole, re.M) and \
            len(whole) >= 0.3 * len(before.strip()):
        # No markers at all, just the file as it should be (a weak model's "edit" was the complete new text; it
        # looped on "No edit given"): take it as the full new content, like write_file.
        pairs = [(before.replace("\r\n", "\n"), whole + ("\n" if before.endswith(("\n", "\r\n")) else ""))]
    if not pairs and body and one_open(body):
        # The old lines behind '<<<<<<< SEARCH' and the new ones in new=: both halves are there, in two places.
        if new_arg := next((v for k, v in args.items() if norm_key(k) in {norm_key(n) for n in NEW_KEYS if n != "content"}
                            and isinstance(v, str) and v.strip() and v is not body), ""):
            from .editing import _CLOSE, _OPEN
            rows = body.replace("\r\n", "\n").split("\n")
            rows = rows[next(i for i, r in enumerate(rows) if _OPEN.match(r)) + 1:]
            pairs = [("\n".join(r for r in rows if not _CLOSE.match(r)).strip("\n"), new_arg.strip("\n"))]
    if not pairs and body:
        pairs = missing_divider_pair(body, before.replace("\r\n", "\n"))
    if not pairs:
        got = (body or "").strip()[:160]
        from .editing import _CLOSE, _DIV, _OPEN
        rows = (body or "").replace("\r\n", "\n").split("\n")
        has = [any(rx.match(r) for r in rows) for rx in (_OPEN, _DIV, _CLOSE)]
        # Which marker is missing is said plainly: told only "No edit found", a model sent the same broken block again.
        why = (" Your block has only the OLD text (every line of it is in the file) and no '=======' line and new "
               "text after it - nothing was changed. Send the old lines, '=======', the new lines and '>>>>>>> REPLACE' "
               "in ONE call." if has[0] and not has[1] and half_block(body or "", before.replace("\r\n", "\n")) else
               " Your block has '<<<<<<< SEARCH' but no '=======' line on its own between the old and the new text."
               if has[0] and not has[1] else
               " Your block has '=======' but no '<<<<<<< SEARCH' line before the old text." if has[1] and not has[0]
               else " The SEARCH part of your block is empty." if all(has[:2]) else "")
        # The same broken call again: the blocks are not working for this model; the plain arguments always do.
        sig = hashlib.sha256(f"{args.get('path')}|{body}|{sorted(args)}".encode()).hexdigest()[:12]
        fails = getattr(ctx, "edit_format_fails", None)
        if fails is None:
            fails = ctx.edit_format_fails = {}
        fails[sig] = fails.get(sig, 0) + 1
        again = ("\nThis is the same edit that failed before. Do NOT send blocks again: call edit_file with the "
                 "separate arguments path=, old= (a few exact lines copied from the file) and new= (their replacement)."
                 if fails[sig] > 1 else "")
        names = ", ".join(sorted(args))
        return ToolResult(False, "No edit found." + why + " Send old= (exact text from the file) and new=, or "
                                 "SEARCH/REPLACE blocks, each marker on its own line:\n<<<<<<< SEARCH\nexact old lines\n"
                                 "=======\nnew lines\n>>>>>>> REPLACE\nFor a complete rewrite use write_file."
                                 + (f" (received: {got!r}; argument names: {names})" if got
                                    else f" (received no edit text; argument names: {names})") + again)
    seen = getattr(ctx, "seen_sha", {}).get(safe_io.key(target))
    stale = safe_io.stale_overwrite(ctx, target) or (seen and seen != safe_io.sha_text(before))
    if stale and any(old.strip() == before.strip() or old not in before.replace("\r\n", "\n")
                     or len(old) > len(before) * 0.8 for old, _ in pairs):
        from difflib import get_close_matches
        lines = before.splitlines()
        wanted = next((s for s in pairs[0][0].splitlines() if s.strip()), "")
        near = get_close_matches(wanted, lines, n=1, cutoff=0.35)
        at = lines.index(near[0]) if near else 0
        return ToolResult(False, f"Not edited: {args['path']} has changed since you read it, and the text you want to replace is not in it any more. "
                                 f"The lines there now ({max(1, at - 2)}-{min(len(lines), at + 9)} of {len(lines)}):\n" + "\n".join(lines[max(0, at - 3):at + 9])[:1800]
                                 + "\nIs your change still needed, send the edit with this text; for more of the file: read_file.")
    if target.suffix.lower() not in (".md", ".rst", ".txt", ".adoc", ".diff", ".patch"):  # there a line of = is text
        from .editing import one_divider
        pairs = [(old, one_divider(old, new.replace("\r\n", "\n"))) for old, new in pairs]
    crlf = "\r\n" in before
    text = before.replace("\r\n", "\n")
    replace_all = str(args.get("replace_all", "")).lower() in ("true", "1", "yes")
    if all(o.replace("\r\n", "\n").strip() == n.replace("\r\n", "\n").strip() for o, n in pairs) and not any(o.replace("\r\n", "\n").strip() in text for o, _ in pairs):
        # Lines meant to be added, sent as old and as new alike: answered with the whole file and "not found" (2026-12-26)
        return ToolResult(False, f"Nothing was changed: old and new are the same text, and {args['path']} does not have it yet. To add these lines "
                                 f"at its end: write_file path={args['path']} append=true with only them; to put them elsewhere: old = the line they follow, new = that line and them.")
    done = 0
    failed: list[str] = list(unread)
    applied: list[tuple[str, str]] = []
    from .editing import _defs
    expect = dict(_defs(text))
    for i, (old, new) in enumerate(pairs, 1):
        if len(pairs) > 1 and (o := old.replace("\r\n", "\n").strip()) and o == new.replace("\r\n", "\n").strip() and o in text:
            continue  # one of several that changes nothing: twelve edits, eleven of them saved, were shown as a failed step (2026-12-26)
        try:
            text, n = apply_edit(text, old.replace("\r\n", "\n"), new.replace("\r\n", "\n"), replace_all)
        except EditError as e:
            # The blocks that match are kept (all-or-nothing made weak models rewrite whole files from memory);
            # the ones that do not are reported for a retry against the file as it is now.
            if len(pairs) > 1 and len(want := new.replace("\r\n", "\n").strip()) > 20 and want in text:
                continue  # it is there already
            failed.append(f"Edit {i} of {len(pairs)} NOT applied: {e}" if len(pairs) > 1 else str(e))
            continue
        applied.append((old, new))
        for k, v in _defs(old).items():
            expect[k] = expect.get(k, 0) - v * n
        for k, v in _defs(new).items():
            expect[k] = expect.get(k, 0) + v * n
        done += n
    doubled = [k for k, v in _defs(text).items() if v > max(1, expect.get(k, 0))]
    if done and doubled:
        # The edit would leave the same function twice (the old copy stayed under the new one): never saved.
        return ToolResult(False, f"Not saved: after this edit {', '.join(doubled[:5])} would be defined twice - the "
                                 "SEARCH text did not cover the whole old code, so the old copy would stay below the new "
                                 "one. Copy the SEARCH text exactly from the file, or rewrite the file with write_file."
                          + _current_file_note(before, args["path"]))
    if failed and not done:
        current = text.replace("\n", "\r\n") if crlf else text
        return ToolResult(False, "\n".join(failed) + _current_file_note(current, args["path"]))
    after = text.replace("\n", "\r\n") if crlf else text
    from .editing import MARKER_LINE
    if len(MARKER_LINE.findall(text)) > len(MARKER_LINE.findall(before)):
        # The edit would leave SEARCH/REPLACE markers in the file (a malformed block): nothing is saved.
        return ToolResult(False, "Not saved: this edit would write SEARCH/REPLACE markers (<<<<<<< / ======= / "
                                 ">>>>>>>) into the file - a block was malformed. Each marker must be on its own line: "
                                 "<<<<<<< SEARCH, the exact old lines, =======, the new lines, >>>>>>> REPLACE."
                                 + _current_file_note(before, args["path"]))
    from .runaway import degenerate
    if (why := degenerate(text)) and not degenerate(before):
        # The edit brought in a runaway (one endless name, one character repeated); an edit that removes an old one
        # is never refused.
        return ToolResult(False, f"Not saved: the new text is a generation loop ({why}). The file is unchanged.",
                          {"path": args["path"]})
    if (broke := breaks_syntax(target.suffix, before.replace("\r\n", "\n"), text)):
        # F3 (benchmark 2026-12-10): a file that parsed before this edit and would not after it is not saved. Saved with
        # a "SYNTAX ERROR" note, the next test failed for a reason the model never meant and the run spent dozens of
        # steps on it. All blocks of the call are checked together, so a correct multi-block edit always passes.
        ln = broke[0]
        rows = text.split("\n")
        around = "\n".join(f"{i}: {rows[i - 1]}" for i in range(max(1, ln - 3), min(len(rows), ln + 3) + 1))
        return ToolResult(False, f"Not saved: this edit would break {args['path']} - line {ln}: {broke[1]}. The file is "
                                 f"unchanged. The edited text would read:\n{around}\nSend the edit again so the file still "
                                 "parses (whole statements in old and new, same indentation).",
                          {"path": args["path"], "changed": False})
    if after == before:
        # A weak model "fixed" an image path three times this way while the page kept showing the old one: say what
        # it means, and a repeat is a failure (the stuck guard then makes it change route).
        seen = getattr(ctx, "noop_edits", {})
        seen[args["path"]] = seen.get(args["path"], 0) + 1
        ctx.noop_edits = seen
        rest = _left_over(pairs, text)
        return ToolResult(seen[args["path"]] < 2,
                          f"{args['path']}: no change - the file already contains exactly this new text (or old and "
                          "new are the same). The fix you meant is either already there or belongs somewhere else: "
                          "read_file the file (or search_code for the wrong value) and check what really causes the "
                          "problem before editing again." + rest,
                          {"path": args["path"], "noop": True, "left_over": bool(rest)})
    op = {"tool": "edit_file", "path": str(target), "sha": hashlib.sha256(after.encode()).hexdigest()[:16]}
    preview = lambda: change_preview("edit", before.replace("\r\n", "\n"), text, _rel(ctx, target))  # noqa: E731
    if msg := await gate(ctx, op, policy.decide_file_write(target, ctx.root, ctx.mode), preview):
        return ToolResult(False, msg)
    if safe_io.sha_file(target) != safe_io.sha_text(before):
        return ToolResult(False, "File changed during edit. Read its current lines and retry a narrow patch.")
    async with langserver.watch(ctx, target, after) as uses:
        undo.before(ctx, target)
        safe_io.wrote(ctx, target, safe_io.atomic_write_text(target, after))
        undo.after(ctx, target)
    rel = _rel(ctx, target)
    ctx.files_changed.append(rel)
    patch = diff(before.replace("\r\n", "\n"), text, rel)
    added = sum(1 for l in patch.splitlines() if l.startswith("+") and not l.startswith("+++"))
    removed = sum(1 for l in patch.splitlines() if l.startswith("-") and not l.startswith("---"))
    js = await page_check(ctx, target)
    js += await _syntax_note(target) + uses.note
    if failed:
        js += ("\n" + "\n".join(failed) + "\nThe other edits WERE saved. Send only the failed ones again, copied from "
               "the file as it is now (read_file it)." + _current_file_note(text, rel))
    return ToolResult(not failed, f"edited {rel}: {done} replacement(s), +{added} -{removed} lines" + (f"\n{js}" if js else "")
                      + ("" if failed else "\n" + _regions(patch, text))
                      + ports.setting_note("\n".join(ln[1:] for ln in patch.splitlines() if ln.startswith("+"))),
                      {"path": rel, "language": target.suffix.lstrip("."), "diff": patch,
                       "added": added, "removed": removed, "sha": text_sha(after),
                       # for the Verification Engine only (taken out before the result goes anywhere else)
                       "_verify": {"pairs": applied, "before": before}})


@tool("search_code", '<tool name="search_code" path="." glob="*.js,*.css" regex="false">text to find</tool>',
      "Search the project's files for text or a regular expression; returns path:line: matching line. Use it to find "
      "where something is defined or used instead of reading files one by one.",
      {"query": S("Text or regular expression to find"), "path": S("Folder or file to search, default '.'"),
       "glob": S("Only files matching these patterns, comma separated (e.g. *.py,*.js)"),
       "regex": {"type": "boolean", "description": "Treat the query as a regular expression"},
       "case_sensitive": {"type": "boolean", "description": "Match upper/lower case exactly"}},
      main="query", required=("query",))
async def search_code(ctx, args, body):
    from .editing import EditError, search
    query = body.strip() or args.get("query", "") or args.get("pattern", "")
    rx = str(args.get("regex", "")).strip()
    if not query and rx and rx.lower() not in ("true", "false", "1", "0", "yes", "no"):
        # The pattern was put into the regex switch (regex="^export (function|const)"): seen live twice in one task.
        query, args = rx, {**args, "regex": "true"}
    if not query:
        return ToolResult(False, "Empty query: put the text or pattern in query (and regex=true for a pattern).")
    base = _path(ctx, args.get("path") or ".")
    if not base.exists():
        if (ask := getattr(ctx, "unwritten", None)) and (said := ask(str(args.get("path") or ""))):
            return ToolResult(True, said, {"unwritten": True})  # planned and still being written: what it will hold is the answer
        return ToolResult(False, f"not found: {args.get('path')}")
    flag = lambda k: str(args.get(k, "")).lower() in ("true", "1", "yes")  # noqa: E731
    skipped: list[str] = []
    try:
        lines, scanned, total = await asyncio.to_thread(
            search, ctx.root.resolve(), base, query, flag("regex"), args.get("glob", ""), flag("case_sensitive"), 120, skipped)
    except EditError as e:
        return ToolResult(False, str(e))
    if not lines and not flag("regex") and re.search(r"\\[.\w(){}\[\]$]|\||\.[*+]|\[[^\]]+\]|^\^|\$$", query):
        # a pattern sent without the switch: "no matches" was said of a text that stood in every file (finding 613)
        try:
            lines, scanned, total = await asyncio.to_thread(
                search, ctx.root.resolve(), base, query, True, args.get("glob", ""), flag("case_sensitive"))
        except EditError:
            lines = []
        if lines:
            more = f"\n... {total - len(lines)} more matches (narrow the search with path or glob)" if total > len(lines) else ""
            return ToolResult(True, f"{total} matches ({scanned} files searched), read as a regular expression:\n" + "\n".join(lines) + more, {"matches": total})
    if not lines:
        return ToolResult(True, f"No matches for {query!r} in {scanned} files." + (" Not looked at: " + "; ".join(skipped[:5]) + "." if skipped else ""), {"matches": 0})
    more = f"\n... {total - len(lines)} more matches (narrow the search with path or glob)" if total > len(lines) else ""
    more += "\nNot looked at: " + "; ".join(skipped[:5]) if skipped else ""
    return ToolResult(True, f"{total} matches ({scanned} files searched):\n" + "\n".join(lines) + more, {"matches": total})


MULTI_RANGE = re.compile(r"\s*\d+\s*-\s*\d+(?:\s*[,;]\s*\d+(?:\s*-\s*\d+)?)+\s*")


def line_range(args: dict) -> dict:
    """The line range under the names models use: lines=1 count=60, offset/limit, start/end, start_line/end_line,
    a number instead of "40-120" ("lines": 1030 crashed the range check)."""
    def num(k):
        v = args.get(k)
        return int(v) if isinstance(v, (int, float)) or (isinstance(v, str) and v.strip().isdigit()) else None
    lines = args.get("lines")
    if isinstance(lines, str):
        # 40-120, 40:120, 40..120, L40-L120, "40 to 120", 40–120 (dash variants): one form, never a silent line 1
        rng = re.fullmatch(r"\s*[Ll]?(\d+)\s*(?:-|:|\.\.|–|—|to|,)\s*[Ll]?(\d+)\s*", lines)
        if rng:
            return {**args, "lines": f"{rng.group(1)}-{rng.group(2)}"}
        if re.fullmatch(r"\s*[Ll]?(\d+)\s*-?\s*", lines):
            return {**args, "lines": re.sub(r"\D", "", lines)}
        if lines.strip() and lines.strip().lower() not in ("all", "*", "full", "whole"):
            return {**args, "lines": "?" + lines}  # read_file answers with the accepted forms
        if lines.strip():
            return {k: v for k, v in args.items() if k != "lines"}
    start = num("start_line") or num("start") or num("offset") or num("from") or (num("lines") if lines is not None else None)
    if isinstance(lines, (list, tuple)) and len(lines) == 2 and all(str(x).isdigit() for x in lines):
        return {**args, "lines": f"{lines[0]}-{lines[1]}"}
    count = num("count") or num("limit") or num("n")
    end = num("end_line") or num("end") or num("to")
    if start is None and (count or end):
        start = 1
    if start is None:
        return {**args, "lines": str(lines)} if lines is not None and not isinstance(lines, str) else args
    if end is None and count:
        end = start + count - 1
    return {**args, "lines": f"{start}-{end}" if end else str(start)}  # a start alone: from there to the end


@tool("read_file", '<tool name="read_file" path="REL/PATH" lines="40-120"></tool>',
      "Read a text file. Plan what you need and read it in one call: a small file comes whole; in a big file give "
      "the range you need, or several ranges at once (lines=\"1-80,200-260\", e.g. from search_code / symbols) - "
      "never the same file in small consecutive parts.",
      {"path": S("File path"), "lines": S("Optional line range, e.g. 40-120"),
       "full": {"type": "boolean", "description": "Return text again instead of a reference or diff"}}, required=("path",))
async def read_file(ctx, args, body):
    asked = str(args.get("path", ""))
    if (real := policy.expand_vars(asked)) != asked:  # %APPDATA%/x, $env:APPDATA/x: the real path is said (Sorun 45)
        res = await read_file(ctx, {**args, "path": str(real)}, body)
        return ToolResult(res.ok, f"[{asked} = {real}]\n{res.output}", res.data)
    if str(args.get("path", "")).lower().startswith(("https://", "http://")):
        return ToolResult(False, "This is a URL. Read it with fetch_url url=. Set save= only for a local copy.",
                          {"code": "url_requires_fetch"})
    if isinstance(args.get("lines"), str) and MULTI_RANGE.fullmatch(args["lines"]):
        # Several ranges of one file in ONE call ("1-80,200-260"): every range a model needs, read at once, instead
        # of one call (and one model round trip) per range.
        parts = []
        for r in re.split(r"\s*[,;]\s*", args["lines"].strip()):
            res = await read_file(ctx, {**args, "lines": r}, body)
            if not res.ok or "small enough to read at once]" in res.output.split("\n", 1)[0]:
                return res  # a failure, or the whole (small) file already came with the first range
            parts.append(res.output)
        return ToolResult(True, "\n\n".join(parts), {"path": args.get("path")})
    args = line_range(args)
    if str(args.get("lines") or "").startswith("?"):
        return ToolResult(False, f"lines={args['lines'][1:]!r} is not a line range. Use lines=\"40-120\" (also 40:120, "
                                 "40..120, L40-L120), lines=\"40\" for line 40 to the end, or no lines for the whole file.",
                          {"path": args.get("path")})
    target = _path(ctx, args["path"])
    if not target.is_file():
        if target.is_dir():
            return ToolResult(False, f"{args['path']} is a folder; list it with list_dir")
        # A file of the plan that is not written yet is no other file of the same name (includes/randevu.php got the root's randevu.php, 2026-12-26)
        if (ask := getattr(ctx, "unwritten", None)) and (said := ask(args["path"])):
            return ToolResult(True, said, {"unwritten": True})  # whose it is and what it will give is the answer, no failed step
        # One file of that name in the project: it is the one meant (tests/ISSUE.md for the root's ISSUE.md) -
        # read it, saying so, instead of a failed call and a second round trip (benchmark 2026-12-10, 7 such calls).
        from .shell_tools import same_name
        asked_dir = args["path"].replace("\\", "/").rpartition("/")[0]
        if len(hits := [h for h in same_name(ctx, target.name) if (ctx.root / h).is_file()]) == 1 \
                and (hits[0].count("/") * asked_dir.count("/") == 0 or not asked_dir
                     or hits[0].startswith(asked_dir + "/")) and not args.get("_resolved"):
            # another job folder's davet.docx.json is another file (2026-12-26); one below the asked folder is the one meant
            res = await read_file(ctx, {**args, "path": hits[0], "_resolved": True}, body)
            if res.ok:
                return ToolResult(True, f"[{args['path']} does not exist; this is {hits[0]}, the only file of that "
                                        f"name - use that path]\n" + res.output, {**(res.data or {}), "path": hits[0]})
        # A model that "remembers" a file it never wrote (babel.config.js in an Expo project) learns what is really
        # there, so it writes the missing file or reads the right one instead of guessing again.
        here = ""
        folder = target.parent
        while folder != ctx.root.resolve().parent and not folder.is_dir():
            folder = folder.parent
        if folder.is_dir():
            try:
                names = sorted((p.name + ("/" if p.is_dir() else "") for p in folder.iterdir()
                                if p.name not in ("node_modules", ".git", "__pycache__", ".expo")), key=str.lower)[:40]
                here = (f". It does not exist (write it first if it is needed). {_rel(ctx, folder) or '.'} has: "
                        f"{', '.join(names) or '(empty)'}")
            except OSError:
                pass
        if (seen := _did_you_mean(ctx, target.name)) and here:  # "it exists at X" and "write it first" said together
            here = here.replace(". It does not exist (write it first if it is needed)", "", 1)
        return ToolResult(False, f"not found: {args['path']}" + seen + here)
    if (old := getattr(ctx, "older", None)) and not args.get("_older") and (said := old(args["path"])):
        res = await read_file(ctx, {**args, "_older": True}, body)  # a teammate's planned file left from an earlier run (finding 1290)
        return ToolResult(res.ok, said + "\n" + res.output, res.data)
    from .docread import DOC_EXTS
    if target.suffix.lower() in DOC_EXTS - {".txt", ".md", ".json", ".xml", ".html", ".htm", ".log", ".csv", ".tsv"}:
        return await read_document(ctx, {"path": args["path"]}, "")  # PDF/Office/image: pages, OCR
    with open(target, "rb") as fh:
        head = fh.read(4096)
    if b"\0" in head:
        # A binary file read as text came back empty and a weak model kept reading it to see its tables.
        if head.startswith(b"SQLite format 3"):
            import sqlite3
            try:
                con = sqlite3.connect(f"file:{target}?mode=ro", uri=True)
                tables = [r[0] for r in con.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name")]
                counts = []
                for t in tables[:30]:
                    n = con.execute('SELECT COUNT(*) FROM "' + t.replace('"', '""') + '"').fetchone()[0]
                    counts.append(f"{t}: {n} rows")
                info = "; ".join(counts) or "no tables yet (the schema was never created)"
                con.close()
            except sqlite3.Error as e:
                info = f"could not open it: {e}"
            return ToolResult(True, f"{args['path']} is an SQLite database - {info}. Query it with run, e.g. "
                                    f"python -c \"import sqlite3; print(sqlite3.connect('{args['path']}').execute("
                                    "'SELECT * FROM <table> LIMIT 5').fetchall())\"", {"path": args["path"]})
        return ToolResult(False, f"{args['path']} is a binary file ({target.stat().st_size} bytes), not text: inspect it "
                                 "with the program or library for its format via run (inspect_media for media).",
                          {"path": args["path"]})
    text = target.read_text(encoding="utf-8", errors="replace")
    # Inline images (data:...;base64) are megabytes of noise for a model: shown as a short placeholder.
    text = re.sub(r"(data:[\w/+.-]+;base64,)[A-Za-z0-9+/=\s]{300,}",
                  lambda m: f"{m.group(1)}[{len(m.group(0)) * 3 // 4096} KB image data omitted]", text)
    st = target.stat()
    key = str(target.resolve())
    # A history reset drops snapshots. Explicit full reads always return text.
    again = ""
    if not args.get("lines") and ctx.read_seen.get(key) == (st.st_mtime_ns, st.st_size):
        again = f"[{args['path']} is unchanged since your last read in this task.]\n"
    all_lines = text.split("\n")
    m = re.fullmatch(r"\s*(\d+)\s*(?:-\s*(\d+))?\s*", args.get("lines") or "")
    limit0 = getattr(ctx, "read_limit", 20000) or 20000
    if m and len(text) <= limit0 // 2 and not again and ctx.read_seen.get(key) != (st.st_mtime_ns, st.st_size):
        # A small file comes whole even when a range was asked: reading lines 50-100 and then "the rest: 101-300"
        # cost one model round trip per part, for a file that fits in one read many times over.
        again = f"[{args['path']}: the whole file ({len(all_lines)} lines) - small enough to read at once]\n"
        m = None
    start = max(1, int(m.group(1))) if m else 1
    end = min(len(all_lines), int(m.group(2) or len(all_lines)) if m else len(all_lines))
    if start > len(all_lines):  # "lines 100-99 of 74" came back empty and the model thought the file was empty
        return ToolResult(False, f"{args['path']} has only {len(all_lines)} lines; read lines=1-{len(all_lines)} "
                                 "(or without lines for the whole file).", {"path": args["path"]})
    if m and ctx.read_seen.get(f"{key}#{start}-{end}") == (st.st_mtime_ns, st.st_size):
        again = f"[lines {start}-{end} of {args['path']} are unchanged since your last read in this task.]\n"
    # Whole lines up to the read limit, never a cut in the middle: a model that got "...[omitted]..." read the same
    # file again and again in overlapping parts. What does not fit is named as the next range to read.
    limit, size, last = getattr(ctx, "read_limit", 20000) or 20000, 0, start - 1
    for i in range(start - 1, end):
        size += len(all_lines[i]) + 1
        if size > limit and last >= start:
            break
        last = i + 1
    part = "\n".join(all_lines[start - 1:last])
    if last - start + 1 > 0 and len(part) > limit:  # one giant line (minified file)
        part = part[:limit] + f"\n...[{len(part) - limit} more characters on this line]"
    whole = start == 1 and last == len(all_lines)
    ctx.read_seen[key if whole and not m else f"{key}#{start}-{last}"] = (st.st_mtime_ns, st.st_size)
    if whole and not m:
        safe_io.note_seen(ctx, target)  # this agent now has the file's current version (parallel-change check)
    snapshots = ctx.__dict__.setdefault("read_snapshots", {})
    cache_key = (getattr(ctx, "agent", ""), key, str(args.get("lines", "")))
    previous = snapshots.pop(cache_key, None)
    if len(snapshots) >= 32:
        snapshots.pop(next(iter(snapshots)))
    snapshots[cache_key] = part
    if previous is not None and str(args.get("full", "")).lower() not in ("true", "1", "yes"):
        if previous == part:
            return ToolResult(True, f"[{args['path']} lines {start}-{last} unchanged. read_file full=true to expand.]",
                              {"path": args["path"], "cached_read": True, "reused_chars": len(part)})
        if whole and not m and len(part) > 1200:
            import difflib
            delta = "\n".join(difflib.unified_diff(previous.splitlines(), part.splitlines(), n=3, lineterm=""))
            if delta and len(delta) < len(part) // 2:
                return ToolResult(True, f"[{args['path']} changes. full=true to expand.]\n" + delta,
                                  {"path": args["path"], "delta": True})
    if whole:
        return ToolResult(True, again + part, {"path": args["path"]})
    more = (f" - the rest: read_file lines={last + 1}-{end}" if last < end else "")
    return ToolResult(True, again + f"[{args['path']} lines {start}-{last} of {len(all_lines)}{more}]\n" + part,
                      {"path": args["path"]})


@tool("read_document", '<tool name="read_document" path="docs/report.pdf" pages="3-7">optional question to find passages</tool>',
      "Read a document with page numbers: PDF (scanned pages are OCR'd), Word, Excel, PowerPoint, OpenDocument "
      "(odt/ods/odp), CSV, text, or an image (OCR). Every part is labelled (p. 3, slide 2, sheet rows, paragraphs) "
      "so answers can cite where each fact is. Long documents: give a question to get the best passages, or "
      "pages=\"a-b\". Web documents: use fetch_url with the document's URL.",
      {"path": S("Document path"), "pages": S("Optional page range, e.g. 3-7 (PDF pages)"),
       "query": S("Optional: what to look for; returns the best passages with their page numbers")},
      main="query", required=("path",))
async def read_document(ctx, args, body):
    from . import docread
    if str(args["path"]).lower().startswith(("https://", "http://")):
        return ToolResult(False, "This is a URL. Use fetch_url with url= and the same query to read it. "
                          "Set save= only if you need a local copy.", {"code": "url_requires_fetch"})
    target = _path(ctx, args["path"])
    if not target.is_file():
        return ToolResult(False, f"not found: {args['path']}")
    pages = docread.parse_pages(args.get("pages"))
    try:
        doc = await asyncio.to_thread(docread.load, target, "tr" if ctx.lang == "tr" else "en", pages)
    except ValueError as e:
        return ToolResult(False, str(e))
    except Exception as e:  # a damaged or password-protected file
        return ToolResult(False, f"could not read {args['path']}: {type(e).__name__}: {str(e)[:200]}")
    text = clip(docread.render(doc, (body.strip() or args.get("query") or "").strip()), 16000)
    made = target.parent / ".doc-sources" / f"{target.name}.md"
    if made.is_file() and target.stat().st_mtime <= made.stat().st_mtime + 5:  # two members patched the file's XML and its source text by hand (2026-12-26)
        text += (f"\n[App note: make_doc built this from {_rel(ctx, made)}. To change it: edit_file there, then make_doc source={_rel(ctx, made)} path={args['path']}.]")
    return ToolResult(True, text, {"path": args["path"], "parts": len(doc.parts),
                                                "ocr": sum(p.ocr for p in doc.parts)})


@tool("list_dir", '<tool name="list_dir" path="."></tool>', "List a directory tree (ignores node_modules/.git).",
      {"path": S("Directory path, default '.'")})
async def list_dir(ctx, args, body):
    from ..workspace import tree
    target = _path(ctx, args.get("path", ".") or ".")
    if not target.exists():
        if (ask := getattr(ctx, "unwritten", None)) and (said := ask(str(args.get("path") or ""))):
            return ToolResult(True, said, {"unwritten": True})
        near = _did_you_mean(ctx, target.name)
        if not near and target.parent.is_dir():  # "is it there yet?" has an answer: no, and what is there instead
            here = ", ".join(sorted(x.name + ("/" if x.is_dir() else "") for x in target.parent.iterdir() if not x.name.startswith("."))[:40])
            return ToolResult(True, f"There is no folder {args.get('path')} yet (write_file makes it). {_rel(ctx, target.parent) or '.'} holds: {here or 'nothing'}")
        return ToolResult(False, f"no such folder: {args.get('path')}" + near)
    if target.is_file():
        return ToolResult(True, f"{_rel(ctx, target)} is a file, not a folder (read it with read_file)")
    rel = _rel(ctx, target)
    base = "" if rel in (".", "") else rel.rstrip("/") + "/"
    # Paths are given from the working folder, so they can be passed to read_file / run as they are (a weak model
    # took "sub/x.php" under "app/" for "./sub/x.php" and looped between the two folders).
    items = tree(target, 6000)
    left = ""
    if len(items) > 300:  # what lies on top first: 300 pictures of one folder hid package.json, and it was taken for missing (2026-12-26)
        deep = sorted(range(len(items)), key=lambda n: items[n]["path"].count("/"))
        keep = set(deep[:300])
        cut = sorted({items[n]["path"].rpartition("/")[0] for n in deep[300:]}, key=lambda d: (d.count("/"), d))
        left = f"\n{len(items) - 300}{'+' if len(items) >= 6000 else ''} more entries are not shown, in: {', '.join(base + d + '/' for d in cut[:12])}{' …' if len(cut) > 12 else ''} (list_dir with that path shows them)"
        items = [x for n, x in enumerate(items) if n in keep]
    lines = [("📁 " if i["dir"] else "   ") + base + i["path"] for i in items]
    return ToolResult(True, (f"{base or './'} (paths from the working folder)\n" + "\n".join(lines) + left) if lines else f"{base or './'} is empty")


@tool("delete_file", '<tool name="delete_file" path="REL/PATH"></tool>',
      "Delete one file (not a folder). To rename or change its type (.js to .ts) run mv OLD NEW instead. It can be undone from the chat (Undo). Asks the user first, except in full "
      "access, and in auto mode for a file this task made itself (a failed output, a temp file). The chat's .session "
      "folder cannot be deleted.",
      {"path": S("File path")}, required=("path",))
async def delete_file(ctx, args, body):
    target = _path(ctx, args["path"])
    op = {"tool": "delete_file", "path": str(target)}
    preview = lambda: change_preview("delete", _text_of(target), None, _rel(ctx, target)) if target.is_file() else None  # noqa: E731
    from .task_scratch import holds
    if ".session" in target.parts and not holds(ctx, target):
        return ToolResult(False, "The chat's .session folder is the app's own record; it cannot be deleted.")
    if not target.exists():
        # Gone already is what a delete wants ("not a file" sent a model looking for a problem, 2026-12-10); a file of
        # that name elsewhere may be the one meant, so that case stays a failure with its path.
        if hint := _did_you_mean(ctx, target.name):
            return ToolResult(False, f"not found: {args['path']}{hint}")
        return ToolResult(True, f"nothing to delete: {args['path']} does not exist", {"path": args["path"]})
    if target.is_dir():
        return ToolResult(False, f"{args['path']} is a folder; delete_file removes files only")
    try:  # a file this task itself made (a failed output, a temp file) in the working folder: its own to remove
        own = target.is_file() and target.stat().st_mtime >= ctx.started - 1 and target.resolve().is_relative_to(ctx.root.resolve())
    except OSError:
        own = False
    # 'full' (Tam erişim): never asked; 'auto': only files this task made; 'ask': always asked.
    decision = policy.Decision("allow", "write") if ctx.mode == "full" or (own and ctx.mode == "auto") else \
        policy.Decision("ask", "dangerous", ["file deletion"])
    if msg := await gate(ctx, op, decision, preview):
        return ToolResult(False, msg)
    if target.is_file():
        rel = _rel(ctx, target)
        async with langserver.watch(ctx, target, None) as uses:
            undo.before(ctx, target)
            target.unlink()
            undo.after(ctx, target)
        ctx.files_changed.append(rel)
        ctx.doc_results.pop(rel, None)
        source_changed(ctx, rel)
        return ToolResult(True, f"deleted {rel}{uses.note}", {"path": rel, "changed": True})
    return ToolResult(False, "not a file")
