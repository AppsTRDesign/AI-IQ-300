"""/api/workflows: the editor's API (list, save, run, stop, history, files, templates, a draft from a sentence)."""
from __future__ import annotations

import json
import re
import time

from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel

from .. import policy
from ..config import load_settings
from . import engine, nodes, schedule, store, templates

router = APIRouter(prefix="/api/workflows")


def _lang() -> str:
    return load_settings().get("language") or "en"


def _out(wf: dict) -> dict:
    """A workflow for the editor: its problems and the next timed run alongside."""
    return {**wf, "problems": nodes.check(wf), "running": engine.running_for(wf["id"])}


def _need(wid: str) -> dict:
    wf = store.get(wid)
    if not wf:
        raise HTTPException(404, "Unknown workflow")
    return wf


@router.get("")
def list_workflows():
    return {"workflows": [_out(w) for w in store.all_workflows()], "running": engine.running()}


@router.get("/node-types")
def node_types():
    return nodes.catalogue()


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
            raise HTTPException(404, "Unknown template")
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
        except ValueError:
            pass
    return _out(store.get(wid) or wf)


@router.delete("/{wid}")
def remove(wid: str):
    if rid := engine.running_for(wid):
        engine.stop(rid)
    return {"ok": store.delete(wid)}


@router.post("/{wid}/run")
async def run(wid: str):
    wf = _need(wid)
    if engine.running_for(wid):
        raise HTTPException(409, "This workflow is already running")
    try:
        rid = engine.start(wf, {"kind": "manual"})
    except ValueError as e:
        raise HTTPException(400, str(e)) from None
    return {"run_id": rid}


@router.post("/runs/{rid}/stop")
def stop(rid: str):
    return {"ok": engine.stop(rid)}


@router.get("/{wid}/runs")
def runs(wid: str):
    _need(wid)
    return {"runs": store.runs(wid)}


@router.get("/{wid}/runs/{rid}")
def run_detail(wid: str, rid: str):
    r = store.get_run(wid, rid)
    if not r:
        live = next((x for x in engine._RUNNING.values() if x["run"]["id"] == rid), None)
        if not live:
            raise HTTPException(404, "Unknown run")
        r = live["run"]
    return r


@router.get("/{wid}/file")
def file(wid: str, path: str, download: bool = False):
    _need(wid)
    try:
        p = policy.resolve_in(store.files_dir(wid), path)
    except (PermissionError, ValueError):
        raise HTTPException(403, "Outside the workflow folder") from None
    if not p.is_file():
        raise HTTPException(404)
    return FileResponse(p, filename=p.name if download else None,
                        content_disposition_type="attachment" if download else "inline")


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
  and "days": [0-6, 0 = Sunday], kind "interval" with "minutes", kind "cron" with "cron": "m h dom mon dow". Exactly one.
- {"id": "...", "type": "ai", "label": "...", "params": {"prompt": "...", "json": false}} a model writes text; with
  "json": true it answers JSON and later nodes read fields as {{id.json.field}} or {{id.json.items.0.field}}.
- {"id": "...", "type": "tool", "label": "...", "params": {"tool": "<name>", "args": {...}}} one of the tools below.
- {"id": "...", "type": "condition", "label": "...", "params": {"left": "{{id.output}}", "op": "contains|not_contains|equals|not_equals|not_empty|empty|regex|gt|lt", "right": "..."}}
  then edges with "cond": "true" or "false" choose the branch.
- {"id": "...", "type": "delay", "params": {"seconds": 60}}
- {"id": "...", "type": "notify", "label": "...", "params": {"title": "...", "text": "..."}} a notification on the computer and paired phones.

Templates in any text: {{id.output}} (a node's text), {{id.file}} / {{id.files}} (files it wrote),
{{trigger.date}}, {{trigger.time}}, {{now}}. Files go in relative paths (images/a.png, videos/x.mp4).
Write labels and texts in %LANG%. Use only the tools listed. Keep it short: only the steps the request needs.

Tools (name: required args | other args):
%TOOLS%

The user's request:
%TEXT%"""


def _tool_lines() -> str:
    lines = []
    for t in nodes.catalogue()["tools"]:
        props = t["schema"]["properties"]
        req = t["schema"]["required"]
        first = re.split(r"(?<=[.!?])\s", t["description"].strip(), maxsplit=1)[0][:140]
        lines.append(f"- {t['name']}: {', '.join(req) or '-'} | {', '.join(k for k in props if k not in req)[:120]}"
                     f" — {first}")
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


@router.post("/draft")
async def draft(body: DraftIn):
    from ..llm import router as llm
    text = body.text.strip()
    if not text:
        raise HTTPException(400, "Describe the workflow")
    mid = body.model.strip()
    if not mid:
        mid, _ = await llm.pick("reasoning", 6000)
        mid = mid or load_settings().get("active_model") or ""
    if not mid:
        raise HTTPException(400, "No model is set up")
    prompt = DRAFT_PROMPT.replace("%LANG%", "Turkish" if _lang() == "tr" else "English") \
        .replace("%TOOLS%", _tool_lines()).replace("%TEXT%", text[:4000])
    problems: list[str] = []
    messages = [{"role": "system", "content": "You design automation workflows. Answer with JSON only."},
                {"role": "user", "content": prompt}]
    for _ in range(2):  # one repair round when the first graph has problems
        answer = await llm.complete(mid, messages, {})
        raw = re.sub(r"^```(?:json)?\s*|\s*```$", "", answer.strip())
        m = re.search(r"\{.*\}", raw, re.S)
        try:
            data = json.loads(m.group(0) if m else raw)
        except ValueError:
            problems = ["The answer was not valid JSON."]
        else:
            wf = store.normalize({**data, "id": "draft"})
            problems = nodes.check(wf)
            if not problems:
                return {"workflow": layout(wf), "model": mid}
        messages += [{"role": "assistant", "content": answer},
                     {"role": "user", "content": "Fix these problems and answer with the whole JSON again: "
                                                 + " ".join(problems)}]
    raise HTTPException(422, "The model could not make a valid workflow: " + " ".join(problems[:3]))
