"""The node catalogue and the graph helpers the engine and the editor share.

Built-in node types:
    trigger    how a run starts: manual, daily (time + weekdays), interval (minutes), cron (5 fields)
    ai         a prompt to a model (any model, or the most available one of the pool); optional JSON answer
    tool       any tool of the registry (the same call the agents make), arguments as a form from its schema
    condition  compares a template with a value; edges marked "true" / "false" pick the branch
    delay      waits a number of seconds
    notify     a notification on every open app window (computer and paired phones)

Templates: {{node_id}} or {{node_id.output}} is the text a node produced, {{node_id.files}} the files it wrote
(one per line), {{node_id.json.key}} a field of an AI node's JSON answer, {{trigger.time}} / {{trigger.date}} /
{{now}} the run's start time, {{workflow.name}}."""
from __future__ import annotations

import json
import re
from collections import deque

BUILTIN = ("trigger", "ai", "tool", "condition", "delay", "notify")
CONDITION_OPS = ("contains", "not_contains", "equals", "not_equals", "not_empty", "empty", "regex", "gt", "lt")
TRIGGER_KINDS = ("manual", "daily", "interval", "cron")

# Tools that only make sense inside an agent's conversation (its to-do list, its tool groups, its team, a hand-off
# to the user in the browser): not offered as workflow nodes.
AGENT_ONLY = {"todo", "need_tools", "use_skill", "team", "browser_handoff", "save_catalog", "remember", "recall",
              "symbols", "impact", "mcp_add", "mcp_search"}

# The palette groups tools by what they do (the editor shows the group as a heading).
GROUPS = {
    "web": ("web_search", "fetch_url", "research", "web_screenshot", "browser_check", "places", "my_location"),
    "media": ("generate_image", "stock_photo", "edit_video", "animate_image", "generate_video", "text_to_speech",
              "speech_to_text", "inspect_media", "render_diagram"),
    "files": ("write_file", "edit_file", "read_file", "list_dir", "delete_file", "read_document", "make_doc",
              "doc_template", "search_code"),
    "system": ("run", "start", "stop", "system_info", "hardware_info", "software_info", "wsl_env", "mobile_env",
               "mobile_info"),
    "services": ("mcp", "google", "ask_model"),
}
_GROUP_OF = {t: g for g, names in GROUPS.items() for t in names}


def catalogue() -> dict:
    """Node types for the editor's palette: the built-ins and every registry tool with its argument schema."""
    from ..tools.registry import TOOLS
    tools = []
    for name, spec in TOOLS.items():
        if name in AGENT_ONLY:
            continue
        tools.append({"name": name, "group": _GROUP_OF.get(name, "browser" if name.startswith("browser_") else "other"),
                      "description": spec.description, "main": spec.main,
                      "schema": {"type": "object", "properties": spec.params, "required": list(spec.required)}})
    return {"builtin": list(BUILTIN), "tools": tools, "condition_ops": list(CONDITION_OPS),
            "trigger_kinds": list(TRIGGER_KINDS)}


def trigger_of(wf: dict) -> dict | None:
    return next((n for n in wf.get("nodes") or [] if n.get("type") == "trigger"), None)


def check(wf: dict) -> list[str]:
    """Problems that stop a workflow from running (shown in the editor, refused by the engine)."""
    from ..tools.registry import TOOLS
    from .schedule import parse_cron
    errs = []
    nodes = wf.get("nodes") or []
    triggers = [n for n in nodes if n["type"] == "trigger"]
    if len(triggers) != 1:
        errs.append("A workflow needs exactly one trigger node.")
    ids = {n["id"] for n in nodes}
    for n in nodes:
        p, t = n.get("params") or {}, n["type"]
        if t not in BUILTIN:
            errs.append(f"{n['id']}: unknown node type '{t}'.")
        elif t == "tool":
            name = p.get("tool") or ""
            if name not in TOOLS or name in AGENT_ONLY:
                errs.append(f"{n['id']}: choose a tool (unknown: '{name}').")
        elif t == "ai" and not str(p.get("prompt") or "").strip():
            errs.append(f"{n['id']}: the AI node needs a prompt.")
        elif t == "condition" and p.get("op") not in CONDITION_OPS:
            errs.append(f"{n['id']}: choose a comparison.")
        elif t == "trigger":
            kind = p.get("kind") or "manual"
            if kind not in TRIGGER_KINDS:
                errs.append(f"{n['id']}: unknown trigger '{kind}'.")
            elif kind == "daily" and not re.fullmatch(r"([01]?\d|2[0-3]):[0-5]\d", str(p.get("time") or "")):
                errs.append(f"{n['id']}: give the time as HH:MM.")
            elif kind == "interval" and not (1 <= _num(p.get("minutes"), 0) <= 10080):
                errs.append(f"{n['id']}: the interval is 1 to 10080 minutes.")
            elif kind == "cron":
                try:
                    parse_cron(str(p.get("cron") or ""))
                except ValueError as e:
                    errs.append(f"{n['id']}: {e}")
    for e in wf.get("edges") or []:
        if e["to"] in {n["id"] for n in triggers}:
            errs.append("Nothing can lead into the trigger.")
        if e["from"] not in ids or e["to"] not in ids:
            errs.append("An edge points to a missing node.")
    if order(wf) is None:
        errs.append("The workflow has a loop; edges must go one way.")
    return errs


def order(wf: dict) -> list[str] | None:
    """Node ids in dependency order (Kahn), or None when the edges form a cycle."""
    ids = [n["id"] for n in wf.get("nodes") or []]
    indeg = {i: 0 for i in ids}
    outs: dict[str, list[str]] = {i: [] for i in ids}
    for e in wf.get("edges") or []:
        if e["from"] in indeg and e["to"] in indeg:
            indeg[e["to"]] += 1
            outs[e["from"]].append(e["to"])
    # the trigger first, then the order the nodes were placed in (stable for the same graph)
    q = deque(sorted((i for i in ids if indeg[i] == 0), key=lambda i: (i != "trigger", ids.index(i))))
    out = []
    while q:
        i = q.popleft()
        out.append(i)
        for j in outs[i]:
            indeg[j] -= 1
            if indeg[j] == 0:
                q.append(j)
    return out if len(out) == len(ids) else None


def _num(v, default: float) -> float:
    try:
        return float(v)
    except (TypeError, ValueError):
        return default


# ---------- templates ----------
TPL = re.compile(r"\{\{\s*([\w-]+)(?:\.([\w.-]+))?\s*\}\}")


def render(value, ctx: dict):
    """Fill {{...}} in a string (or in every string of a dict / list). Unknown names stay as written, so a typo
    shows up in the output instead of silently becoming empty."""
    if isinstance(value, dict):
        return {k: render(v, ctx) for k, v in value.items()}
    if isinstance(value, list):
        return [render(v, ctx) for v in value]
    if not isinstance(value, str) or "{{" not in value:
        return value
    # a JSON text (a video timeline, MCP arguments): filled-in values are escaped, so a quote or a line break in a
    # model's answer keeps the JSON valid
    head = value.lstrip()
    as_json = head[:1] == "[" or (head[:1] == "{" and head[:2] != "{{")

    def one(m: re.Match) -> str:
        out = _one(m)
        return json.dumps(out, ensure_ascii=False)[1:-1] if as_json and out != m.group(0) else out

    def _one(m: re.Match) -> str:
        name, path = m.group(1), m.group(2) or ""
        if name in ("now",) and not path:
            return ctx["trigger"]["datetime"]
        src = ctx.get("trigger") if name == "trigger" else ctx.get("workflow") if name == "workflow" \
            else (ctx.get("nodes") or {}).get(name)
        if src is None:
            return m.group(0)
        if name in ("trigger", "workflow"):
            return str(src.get(path or "datetime" if name == "trigger" else path or "name", m.group(0)))
        if not path or path == "output":
            return str(src.get("output") or "")
        if path == "files":
            return "\n".join(src.get("files") or [])
        if path == "file":
            return (src.get("files") or [""])[0]
        if path == "ok":
            return "true" if src.get("status") == "done" else "false"
        if path.startswith("json"):
            data = src.get("json")
            for part in [p for p in path.split(".")[1:] if p]:
                if isinstance(data, dict):
                    data = data.get(part)
                elif isinstance(data, list) and part.isdigit() and int(part) < len(data):
                    data = data[int(part)]
                else:
                    data = None
                    break
            return data if isinstance(data, str) else json.dumps(data, ensure_ascii=False) if data is not None else ""
        return m.group(0)

    return TPL.sub(one, value)


def compare(left: str, op: str, right: str) -> bool:
    left, right = str(left or ""), str(right or "")
    if op == "contains":
        return right.lower() in left.lower()
    if op == "not_contains":
        return right.lower() not in left.lower()
    if op == "equals":
        return left.strip() == right.strip()
    if op == "not_equals":
        return left.strip() != right.strip()
    if op == "not_empty":
        return bool(left.strip())
    if op == "empty":
        return not left.strip()
    if op == "regex":
        try:
            return re.search(right, left, re.I | re.M) is not None
        except re.error:
            return False
    if op in ("gt", "lt"):
        a, b = _num(re.sub(r"[^\d.,-]", "", left).replace(",", "."), float("nan")), _num(right.replace(",", "."), float("nan"))
        if a != a or b != b:  # NaN: not a number on one side
            return False
        return a > b if op == "gt" else a < b
    return False
