"""The central Verification Engine: every tool call that changes something is checked after it ran, by the verifier
of its kind, the same way for every provider and model.

  tool                                   verifier
  write_file                             file_check       (read-back against the written text's sha, parse)
  edit_file                              patch_check + file_check (sha of the expected file, blocks in, parse)
  run / start                            execution_check  (+ git_check when the command runs git)
  make_doc                               doc_check        (make_doc verifies before it commits: its result is reused)
  generate_image / stock_photo           image_check
  edit_video / generate_video /          media_check
  animate_image / text_to_speech
  browser_*                              browser_verify
  workflows                              workflow_check   (called by the workflow engine and editor)

prepare() runs before the tool (the "before" picture a verifier needs), apply() after it: it adds the result to the
tool result (data["verification"], one "Verification FAILED - ..." line in the output), records it per target in
ctx.verifications, and turns a FAILED check into a failed tool call - a tool that says "done" while its effect is not
there is not done."""
from __future__ import annotations

import asyncio
import re
import time
from pathlib import Path

from . import browser_verify, execution_check, file_check, git_check, image_check, media_check, patch_check
from .core import Finding, Result

IMAGE_TOOLS = {"generate_image", "stock_photo"}
MEDIA_TOOLS = {"edit_video", "generate_video", "animate_image", "text_to_speech", "sound_effect"}
BROWSER_TOOLS = {"browser_navigate", "browser_batch", "browser_check", "browser_click", "browser_type",
                 "browser_snapshot", "web_screenshot"}
VERIFIERS = {"write_file": "file_check", "edit_file": "patch_check", "run": "execution_check",
             "start": "execution_check", "make_doc": "doc_check", "workflow": "workflow_check", "git": "git_check",
             **{t: "image_check" for t in IMAGE_TOOLS}, **{t: "media_check" for t in MEDIA_TOOLS},
             **{t: "browser_verify" for t in BROWSER_TOOLS}}
MAX_FILES = 12  # files of one call checked (a stock_photo call may save many)


def verifier_for(tool: str) -> str | None:
    return VERIFIERS.get(tool)


def _command(args: dict, body: str) -> str:
    return str(args.get("command") or args.get("cmd") or body or "").strip()


def _cwd(ctx, args: dict) -> Path:
    root = Path(ctx.root)
    sub = str(args.get("cwd") or "").strip()
    if sub:
        p = (root / sub) if not Path(sub).is_absolute() else Path(sub)
        if p.is_dir():
            return p
    return root


async def prepare(ctx, name: str, args: dict, body: str) -> dict | None:
    if name in ("run", "start"):
        cmd = _command(args, body)
        if "git" in cmd:
            before = await asyncio.to_thread(git_check.prepare, _cwd(ctx, args), cmd)
            return {"git": before} if before else None
    return None


def _files(ctx, data: dict) -> list[Path]:
    rels = list(data.get("files") or []) or ([data["path"]] if data.get("path") else [])
    out = []
    for r in rels[:MAX_FILES]:
        p = Path(str(r))
        out.append(p if p.is_absolute() else Path(ctx.root) / p)
    return out


def _merge(kind: str, results: list[Result], target: str) -> Result:
    if len(results) == 1:
        return results[0]
    findings, checked, not_checked = [], [], []
    for r in results:
        findings += r.findings
        checked += [f"{r.target}: {c}" for c in r.checked]
        not_checked += [f"{r.target}: {c}" for c in r.not_checked]
    return Result.of(kind, findings, checked=checked, not_checked=not_checked, target=target)


async def check(ctx, name: str, args: dict, body: str, res, prep: dict | None) -> Result | None:
    """The verification of one finished tool call (None when nothing applies)."""
    data = res.data or {}
    if name == "write_file" and res.ok and data.get("path"):
        return await asyncio.to_thread(file_check.verify, Path(ctx.root) / data["path"], None, data.get("sha"))
    if name == "edit_file" and res.ok and data.get("path"):
        extra = data.pop("_verify", None) or {}
        path = Path(ctx.root) / data["path"]
        parts = [await asyncio.to_thread(patch_check.verify, path, extra.get("pairs") or [], extra.get("before"))]
        if data.get("sha"):
            landed = await asyncio.to_thread(file_check.verify, path, None, data["sha"])
            parts.append(Result.of("patch", [f for f in landed.findings if f.code != "SYNTAX_ERROR"],
                                   checked=landed.checked, target=landed.target))
        return _merge("patch", parts, data["path"])
    data.pop("_verify", None)
    if name in ("run", "start") and res.ok:
        cmd = _command(args, body)
        parts = [execution_check.verify(cmd, res.ok, res.output, background=name == "start")]
        if prep and prep.get("git"):
            parts.append(await asyncio.to_thread(git_check.verify, _cwd(ctx, args), cmd, res.ok, prep["git"]))
        return _merge("execution", parts, cmd[:120])
    if name == "make_doc" and isinstance(data.get("verification"), dict):
        return None  # verified by doc_check inside make_doc before the file was committed; recorded below
    if name in IMAGE_TOOLS and res.ok:
        files = _files(ctx, data)
        return _merge("image", [await asyncio.to_thread(image_check.verify, f) for f in files],
                      ", ".join(f.name for f in files)) if files else None
    if name in MEDIA_TOOLS and res.ok:
        files = [f for f in _files(ctx, data) if f.suffix.lower() not in (".srt", ".vtt", ".txt", ".json")]
        if not files:
            return None
        results = []
        for f in files:
            results.append(await (media_check.verify(f) if f.suffix.lower() not in image_check.FORMATS
                                  else asyncio.to_thread(image_check.verify, f)))
        return _merge("media", results, ", ".join(f.name for f in files))
    if name in BROWSER_TOOLS or name.startswith("browser_"):
        return browser_verify.verify(name, res.ok, res.output)
    return None


async def apply(ctx, name: str, args: dict, body: str, res, prep: dict | None = None):
    """Verify a finished call and return the tool result carrying it (see the module text)."""
    from ..tools.registry import ToolResult
    try:
        result = await check(ctx, name, args, body, res, prep)
    except Exception as e:  # noqa: BLE001 - a verifier that breaks must not break the tool; said, never a pass
        result = Result.of(verifier_for(name) or name, [Finding("VERIFIER_ERROR", "unverified", "a check", str(e)[:120],
                                                                f"the check of {name} could not run: {e}", False)])
    data = dict(res.data or {})
    data.pop("_verify", None)
    store = getattr(ctx, "verifications", None)
    if result is None:
        if name == "make_doc" and isinstance(data.get("verification"), dict) and store is not None:
            v = data["verification"]
            store[str(data.get("path") or v.get("target") or "")] = {
                "status": v.get("status"), "kind": "document", "codes": v.get("codes", []),
                "problems": [f.get("message", "") for f in v.get("findings", [])
                             if f.get("severity") in ("error", "unverified")][:4], "tool": name, "at": time.time()}
        return ToolResult(res.ok, res.output, data) if data != (res.data or {}) else res
    data["verification"] = result.to_dict()
    key = str(data.get("path") or result.target or name)
    if name in BROWSER_TOOLS or name.startswith("browser_"):
        if isinstance(args, dict) and args.get("url"):
            ctx.__dict__["last_browser_url"] = str(args["url"])
        url = str(ctx.__dict__.get("last_browser_url") or "")
        # a click on a wrong place is a step that failed, not a fault of the page: it stood under "not finished" to the end (2026-12-26)
        if name not in ("browser_navigate", "browser_check", "web_screenshot", "browser_batch"):
            store = None
        # Someone else's site is not this task's work: its failures stay in the step, never in the task's open
        # checks ("not finished: check failed" for a click on a public page, audit 2026-12-09).
        if url and not re.match(r"(?i)(file:|https?://(localhost|127\.|0\.0\.0\.0|\[::1\]|[\w-]+\.localhost|[\w.-]+\.test)(?:[:/]|$))", url):
            store = None
    if store is not None:
        # files are recorded always (a PASS clears an earlier FAILED of the same file); commands and pages only when
        # something is wrong, or when a later run of the same command / page passes
        if result.status != "PASS" or name not in BROWSER_TOOLS | {"run", "start"} or key in store:
            store[key] = {"status": result.status, "kind": result.kind, "codes": data["verification"]["codes"],
                          "problems": result.problems()[:4], "tool": name, "at": time.time()}
    output = res.output
    # Sorun 16-17 (2026-12-09): only a measured failure goes to the model; PARTIAL / UNVERIFIED notes stay in the
    # step's data for the user (they sent models re-checking work that was fine).
    if result.status == "FAILED" and (line := result.line()):
        output = output.rstrip() + "\n" + line
    ok = res.ok and result.status != "FAILED"
    return ToolResult(ok, output, data)


def open_checks(ctx, skip: set | None = None) -> dict:
    """Targets whose last verification is FAILED or UNVERIFIED - not done - leaving out documents (their own rows),
    commands (the test evidence) and files in skip; a file whose only problem is a syntax error is left to the
    syntax rows."""
    out = {}
    for key, r in (getattr(ctx, "verifications", None) or {}).items():
        # Only a measured failure is "not done": UNVERIFIED means the app's own checker could not look (no Pillow, no
        # ffprobe, a file too large) - the model cannot change that, and listing it every turn sent it to redo work.
        if r.get("status") != "FAILED" or r.get("kind") in ("document", "execution"):
            continue
        if r.get("kind") == "browser" and r.get("codes") == ["BROWSER_FAILED"] and r.get("tool") in (
                "browser_handle_dialog", "browser_press_key", "browser_key"):
            # Interaction errors remain in the trace. A rejected driver argument is not a failed page assertion.
            continue
        if key in (skip or set()) or set(r.get("codes") or []) <= {"SYNTAX_ERROR"}:
            continue
        out[key] = r
    return out
