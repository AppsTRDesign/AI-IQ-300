"""/api/workflows: the editor's API (list, save, run, stop, history, files, templates, a draft from a sentence)."""
from __future__ import annotations

import json
import re
import time

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel

from .. import approvals, policy
from ..config import load_settings
from ..connections import google_connected
from ..errors import fail
from . import engine, nodes, schedule, store, templates

router = APIRouter(prefix="/api/workflows")


def _lang() -> str:
    from ..config import ui_lang
    return ui_lang()


def _out(wf: dict) -> dict:
    """A workflow for the editor: its problems and the next timed run alongside."""
    from ..verification.workflow_check import verify_definition
    from . import inbox
    tp = (nodes.trigger_of(wf) or {}).get("params") or {}
    msg = {"hook_path": inbox.hook_path(wf), "listen": inbox.STATE.get(tp.get("channel") or "", "")} if tp.get("kind") == "message" else {}
    return {**{k: v for k, v in wf.items() if k != "hook_key"}, **msg,
            "problems": nodes.check(wf, lang=_lang()), "upcoming": schedule.upcoming(tp), "running": engine.running_for(wf["id"]),
            "verification": verify_definition(wf).to_dict()}


def _need(wid: str) -> dict:
    wf = store.get(wid)
    if not wf:
        raise fail(404, "wf_gone", "This workflow no longer exists")
    return wf


@router.get("")
def list_workflows():
    return {"workflows": [_out(w) for w in store.all_workflows()], "running": engine.running(),
            "approvals": [{**c, "workflow_id": wid} for rid, wid in engine.waiting_runs() for c in approvals.pending_for(rid)]}


class ScheduleIn(BaseModel):
    params: dict = {}


@router.post("/upcoming")
def upcoming(body: ScheduleIn):
    """The next runs a trigger gives, while it is being set (the form shows them)."""
    return {"upcoming": schedule.upcoming(body.params)}


@router.get("/node-types")
def node_types():
    return {**nodes.catalogue(), "google": google_connected()}


@router.get("/templates")
def list_templates():
    return {"templates": templates.listing(_lang())}


class CreateIn(BaseModel):
    name: str = ""
    template: str = ""
    workflow: dict | None = None  # a draft from /draft, or an imported workflow


@router.post("")
def create(body: CreateIn):
    if body.template:
        wf = templates.build(body.template, _lang())
        if not wf:
            raise fail(404, "wf_template_gone", "Unknown template")
    elif body.workflow:
        wf = {k: v for k, v in body.workflow.items() if k not in ("id", "next_at", "last_run")}
    else:
        wf = store.blank(body.name)
    wf["id"] = store.new_id()
    wf["enabled"] = False  # a new workflow never starts on its own before the user switches it on
    return _out(store.save(wf, keep_state=False))


@router.get("/{wid}")
def get_one(wid: str):
    return _out(_need(wid))


@router.put("/{wid}")
def update(wid: str, body: dict):
    _need(wid)
    wf = store.save({**body, "id": wid})
    if not schedule.timed(wf) and wf.get("next_at"):
        store.patch_state(wid, next_at=None)
    elif schedule.timed(wf):  # a changed time takes effect at once, not after the old due time
        try:
            store.patch_state(wid, next_at=schedule.next_due((nodes.trigger_of(wf) or {}).get("params") or {},
                                                             time.time()))
        except (ValueError, TypeError):
            pass
    return _out(store.get(wid) or wf)


class SwitchIn(BaseModel):
    on: bool


@router.put("/{wid}/enabled")
def switch(wid: str, body: SwitchIn):
    """Only the switch: a list or an editor that holds an older copy of the steps never writes them back with it."""
    return update(wid, {**_need(wid), "enabled": body.on})


@router.delete("/{wid}")
async def remove(wid: str):
    """The automation with its history, wherever it stands: its runs, the office's tasks it gave and their chats."""
    from .. import gone
    if not store.get(wid):
        return {"ok": False}
    return {"ok": True, "gone": await gone.wipe(wids=[wid])}


@router.delete("/{wid}/runs/{rid}")
async def remove_run(wid: str, rid: str):
    from .. import gone
    _need(wid)
    return {"ok": True, "gone": await gone.wipe(runs=[(wid, rid)])}


@router.post("/{wid}/run")
async def run(wid: str):
    wf = _need(wid)
    return _start(wf, {"kind": "manual"})


def _start(wf: dict, trigger: dict | None = None, **how) -> dict:
    if engine.running_for(wf["id"]):
        raise fail(409, "wf_running", "This workflow is already running")
    try:
        return {"run_id": engine.start(wf, trigger, **how)}
    except ValueError as e:
        raise HTTPException(400, str(e)) from None


@router.post("/{wid}/runs/{rid}/resume")
async def resume(wid: str, rid: str):
    """A new run that goes on where that one stopped: its finished steps are taken over, not run again."""
    wf = _need(wid)
    old = store.get_run(wid, rid)
    if not old:
        raise fail(404, "wf_run_gone", "This run is no longer in the history")
    return _start(wf, reuse=old)


@router.post("/{wid}/nodes/{nid}/try")
async def try_step(wid: str, nid: str):
    """One step alone, with the results of the newest run that has them."""
    wf = _need(wid)
    if not any(n["id"] == nid for n in wf["nodes"]):
        raise fail(404, "wf_gone", "Unknown step")
    olds = [r for r in (store.get_run(wid, x["id"]) for x in store.runs(wid, 8)) if r and r.get("nodes")]
    before = nodes._ancestors(wf).get(nid, set())
    best = max(olds, key=lambda r: sum(r["nodes"].get(b, {}).get("status") == "done" for b in before), default=None)
    return _start(wf, {"kind": "manual"}, reuse=best or {"nodes": {}}, only=nid)


@router.post("/runs/{rid}/stop")
async def stop(rid: str):  # async: the signal is given on the loop the run waits on
    return {"ok": engine.stop(rid)}


@router.get("/{wid}/runs")
def runs(wid: str):
    _need(wid)
    return {"runs": store.runs(wid)}


@router.get("/{wid}/runs/{rid}")
def run_detail(wid: str, rid: str):
    live = engine._RUNNING.get(rid)  # while it runs, the file on the disk is a step behind
    r = live["run"] if live else store.get_run(wid, rid)
    if not r:
        raise fail(404, "wf_run_gone", "This run is no longer in the history")
    root, info = store.files_dir(wid), {}
    for f in {f for v in r["nodes"].values() for f in v.get("files") or []}:
        try:
            st = (root / f).stat()
            # a later run wrote the same path: the file is that run's now, and the page says so
            info[f] = {"size": st.st_size, "changed": bool(r.get("ended") and st.st_mtime > r["ended"] + 2)}
        except OSError:
            info[f] = {"gone": True}
    return {**r, "file_info": info}


def _file(wid: str, path: str):
    _need(wid)
    try:
        p = policy.resolve_in(store.files_dir(wid), path)
    except (PermissionError, ValueError):
        raise fail(403, "path_escape", "Outside the workflow folder") from None
    if not p.is_file():
        raise fail(404, "file_not_found", "File not found")
    return p


# The same addresses the chat's files have (/fs/raw, /fs/slides), so the app's own viewers open a workflow's files too.
@router.get("/{wid}/fs/raw")
@router.get("/{wid}/file")
def file(wid: str, path: str, download: bool = False):
    p = _file(wid, path)
    # always with its name: without it the browser saved the file as "file", which nothing could open (2026-12-22)
    return policy.shown(p, download)


@router.get("/{wid}/fs/slides")
def slides(wid: str, path: str):
    p = _file(wid, path)
    from ..tools import slides_view
    try:
        return slides_view.slides(p)
    except Exception as e:  # noqa: BLE001
        raise fail(400, "bad_document", f"Unreadable presentation: {e}") from None


@router.post("/{wid}/folder/open")
def open_folder(wid: str):
    _need(wid)
    from .. import environment
    try:
        environment.reveal(store.files_dir(wid))
    except OSError as e:
        raise fail(500, "open_failed", str(e)) from None
    return {"ok": True}


class RevealIn(BaseModel):
    path: str


@router.post("/{wid}/fs/reveal")
def reveal_file(wid: str, body: RevealIn, request: Request):
    from .. import environment
    if request.scope.get("aiiq_remote"):
        raise fail(403, "reveal_local_only", "The file manager opens on the computer the app runs on, not here")
    p = _file(wid, body.path)
    try:
        environment.reveal(p, select=True)
    except OSError as e:
        raise fail(500, "open_failed", str(e)) from None
    return {"ok": True}


@router.get("/{wid}/folder")
def folder(wid: str):
    _need(wid)
    return {"path": str(store.files_dir(wid))}


# ---------- a workflow from one sentence ----------
class DraftIn(BaseModel):
    text: str
    model: str = ""


DRAFT_PROMPT = """Turn the user's request into an automation workflow for this app. Answer with ONE JSON object only:
{"name": "...", "description": "...", "nodes": [...], "edges": [{"from": "id", "to": "id", "cond": ""}]}

Node shapes (ids: short lowercase words, unique):
- {"id": "trigger", "type": "trigger", "label": "...", "params": {"kind": "manual"}} or kind "daily" with "time": "HH:MM"
  and "days": [0-6, 0 = Sunday], kind "interval" with "minutes", kind "cron" with "cron": "m h dom mon dow", or kind
  "message" with "channel": "telegram|discord|whatsapp|sms|webhook" (a message someone sends starts the run; optional
  "match": "comma separated keywords", "allow": "allowed senders"). Exactly one.
  Kind "monthly" has "day": 1-31 and "time"; kind "once" has "at": "YYYY-MM-DDTHH:MM" (one date, today is %TODAY%).
- {"id": "...", "type": "reply", "label": "...", "params": {"text": "{{answer.output}}"}} answers the sender of the
  message that started the run, on the same channel (only with a "message" trigger). The message is {{trigger.text}},
  the sender {{trigger.name}} / {{trigger.from}}.
- {"id": "...", "type": "ai", "label": "...", "params": {"prompt": "...", "json": false}} a model writes text; with
  "json": true it answers JSON and later nodes read fields as {{id.json.field}} or {{id.json.items.0.field}}.
- {"id": "...", "type": "tool", "label": "...", "params": {"tool": "<name>", "args": {...}}} one of the tools below.
- {"id": "...", "type": "gdrive", "label": "...", "params": {"file": "{{id.file}}", "folder": ""}} uploads a file to Google Drive.
- {"id": "...", "type": "gmail", "label": "...", "params": {"to": "me", "subject": "...", "text": "...", "files": "{{id.file}}"}} sends an
  e-mail ("me" = the user's own address; "files" is optional).
- {"id": "...", "type": "gsheet", "label": "...", "params": {"sheet": "<address of the sheet>", "tab": "", "rows": "a | b | c"}} adds rows to
  a Google sheet, one line per row; only when the user gave the sheet's address.
- {"id": "...", "type": "condition", "label": "...", "params": {"match": "all|any", "rules": [{"left": "{{id.output}}", "op": "contains|not_contains|equals|not_equals|not_empty|empty|gt|lt|ai|regex", "right": "..."}]}}
  then edges with "cond": "true" or "false" choose the branch. Op "ai": a model answers the yes / no question in "right" about "left".
- {"id": "...", "type": "team", "label": "...", "params": {"task": "..."}} the user's office team (several agents that write files, run
  commands and research together) does one whole job from this text; its answer is {{id.output}}, its files {{id.files}}. For a job that
  needs many steps; not for a single text (ai) or a single tool.
- {"id": "...", "type": "delay", "params": {"seconds": 60}} or {"until": "HH:MM"}
- {"id": "...", "type": "notify", "label": "...", "params": {"title": "...", "text": "..."}} a notification on the computer and paired phones
  (the channels of Settings > Notifications); only when the request names channels add "channels": a list of
  desktop|push|discord|telegram|sms.

Templates in any text: {{id.output}} (a node's text), {{id.file}} / {{id.files}} (files it wrote),
{{trigger.date}}, {{trigger.time}}, {{now}}. Files go in relative paths (images/a.png, videos/x.mp4).
Write labels and texts in %LANG%. Use only the tools listed. Keep it short: only the steps the request needs.

Rules (a run fails when one is broken):
- An "ai" node only WRITES text with a language model: it cannot search the web, open pages, draw pictures, speak or
  make files. Searching = web_search / research / fetch_url, pictures = generate_image (or stock_photo), voice =
  text_to_speech, video from pictures + voice + captions + music = edit_video, documents = make_doc.
- {{id.json.field}} works only when node "id" is an ai node with "json": true AND its prompt spells out that exact
  JSON shape, e.g. Answer as JSON: {"title": "...", "items": [{"caption": "...", "image": "..."}]}. Read only the
  fields that prompt names. A reference may only point at a node that runs earlier on the same path (an edge chain).
- Arguments: use the names listed for the tool; a value marked a|b|c must be one of those; leave optional ones out
  (no "standard" / "default" placeholders); booleans are true / false, numbers are plain numbers.
- Notifications use a "notify" node.

Example (a daily news video; copy this pattern for video requests):
{"nodes": [
 {"id": "trigger", "type": "trigger", "params": {"kind": "daily", "time": "10:00", "days": [0,1,2,3,4,5,6]}},
 {"id": "news", "type": "tool", "params": {"tool": "web_search", "args": {"query": "science news {{trigger.date}}"}}},
 {"id": "script", "type": "ai", "params": {"json": true, "prompt": "Pick 3 stories from these results. Answer as JSON: {\\"title\\": \\"...\\", \\"items\\": [{\\"caption\\": \\"one sentence\\", \\"image\\": \\"English picture description\\"}], \\"narration\\": \\"the whole voice-over\\"}\\n\\n{{news.output}}"}},
 {"id": "img1", "type": "tool", "params": {"tool": "generate_image", "args": {"prompt": "{{script.json.items.0.image}}", "path": "images/1.png", "width": 1280, "height": 720}}},
 (img2, img3 the same with items.1 / items.2)
 {"id": "voice", "type": "tool", "params": {"tool": "text_to_speech", "args": {"text": "{{script.json.narration}}", "path": "audio/voice.mp3", "language": "%LCODE%", "studio": "video"}}},
 {"id": "video", "type": "tool", "params": {"tool": "edit_video", "args": {"timeline": "{\\"photos\\": [\\"images/1.png\\", \\"images/2.png\\", \\"images/3.png\\"], \\"title\\": \\"{{script.json.title}}\\", \\"captions\\": [\\"{{script.json.items.0.caption}}\\", \\"{{script.json.items.1.caption}}\\", \\"{{script.json.items.2.caption}}\\"], \\"narration\\": \\"audio/voice.mp3\\", \\"music\\": \\"corporate\\", \\"subtitles\\": true, \\"output\\": \\"videos/news-{{trigger.date}}.mp4\\"}"}}, "timeout": 1800},
 {"id": "done", "type": "notify", "params": {"title": "The video is ready", "text": "{{video.file}}"}}],
 "edges": [trigger->news->script->img1->img2->img3->voice->video->done]}

Tools (name: args, * = required; a|b = allowed values):
%TOOLS%

The user's request:
%TEXT%"""


def _tool_lines() -> str:
    """One line per tool: its arguments with type or allowed values (the model wrote voice="standard",
    studio="true" when it saw only the names), then the first sentence of its description."""
    lines = []
    for t in nodes.catalogue()["tools"]:
        props = t["schema"]["properties"]
        req = set(t["schema"]["required"])
        args = []
        for k, sch in props.items():
            kind = "|".join(str(c) for c in sch.get("enum") if str(c)) if sch.get("enum") else \
                {"integer": "int", "number": "num", "boolean": "bool", "array": "list", "object": "obj"}.get(
                    sch.get("type"), "")
            args.append(f"{k}{'*' if k in req else ''}" + (f" ({kind})" if kind else ""))
        first = re.split(r"(?<=[.!?])\s", t["description"].strip(), maxsplit=1)[0][:140]
        lines.append(f"- {t['name']}: {', '.join(args)[:400] or '-'} — {first}")
    return "\n".join(lines)


def layout(wf: dict) -> dict:
    """Positions for nodes that came without one: a vertical chain in dependency order, branches side by side."""
    order = nodes.order(wf) or [n["id"] for n in wf["nodes"]]
    by = {n["id"]: n for n in wf["nodes"]}
    depth: dict[str, int] = {}
    for nid in order:
        ins = [e["from"] for e in wf["edges"] if e["to"] == nid]
        depth[nid] = max((depth.get(i, 0) + 1 for i in ins), default=0)
    col: dict[int, int] = {}
    for nid in order:
        n = by[nid]
        if not n.get("pos") or (not n["pos"].get("x") and not n["pos"].get("y")):
            d = depth[nid]
            n["pos"] = {"x": 120 + col.get(d, 0) * 300, "y": 40 + d * 150}
            col[d] = col.get(d, 0) + 1
    return wf


def _balance(s: str) -> str:
    """Brackets set right outside strings: a closer that matches nothing open is dropped, closers still missing at the
    end are added. 120B's draft had one '}' too many after the edges ("Extra data", retest 2026-12-08)."""
    out, stack, in_str, esc = [], [], False, False
    for ch in s:
        if in_str:
            out.append(ch)
            if ch == '"' and not esc:
                in_str = False
            esc = (ch == "\\") and not esc
            continue
        if ch == '"':
            in_str, esc = True, False
        elif ch in "{[":
            stack.append("}" if ch == "{" else "]")
        elif ch in "}]":
            if not stack or stack[-1] != ch:
                continue  # stray closer
            stack.pop()
        out.append(ch)
    return "".join(out) + "".join(reversed(stack))


def draft_json(answer: str) -> dict:
    """The workflow object from a model's answer: in a fence or with words around it, raw line breaks inside strings,
    trailing commas, // comments. ValueError says where it broke (the repair round fixes that spot)."""
    s = re.sub(r"<think>.*?</think>", "", answer or "", flags=re.S).strip()
    s = re.sub(r"^```(?:json)?\s*|\s*```$", "", s.strip())
    start, end = s.find("{"), s.rfind("}")
    if start < 0 or end <= start:
        raise ValueError("no JSON object in the answer")
    s = s[start:end + 1]
    last = None
    for fix in (lambda x: x, lambda x: re.sub(r",\s*([\]}])", r"\1", x),
                lambda x: re.sub(r",\s*([\]}])", r"\1", re.sub(r"(?m)^\s*//[^\n]*$", "", x)),
                lambda x: _balance(re.sub(r",\s*([\]}])", r"\1", re.sub(r"(?m)^\s*//[^\n]*$", "", x)))):
        try:
            v = json.JSONDecoder(strict=False).decode(fix(s))
            if isinstance(v, dict):
                return v
            last = ValueError("the JSON is not an object")
        except ValueError as e:
            last = e
    e = last
    pos = getattr(e, "pos", None)
    near = f", near {s[max(0, pos - 40):pos + 40]!r}" if isinstance(pos, int) else ""
    raise ValueError(f"{getattr(e, 'msg', e)} at line {getattr(e, 'lineno', '?')} column {getattr(e, 'colno', '?')}{near}")


@router.post("/draft")
async def draft(body: DraftIn):
    from ..llm import router as llm
    from ..llm.providers import ProviderError
    text = body.text.strip()
    if not text:
        raise fail(400, "wf_describe", "Describe the workflow")
    mid = body.model.strip()
    if not mid:
        mid, _ = await llm.pick("reasoning", 6000)
        mid = mid or load_settings().get("active_model") or ""
    if not mid:
        raise fail(400, "wf_no_model", "No model is set up")
    prompt = DRAFT_PROMPT.replace("%LANG%", nodes.lang_name(_lang())).replace("%LCODE%", _lang() or "en") \
        .replace("%TODAY%", time.strftime("%Y-%m-%d")) \
        .replace("%TOOLS%", _tool_lines()).replace("%TEXT%", text[:4000])
    problems: list[str] = []
    messages = [{"role": "system", "content": "You design automation workflows. Answer with JSON only."},
                {"role": "user", "content": prompt}]
    # a local model writes the object under constrained decoding (Cyber Coder's three drafts were all invalid JSON)
    # cloud servers with a JSON mode get it as well (providers.JSON_MODE_HOSTS; EVREN's wf_table draft was invalid, I6)
    opts = {"json": True}
    for _ in range(3):  # up to two repair rounds when the graph has problems
        try:  # the model's own error (quota, sign-in, a program that failed) instead of a bare "Internal Server Error"
            answer = await llm.complete(mid, messages, opts)
        except ProviderError as e:
            raise HTTPException(502, f"{mid}: {e}") from None
        try:
            data = draft_json(answer)
        except ValueError as e:
            problems = [f"The answer was not valid JSON ({e}). Answer with the JSON object only: double quotes, "
                        "no comments, no trailing commas, \\n for line breaks inside strings."]
        else:
            wf = nodes.close_refs(store.normalize({**data, "id": "draft"}))
            problems = nodes.check(wf, strict=True)
            if not problems:
                return {"workflow": layout(wf), "model": mid}
        messages += [{"role": "assistant", "content": answer},
                     {"role": "user", "content": "Fix these problems and answer with the whole JSON again: "
                                                 + " ".join(problems)}]
    raise HTTPException(422, {"code": "wf_draft_bad", "message": "The model could not make a valid workflow", "problems": problems[:3]})
