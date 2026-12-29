"""The node catalogue and the graph helpers the engine and the editor share.

Built-in node types:
    trigger    how a run starts: manual, daily (time + weekdays), monthly (day + time), once (date + time),
               interval (minutes), cron (5 fields), message
    ai         a prompt to a model (any model, or the most available one of the pool); optional JSON answer
    tool       any tool of the registry (the same call the agents make), arguments as a form from its schema
    gdrive     uploads files to Google Drive; gmail sends an e-mail; gsheet adds rows to a Google sheet
    condition  one or more rules (all / any; a rule can be a question to a model); edges marked "true" / "false"
               pick the branch
    delay      waits a number of seconds, or until a time of day
    notify     a notification on every open app window (computer and paired phones)
    reply      an answer to the message that started the run (Telegram, Discord, WhatsApp, SMS, web hook)

Templates: {{node_id}} or {{node_id.output}} is the text a node produced, {{node_id.files}} the files it wrote
(one per line), {{node_id.link}} the address of what it made (Drive, a sheet), {{node_id.json.key}} a field of an AI node's JSON answer, {{trigger.time}} / {{trigger.date}} /
{{now}} the run's start time, {{workflow.name}}; for a message trigger {{trigger.text}}, {{trigger.from}} (the
sender), {{trigger.name}}, {{trigger.channel}} and {{trigger.chat}}."""
from __future__ import annotations

import datetime as dt
import json
import re
from collections import deque

GOOGLE_STEPS = ("gdrive", "gmail", "gsheet")
BUILTIN = ("trigger", "ai", "tool", *GOOGLE_STEPS, "condition", "delay", "notify", "reply", "team")
CONDITION_OPS = ("contains", "not_contains", "equals", "not_equals", "not_empty", "empty", "gt", "lt", "ai", "regex")
TRIGGER_KINDS = ("manual", "daily", "monthly", "once", "interval", "cron", "message")
# Where a "message received" trigger listens (workflows/inbox.py): a Telegram bot (polling), a Discord bot
# (gateway), the WhatsApp Cloud API and SMS / any service through a web hook on the remote-control tunnel.
MESSAGE_CHANNELS = ("telegram", "discord", "whatsapp", "sms", "webhook")
LANG_NAMES = {"tr": "Turkish", "en": "English", "de": "German", "fr": "French", "pt": "Portuguese",
              "ja": "Japanese", "zh": "Simplified Chinese", "ar": "Arabic"}


def lang_name(code: str) -> str:
    """The language a model is asked to write in: the app's language (eight of them; English for any other)."""
    return LANG_NAMES.get(code or "en", "English")


class Say:
    """Texts the workflow engine writes for people, in the app's language (languages/*.json wf_e_<key>), English
    as the fallback and for a model's draft."""

    def __init__(self, lang: str = "en") -> None:
        self.lang = lang or "en"

    def __call__(self, key: str, fallback: str, **values) -> str:
        if self.lang == "en":
            return fallback.format(**values)
        from ..agents.checks import ui_text
        return ui_text(self.lang, "wf_e_" + key, fallback, **values)


def shown(key: str, fallback: str, lang: str) -> str:
    """A name as the editor shows it (wftn_ tools, wfa_ fields, wf_type_ steps)."""
    from ..agents.checks import ui_text
    return ui_text(lang, key, fallback)


def titled(n: dict, lang: str = "en") -> str:
    """How the editor names a step: its own name, else the name of what it does."""
    if name := str(n.get("label") or "").strip():
        return name
    tool = str((n.get("params") or {}).get("tool") or "") if n.get("type") == "tool" else ""
    return shown(f"wftn_{tool}", tool.replace("_", " "), lang) if tool else shown(f"wf_type_{n.get('type')}", n["id"], lang)


def ui_lang() -> str:
    """The language of the request being served (X-AIIQ-Lang), else the saved setting (config.ui_lang)."""
    from ..config import ui_lang as request_lang
    return request_lang() or "en"

# Tools that only make sense inside an agent's conversation (its to-do list, its tool groups, its team, a hand-off
# to the user in the browser): not offered as workflow nodes.
AGENT_ONLY = {"todo", "need_tools", "use_skill", "team", "browser_handoff", "save_catalog", "remember", "recall",
              "symbols", "impact", "mcp_add", "mcp_search"}

TIME = r"(?:[01]?\d|2[0-3]):[0-5]\d"

# The palette groups tools by what they do (the editor shows the group as a heading).
GROUPS = {
    "web": ("web_search", "fetch_url", "research", "web_screenshot", "browser_check", "places", "my_location"),
    "media": ("generate_image", "stock_photo", "edit_video", "animate_image", "generate_video", "text_to_speech", "sound_effect",
              "speech_to_text", "inspect_media", "render_diagram"),
    "files": ("write_file", "edit_file", "read_file", "list_dir", "delete_file", "read_document", "make_doc",
              "doc_template", "search_code"),
    "system": ("run", "start", "stop", "system_info", "hardware_info", "software_info", "wsl_env", "mobile_env",
               "mobile_info"),
    "services": ("mcp", "google", "social", "ask_model"),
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


def check(wf: dict, strict: bool = False, lang: str = "en") -> list[str]:
    """Problems that stop a workflow from running (shown in the editor, refused by the engine).

    strict (a model's draft): also unknown argument names, values outside a tool's choices, references to a step
    that does not run before this one, and JSON fields the AI step's prompt never asks for. A draft's problems go
    back to the model: English, steps named by id. The editor's (2026-12-16: "everything in the automation is in
    English") are in the app's language, steps named by their title."""
    from ..tools.registry import TOOLS
    from .schedule import _cron_next, parse_cron
    say = Say("en" if strict else lang)
    who = (lambda n: n["id"]) if strict else (lambda n: titled(n, lang))
    errs = []
    nodes = wf.get("nodes") or []
    triggers = [n for n in nodes if n["type"] == "trigger"]
    if len(triggers) != 1:
        errs.append(say("one_trigger", "A workflow needs exactly one trigger node."))
    kind_of_trigger = ((triggers[0].get("params") or {}).get("kind") or "manual") if len(triggers) == 1 else ""
    ids = {n["id"] for n in nodes}
    for n in nodes:
        p, t, node = n.get("params") or {}, n["type"], who(n)
        if t not in BUILTIN:
            errs.append(say("unknown_type", "{node}: unknown node type '{type}'.", node=node, type=t))
        elif t == "tool":
            name = p.get("tool") or ""
            if name not in TOOLS or name in AGENT_ONLY:
                errs.append(say("choose_tool", "{node}: choose a tool (unknown: '{tool}').", node=node, tool=name))
            else:
                errs += _arg_problems(n, TOOLS[name], strict, say, node)
        elif t == "ai" and not str(p.get("prompt") or "").strip():
            errs.append(say("ai_prompt", "{node}: the AI step needs a prompt.", node=node))
        elif t == "team" and not str(p.get("task") or "").strip():
            errs.append(say("team_task", "{node}: write what the team should do.", node=node))
        elif t == "condition":
            from .steps import rules_of
            for r in rules_of(p):
                if r.get("op") not in CONDITION_OPS:
                    errs.append(say("choose_op", "{node}: choose a comparison.", node=node))
                elif r["op"] == "ai" and not str(r.get("right") or "").strip():
                    errs.append(say("ask_what", "{node}: write the question the model answers with yes or no.", node=node))
        elif t == "gdrive" and not str(p.get("file") or "").strip():
            errs.append(say("drive_file", "{node}: choose the file to upload.", node=node))
        elif t == "gsheet" and not (str(p.get("sheet") or "").strip() and str(p.get("rows") or "").strip()):
            errs.append(say("sheet_what", "{node}: give the sheet's address and the row to add.", node=node))
        elif t == "gmail" and not (str(p.get("subject") or "").strip() or str(p.get("text") or "").strip()):
            errs.append(say("mail_what", "{node}: write the subject or the text of the e-mail.", node=node))
        elif t == "delay" and p.get("until") and not re.fullmatch(TIME, str(p["until"])):
            errs.append(say("time_fmt", "{node}: give the time as HH:MM.", node=node))
        elif t == "reply":
            if not str(p.get("text") or "").strip():
                errs.append(say("reply_text", "{node}: write the reply (it can use {ref}).", node=node,
                                ref="{{trigger.text}}"))
            if kind_of_trigger and kind_of_trigger != "message":
                errs.append(say("reply_trigger", "{node}: a reply answers a message, so the trigger must be "
                                "'Message received'.", node=node))
        elif t == "trigger":
            kind = p.get("kind") or "manual"
            if kind not in TRIGGER_KINDS:
                errs.append(say("unknown_trigger", "{node}: unknown trigger '{kind}'.", node=node, kind=kind))
            elif kind in ("daily", "monthly") and not re.fullmatch(TIME, str(p.get("time") or "")):
                errs.append(say("time_fmt", "{node}: give the time as HH:MM.", node=node))
            elif kind == "daily" and p.get("days") == []:
                errs.append(say("no_day", "{node}: choose at least one day.", node=node))
            elif kind == "monthly" and not 1 <= _num(p.get("day"), 0) <= 31:
                errs.append(say("month_day", "{node}: the day of the month is 1 to 31.", node=node))
            elif kind == "once" and not re.fullmatch(r"\d{4}-\d\d-\d\dT" + TIME, str(p.get("at") or "")):
                errs.append(say("once_at", "{node}: choose the date and time.", node=node))
            elif kind == "interval" and not (1 <= _num(p.get("minutes"), 0) <= 10080):
                errs.append(say("interval", "{node}: the interval is 1 to 10080 minutes.", node=node))
            elif kind == "message" and p.get("channel") not in MESSAGE_CHANNELS:
                errs.append(say("msg_channel", "{node}: choose where the messages come from.", node=node))
            elif kind == "cron":
                try:
                    _cron_next(parse_cron(str(p.get("cron") or "")), dt.datetime.now())
                except ValueError as e:
                    key, fallback, values = e.said
                    errs.append(say("cron", "{node}: the cron expression is not valid ({error}).", node=node,
                                    error=say(key, fallback, **values)))
    for e in wf.get("edges") or []:
        if e["to"] in {n["id"] for n in triggers}:
            errs.append(say("into_trigger", "Nothing can lead into the trigger."))
        if e["from"] not in ids or e["to"] not in ids:
            errs.append(say("missing_edge", "A connection points to a missing step."))
    if order(wf) is None:
        errs.append(say("loop", "The workflow has a loop; connections must go one way."))
    else:
        errs += ref_problems(wf, strict, lang)
    return list(dict.fromkeys(errs))


def _arg_problems(n: dict, spec, strict: bool, say=None, node: str = "") -> list[str]:
    """A tool step's arguments against the tool's schema: required ones present; in strict mode also known names
    and values inside the tool's choices (a value with a {{template}} is checked at run time instead)."""
    say = say or Say("en")
    node = node or n["id"]
    p = n.get("params") or {}
    args = p.get("args") or {}
    out = []
    has_body = bool(str(p.get("body") or "").strip())
    for r in spec.required:
        if str(args.get(r) if args.get(r) is not None else "").strip() == "" and not (r == spec.main and has_body):
            out.append(say("needs_arg", "{node}: {tool} needs '{arg}'.", node=node, tool=spec.name, arg=r) if strict else
                       say("fill_field", "{node}: '{field}' is empty.", node=node, field=shown(f"wfa_{r}", r.replace("_", " "), say.lang)))
    if not strict:
        return out
    for k, v in args.items():
        sch = spec.params.get(k)
        if sch is None:
            out.append(f"{n['id']}: {spec.name} has no argument '{k}' (it has: {', '.join(spec.params)}).")
            continue
        if isinstance(v, str) and "{{" in v:
            continue
        choices = sch.get("enum")
        if choices and str(v).strip() not in [str(c) for c in choices]:
            out.append(f"{n['id']}: {spec.name} {k}='{v}' is not one of {', '.join(map(str, choices))}.")
        elif sch.get("type") in ("integer", "number") and str(v).strip() and _num(v, float("nan")) != _num(v, float("nan")):
            out.append(f"{n['id']}: {spec.name} {k} must be a number, not '{v}'.")
        elif sch.get("type") == "boolean" and str(v).strip().lower() not in ("true", "false"):
            out.append(f"{n['id']}: {spec.name} {k} must be true or false, not '{v}'.")
    return out


def refs_in(value) -> list[tuple[str, str]]:
    """Every {{name.path}} in a value (strings of dicts / lists too) as (name, path)."""
    if isinstance(value, dict):
        return [r for v in value.values() for r in refs_in(v)]
    if isinstance(value, list):
        return [r for v in value for r in refs_in(v)]
    if not isinstance(value, str):
        return []
    return [(m.group(1), m.group(2) or "") for m in TPL.finditer(value)]


def close_refs(wf: dict) -> dict:
    """A reference to a known step with one closing brace lost ("{{sayfa.output}" at the end of a prompt) is closed.
    Left as it was, it rendered as plain text: the page never reached the AI step and the CSV got no version
    (big test 2026-12-08, B11). Only names of steps of this workflow are touched."""
    ids = {n["id"] for n in wf.get("nodes") or []} | {"trigger", "now", "workflow"}
    rx = re.compile(r"\{\{\s*([A-Za-z_][\w-]*)((?:\.[\w-]+)*)\s*\}(?!\})")

    def fix(v):
        if isinstance(v, dict):
            return {k: fix(x) for k, x in v.items()}
        if isinstance(v, list):
            return [fix(x) for x in v]
        if isinstance(v, str):
            return rx.sub(lambda m: "{{" + m.group(1) + m.group(2) + "}}" if m.group(1) in ids else m.group(0), v)
        return v
    for n in wf.get("nodes") or []:
        if n.get("params"):
            n["params"] = fix(n["params"])
    return wf


def _ancestors(wf: dict) -> dict[str, set[str]]:
    ins: dict[str, list[str]] = {n["id"]: [] for n in wf.get("nodes") or []}
    for e in wf.get("edges") or []:
        if e["to"] in ins:
            ins[e["to"]].append(e["from"])
    out: dict[str, set[str]] = {}
    for nid in order(wf) or []:
        acc: set[str] = set()
        for src in ins.get(nid, []):
            acc |= {src} | out.get(src, set())
        out[nid] = acc
    return out


def ref_problems(wf: dict, strict: bool = False, lang: str = "en") -> list[str]:
    """{{...}} references that cannot be filled: an unknown step, a .json field of a step that gives no JSON; in
    strict mode also a step that does not run before this one and a field the AI step's prompt never names."""
    by = {n["id"]: n for n in wf.get("nodes") or []}
    before = _ancestors(wf) if strict else {}
    say = Say("en" if strict else lang)
    out = []
    for n in wf.get("nodes") or []:
        seen = set()
        node = n["id"] if strict else titled(n, lang)
        for name, path in refs_in(n.get("params") or {}):
            if name in ("now", "trigger", "workflow") or (name, path) in seen:
                continue
            seen.add((name, path))
            src = by.get(name)
            ref = "{{" + name + (("." + path) if path else "") + "}}"
            if src is None and not strict:
                out.append(say("ref_none", "{node}: {ref} names no step of this workflow.", node=node, ref=ref)
                           + say("ref_shapes", " A reference is {a} or {b} (STEP: {steps}); there are no per-item "
                                 "variables.", a="{{STEP.output}}", b="{{STEP.json.FIELD}}", steps=", ".join(by)))
                continue
            if src is None:
                # A bare field ({{title}}, {{source}}) as in a per-item template: there is none; the repair must know
                # the only two shapes (evren repeated {{title}} for three rounds; big test 2026-12-08)
                out.append(f"{n['id']}: {ref} names no step. A reference is always {{{{STEP.output}}}} or "
                           f"{{{{STEP.json.FIELD}}}} with STEP one of: {', '.join(by)}; there are no per-item "
                           "variables - let an ai step write the whole text and use {{that_step.output}}.")
                continue
            if name == n["id"]:
                out.append(say("ref_self", "{node}: {ref} points at the step itself.", node=node, ref=ref))
                continue
            if path.startswith("json"):
                if src["type"] != "ai" or not (src.get("params") or {}).get("json"):
                    out.append(say("ref_json", "{node}: {ref} reads JSON, but '{src}' does not answer JSON (turn on "
                                   "the JSON answer of that AI step, or use {out} for its text).", node=node, ref=ref,
                                   src=titled(src, lang) if not strict else name,
                                   out="{{" + name + ".output}}"))
                    continue
                field = next((x for x in path.split(".")[1:] if x and not x.isdigit()), "")
                prompt = str((src.get("params") or {}).get("prompt") or "")
                if strict and field and not re.search(rf"[\"']{re.escape(field)}[\"']\s*:|\b{re.escape(field)}\s*:", prompt):
                    out.append(f"{n['id']}: {ref} reads the field '{field}', but the prompt of '{name}' never asks for "
                               f"it: give the exact JSON shape in that prompt, e.g. {{\"{field}\": ...}}.")
            if strict and name not in before.get(n["id"], set()):
                out.append(f"{n['id']}: {ref} uses '{name}', which does not run before this step (add an edge "
                           f"from '{name}' on the way here).")
    return out


def empty_refs(value, ctx: dict) -> list[str]:
    """References in a value that fill in as empty text right now (a step that gave nothing, a missing field)."""
    out = []
    for name, path in refs_in(value):
        ref = "{{" + name + (("." + path) if path else "") + "}}"
        filled = render(ref, ctx)
        if filled == "" and ref not in out:
            out.append(ref)
    return out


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
        if path == "link":
            return str(src.get("link") or "")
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


def number(text: str, lang: str = "en") -> float | None:
    """The first number in a text, in both ways of writing: 1.250,50 and 1,250.50. One separator before exactly three
    digits (1.250) is read as the language writes it. "1 USD = 1.250,50 TL" is about what stands after the sign."""
    text = str(text or "")
    after = text.rsplit("=", 1)[-1]
    m = re.search(r"-?\d[\d.,]*", after if re.search(r"\d", after) else text)
    if not m:
        return None
    s = m.group(0).rstrip(".,")
    dot, comma = s.rfind("."), s.rfind(",")
    if dot >= 0 and comma >= 0:
        dec = "." if dot > comma else ","
    else:
        sep = "." if dot >= 0 else ","
        thousands = "." if lang in ("tr", "de", "fr", "pt") else ","
        grouped = s.count(sep) > 1 or (sep == thousands and re.fullmatch(rf"-?[1-9]\d{{0,2}}{re.escape(sep)}\d{{3}}", s))
        dec = "" if grouped else sep
    s = "".join("." if c == dec else c for c in s if c not in ".," or c == dec)
    return _num(s, 0.0)


def compare(left: str, op: str, right: str, lang: str = "en") -> bool:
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
        a, b = number(left, lang), number(right, lang)
        if a is None or b is None:  # not a number on one side
            return False
        return a > b if op == "gt" else a < b
    return False
