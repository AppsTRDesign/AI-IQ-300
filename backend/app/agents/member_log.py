"""Every step of a team member, with what went in and what came out (2026-12-24, finding 492).

A card says "30 steps" and shows the last one; the user could not see what the other 29 were. They are kept here while the
part runs and, when it ends, in the chat's own folder (trails/card-<id>.json), so an old task can still be read. The board
that is sent several times a second carries none of it: the page asks for a person's steps when it is opened (office_api)."""
from __future__ import annotations

import json
import re
import shlex
import time
from collections import OrderedDict

from .. import sessions
from ..config import redact

KEEP, CARDS = 300, 60  # steps of one member; members kept in memory
IN, OUT, MIND = 2500, 3500, 3000  # characters of a call, of its result, of the thought before it
NOW = 6000  # characters of the thought that is being thought
LIVE: OrderedDict[str, list[dict]] = OrderedDict()  # card id -> its steps
MINDS: dict[str, dict] = {}  # card id -> what it is thinking now: {"n": characters so far, "text": the end of it, "at"}

# what a step was, for the page's words (ost_<kind>)
KIND = {"read_file": "read", "read_document": "read", "list_dir": "look", "search_code": "search", "symbols": "search", "impact": "search", "write_file": "write",
        "edit_file": "edit", "delete_file": "delete", "run": "run", "start": "run", "stop": "run", "process": "run", "web_search": "search", "research": "search",
        "fetch_url": "open", "browser_navigate": "open", "browser_click": "click", "browser_type": "type", "browser_form": "type", "browser_key": "type",
        "browser_batch": "try", "browser_screenshot": "shot", "web_screenshot": "shot", "team_message": "talk", "team_return": "back", "team_tasks": "plan", "todo": "plan", "report": "report", "$": "run", "~": "edit", "use_skill": "skill", "mcp": "mcp"}
_ACT = {"read": "read", "write": "write", "run": "run", "web": "look", "doc": "doc", "media": "media", "talk": "talk", "plan": "plan", "lead": "team"}


def kind_of(tool: str) -> str:
    from .. import mcp_live, office
    tool = tool.removeprefix("mcp__aiiq__").removeprefix("aiiq/")
    tool = mcp_live.CLI_TOOLS.get(tool, tool)
    return KIND.get(tool) or ("mcp" if "__" in tool else "") or ("look" if tool.startswith("browser_") else _ACT.get(office.act_of(tool), "tool"))


def _tried(out: str) -> str:
    """Several steps on a page in a few words: what was clicked and what the page answered."""
    seen = [m[0] or f"“{m[1]}”" for m in re.findall(r"""clicked \S+ "([^"\n]{1,40})"|'([^'\n]{1,40})'(?=[^\n]* is on the page)""", out)]
    return " · ".join(dict.fromkeys(seen))[:200]


def _what(tool: str, args: dict) -> str:
    """What the step worked on, in one line. What was typed into a page is not in it (finding 490); the opened step has it."""
    if tool.endswith("mcp") and args.get("server"):
        return f"{_text(args['server'])} · {_text(args.get('tool') or args.get('name') or '')}"[:200]
    if "__" in tool and not tool.startswith("mcp__aiiq"):  # a connected server's own tool: server__tool
        return " · ".join(tool.removeprefix("mcp__").split("__", 1))[:200]
    keys = ("path", "command", "argv", "url", "query", "pattern", "label", "element", "selector", *(("text",) if tool.endswith("browser_click") else ()), "target", "to", "name", "what", "action", "ref")
    text = " ".join(_text(next((args[k] for k in keys if args.get(k)), "")).split())
    if args.get("path") and len(text) > 60 and re.match(r"[A-Za-z]:[\\/]|/", text):  # a whole address of a file hid its name
        text = "…/" + "/".join(re.split(r"[\\/]+", text)[-2:])
    return text[:200]


def _text(v) -> str:
    if isinstance(v, list) and all(isinstance(x, str) for x in v):
        return shlex.join(v)
    return v if isinstance(v, str) else json.dumps(v, ensure_ascii=False, default=str)


def _given(tool: str, args: dict) -> tuple[str, str]:
    """What went in, as a person reads it: the command, the message, the text itself, not the tool's field names; and its settings
    (a mode, a limit) in one line of their own."""
    main = {k: _text(v) for k, v in args.items() if k in ("command", "argv", "code", "content", "text", "message", "query", "pattern", "url", "task", "report", "path") and v not in (None, "", [])}
    if len(main) > 1:
        main.pop("path", None)  # the line of the step has it
    said = "\n\n".join(main.values())
    old, new = next(((args.get(a) or "", args.get(b) or "") for a, b in (("old", "new"), ("old_text", "new_text"), ("old_string", "new_string")) if a in args or b in args and args.get(b)), ("", "")) if not main.get("content") else ("", "")
    if old or new:
        said = "\n".join([*(f"- {x}" for x in str(old).splitlines()), *(f"+ {x}" for x in str(new).splitlines())])
    if tool == "team_message":
        return said, ""
    if tool == "write_file" and args.get("note"):
        return said, _text(args["note"])
    known = {*main, "path", "old", "new", "old_text", "new_text", "old_string", "new_string"}
    rest = {k: v for k, v in args.items() if k not in known and v not in (None, "", [])}
    big = [k for k, v in rest.items() if len(_text(v)) > 120]  # edits, a form's fields: too long for the line of the settings
    said = "\n\n".join(x for x in (said, *(rest[k] if isinstance(rest[k], str) else json.dumps(rest[k], ensure_ascii=False, indent=1, default=str) for k in big)) if x)
    return said, " · ".join(f"{k} {_text(v)}" for k, v in rest.items() if k not in big)


def given(tool: str, args) -> str:
    """What went into a call, as text (for a change: its - and + lines)."""
    return _given(tool, args if isinstance(args, dict) else {})[0]


def think(cid: str, text: str) -> None:
    """A piece of what a member is thinking right now. Its next step takes it along; the page asks for it while the person is open."""
    if text:
        m = MINDS.setdefault(cid, {"n": 0, "text": "", "at": time.time()})
        m["n"], m["text"] = m["n"] + len(text), (m["text"] + text)[-NOW:]


def mind(cid: str) -> dict | None:
    m = MINDS.get(cid)
    return shown_mind(m["text"], m["n"], m["at"]) if m else None


def shown_mind(text: str, n: int, at: float) -> dict:
    """The thought as the page gets it. The word still being written stays back: half a key would not be known as one."""
    done = text.rstrip() if text[-1:].isspace() else text[:max(text.rfind(" "), text.rfind("\n")) + 1] or (text if len(text) < 40 else "")
    return {"n": n - (len(text) - len(done)), "text": redact(done), "at": at}


def add(card: dict, tool: str, args, ok: bool, out: str, t0: float, mind: str = "", said: str = "") -> None:
    """One step of an app member: its call and the result."""
    args = args if isinstance(args, dict) else {}
    given, opts = _given(tool, args)
    if ok and tool == "team_message" and not args.get("ask"):
        out = ""  # a note to the model ("go on with your part"), not a result
    _put(card, {"tool": tool, "what": _tried(out) if tool.endswith("browser_batch") else _what(tool, args), "ok": bool(ok), "at": t0, "ms": round((time.time() - t0) * 1000), "in": given[:IN], "opts": opts[:400], "out": _cut(out), "mind": _tail(mind),
                "said": said.strip()[:MIND]})


def line(card: dict, text: str, mind: str = "") -> None:
    """One step of an installed coding agent, as it tells it: "$ npm test", "~ update app.js", "Read a.js". Its time ends with the next one."""
    now, head = time.time(), text.partition(" ")
    if (old := LIVE.get(card["id"])) and not old[-1]["ms"]:
        old[-1]["ms"] = round((now - old[-1]["at"]) * 1000)
    what, _, more = head[2].partition("\t")  # "to\tthe message" (cli_agents.base._brief): the line names whom, the step holds what
    _put(card, {"tool": head[0], "what": " ".join(what.split())[:200], "ok": True, "at": now, "ms": 0, "in": (more or what)[:IN], "out": "", "mind": _tail(mind), "said": ""})


def _cut(text: str) -> str:
    text = str(text or "")
    return text if len(text) <= OUT else f"{text[:OUT * 2 // 3]}\n…\n{text[-OUT // 3:]}"


def _tail(text: str) -> str:
    text = re.sub(r"\n{3,}", "\n\n", str(text or "")).strip()
    return text if len(text) <= MIND else "…" + text[-MIND:]


def _put(card: dict, step: dict) -> None:
    MINDS.pop(card["id"], None)
    steps = LIVE.setdefault(card["id"], [])
    LIVE.move_to_end(card["id"])
    step["n"] = steps[-1]["n"] + 1 if steps else 1
    steps.append(step)
    del steps[:-KEEP]
    while len(LIVE) > CARDS:
        LIVE.popitem(last=False)


def _file(sid: str, cid: str):
    if not re.fullmatch(r"[0-9a-f]{6,40}", cid):
        raise ValueError(cid)
    return sessions.path(sid, create=False) / "trails" / f"card-{cid}.json"


def save(cid: str, sid: str) -> None:
    """The part is over: its steps go to the chat's folder and are deleted with it."""
    MINDS.pop(cid, None)
    if not (steps := LIVE.get(cid)) or not sid:
        return
    try:
        f = _file(sid, cid)
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(redact(json.dumps(steps, ensure_ascii=False)), encoding="utf-8")
    except (OSError, ValueError):
        pass


def steps(cid: str, sid: str = "") -> list[dict]:
    if cid in LIVE:
        return LIVE[cid]
    try:
        return json.loads(_file(sid, cid).read_text(encoding="utf-8")) if sid else []
    except (OSError, ValueError):
        return []


def rows(cid: str, sid: str = "") -> list[dict]:
    """The steps as the list shows them; one() has what went in and out."""
    return [{"n": s["n"], "kind": kind_of(s["tool"]), "tool": s["tool"], "what": redact(s["what"]), "ok": s["ok"], "at": s["at"], "ms": s["ms"],
             "mind": bool(s["mind"]), "more": bool(s["in"] or s["out"] or s["mind"] or s["said"])} for s in steps(cid, sid)]


def one(cid: str, n: int, sid: str = "") -> dict | None:
    s = next((x for x in steps(cid, sid) if x["n"] == n), None)
    return s and {**s, "kind": kind_of(s["tool"]), **{k: redact(s.get(k) or "") for k in ("what", "in", "opts", "out", "mind", "said")}}
