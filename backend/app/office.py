"""The virtual office: who works on what right now, for the Office page (2026-12-24, findings 465-467).

One source of truth. It invents nothing and asks no model anything: every person, state and handover is read from what the
app already knows - the running tasks (agents/runstate.RUNS), the team boards in their steps (agents/team.py), the waiting
approvals, the automations and the calls of MCP programs (mcp_live.ROWS).

    floor      one piece of work: a chat's task ("chat"), an automation ("flow"), an MCP program's work ("mcp")
    person     an agent on a floor: the lead (the task's own model) and up to six members. Always sent whole, so one lost
               event does no harm: the next one puts it right
    handoff    something that happens once and has an id: assign (lead -> member), handoff (member -> member), report
               (member -> lead), message. A page plays an id once, also after a reconnect

watch() listens to the event bus, marks the floors that moved and sends what changed, at most four times a second per floor
(approvals, errors and ends at once). A page that opens gets snapshot() and needs nothing else.
AIIQ_OFFICE_RECORD=<file> writes every office event down, for replays."""
from __future__ import annotations

import asyncio
import functools
import json
import logging
import os
import re
import time
from collections import deque
from pathlib import Path

from .config import redact
from .events import bus

log = logging.getLogger("aiiq.office")
EVERY = 0.25  # seconds between two updates of a floor
KEEP_DONE, KEEP_FLOORS = 1800, 6  # finished floors stay visible for half an hour, the newest six
MCP_BREAK = 600  # a longer silence of an MCP program: its next step is a new piece of work
RECENT = 2.5  # a step this short ago still shows (reading a file takes milliseconds)
FLOORS: dict[str, dict] = {}  # id -> {"meta", "people", "handoffs", "ids", and what is needed to read it again}

# what a step means in the room: think, plan, read, write, run, web, doc, media, talk, lead, tool
ACT = {"thinking": "think", "prepare": "think", "file": "write", "edit": "write", "delete": "write", "read": "read", "list": "read", "grep": "read",
       "command": "run", "process": "run", "stop": "run", "search": "web", "fetch": "web", "visual": "web", "screenshot": "web", "browser": "web",
       "places": "web", "google": "web", "social": "web", "document": "doc", "diagram": "doc", "photo": "media", "image_gen": "media", "video_gen": "media",
       "video_edit": "media", "speech": "media", "transcribe": "media", "inspect": "read", "team": "lead", "delegate": "lead", "external": "lead", "office": "lead",
       "todo": "plan", "approval": "tool"}
OWN = {"run": "run", "start": "run", "stop": "run", "process": "run", "team_message": "talk", "team_return": "talk", "team_tasks": "plan", "report": "talk", "$": "run",
       "~": "write", "search:": "web"}


def act_of(tool: str) -> str:
    from .agents.runstate import TOOL_TITLES
    from .mcp_live import CLI_TOOLS
    tool = tool.removeprefix("mcp__aiiq__").removeprefix("aiiq/")
    tool = CLI_TOOLS.get(tool, tool)
    return OWN.get(tool) or ACT.get(TOOL_TITLES.get(tool, ""), "") or ("web" if tool.startswith("browser_") else "tool")


@functools.lru_cache(maxsize=4096)
def _clean(text: str, n: int, _age: int) -> str:
    text = " ".join(redact(text).split())
    return text if len(text) <= n else text[: n - 1] + "…"


def short(text, n: int = 90) -> str:
    """One line without saved keys. The same few texts come four times a second, so they are kept for some seconds."""
    return _clean(str(text or ""), n, int(time.time() // 10)) if text else ""


def _plain(cmd) -> str:
    from .cli_agents.codex import plain_command
    return plain_command(str(cmd)) if cmd else ""


def _where(url) -> str:
    """An address; of a page on this computer only its file, not the whole path."""
    from urllib.parse import unquote
    return unquote(str(url).rstrip("/").rsplit("/", 1)[-1]) if str(url or "").startswith("file:") else str(url or "")


def paths(files) -> list[str]:
    """Made files as shown to the user; .tmp/ is the scratch folder the agents are told to use, not a result."""
    out = [str(f).replace("\\", "/").removeprefix("./") for f in files or []]
    # the task's temporary folder too: its pictures are gone when the task ends, a click on one opened an empty window (the user, 2026-12-25)
    return [f for f in out if not f.startswith(".tmp/") and "/.tmp/" not in f and not re.search(r"(?:^|/)scripts/task-\w+/", f)]


def _said(report) -> str:
    """A member's report without the line in front that tells the lead what the program's run cost."""
    return re.sub(r"^\[[^\]\n]*· exit -?\d+ ·[^\]\n]*\]\s*", "", str(report or ""))


def _why(report) -> str:
    """Why a part failed, for the user: without the program's own bookkeeping line; "-" when it gave no reason, the page says that in words."""
    text = re.sub(r"^\[[^\]\n]*\]\s*|^failed:\s*", "", re.sub(r"^\[[^\]\n]*\]\s*", "", str(report or "").strip()))
    return short(text, 200) if re.sub(r"\W|error|unknown", "", text, flags=re.I) else "-"


def _line(last: str) -> tuple[str, str]:
    """A card's last step ("write_file src/app.js", "$ npm test") as (activity, what it works on)."""
    head, _, rest = str(last or "").strip().partition(" ")
    if not head:
        return "", ""
    act = act_of(head)
    if head == "~":  # a coding agent's change: "add src/app.js, update b.css"
        rest = re.sub(r"(^|, )(?:add|update|delete|move) ", r"\1", rest)
        rest = rest if ", " in rest else rest.replace("\\", "/").rsplit("/", 1)[-1]
    if re.match(r"[A-Za-z]:[\\/]|/\w+/", rest) and act in ("read", "write", "doc"):  # a whole path, maybe cut: its file's name or nothing
        rest = re.split(r"[\\/]", rest)[-1]
        rest = rest if "." in rest else ""
    if act in ("read", "write", "doc") and rest and " " not in rest.strip():
        rest = rest.replace("\\", "/").rstrip("/").rsplit("/", 1)[-1]
    if rest.startswith("file:"):  # a page of this computer, its address maybe cut
        rest = _where(rest) if "." in _where(rest) else ""
    return act, short(rest) if rest.strip("*./ ") else ""


def _member(c: dict, fid: str, run_id: str, cards: list[dict], local, over: bool = False) -> dict:
    """One card of a team board as a person."""
    state = {"queued": "queued", "running": "working"}.get(c.get("state") or "queued", c.get("state"))
    if over and state in ("queued", "working"):  # a task from before 2026-12-28 kept them "working" for good
        state = "stopped"
    if c.get("stopped") and state in ("error", "skipped"):
        state = "stopped"
    waiting = c.get("waiting") or ""
    ids = {o["title"]: o["id"] for o in cards if o.get("id")}
    after = [ids[t] for t in [*(c.get("after") or []), *([c["turn"]] if c.get("turn") else [])] if t in ids]
    act, what = _line(c.get("last") or "")
    if state == "queued" and after and not waiting:
        waiting = "member"
    if waiting:
        state = "waiting"
    if state == "working":
        if c.get("meet"):
            act, what = "meet", ""
        elif c.get("handed"):
            act, what = "talk", ""
        elif c.get("doing") in ("thinking", "writing"):  # between two steps: the last step's file is no longer what it does
            act, what = "think" if c["doing"] == "thinking" else "write", ""
        act = act or "think"
    else:
        act, what = "", ""
    meter, model = c.get("meter") or {}, str(c.get("model") or c.get("reserved") or c.get("solo") or "")
    files = paths(c.get("files"))
    return {**({"handed": True} if act == "talk" and c.get("handed") else {}), "id": c["id"], "floor": fid, "run": run_id, "lead": False, "title": short(c.get("title") or model, 60), "task": short(c.get("task"), 200),
            "role": c.get("role") or "", "kind": c.get("kind") or "", "skill": c.get("skill") or "", "mcp": c.get("mcp") or "", "model": model, "state": state, "act": act, "what": what, "waiting": waiting,
            "after": after, "files": files[-6:], "nfiles": len(files), "steps": int(c.get("steps") or 0), "in": int(meter.get("input") or 0),
            "cached": min(int(meter.get("cached") or 0), int(meter.get("input") or 0)), "calls": int(meter.get("turns") or 0),
            "out": int(meter.get("output") or 0), "since": c.get("started") or 0, "ended": c.get("finished") or 0,
            "note": short(c.get("note"), 140), "why": _why(c.get("report")) if state == "error" else "",
            "settled": c.get("settled") or "", "local": bool(model and local(model)), "person": c.get("person") or "", "name": c.get("name") or "", "guest": c.get("guest") or "", "look": int(c.get("look") or 0), "instead": short(c.get("instead"), 120), "met": bool(c.get("meet"))}


def _handoffs(floor: dict, cards: list[dict], lead: str, talk: list[dict]) -> list[dict]:
    """What newly passed from one to another. Read from the board, with ids made of the board's own: the same state gives the
    same ids, so nothing is told twice."""
    out, ids = [], floor["ids"]
    by_title = {"lead": lead, **{c["title"]: c["id"] for c in cards if c.get("id")}}
    if cards and cards[0].get("meet"):  # a meeting: nobody gets work, everybody speaks
        talk, cards = [{**m, "kind": "say"} for m in talk if m.get("ts")], []

    def add(hid: str, kind: str, frm: str, to: str, files=(), text: str = "", at: float = 0, **more) -> None:
        if hid not in ids:
            ids.add(hid)
            whole = kind not in ("assign", "handoff")  # what somebody wrote keeps its lines: a report became one huge heading (finding 493)
            out.append({"id": hid, "kind": kind, "from": frm, "to": to, "files": paths(files)[-6:],
                        "text": redact(str(text or "")).strip()[:12_000] if whole else short(text, 1000), "at": at or time.time(), **more})
    for c in cards:
        if not c.get("id") or c.get("resumed"):
            continue
        before = [o for o in cards if o["title"] in (c.get("after") or []) and o.get("id")]
        if c.get("given") or c.get("started") and not before:  # every part the lead hands out, also one that waits: "3 parts" of four, the tester missing (finding 1398)
            add(f"a:{c['id']}", "assign", lead, c["id"], (), c.get("title") or c.get("task"), c.get("given") or c["started"], brief=short(c.get("task"), 260), plan=paths(c.get("plan") or ())[:12])
        if c.get("started"):
            for o in before:
                add(f"h:{o['id']}:{c['id']}", "handoff", o["id"], c["id"], o.get("files") or (), o["title"], c["started"])
        for path, at in (c.get("made_at") or {}).items():
            if path in (c.get("files") or []) and paths([path]):
                add(f"f:{c['id']}:{path}", "made", c["id"], "all", [path], (c.get("made_note") or {}).get(path, ""), at)
        if c.get("state") == "done" and c.get("finished"):  # every finished part goes to the lead, also one a colleague builds on (user, 2026-12-25)
            add(f"r:{c['id']}", "report", c["id"], lead, c.get("files") or (), _said(c.get("report")), c["finished"])
    for m in talk:
        if m.get("auto") or not m.get("ts") or m.get("re"):
            continue  # an automatic one repeats the report; what somebody says to a message stands under that message
        frm = "user" if m.get("user") else by_title.get(m.get("from"))
        to = m["to"] if m.get("to") in ("all", "user") else by_title.get(m.get("to"))
        if frm and to:
            put = next((c.get("files") or () for c in cards if c.get("id") == frm), ()) if m.get("kind") == "fixed" else ()  # what was put right can be opened there
            hid, more = f"m:{m.get('id') or frm + ':' + str(m['ts'])}", {"by": m["by"]} if m.get("by") else {}
            asks = m.get("ask") and to == lead  # a question to the lead showed nothing: neither that it was read nor what came of it (user, 2026-12-26)
            if (asks or to not in ("all", "user", lead)) and frm not in ("user", lead):  # what became of it (sent, read, answered, nobody could)
                state = "answered" if m.get("answered") else ("open" if asks else "late") if m.get("late") else "read" if asks and m.get("beside") or m["to"] in (m.get("seen") or ()) or m["to"] in (m.get("got") or ()) else "sent"
                more |= {"state": state, **({"react": redact(m["react"])} if m.get("react") else {})}
                if floor.setdefault("told", {}).get(hid, state) != state:
                    ids.discard(hid)  # the same line again, with its new state: the page replaces it
                floor["told"][hid] = state
            add(hid, m.get("kind") or ("ask" if m.get("ask") else "message"), frm, to, put, m.get("text"), m["ts"], **more)
    return out


def _wait(aps: list[dict]) -> list[dict]:
    """The waiting approvals as the office asks them: what it is, never a file's text."""
    out = []
    for a in aps:
        op = a.get("op") or {}
        out.append({"approval_id": a["approval_id"], "hash": a["hash"], "category": a.get("category") or "", "member": a.get("member") or "",
                    "who": short(a.get("member_title"), 60), "tool": short(op.get("tool"), 40), "at": a.get("at") or 0,
                    "what": short(op.get("command") or op.get("task") or op.get("path") or op.get("url") or op.get("model")
                                  or (f"{op['server']} · {op.get('name') or ''}" if op.get("server") else op.get("tool")), 240),
                    "reasons": [short(r, 200) for r in a.get("reasons") or []][:3]})
    return out


_titles: dict[str, tuple[float, str]] = {}


def _chat_title(sid: str, fallback: str) -> str:
    at, title = _titles.get(sid, (0.0, ""))
    if time.time() - at > 3:
        from . import db
        row = db.query("SELECT title FROM sessions WHERE id=?", (sid,))
        title = str(row[0]["title"] or "") if row else ""
        _titles[sid] = (time.time(), title)
    return short(title or fallback, 80)


def _read_run(floor: dict) -> tuple[dict, list[dict], list[dict]]:
    """(meta, people, new handoffs) of a chat's task."""
    from . import approvals
    from .llm import router
    run, fid = floor["run"], floor["id"]
    now, status, aps = time.time(), floor["status"], approvals.pending_for(floor["run_id"]) if floor["status"] == "running" else []
    team = [s for s in run.steps if s["kind"] in ("team", "delegate", "external", "office")]
    cards: list[dict] = []
    passed: list[dict] = []
    boards = [s for s in team if (s.get("data") or {}).get("members")]
    live = [s for s in boards if s["status"] == "running"] or boards[-1:]
    for s in boards if floor.get("past") else live:
        d, here = s["data"], [c for c in s["data"]["members"] if c.get("id")]
        cards += here
        if meet := d.get("meeting"):
            hid = f"meet:{s['id']}"
            if hid not in floor["ids"]:
                floor["ids"].add(hid)
                passed.append({"id": hid, "kind": "meet", "from": run.id, "to": "all", "files": [], "text": redact(str(meet.get("topic") or ""))[:1500], "title": short(meet.get("title"), 80),
                               "at": min((c.get("started") or s["ts"] for c in here), default=s["ts"])})
        passed += _handoffs(floor, here, run.id, d.get("messages") or [])
    for s in team:
        d = s.get("data") or {}
        for x in d.get("talk") or []:  # the user's word with the lead (office_talk)
            if (hid := f"m:{x['id']}") not in floor["ids"]:
                floor["ids"].add(hid)
                passed.append({"id": hid, "kind": "message", "from": "user" if x.get("user") else run.id, "to": run.id if x.get("user") else "user", "files": [], "text": redact(x["text"]), "at": x["ts"]})
        if d.get("decision") and (hid := f"dec:{s['id']}") not in floor["ids"]:
            floor["ids"].add(hid)
            passed.append({"id": hid, "kind": "decide", "from": run.id, "to": "all", "files": [], "text": redact(str(d["decision"]))[:2000], "title": short(d.get("title"), 80), "at": d.get("at") or s["ts"]})
    solo = []
    for s in team:  # one model or program asked for one thing: a person too, without a board of its own
        if s in boards or s["kind"] in ("office", "team") or (s["status"] != "running" and len(cards) >= 3):
            continue
        d = s.get("data") or {}
        state = "running" if s["status"] == "running" and status == "running" else "error" if s["status"] == "error" else "done"
        solo.append({"id": s["id"], "title": str(d.get("agent") or d.get("model") or s["title"])[:60], "task": d.get("task") or s["title"], "state": state,
                      "model": str(d.get("model") or d.get("agent") or ""), "steps": 0, "started": s.get("t0") or s["ts"],
                      "finished": 0 if state == "running" else s["ts"], "report": s.get("detail") or "", "last": ""})
    passed += _handoffs(floor, solo, run.id, [])
    cards = (cards + solo)[-12 if floor.get("past") else -6:]
    people = [_member(c, fid, run.id, cards, router.is_local, status != "running") for c in cards]
    mine = [a for a in aps if not a.get("member")]
    act, what, waiting = "", "", ""
    if status == "running":
        busy = next((s for s in reversed(run.steps[-40:]) if s["status"] == "running"), None)
        last = busy or next((s for s in reversed(run.steps[-6:]) if now - s["ts"] < RECENT and s["kind"] != "note"), None)
        if last:
            d = last.get("data") or {}
            act = ACT.get(last["kind"], "tool")
            what = "" if act in ("think", "lead") else short(d.get("path") or _plain(d.get("command")) or _where(d.get("url")) or ("" if d.get("tool") == "browser_inspect" else last["title"]))
            if act in ("read", "write", "doc"):
                what = what.replace("\\", "/").rsplit("/", 1)[-1]
        elif now - floor.get("spoke", 0) < 3:
            act = "talk"
        act = act or "think"
        if any(p["state"] in ("working", "waiting", "queued") for p in people) and act in ("think", "lead"):
            act = "lead"
            if floor.get("checks"):  # it looks at somebody's work right now
                act, what = "check", floor["checks"]
        waiting = "approval" if mine else ""
    state = "waiting" if waiting else {"running": "working", "ok": "done", "budget": "done"}.get(status, "stopped" if status == "cancelled" else "error")
    model = str(run.model or floor["opts_model"] or "")
    turns = [*(run.perf.get("turns") or []), *_live_turn(run)]
    made = paths(getattr(run.live_ctx, "files_changed", None))
    lead = {"id": run.id, "floor": fid, "run": run.id, "lead": True, "title": "", "task": short(floor["request"], 200), "role": run.role or "", "kind": "",
            "model": model, "state": state, "act": act, "what": what, "waiting": waiting, "after": [], "files": list(dict.fromkeys(made))[-6:],
            "nfiles": len(set(made)), "steps": sum(1 for s in run.steps if s["kind"] not in ("thinking", "prepare", "note")),
            "in": sum(int(t.get("in_tokens") or 0) for t in turns), "out": sum(int(t.get("out_tokens") or 0) for t in turns),
            # how much of what it read came from the provider's cache: 814K read was 775K cached (user, 2026-12-27; finding 1426)
            "cached": sum(min(int(t.get("cached_tokens") or 0), int(t.get("in_tokens") or 0)) for t in turns), "calls": len(turns),
            "since": run.started, "ended": floor["ended"], "note": "", "why": short(floor["error"], 200), "settled": "",
            "local": bool(model and router.is_local(model))}
    todos = [{"t": short(t.get("content"), 90), "s": t.get("status") or "pending"} for t in run.todos or []]
    from . import office_team
    task = office_team.of_session(run.session["id"]) or {}
    _name_people(people)
    lead["person"] = "lead"
    gather, guests = _gather(run, task, model) if status == "running" else ([], [])
    if (gather or floor.get("past") and boards and task and not task.get("again")) and (hid := f"open:{run.id}") not in floor["ids"]:
        floor["ids"].add(hid)
        passed.insert(0, {"id": hid, "kind": "meet", "open": True, "from": run.id, "to": "all", "files": [], "text": "", "title": "", "at": run.started})
    meta = {"id": fid, "kind": "chat", "task": task.get("id") or "", "request": redact(floor["request"])[:1500],
            "answer": redact(run.text or "")[-6000:] if status != "running" else "", "title": task.get("title") or _chat_title(run.session["id"], floor["request"]), "session": run.session["id"], "run": run.id,
            "status": status, "started": run.started, "ended": floor["ended"], "approvals": _wait(aps), "todos": todos[:10],
            "todo_done": sum(1 for t in todos if t["s"] == "completed"), "todo_all": len(todos), "client": "", "gather": gather, **({"guests": g} if (g := guests or run.__dict__.get("guests")) else {}),
            "local": lead["local"] or any(p["local"] for p in people)}
    return meta, [lead, *people], passed


def _gather(run, task: dict, model: str) -> tuple[list[str], list[dict]]:
    """The opening of a job (user, 2026-12-24): from the moment it is given the team sits with the lead in the meeting room, until
    the parts are handed out or the lead does the work alone; not for a wish to one person after the job. It takes no time of its own: the lead plans meanwhile. A chat in multi-agent mode opens the same way
    (user, 2026-12-25: "handed out without a meeting"): its members are not known before the plan, so the first of those who will do the parts sit there."""
    opts = run.__dict__.get("opts_keep") or {}
    if run.__dict__.get("no_meeting"):  # the app's last revision after the work was done: the team sat down in the meeting room again (user, 2026-12-27; finding 1418)
        return [], []
    # a team step without its members yet is still the lead handing out: in that gap everybody walked out of the door and came in again as somebody new (user, 2026-12-26)
    if not task and not opts.get("team_mode") or task.get("again") or any(s["kind"] in ("team", "delegate", "external", "office") and (s["kind"] != "team" or (s.get("data") or {}).get("members")) or ACT.get(s["kind"]) in ("write", "run", "web", "doc", "media") for s in run.steps):
        return [], []
    from . import office_team
    if not task and not opts.get("team_people"):
        if (guests := run.__dict__.get("guests")) is None:  # who worked in this chat before sits there again; the team keeps these faces
            guests = run.__dict__["guests"] = _faces(run.session["id"]) or [{"id": f"new{k}", **x} for k, x in enumerate(office_team.newcomers(4))]
        return [g["id"] for g in guests], guests
    who, as_ = (task.get("who"), task.get("as")) if task else (opts["team_people"], opts.get("team_as"))
    return [p["id"] for p in office_team.usable(office_team.chosen(who, as_), model)][:6], []


def _faces(sid: str) -> list[dict]:
    """The members of this chat's last team, each once: they come to the next meeting, not four others with new names."""
    from types import SimpleNamespace
    from .agents import lead_rule
    out: dict[str, dict] = {}
    for c in lead_rule.before(SimpleNamespace(owner=sid)):
        if c.get("name") and not c.get("person"):
            out.setdefault(c["name"], {"id": c.get("guest") or f"back{c['name']}", "name": c["name"], "look": c.get("look") or 0})
    return list(out.values())[:6]


def _name_people(people: list[dict]) -> None:
    """A part done by an agent of the office's team carries that person's name, also in a chat that was started elsewhere."""
    from . import office_team
    taken = {p["person"] for p in people if p["person"]}
    for p in people:
        if not p["person"] and not p.get("name") and p["model"] and (who := office_team.match(p["model"], taken)):
            p["person"] = who["id"]
            taken.add(who["id"])


def _read_mcp(floor: dict) -> tuple[dict, list[dict], list[dict]]:
    """An MCP program's work: the program itself leads, the models it asked are its team."""
    from . import mcp_live
    from .llm import router
    fid, sid, now = floor["id"], floor["session"], time.time()
    rows = [r for r in list(mcp_live.ROWS) if r["session"] == sid and r["at"] >= floor["from"] and r["tool"] not in mcp_live.QUIET]
    busy = [r for r in rows if r["ms"] is None]
    last = max((r["at"] + (r["ms"] or 0) / 1000 for r in rows), default=floor["from"])
    card = mcp_live._newest(sid) or {}
    over = not busy and (now - last > mcp_live.IDLE or (card.get("done") or 0) >= last)
    with_sub = [r for r in rows if r["sub"]]
    shown = [r for r in with_sub if r["ms"] is None] or with_sub[-1:]
    cards = [c for r in shown for c in r["sub"] if c.get("id")][-6:]
    talk = [m for r in shown for m in r.get("talk") or []]
    people = [_member(c, fid, f"mcp:{sid}", cards, router.is_local) for c in cards]
    _name_people(people)
    row = busy[-1] if busy else rows[-1] if rows and now - last < RECENT else None
    client = next((r["client"] for r in reversed(rows) if r["client"]), "")
    act = "" if over else act_of(row["tool"]) if row else "think"
    files = [str(f).replace("\\", "/").rsplit("/", 1)[-1] for r in rows for f in r["files"]]
    failed = bool(rows and over and rows[-1]["ok"] is False)
    lead = {"id": fid, "floor": fid, "run": "", "lead": True, "title": client, "task": short(card.get("title"), 200), "role": "", "kind": "", "model": client,
            "state": "done" if over else "working", "act": act, "what": short(row["what"]) if row and act != "lead" else "", "waiting": "", "after": [],
            "files": list(dict.fromkeys(files))[-6:], "nfiles": len(set(files)), "steps": len(rows), "in": 0, "out": 0, "since": floor["from"],
            "ended": last if over else 0, "note": "", "why": "", "settled": "", "local": False}
    meta = {"id": fid, "kind": "mcp", "title": short(card.get("title") or client or "MCP", 80), "session": "", "run": "",
            "status": ("error" if failed else "ok") if over else "running", "started": floor["from"], "ended": last if over else 0, "approvals": [],
            "todos": [], "todo_done": 0, "todo_all": 0, "client": client, "local": any(p["local"] for p in people)}
    return meta, [lead, *people], _handoffs(floor, cards, fid, talk)


def _read_flow(floor: dict) -> tuple[dict, list[dict], list[dict]]:
    """An automation's run: its steps are not agents, so one person does them in order."""
    from . import approvals
    run, fid = floor["run"], floor["id"]
    aps = approvals.pending_for(f"wf-{run['id']}")
    nodes = list(run["nodes"].values())
    at = [n for n in nodes if n.get("status") == "running"]
    done = [n for n in nodes if n.get("status") in ("done", "skipped")]
    live, node = run["status"] == "running", at[-1] if at else None
    names = {"ai": "think", "agent": "think", "condition": "plan", "wait": "plan", "approval": "plan", "notify": "talk", "doc": "doc"}
    act = "" if not live else act_of(node["tool"]) if node and node.get("tool") else names.get((node or {}).get("type") or "", "tool")
    status = run["status"] if run["status"] != "stopped" else "cancelled"
    lead = {"id": fid, "floor": fid, "run": "", "lead": True, "title": short(run.get("name"), 60), "task": "", "role": "", "kind": "",
            "model": str((node or {}).get("model") or ""), "state": "waiting" if aps else "working" if live else "done" if status == "ok" else
            "stopped" if status == "cancelled" else "error", "act": act, "what": short((node or {}).get("label") or ""),
            "waiting": "approval" if aps else "", "after": [], "files": [], "nfiles": 0, "steps": len(done), "in": 0, "out": 0, "since": run["started"],
            "ended": run.get("ended") or 0, "note": "", "why": short(run.get("error"), 200), "settled": "", "local": False}
    todos = [{"t": short(n.get("label") or n.get("type"), 90), "s": {"done": "completed", "skipped": "completed", "running": "in_progress"}.get(
        n.get("status"), "pending")} for n in nodes]
    meta = {"id": fid, "kind": "flow", "title": short(run.get("name"), 80), "session": "", "run": "", "flow": run["workflow_id"], "flow_run": run["id"],
            "status": status, "started": run["started"], "ended": run.get("ended") or 0, "approvals": _wait(aps), "todos": todos[:10],
            "todo_done": len(done), "todo_all": len(nodes), "client": "", "local": False}
    return meta, [lead], []


READ = {"chat": _read_run, "mcp": _read_mcp, "flow": _read_flow}
_dirty: dict[str, bool] = {}  # floor id -> it cannot wait for the next round


def _open(fid: str, kind: str, **more) -> dict:
    floor = FLOORS[fid] = {"id": fid, "kind": kind, "meta": {}, "people": {}, "handoffs": deque(maxlen=120), "ids": set(), "sent": 0.0, "status": "running",
                           "ended": 0, "error": "", **more}
    return floor


def _whole(fid: str, m: dict, people: dict, passed) -> list[dict]:
    """A round of a task as one talk: what was asked, what they said and handed over, the answer."""
    lead = next((i for i, p in people.items() if p["lead"]), "")
    said = [{"id": f"ask:{fid}", "kind": "message", "from": "user", "to": lead, "files": [], "text": m.get("request") or "", "at": m["started"] - 0.5}, *passed]
    if m.get("answer"):
        # with its own files and time: every earlier answer showed those of the newest one (finding 1434)
        said.append({"id": f"end:{fid}", "kind": "answer", "from": lead, "to": "user", "files": list(dict.fromkeys(f for p in people.values() for f in p["files"])),
                     "text": m["answer"], "at": m["ended"], "took": m["ended"] - m["started"]})
    return [h for h in said if h["text"] or h["kind"] != "message"]


def _earlier(sid: str, before: int, rounds: int = 6) -> tuple[list[dict], dict]:
    """(talk, people) of a chat's rounds before a message, the oldest first."""
    said, left = [], {}
    for _ in range(rounds):
        past = _past(sid, before)
        if not past:
            break
        meta, people, passed = _read_run(past)
        people = {p["id"]: p for p in people}
        said, left = [*_whole(past["run_id"], meta, people, sorted(passed, key=lambda h: h["at"])), *said], {**people, **left}
        before = past["first"]
    return said, left


def _go_on(floor: dict, sid: str) -> None:
    """The chat of this floor had a task before: its talk stands above the new one and the old floor closes. A wish after the end
    opened a second page of the same name, empty but for that wish (finding 545)."""
    old = next((f for f in reversed(list(FLOORS.values())) if f is not floor and f["kind"] == "chat" and f["status"] != "running" and f["meta"].get("session") == sid), None)
    if old:
        said, left = _whole(old["id"], old["meta"], old["people"], old["handoffs"]), {**dict(list(old.get("left", {}).items())[-40:]), **old["people"]}
    else:  # the app was started again in between, or the floor has long closed: read from the chat's record
        said, left = _earlier(sid, floor["run"].user_msg_id)
    floor["extra"] = said[-80:]
    floor["ids"].update(h["id"] for h in floor["extra"])
    floor["left"] = left
    if not old:
        return
    FLOORS.pop(old["id"], None)
    _send({"floor": old["id"], "closed": True})


def _hear(e: dict) -> None:
    """One event of the bus: which floor moved."""
    topic, kind, p = e["topic"], e["type"], e.get("payload") or {}
    if topic == "run":
        rid = str(p.get("run_id") or "")
        if rid.startswith("wf-"):
            return _dirty.update({f"flow:{rid[3:]}": True})
        fid = f"chat:{rid}"
        floor = FLOORS.get(fid)
        if not floor:
            from .agents.orchestrator import RUNS
            run = RUNS.get(rid)
            if not run:
                return
            from . import db
            row = db.query("SELECT content FROM messages WHERE id=?", (run.user_msg_id,))
            floor = _open(fid, "chat", run=run, run_id=rid, request=str(row[0]["content"]) if row else "",
                          opts_model=(run.__dict__.get("opts_keep") or {}).get("model") or "")
            from . import office_team
            office_team.began(run.session["id"], rid)
            _go_on(floor, run.session["id"])
        if kind == "delta":
            floor["spoke"] = e["ts"]
        elif kind == "error":
            floor["error"] = str(p.get("message") or "")
        elif kind == "done":
            floor.update(status=str(p.get("status") or "ok"), ended=e["ts"])
            from . import office_team
            office_team.ended(floor["run"].session["id"], floor["run"], p, floor["error"])
        _dirty[fid] = _dirty.get(fid, False) or kind in ("done", "error", "approval.request", "approval.resolved")
    elif topic == "workflow" and kind in ("run", "node"):
        rid = str(p.get("run_id") or p.get("id") or "")
        fid = f"flow:{rid}"
        if fid not in FLOORS:
            from .workflows import engine
            entry = engine._RUNNING.get(rid)
            if not entry or entry["run"].get("test"):
                return
            if all(n.get("type") in ("trigger", "team") for n in entry["run"]["nodes"].values()):
                return  # it only gives the team its work: that is a floor of its own, and two of one name would be shown
            _open(fid, "flow", run=entry["run"])
        _dirty[fid] = kind == "run"
    elif topic == "mcp" and p.get("session"):
        from . import mcp_live
        sid = p["session"]
        rows = [r for r in list(mcp_live.ROWS) if r["session"] == sid and r["tool"] not in mcp_live.QUIET]
        if not rows:
            return
        floor = next((f for f in reversed(list(FLOORS.values())) if f["kind"] == "mcp" and f["session"] == sid), None)
        ended = (floor or {}).get("meta", {}).get("ended") or 0
        if not floor or ended and rows[-1]["at"] - ended > MCP_BREAK:
            floor = _open(f"mcp:{rows[-1]['id']}", "mcp", session=sid, **{"from": rows[-1]["at"]})
        _dirty[floor["id"]] = True


def _named(people: list[dict], handoffs: list[dict]) -> tuple[list[dict], list[dict]]:
    """The titles as the page shows them: with the names people have now. The keys the team works with stay as they were."""
    from .office_team import as_now
    return [{**p, "title": as_now(p["title"])} if p.get("title") else p for p in people], [
        {**h, "text": as_now(h["text"])} if h["kind"] in ("assign", "handoff") and h.get("text") else h for h in handoffs]


def _send(payload: dict) -> None:
    if payload.get("people") or payload.get("handoffs"):
        people, handoffs = _named(payload.get("people") or [], payload.get("handoffs") or [])
        payload = {**payload, **({"people": people} if "people" in payload else {}), **({"handoffs": handoffs} if "handoffs" in payload else {})}
    e = bus.publish("office", "delta", payload)
    if to := os.environ.get("AIIQ_OFFICE_RECORD"):
        try:
            with open(to, "a", encoding="utf-8") as f:
                f.write(json.dumps({"ts": e["ts"], **payload}, ensure_ascii=False) + "\n")
        except OSError:
            log.exception("office record")


def _update(fid: str) -> None:
    """Read the floor again and send what is different."""
    floor = FLOORS.get(fid)
    if not floor:
        return
    meta, people, passed = READ[floor["kind"]](floor)
    passed += floor.pop("extra", [])  # the talk with the user (office_talk)
    typing = floor.get("typing") or ()
    now = {p["id"]: {**p, "typing": p["id"] in typing} for p in people}
    out: dict = {"floor": fid}
    if meta != floor["meta"]:
        out["meta"] = meta
        if not floor["meta"] and floor.get("left"):
            out["left"] = floor["left"]
    if changed := [p for i, p in now.items() if floor["people"].get(i) != p]:
        out["people"] = changed
    if gone := [i for i in floor["people"] if i not in now]:
        out["gone"] = gone
        floor["left"] = {**(floor.get("left") or {}), **{i: floor["people"][i] for i in gone}}  # a second team in one task: who made the first parts still has a name and a face (finding 561)
    if passed:
        out["handoffs"] = passed
        fresh = {h["id"] for h in passed}  # an id that comes again replaces what it was: "sent" under the user's message
        for h in [h for h in floor["handoffs"] if h["id"] in fresh]:
            floor["handoffs"].remove(h)
        floor["handoffs"].extend(passed)
        if len(fresh) < len(floor["handoffs"]) or floor.get("left"):
            floor["handoffs"] = deque(sorted(floor["handoffs"], key=lambda h: h["at"]), maxlen=floor["handoffs"].maxlen)
    floor.update(meta=meta, people=now, sent=time.time())
    if len(out) > 1:
        _send(out)


def _tidy() -> None:
    done = sorted((f for f in FLOORS.values() if f["meta"].get("ended")), key=lambda f: -f["meta"]["ended"])
    for i, f in enumerate(done):
        if i >= KEEP_FLOORS or time.time() - f["meta"]["ended"] > KEEP_DONE:
            FLOORS.pop(f["id"], None)
            _send({"floor": f["id"], "closed": True})


def close(which) -> None:
    """The floors of work that was deleted close at once."""
    for f in [f for f in FLOORS.values() if f["meta"] and which(f)]:
        FLOORS.pop(f["id"], None)
        _send({"floor": f["id"], "closed": True})


def snapshot() -> dict:
    """Everything a page needs that has just opened. Handovers in it have happened already: they are listed, not played."""
    from . import office_team
    return {"floors": [{"meta": f["meta"], **dict(zip(("people", "handoffs"), _named(list(f["people"].values()), list(f["handoffs"])))), "left": f.get("left") or {}}
                       for f in FLOORS.values() if f["meta"]], "team": office_team.public(), "tasks": office_team.board(), "plans": office_team.schedules()}


def _live_turn(run) -> list[dict]:
    """A coding agent's turn that is still running: its requests so far. The lead's card showed no tokens until the end
    of a six-minute task, because the turn is written down only when it ends (user, 2026-12-27; finding 1422)."""
    turn = run.__dict__.get("cli_turn") if hasattr(run, "__dict__") else None
    if turn is None:
        return []
    if turn.reqs:
        return [{"in_tokens": r["fresh"] + r["cached"], "cached_tokens": r["cached"], "out_tokens": r["out"]} for r in turn.reqs]
    return [{"in_tokens": int(turn.used or 0), "out_tokens": int(turn.gen.get("tok") or 0)}]


def _past(sid: str, before: int = 0) -> dict | None:
    """The last task of a chat as a floor again, read from its record."""
    from types import SimpleNamespace
    from . import db
    rows = db.query("SELECT id,role,content,meta,created FROM messages WHERE session_id=? AND id<? ORDER BY id DESC LIMIT 40", (sid, before or 1 << 62))
    last = next((r for r in rows if r["role"] == "assistant"), None)
    if not last:
        return None
    ask = next((r for r in rows if r["role"] == "user" and r["id"] < last["id"] and not json.loads(r["meta"] or "{}").get("steer")), None)
    m = json.loads(last["meta"] or "{}")
    began = ask["created"] if ask else last["created"]
    # the task's tokens and files from its answers' record: after a restart the lead's card showed "–" and 0 files, though
    # it had read 1.3 M tokens and changed nine files (finding 1422). A last revision is an answer of its own: all of them count.
    mine = [json.loads(r["meta"] or "{}") for r in rows if r["role"] == "assistant" and (not ask or r["id"] > ask["id"])]
    turns = [{"in_tokens": int((x.get("timing") or {}).get("in_tokens") or 0), "cached_tokens": int((x.get("timing") or {}).get("cached_tokens") or 0),
              "out_tokens": int((x.get("timing") or {}).get("out_tokens") or 0)} for x in mine]
    made = [f["path"] for x in reversed(mine) for f in (x.get("changes") or {}).get("files") or [] if f.get("path") and f.get("status") != "deleted"]
    run = SimpleNamespace(id=f"past-{last['id']}", session={"id": sid}, steps=m.get("steps") or [], model=m.get("model") or "", perf={"turns": turns}, role="",
                          live_ctx=SimpleNamespace(files_changed=list(dict.fromkeys(made))), todos=m.get("todos") or [], started=began, text=last["content"] or "")
    return {"id": f"past:{sid}", "kind": "chat", "run": run, "run_id": run.id, "status": m.get("status") or "ok", "ended": last["created"], "error": m.get("error") or "",
             "request": ask["content"] if ask else "", "opts_model": "", "ids": set(), "past": True, "first": ask["id"] if ask else last["id"]}


def stored(sid: str) -> dict | None:
    """What a finished task of the board looked like."""
    floor = _past(sid)
    if not floor:
        return None
    meta, people, passed = _read_run(floor)
    said, left = _earlier(sid, floor["first"])
    return {"meta": {**meta, "past": True}, "people": people, "handoffs": [*said, *sorted(passed, key=lambda h: h["at"])][-160:], **({"left": left} if left else {})}


async def watch() -> None:
    from . import office_team
    q, _, _ = bus.subscribe()
    while True:
        try:
            live = any(not f["meta"].get("ended") for f in FLOORS.values())
            try:
                e = await asyncio.wait_for(q.get(), 0.1 if _dirty else 1.0 if live else 15.0)
                while True:
                    if e["topic"] == "system" and e["type"] == "gap":
                        _dirty.update(dict.fromkeys(FLOORS, True))
                    elif e["topic"] in ("run", "workflow", "mcp"):
                        _hear(e)
                    if q.empty():
                        break
                    e = q.get_nowait()
            except asyncio.TimeoutError:
                for f in list(FLOORS.values()):  # what time alone changes: a step that is over, a program gone silent
                    if not f["meta"].get("ended"):
                        _dirty.setdefault(f["id"], False)
            office_team.due()
            now = time.time()
            for fid, urgent in list(_dirty.items()):
                if fid not in FLOORS:
                    _dirty.pop(fid)
                elif urgent or now - FLOORS[fid]["sent"] >= EVERY:
                    _dirty.pop(fid)
                    _update(fid)
            _tidy()
            await asyncio.sleep(0.05)  # what comes together goes out together
        except asyncio.CancelledError:
            bus.unsubscribe(q)
            raise
        except Exception:  # noqa: BLE001 - the office only shows: a mistake here never reaches a task
            log.exception("office")
            _dirty.clear()
            await asyncio.sleep(1)


def _find(fid: str, pid: str) -> tuple[dict, dict] | None:
    floor = FLOORS.get(fid)
    person = (floor or {}).get("people", {}).get(pid)
    return (floor, person) if person else None


def _open_past(fid: str) -> dict | None:
    """The floor of a task that is long over, by its chat."""
    floor = _past(fid.partition(":")[2])
    if floor:
        floor["meta"], people, floor["handoffs"] = _read_run(floor)
        floor["people"] = {p["id"]: p for p in people}
    return floor


def _where_is(fid: str, pid: str) -> tuple[dict, dict] | None:
    if hit := _find(fid, pid):
        return hit
    if (floor := FLOORS.get(fid)) and pid in (floor.get("left") or {}):
        return floor, floor["left"][pid]
    floor = _open_past(fid) if fid.startswith("past:") else None
    return (floor, floor["people"][pid]) if floor and pid in floor["people"] else None


def _titled(s: dict) -> str:
    """What a step of the lead worked on: a skill's step said only the tool's name."""
    args = (s.get("data") or {}).get("args")
    tool = str((s.get("data") or {}).get("tool") or "").removeprefix("mcp__aiiq__")
    if tool == "use_skill" and isinstance(args, dict) and (name := args.get("id") or args.get("name") or args.get("skill")):
        return str(name)
    return str(s["title"]).replace("/", " · ", 1) if tool == "mcp" else s["title"]


def _own_steps(run) -> list[dict]:
    """The lead's steps, each with the thought that led to it ("_mind")."""
    out, thought = [], ""
    for s in run.steps:
        if s["kind"] == "thinking":
            thought = s.get("detail") or thought
        elif s["kind"] not in ("prepare", "note", "approval"):  # an approval stands in the chat, it is no work
            out.append({**s, "_mind": thought})
            thought = ""
    return out


def minds(fid: str, pid: str = "") -> dict:
    """What the people of a floor are thinking right now, by id; the page asks while somebody looks (nothing is sent to anybody else)."""
    from .agents import member_log
    floor = FLOORS.get(fid)
    if not floor:
        return {}
    out = {}
    for p in floor["people"].values():
        if p["state"] != "working" or pid and p["id"] != pid:
            continue
        if p["lead"]:
            last = floor["run"].steps[-1] if floor["kind"] == "chat" and floor["run"].steps else {}
            if last.get("kind") == "thinking" and last.get("status") == "running" and last.get("detail"):
                text = last["detail"]
                out[p["id"]] = member_log.shown_mind(text[-member_log.NOW:], (last.get("data") or {}).get("chars") or len(text), last.get("t0") or last["ts"])
        elif m := member_log.mind(p["id"]):
            out[p["id"]] = m
    return out


def _row(n: int, tool: str, kind: str, what: str, ok: bool, at: float, ms: float, more: bool = False, mind: bool = False) -> dict:
    return {"n": n, "kind": kind, "tool": tool, "what": short(what, 200), "ok": ok, "at": at, "ms": ms or 0, "mind": mind, "more": more or mind}


def detail(fid: str, pid: str) -> dict | None:
    """What the page shows of one person when it is opened: the whole task, every step, the talk, the report."""
    from .agents import member_log
    hit = _where_is(fid, pid)
    if not hit:
        return None
    floor, p = hit
    out = {**p, "report": "", "trail": [], "messages": [h for h in floor["handoffs"] if pid in (h["from"], h["to"]) and h["kind"] in ("message", "ask", "say")][-30:]}
    cards = []
    if floor["kind"] == "chat":
        run = floor["run"]
        if p["lead"]:
            out["task"], out["report"] = redact(floor["request"])[:4000], redact(run.text or "")[-6000:]
            out["trail"] = [_row(n, (s.get("data") or {}).get("tool") or s["kind"], member_log.kind_of((s.get("data") or {}).get("tool") or s["kind"]) if s["kind"] != "team" else "team", _titled(s),
                                 s["status"] != "error", s.get("t0") or s["ts"], s.get("ms") or 0, bool(s.get("detail") or (s.get("data") or {}).get("output")), bool(s["_mind"]))
                            for n, s in enumerate(_own_steps(run), 1)]
            return out
        cards = [c for s in run.steps for c in (s.get("data") or {}).get("members") or []]
        out["trail"] = member_log.rows(pid, run.session["id"])
    elif floor["kind"] == "mcp":
        from . import mcp_live
        rows = [r for r in list(mcp_live.ROWS) if r["session"] == floor["session"] and r["at"] >= floor["from"] and r["tool"] not in mcp_live.QUIET]
        if p["lead"]:
            out["trail"] = [_row(n, r["tool"], member_log.kind_of(r["tool"]), r["what"], r["ok"] is not False, r["at"], r["ms"]) for n, r in enumerate(rows, 1)]
            return out
        for r in rows:
            for c in r["sub"]:
                if c.get("id") == pid:
                    cards.append(c)
        out["trail"] = member_log.rows(pid)
    if c := next((c for c in reversed(cards) if c.get("id") == pid), None):
        out["task"], out["report"] = redact(str(c.get("task") or ""))[:4000], "" if c.get("stopped") or c.get("state") == "skipped" else redact(_said(c.get("report")))[:12000]  # those texts are notes to the lead; the page says it in the user's language
    return out


def step(fid: str, pid: str, n: int) -> dict | None:
    """What went in and what came out of one step."""
    from .agents import member_log
    hit = _where_is(fid, pid)
    if not hit:
        return None
    floor, p = hit
    if not p["lead"]:
        return member_log.one(pid, n, floor["run"].session["id"] if floor["kind"] == "chat" else "")
    own = _own_steps(floor["run"]) if floor["kind"] == "chat" else []
    if not 0 < n <= len(own):
        return None
    s = own[n - 1]
    d = s.get("data") or {}
    given = d.get("command") or d.get("path") or d.get("url") or d.get("task") or s["title"]
    if given == s["title"]:  # the row says it already
        given = ""
    return {"n": n, "in": redact(str(given))[:3000], "out": redact(member_log._cut(d.get("output") or s.get("detail") or "")), "mind": redact(member_log._tail(s["_mind"])), "said": "", "opts": "", "ok": s["status"] != "error"}


def resting() -> list[dict]:
    """The team when nothing runs: the pool's models and the installed coding agents, and which of them can work now."""
    from . import external_agents
    from .config import load_settings
    from .llm import router
    out = []
    active = str(load_settings().get("active_model") or "")
    seen = set()
    for mid in [active, *(e["model"] for e in router.pool())]:
        if mid and mid not in seen:
            seen.add(mid)
            ok, why = router.availability(mid)
            out.append({"id": mid, "model": mid, "ok": ok, "why": "" if ok else why, "lead": mid == active, "local": router.is_local(mid)})
    for a in external_agents.enabled():
        if not external_agents.main_agent(active) or external_agents.main_agent(active)[0] != a:
            out.append({"id": a, "model": external_agents.NAMES.get(a, a), "ok": not (why := external_agents.used_up_text(a, str(load_settings().get("language") or "en"))), "why": why, "lead": False, "local": False,
                        "pid": external_agents.PID_OF.get(a, a)})
    return out[:7]


def replay_file(path: str) -> list[dict]:
    return [json.loads(x) for x in Path(path).read_text(encoding="utf-8").splitlines() if x.strip()]
