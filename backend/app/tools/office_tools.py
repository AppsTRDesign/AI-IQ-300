"""The office tool: what the lead of the virtual office does besides handing out parts (2026-12-24, findings 481-483). It calls the
team into the meeting room, writes its decisions down, keeps the task board and plans work for later or again and again."""
from __future__ import annotations

import asyncio
import copy
import json
import re
import time

from .. import policy
from .registry import S, ToolContext, ToolResult, clip, gate, tool

TURN = 150  # seconds one person has to say something in a meeting
MAX_ADDED = 10  # tasks one task may put on the board: a team that gives itself work must not grow without end


def _opened(value):
    """A list or an object as the call gave it: every tool gets its arguments as text (registry.split_args), so people and when
    arrive as JSON and nobody was ever found by name (finding 487)."""
    if isinstance(value, str) and value.strip()[:1] in ("[", "{"):
        try:
            return json.loads(value)
        except ValueError:
            return value
    return value


def _find_people(names) -> tuple[list[dict], list[str]]:
    from .. import office_team
    if isinstance(names, str):
        names = re.split(r"[,;]", names)
    want = [str(x).strip().lstrip("@").casefold() for x in names or [] if str(x).strip()]
    staff = office_team.chosen([p["id"] for p in office_team.people()])
    hit = [p for p in staff if {p["id"].casefold(), p["name"].casefold()} & set(want)]
    known = {k for p in staff for k in (p["id"].casefold(), p["name"].casefold())}
    return hit, [x for x in want if x not in known]


def _cast(args: dict) -> dict:
    hit, lost = _find_people(args.get("people"))
    if lost:
        raise ValueError(f"nobody here is called {', '.join(lost)} (action=team lists the people)")
    return {"who": [p["id"] for p in hit]}


@tool("office", '<tool name="office" action="meeting|decide|team|board|add|start|stop|done|remove|schedule|unschedule"></tool>',
      "The user's virtual office, when you lead it. meeting: the people come to the meeting room and discuss the text you give (a question, "
      "options, a plan) in 1-3 rounds, each from its own role; you get what everybody said. Hold one when a choice is open or the views of "
      "several roles matter, not for a plain job. decide: write down what was decided, for the team's memory. team: who is there. board: "
      "the tasks and the planned work. add: a new task for the board (start=true: the team does it after the present one). start / stop / "
      "done / remove: a task by its id. schedule: a task the team does at a time or again and again (when). unschedule: end that.",
      {"action": S("What to do", enum=["meeting", "decide", "team", "board", "add", "start", "stop", "done", "remove", "schedule", "unschedule"]),
       "text": S("meeting: the question with what they must know; decide: the decision and why; add / schedule: the complete task"),
       "title": S("Short title"),
       "people": {"type": "array", "items": {"type": "string"}, "description": "Names of the people (empty = everybody of this task)"},
       "rounds": {"type": "integer", "description": "meeting: 1-3 (default 2: everybody's view, then they answer each other)"},
       "id": S("Id of a task or of planned work (from board)"),
       "start": {"type": "boolean", "description": "add: true = the team starts it when the present task is done"},
       "when": {"type": "object", "description": 'schedule: {"kind":"daily","time":"09:00","days":[1,2,3,4,5]} (0 = Sunday) | {"kind":"interval","minutes":120} '
                                                 '| {"kind":"once","at":"2027-01-05T14:00"} | {"kind":"monthly","day":1,"time":"09:00"}'}},
      main="text", required=("action",))
async def office(ctx, args, body):
    from .. import office_team as ot
    act = str(args.get("action") or "").strip().lower()
    text, title, tid = (body.strip() or str(args.get("text") or "")).strip(), str(args.get("title") or "").strip(), str(args.get("id") or "").strip()
    args = {**args, "people": _opened(args.get("people")), "when": _opened(args.get("when"))}
    try:
        if act == "meeting":
            return await _meeting(ctx, text, title, args)
        if act == "decide":
            return await _decide(ctx, text, title)
        if act == "team":
            return ToolResult(True, _team_text(ctx))
        if act == "board":
            return ToolResult(True, _board_text())
        if act == "add":
            return _add(ctx, text, title, args)
        if act in ("start", "stop", "done", "remove"):
            t = ot.get(tid)
            if not t:
                return ToolResult(False, f"No task {tid!r} on the board (action=board lists them).")
            if t.get("session") == _sid(ctx) and act != "done":
                return ToolResult(False, "That is the task you are working on now.")
            if act == "start":
                t = ot.start(tid, "queue")
                return ToolResult(True, f"{t['title']}: {'it runs after the present task' if t['state'] == 'queued' else 'started'}.")
            ok = await ot.stop(tid) if act == "stop" else bool(ot.edit(tid, state="done")) if act == "done" else t["state"] != "running"
            if act == "remove" and ok and (no := await _wipe(ctx, t["title"], tids=[tid])):
                return ToolResult(False, no)
            return ToolResult(ok, f"{t['title']}: {act}." if ok else "Not possible: a running task is stopped first, a finished one cannot be stopped.")
        if act == "schedule":
            if not text:
                return ToolResult(False, "Give the complete task as text and when.")
            when = ot.check_when(args.get("when"))
            cast = _cast(args)
            if msg := await gate(ctx, {"tool": "office", "task": f"{title or text[:80]} ({ot.when_text(when)})"},
                                 policy.Decision("allow" if ctx.mode == "full" else "ask", "office_schedule", [text[:300]])):
                return ToolResult(False, msg)
            s = ot.schedule(text, title, cast, when, mode=ctx.mode if ctx.mode in ("ask", "auto") else "auto")
            return ToolResult(True, f"Planned: {s['name']} ({ot.when_text(when)}), id {s['id']}. The user sees and changes it on the office's board and "
                                    "under Automations.", {"schedule": s})
        if act == "unschedule":
            if s := next((s for s in ot.schedules() if s["id"] == tid), None):
                no = await _wipe(ctx, s["name"], wids=[tid])
                return ToolResult(not no, no or "Ended.")
            return ToolResult(False, f"No planned work {tid!r} (action=board lists it).")
    except ValueError as e:
        return ToolResult(False, f"Not done: {e}")
    return ToolResult(False, "action is one of: meeting, decide, team, board, add, start, stop, done, remove, schedule, unschedule.")


async def _wipe(ctx, name: str, **what) -> str:
    """Deletes it with its chats and its history, as the user's own delete does; the user is asked when a chat goes with it."""
    from .. import gone
    c = await asyncio.to_thread(gone.collect, **what)
    if _sid(ctx) in c["sids"]:
        return "The task you are working on now belongs to it: it cannot be deleted from here."
    if c["sids"] and (msg := await gate(ctx, {"tool": "office", "task": name[:120]}, policy.Decision("allow" if ctx.mode == "full" else "ask", "office_delete", []))):
        return msg
    await gone.wipe(**what)
    return ""


def _sid(ctx) -> str:
    from ..agents.runstate import RUNS
    run = RUNS.get(str(ctx.run_id or ""))
    return run.session["id"] if run else ""


def _team_text(ctx) -> str:
    from .. import office_team as ot
    able = {p["id"] for p in ot.usable(ot.people(), ctx.model or "")}
    stats = ot.public()["stats"]
    rows = []
    for p in ot.chosen([p["id"] for p in ot.people()], lang=ctx.lang):
        s = stats.get(p["id"]) or {}
        rows.append(f"- {p['name']}, {p['job'] or 'no role'}: works with {p['agent'] or 'a pool model'}; {'' if p['id'] in able else 'cannot join this task; '}"
                    f"{s.get('done', 0)} parts done, {s.get('failed', 0)} failed" + (f". Duties: {'; '.join(p['duties'])[:300]}" if p["duties"] else ""))
    return "The team:\n" + ("\n".join(rows) or "(nobody yet: the user adds people on the office's Team page)")


def _board_text() -> str:
    from .. import office_team as ot
    names = {p["id"]: p["name"] for p in ot.people()}
    rows = [f"- {t['id']} [{t['state']}] {t['title']}" + (f" ({', '.join(names.get(x, '?') for x in t['who'])})" if t["who"] else "")
            + (f": {' '.join(t['text'].split())[:240]}" if t["state"] == "todo" else "") + (f" - {t['error'][:120]}" if t.get("error") else "") for t in ot.board()[:40]]
    plans = [f"- {s['id']} [{'on' if s['on'] else 'off'}] {s['name']}: {ot.when_text(s['when'])}" for s in ot.schedules()]
    return "Tasks:\n" + ("\n".join(rows) or "(none)") + "\nPlanned work:\n" + ("\n".join(plans) or "(none)")


def _add(ctx, text: str, title: str, args: dict) -> ToolResult:
    from .. import office_team as ot
    mine = ot.of_session(_sid(ctx)) or {}
    if mine and sum(1 for t in ot.board() if t.get("by") == mine["id"]) >= MAX_ADDED:
        return ToolResult(False, f"This task has put {MAX_ADDED} tasks on the board already. Do the rest yourself or tell the user.")
    deep = int(mine.get("deep") or 0) + 1 if mine else 0
    t = ot.add(text, title, _cast(args), mode=ctx.mode if ctx.mode in ("ask", "auto") else "", lang=ctx.lang, by=mine.get("id") or "", deep=deep)
    if str(args.get("start") or "").lower() not in ("true", "1", "yes"):
        return ToolResult(True, f"On the board: {t['title']}, id {t['id']}. The user or you start it.", {"task": t["id"]})
    if deep > 2:
        return ToolResult(True, f"On the board: {t['title']}, id {t['id']}. It was not started: tasks that start tasks end here, the user starts this one.", {"task": t["id"]})
    t = ot.start(t["id"], "queue")
    return ToolResult(True, f"On the board: {t['title']}, id {t['id']}; {'it runs after the present task' if t['state'] == 'queued' else 'started'}.", {"task": t["id"]})


async def _decide(ctx, text: str, title: str) -> ToolResult:
    from .. import environment, memory
    if not text:
        return ToolResult(False, "Write the decision as text.")
    data = {"decision": text[:3000], "title": title[:80], "at": time.time()}
    pid, sid = memory.space_of(ctx)
    scope = memory.own_scope(pid, sid)
    if not environment.auto_memory() or not scope or memory.has_secret(text):
        return ToolResult(True, "Decided. The team chat shows it.", data)
    try:
        note = await asyncio.to_thread(memory.save, title or memory.one_line(text, 70), text, memory.one_line(text, 150), "project", scope, by=ctx.model or "model",
                                       chat=sid if scope.startswith("project:") else "")
    except (ValueError, OSError):
        return ToolResult(True, "Decided. The team chat shows it.", data)
    return ToolResult(True, f"Decided, and kept in the team's memory as {note.get('name')}.", {**data, "note": note.get("id")})


async def _meeting(ctx: ToolContext, topic: str, title: str, args: dict) -> ToolResult:
    """Everybody speaks at the same time in a round and hears the others before the next one: a meeting takes as long as its
    slowest answer times its rounds, not one answer per person and round."""
    import uuid

    from .. import approvals, office_team
    from ..agents import team as T
    from .registry import TOOLS
    if not topic:
        return ToolResult(False, "Write what the meeting is about as text.")
    hit, lost = _find_people(args.get("people"))
    if lost:
        return ToolResult(False, f"Nobody here is called {', '.join(lost)} (action=team lists the people).")
    staff = office_team.usable(hit or getattr(ctx, "team_people", None) or office_team.chosen([], lang=ctx.lang), ctx.model or "")[:6]
    full = {p["id"]: p for p in office_team.chosen([p["id"] for p in staff], lang=ctx.lang)}
    staff = [{**full.get(p["id"], p), **({k: p[k] for k in ("role", "job", "duties") if p.get(k)})} for p in staff]
    if not staff:
        return ToolResult(False, "Nobody can come: no member of the team has an agent that works now. Decide yourself.")
    try:
        rounds = max(1, min(3, int(args.get("rounds") or 2)))
    except (TypeError, ValueError):
        rounds = 2
    if len(staff) == 1:
        rounds = 1
    board = [{"id": uuid.uuid4().hex[:8], "title": p["name"], "who": p["name"], "person": p["id"], "task": topic[:400], "model": _shown(p["agent"]), "state": "running",
              "steps": 0, "last": "", "report": "", "stage": 1, "role": "", "kind": "", "started": time.time(), "meet": True} for p in staff]
    shared = T.Shared(board)
    meet = {"topic": topic[:1500], "title": title[:80], "round": 1, "rounds": rounds}

    def push() -> None:
        if ctx.live and ctx.step_id:
            ctx.live("office", title or topic[:120], "running", {"tool": "office", "members": board, "messages": shared.messages[-40:], "meeting": meet}, ctx.step_id)
    shared.push = push
    boss = office_team.lead()["name"]
    lines: list[str] = []

    async def speak(p: dict, card: dict, n: int, stop) -> None:
        mine = copy.copy(ctx)
        mine.cancel = stop
        others = lines
        ask = (f"You are in a meeting of your team. The lead, {boss}, asks:\n{topic}\n" + ("\nSaid so far:\n" + "\n".join(others) + "\n" if others else "")
               + (f"\nThis is round {n} of {rounds}. Answer the others: where you agree say so in a few words, where you do not, say why and what is better. Move the team "
                  "to one choice." if n > 1 else "\nGive your view from your role: what you would do, why, and the risk you see.")
               + " Speak as in a meeting, 2 to 5 plain sentences, no headings and no list. Say something concrete. Look into a file only when your answer depends on it, "
                 "change nothing." + office_team.introduce(p))
        card.update(doing="thinking")
        push()
        approvals.WHO.set({"id": card["id"], "title": card["title"], "wait": lambda what: None})
        try:
            if ext := T.external_of(p["agent"]):
                res = await TOOLS["external_agent"].fn(mine, {"task": ask, "agent": ext[0], **({"model": ext[1]} if ext[1] else {}), "mode": "read", "_team": True,
                                                              "_progress": lambda line, acc: acc.pop("mind", None)}, "")
            else:
                from .agent_tools import ask_one
                res = await ask_one(mine, ask, p["agent"], "reasoning", effort=p.get("effort") or "", system=f"You are {p['name']}, a member of a team in a meeting. Think and answer in the language of the "
                                    "lead's question. No tool calls.")
            if u := (res.data or {}).get("usage"):
                card["meter"] = {"input": card.get("meter", {}).get("input", 0) + int(u.get("input") or 0), "output": card.get("meter", {}).get("output", 0) + int(u.get("output") or 0)}
            if used := (res.data or {}).get("model"):
                card["model"] = _shown(p["agent"], used)
            text = re.sub(r"^\[[^\]\n]*\]\s*", "", res.output).strip() if res.ok else ""
            if text and not T.external_of(p["agent"]):
                text = await T._in_language((res.data or {}).get("model") or p["agent"], text, ctx.lang)
        except Exception as e:  # noqa: BLE001 - who cannot speak is missing, the meeting goes on
            text = ""
            card["note"] = str(e)[:140]
        card.pop("doing", None)
        if text:
            card["steps"] += 1
            card["report"] = text[:2000]
            shared.messages.append({"from": card["title"], "to": "all", "text": text[:2000], "ts": time.time(), "say": n})
        else:
            card.update(state="error", report="Could not answer in the meeting.", finished=time.time())
        push()

    push()
    with T._at_work(ctx, board, shared, push) as entry:
        for n in range(1, rounds + 1):
            meet["round"] = n
            there = [i for i, c in enumerate(board) if c["state"] == "running" and not c.get("stopped")]
            if not there or ctx.cancel.is_set():
                break
            work = asyncio.gather(*(speak(staff[i], board[i], n, entry["stops"][i]) for i in there))
            done, _ = await asyncio.wait({work}, timeout=TURN)
            if not done:  # who is not ready by now is heard no more; the programs they started are closed
                for i in there:
                    if board[i].get("doing"):
                        entry["stops"][i].set()
                await asyncio.wait({work}, timeout=10)
                work.cancel()
            lines = [f"- {'THE USER' if m.get('user') else m['from']}: {m['text']}" for m in shared.messages]
            for m in shared.messages:
                if m.get("user"):
                    m["read"] = True
    for c in board:
        c.pop("doing", None)
        c.update(state="done" if c["steps"] else "error", finished=c.get("finished") or time.time())
    data = {"tool": "office", "members": board, "messages": shared.messages[-40:], "meeting": {**meet, "over": True}}
    said = [m for m in shared.messages if not m.get("user")]
    if not said:
        return ToolResult(False, "Nobody could answer in the meeting. Decide yourself and go on.", data)
    return ToolResult(True, clip("The meeting:\n" + "\n".join(lines) + "\n\nYou lead: weigh it, make the choice and write it down with office action=decide (what and why, "
                                 "in the user's language). Then go on with the work.", 12_000), data)


def _shown(agent: str, used: str = "") -> str:
    from .. import external_agents
    from ..agents.team import external_of
    if ext := external_of(agent) if agent else None:
        model = used or ext[1]
        return external_agents.NAMES.get(ext[0], ext[0]) + (f" · {model}" if model and model != "default" else "")
    return used or agent
