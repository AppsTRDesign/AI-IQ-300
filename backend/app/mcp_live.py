"""What the MCP programs are doing right now (2026-12-20: Claude Duet stopped listing its tool calls in the chat, so the user
could not see whether anything happened).

Every call is kept here from its start. Three places show it: the live card in the chat (show_progress, MCP Apps), the
page behind its link (/connect/live/<token>, aiiq_connect.py) and Settings > MCP > Activity. A token is 256 random bits and shows one
conversation's steps since show_progress was called: names, targets and the files made, never what a tool answered.

data/mcp-live.json keeps the steps for the next start (2026-12-20: after a restart the card in VS Code said "waiting for the
first step" and its link had ended). It holds the cards under the hash of their token, never the token."""
from __future__ import annotations

import atexit
import hashlib
import json
import os
import re
import secrets
import textwrap
import threading
import time
from collections import deque
from pathlib import Path

from .config import DATA_DIR

STORE = DATA_DIR / "mcp-live.json"
SAVE_EVERY = 2.0  # seconds: the steps of a busy moment are written once
ROWS: deque = deque(maxlen=400)
# No program tells by itself that its answer is finished. It is asked to (task_result id="done", finish()); for one that does
# not, silence counts as the end, and a new step opens the card again. 2026-12-20, measured on 265 breaks between two steps:
# 95 % under 52 seconds; a task without files stood at "Thinking" for ten minutes after its answer.
# The same evening in VS Code: nobody said done, and "Thinking" stood there for a minute after the answer. So the card never
# waits for the program: it ends soon. Ended by silence, the next step opens it again (mcp_card.js asks often at first); with
# the answer of its own call or with "done" it is closed, and the next step needs the next card.
IDLE = 30  # 9 of 10 next steps come sooner
IDLE_LAST = 5  # after a step whose result is what the user asked for, the program writes its answer
SENT = 120  # a step this long after the files were sent belongs to a new task
LAST = {"ask_model", "ask_models", "team", "external_agent", "make_doc"}
BREAK = 600  # a longer silence between two steps is no working time
KEEP = 24 * 3600
MIND = 1200  # characters of a model's thoughts that a card gets: their end, the newest
QUIET = {"show_progress", "open_folder", "task_result"}
_lives: dict[str, dict] = {}  # token -> card; a card of before the restart has "#" + the hash of its token
_saving = threading.Lock()
_timer: threading.Timer | None = None


def _plain(row: dict) -> dict:
    """A step as it is kept: the models' own places are found by id(card) while it runs, by position in the file."""
    def who(w: dict) -> dict:
        return {"web": list(w["web"].values())[:24], "trail": [{**t, "key": 0} for t in w["trail"][-24:]], "files": list(w["files"])[-12:]}
    return {**{k: row[k] for k in ("id", "tool", "what", "folder", "session", "client", "at", "ms", "ok")},
            "files": [str(p) for p in row["files"]], "web": list(row["web"].values())[:24],
            "talk": list(row.get("talk") or [])[-20:], "jobs": list(row.get("jobs") or [])[:20],
            "sub": [{**{k: c.get(k) for k in ("title", "model", "state", "steps", "last", "started", "finished", "kind", "after", "tokens",
                                              "report", "note")},
                     "who": who(w) if (w := row["who"].get(id(c))) else None} for c in list(row["sub"])[:6]]}


def _write() -> None:
    global _timer
    with _saving:
        _timer = None
        since = time.time() - KEEP
        tmp = STORE.with_suffix(f".{secrets.token_hex(4)}.tmp")
        try:
            lives = {k if k[0] == "#" else "#" + _hash(k): {**{x: v.get(x, 0) for x in ("title", "folder", "session", "at", "done", "from", "own")}, "net": v.get("net", True), "also": sorted(v["also"])}
                     for k, v in list(_lives.items()) if v["at"] > since}
            if not lives:
                return STORE.unlink(missing_ok=True)
            first = min(v["from"] or v["at"] for v in lives.values())
            rows = [_plain(r) for r in list(ROWS) if r["at"] >= first]
            tmp.write_text(json.dumps({"lives": lives, "rows": rows}, ensure_ascii=False, default=str), encoding="utf-8")
            os.replace(tmp, STORE)
        except (OSError, RuntimeError):  # RuntimeError: a step wrote into its list meanwhile; the next save has it
            tmp.unlink(missing_ok=True)


def _keep() -> None:
    """Saves soon, in a thread of its own: a step never waits for the disk."""
    global _timer
    if _lives and _timer is None:
        _timer = threading.Timer(SAVE_EVERY, _write)
        _timer.daemon = True
        _timer.start()


def _load() -> None:
    try:
        d = json.loads(STORE.read_text(encoding="utf-8"))
        now = time.time()
        for k, v in d["lives"].items():
            if now - v["at"] < KEEP:
                _lives[k] = {**v, "also": set(v["also"]), "cards": {}}
        for r in d["rows"]:
            subs = [{k: x for k, x in c.items() if k != "who"} for c in r["sub"]]
            pages = lambda web: {x["url"]: x for x in web}  # noqa: E731 - used in this line and the next only
            places = {id(s): {"web": pages(c["who"]["web"]), "trail": c["who"]["trail"], "files": dict.fromkeys(c["who"]["files"])}
                      for s, c in zip(subs, r["sub"]) if c.get("who")}
            if r["ms"] is None:  # the app was closed in the middle of it
                r.update(ms=0, ok=False)
            ROWS.append({**r, "files": [Path(p) for p in r["files"]], "web": pages(r["web"]), "sub": subs, "who": places})
    except (OSError, ValueError, TypeError, KeyError, AttributeError):
        return


def _hash(tok: str) -> str:
    return hashlib.sha256(tok.encode()).hexdigest()


def label(tool: str, lang: str = "") -> str:
    from .agents.checks import ui_text
    from .config import ui_lang
    return ui_text(lang or ui_lang(), f"tool_{tool}", tool.replace("_", " ").capitalize())


def finished(tool: str, lang: str = "") -> str:
    """The same for a step that is over: "File sent", not "Sending files" next to a check mark."""
    from .agents.checks import ui_text
    from .config import ui_lang
    return ui_text(lang or ui_lang(), f"tdone_{tool}", "") or label(tool, lang)


# the sign before a step's name (mcp_card.js)
SIGN = {**dict.fromkeys(("web_search", "research", "fetch_url", "places", "google", "mcp_search", "social"), "web"),
        **dict.fromkeys(("write_file", "read_file", "edit_file", "delete_file", "list_dir", "search_code", "symbols", "impact"), "file"),
        **dict.fromkeys(("make_doc", "read_document", "doc_template"), "doc"), "send_file": "send",
        **dict.fromkeys(("run", "start", "stop", "process", "wsl_env", "mobile_env"), "run"),
        **dict.fromkeys(("ask_model", "ask_models", "team", "external_agent", "list_models", "model_performance",
                         "team_message", "team_return", "team_tasks"), "model"),
        **dict.fromkeys(("generate_image", "generate_video", "edit_video", "animate_image", "stock_photo", "render_diagram",
                         "inspect_media", "text_to_speech", "sound_effect", "speech_to_text"), "media"), **dict.fromkeys(("web_screenshot", "look_over"), "browser"),
        **dict.fromkeys(("software_info", "hardware_info", "system_info", "mobile_info", "health_check", "app_settings"), "info")}


def sign(tool: str) -> str:
    return SIGN.get(tool) or ("browser" if tool.startswith("browser_") else "tool")


def target(name: str, args: dict, used: str = "") -> str:
    """What a call works on, short enough for a line: the files, the address, the query, the model."""
    if isinstance(args.get("paths"), list):
        return ", ".join(Path(str(p)).name for p in args["paths"])[:120]
    group = args.get("parts") or args.get("members")
    if isinstance(group, list) and not used:
        return ", ".join(str(p.get("title") or p.get("model") or "") for p in group if isinstance(p, dict)).strip(", ")[:120]
    v = used or next((str(args.get(k)) for k in ("path", "url", "query", "command", "name", "title", "model", "agent",
                                                  "server", "action") if args.get(k)), "")
    return " ".join(v.split())[:120]


_told: dict[str, float] = {}  # session -> when its last "working" event went out


def tell(session: str, now: bool = False) -> None:
    """The office hears that this conversation moved (2026-12-24, finding 466). It reads the steps itself: nothing of them
    goes into the event."""
    if not now and time.time() - _told.get(session, 0) < 0.25:
        return
    _told[session] = time.time()
    if len(_told) > 200:
        _told.pop(next(iter(_told)))
    from .events import bus
    bus.publish("mcp", "changed", {"session": session})


def begin(tool: str, what: str, folder: str, session: str, client: str) -> dict:
    row = {"id": secrets.token_hex(6), "tool": tool, "what": what, "folder": folder, "session": session, "client": client,
           "at": time.time(), "ms": None, "ok": None, "files": [], "sub": [], "web": {}, "who": {}, "talk": [], "jobs": []}
    ROWS.append(row)
    if "/" in folder:
        moved(session, folder)
    _keep()
    tell(session, True)
    return row


def end(row: dict, ok: bool, what: str = "", files: list[Path] | None = None) -> None:
    row.update(ms=int((time.time() - row["at"]) * 1000), ok=ok, what=what or row["what"], files=list(files or []))
    v = _newest(row["session"])
    if v and v.get("own") and not v.get("done") and row["tool"] in LAST and not working(row["session"]):
        v["done"] = time.time()  # the card that came with the call ends with it, whatever the program says or forgets
    _keep()
    tell(row["session"], True)


CLI_LINES = {"$": "run", "~": "edit_file", "search:": "web_search"}  # how the agents' adapters write their steps
# the coding agents' own tools by the app's names, so that their steps read like everybody's, in the user's language
CLI_TOOLS = {"Bash": "run", "PowerShell": "run", "run_command": "run", "command_status": "run", "Write": "write_file", "write_to_file": "write_file",
             "Edit": "edit_file", "MultiEdit": "edit_file", "replace_file_content": "edit_file", "multi_replace_file_content": "edit_file",
             "Read": "read_file", "view_file": "read_file", "LS": "list_dir", "Glob": "list_dir", "find_by_name": "list_dir",
             "Grep": "search_code", "grep_search": "search_code", "codebase_search": "search_code", "WebSearch": "web_search",
             "search_web": "web_search", "WebFetch": "fetch_url", "read_url_content": "fetch_url", "TodoWrite": "team_tasks"}


def note(row: dict, root: Path, tool: str, args: dict, res=None, card: dict | None = None, trail: bool = True,
         line: str = "", mind: str = "") -> None:
    """One step of a call: before it runs (res None) and after it. card: the model that does it - its steps, pages and files
    are kept apart from the other models' (2026-12-20: two models' pages came in one heap). mind: more of what it thinks."""
    from .config import redact
    if card is None:
        if res is not None:
            found(row["web"], tool, args, res)
        return
    who = row["who"].setdefault(id(card), {"web": {}, "trail": [], "files": {}})
    if mind:  # comes in small pieces, many a second; only its end is shown and nothing of it is saved
        who["mind"] = (who.get("mind", "") + mind)[-4000:]
        return
    args = args if isinstance(args, dict) else {}
    if line:  # a coding agent's own step, as its adapter writes it
        head, _, what = line.partition(" ")
        head = head.removeprefix("mcp__aiiq__").removeprefix("aiiq/")
        tool = CLI_LINES.get(head) or CLI_TOOLS.get(head, head)
        for t in who["trail"]:
            t["ok"] = True if t["ok"] is None else t["ok"]
        who["trail"].append({"tool": tool, "what": redact(" ".join(what.split()))[:120], "ok": None, "key": 0})
        if head == "~" and what:
            who["files"][str(root / what.strip())] = None
    elif trail and res is None:
        who["trail"].append({"tool": tool, "what": redact(target(tool, args)), "ok": None, "key": id(args)})
    elif trail:
        for t in who["trail"]:
            if t["key"] == id(args) and t["ok"] is None:
                t["ok"] = bool(res.ok)
    del who["trail"][:-60]
    if res is not None:
        found(who["web"], tool, args, res)
        if res.ok and tool in ("write_file", "edit_file", "make_doc") and (res.data or {}).get("path"):
            who["files"][str(root / str(res.data["path"]))] = None
    _keep()


def found(web: dict, tool: str, args: dict, res) -> None:
    """The web pages a call found and read: the live card lists them as the app's own chat does."""
    if not res.ok or tool not in ("web_search", "research", "fetch_url"):
        return
    data = res.data or {}
    rows = data.get("results") or []
    if tool == "fetch_url":
        rows = [{"url": data.get("url") or args.get("url"), "title": data.get("title") or "", "read": True}]
    for x in rows:
        url = str(x.get("url") or "") if isinstance(x, dict) else ""
        if not url.startswith(("http://", "https://")) or len(web) >= 60 and url not in web:
            continue
        old = web.get(url) or {}
        web[url] = {"url": url, "title": str(x.get("title") or old.get("title") or "")[:140],
                           "text": " ".join(str(x.get("snippet") or old.get("text") or "").split())[:160],
                           "read": bool(x.get("read") or old.get("read"))}


def _web(rows: list[dict], most: int = 90) -> dict:
    """The pages of each step and of each model in it, read ones first; the newest first when there are too many."""
    out: dict = {}
    for r in reversed(rows):
        for key, web in [(r["id"], r["web"]), *((k, w["web"]) for k, w in r["who"].items())]:
            mine = sorted(web.values(), key=lambda x: not x["read"])[:max(0, min(24, most))]
            most -= len(mine)
            out[key] = mine
    return out


def running() -> list[dict]:
    """Settings > MCP > Activity: the calls at work, newest first."""
    return [{k: r[k] for k in ("id", "tool", "what", "folder", "client", "at")} for r in reversed(list(ROWS)) if r["ms"] is None]


def current(session: str) -> str:
    r = next((r for r in reversed(list(ROWS)) if r["ms"] is None and r["session"] == session), None)
    return (label(r["tool"]) + (f": {r['what']}" if r["what"] else "")) if r else ""


def _before(session: str, row: dict | None = None, gap: float = BREAK) -> list[dict]:
    """The conversation's last steps that no card shows, newest first (row: up to this one)."""
    out, edge = [], time.time()
    cards = [v for v in {id(v): v for v in list(_lives.values())}.values()]
    for r in reversed(list(ROWS)) if session else ():
        if r["session"] != session or r["tool"] in QUIET or row and not out and r is not row:
            continue
        if edge - r["at"] - (r["ms"] or 0) / 1000 > gap or any(
                _same(v, r) and any(x is r for x in _steps(v)) for v in cards):
            break
        out.append(r)
        edge, gap = r["at"], BREAK
    return out


def unseen(row: dict) -> bool:
    """This step starts a piece of work that has no card: the program is told once."""
    return _before(row["session"], row) == [row]


def _last(session: str) -> dict | None:
    """The conversation's newest card with steps."""
    return next((v for v in reversed(list(_lives.values())) if session and v["session"] == session and _steps(v)), None)


def open_live(title: str, folder: str, session: str, earlier: bool = False) -> str:
    """2026-12-20, VS Code: the program worked first and opened the card when the user asked for it: 0 steps, finished. A card
    opened late begins with the steps that no card shows yet. earlier: the user wants to see work that is already done."""
    now, old = time.time(), _before(session, gap=KEEP if earlier else BREAK)
    for k in [k for k, v in _lives.items() if now - v["at"] > KEEP]:
        _lives.pop(k)
    tok = secrets.token_hex(32)
    _lives[tok] = earlier and not old and _last(session) or {
        "title": " ".join(title.split())[:120], "folder": folder, "session": session, "at": now, "cards": {}, "net": _net(session),
        "also": {r["folder"] for r in old if "/" in r["folder"]}, "from": old[-1]["at"] if old else 0}
    while len(_lives) > 200:
        _lives.pop(next(iter(_lives)))
    _keep()
    return tok


def _net(session: str) -> bool:
    """The card goes to a program that came over the internet address."""
    from . import mcp_server
    return bool((mcp_server._sessions.get(session) or {}).get("via"))


def moved(session: str, folder: str) -> None:
    """The conversation's folder is often made after the card: by open_folder, or by itself with the first call that
    writes (2026-12-20: in VS Code, which names no folder, the card waited for the first step until the task was over)."""
    for v in reversed(_lives.values()):
        if session and v["session"] == session:
            if "/" not in v["folder"] or not _steps(v):
                v["folder"] = folder
            elif folder != v["folder"] and "/" in folder:
                # 2026-12-20, VS Code: the folder was changed in the middle of the task, and the card never showed the file
                v["also"].add(folder)
            return


def _newest(session: str) -> dict | None:
    return next((v for v in reversed(list(_lives.values())) if session and v["session"] == session), None)


def _over(v: dict, rows: list[dict], now: float) -> bool:
    """The task is finished: told so, its files sent, the next task has a card, or nothing came for a while."""
    if any(r["ms"] is None for r in rows):
        return False
    last = max((r["at"] + (r["ms"] or 0) / 1000 for r in rows), default=v["at"])
    return bool(rows and rows[-1]["tool"] == "send_file" and rows[-1]["ok"]
                or any(o["at"] > v["at"] and _same(v, o) for o in list(_lives.values()))
                or (v.get("done") or 0) >= (rows[-1]["at"] if rows else v["at"])
                # a card that came with a call is about this call: with the models' answer it is finished
                or v.get("own") and rows and rows[-1]["tool"] in LAST
                # the same for every program, whether it ever says "done" or not
                or now - last > (IDLE_LAST if rows and rows[-1]["tool"] in LAST else IDLE))


def attach(session: str, title: str) -> tuple[str, bool]:
    """The card of a call that brings its own (VS Code, Cursor): a new one, or the open one of the work it belongs to.
    (its token, it is shown above already)"""
    v = _newest(session)
    rows = _steps(v) if v else []
    # a card that came with a call ends with it: the next request may follow within seconds (the user's second one after 15)
    if not v or _over(v, rows, time.time()) or v.get("own") and not any(r["ms"] is None for r in rows):
        tok = open_live(title, "", session)
        _lives[tok]["own"] = True
        return tok, False
    tok = secrets.token_hex(32)  # the same card under one more address: the first one may be known by its hash only
    _lives[tok] = v
    return tok, True


def working(session: str) -> bool:
    return any(r["ms"] is None and r["session"] == session and r["tool"] not in QUIET for r in list(ROWS))


def covered(session: str) -> bool:
    """The next step would go to a card whose task has not been declared done."""
    v = _newest(session)
    if not v:
        return False
    rows = _steps(v)
    end = max((r["at"] + (r["ms"] or 0) / 1000 for r in rows), default=v["at"])
    quiet = time.time() - end
    sent = rows and rows[-1]["tool"] == "send_file" and rows[-1]["ok"]
    return any(r["ms"] is None for r in rows) or not v.get("done") and quiet < (SENT if sent else BREAK)


def begun(session: str) -> bool:
    """There are steps of this work already, and no card shows them."""
    return bool(_before(session))


def asking() -> bool:
    """A model is at work inside a call: what it does over a connection of its own belongs to that call."""
    return any(r["ms"] is None and r["tool"] in LAST - {"make_doc"} for r in list(ROWS))


def done_before(session: str, tok: str) -> tuple[list[str], str, int]:
    """For the program that just opened this card: the finished steps on it; the conversation's finished work before it."""
    v = _lives[tok]
    rows, old = [r for r in _steps(v) if r["ms"] is not None], _last(session)
    return ([label(r["tool"], "en") + (f" ({r['what']})" if r["what"] else "") for r in rows],
            *((old["title"], len(_steps(old))) if old and old is not v else ("", 0)))


def finish(session: str) -> None:
    """The newest card of the conversation ends now, without waiting for the silence."""
    for k, v in reversed(list(_lives.items())):
        if session and v["session"] == session:
            if not _steps(v) and (old := _last(session)):  # opened only to show the work before it, which has a card
                v = _lives[k] = old
            v["done"] = v.get("done") or time.time()  # said again later it must not take the next task's steps in
            return _keep()


def forget() -> None:
    """The internet address was closed or renewed: its cards are gone. Those of the programs on this computer stay
    (until 2026-12-20 they went too, in the middle of a task in VS Code)."""
    gone = {v["session"] for v in _lives.values() if v.get("net", True)}
    for k in [k for k, v in _lives.items() if v.get("net", True)]:
        _lives.pop(k)
    keep = [r for r in ROWS if r["ms"] is None or r["session"] not in gone]
    ROWS.clear()
    ROWS.extend(keep)
    _write()


def _same(v: dict, o: dict) -> bool:
    """o (a step or another card) belongs to v's conversation: the same folder, or the same session while one of them
    had no folder of its own yet (a web search comes before the folder)."""
    if v["session"] and o["session"] == v["session"] and (o["folder"] in v["also"] or not ("/" in v["folder"] and "/" in o["folder"])):
        return True
    # without a folder of its own a step of another session counts only when that session has no card itself
    return o["folder"] == v["folder"] and ("/" in v["folder"] or not any(x["session"] == o["session"] for x in list(_lives.values())))


def _steps(v: dict) -> list[dict]:
    until = min((o.get("from") or o["at"] for o in list(_lives.values()) if o is not v and o["at"] > v["at"] and _same(v, o)),
                default=float("inf"))  # the next task of the same conversation has a card of its own
    # a session that opened a card of its own since writes there, also when it reads in this one's folder (2026-12-20: the
    # next task read the finished one's file, which was then "at work" again, with 36 minutes in place of 12)
    other: dict[str, float] = {}
    for o in list(_lives.values()):
        if o is not v and o["session"] and o["session"] != v["session"] and o["at"] > v["at"]:
            other[o["session"]] = min(o["at"], other.get(o["session"], o["at"]))
    # a finished card is closed: the next task's steps never go on it (2026-12-20, a short task without a card of its own);
    # only the files of the finished one may still follow
    end = v.get("done") or float("inf")
    return [r for r in list(ROWS) if (v.get("from") or v["at"]) <= r["at"] < until and r["tool"] not in QUIET and _same(v, r)
            and (r["at"] <= end or r["tool"] == "send_file" and r["at"] - end < 60)
            and r["at"] < other.get(r["session"], float("inf"))]


def _spent(at: float, rows: list[dict], now: float | None, done: float = 0) -> float:
    """How long the task took, without the break after it was finished (done, or its files sent). now: it still goes on."""
    total, edge, sent = 0.0, at, False
    for r in rows:
        stop = r["at"] + r["ms"] / 1000 if r["ms"] is not None else now or r["at"]
        if (gap := r["at"] - edge) <= (30 if sent or edge <= done <= r["at"] else BREAK):
            total += max(0.0, gap)
        total += max(0.0, stop - max(edge, r["at"]))
        edge, sent = max(edge, stop), r["tool"] == "send_file" and bool(r["ok"])
    return total + max(0.0, now - edge) if now else total


def _joined(steps: list[dict]) -> list[dict]:
    """The same step several times in a row is one line with its number; done here, so that every view shows the same."""
    out: list[dict] = []
    for s in steps:
        p = out[-1] if out else None
        if p and p["state"] == s["state"] == "ok" and (p["label"], p["what"]) == (s["label"], s["what"]) \
                and not any(x[k] for x in (p, s) for k in ("sub", "web", "talk")):
            p.update(n=p["n"] + 1, secs=round(p["secs"] + s["secs"], 1))
        else:
            out.append({**s, "n": 1})
    return out


def _sub(card: dict, lang: str, who: dict | None = None, web: list | None = None) -> dict:
    """One model at work inside a call (ask_model, ask_models, team): its name, what it does now, its steps."""
    from .agents.checks import ui_text
    from .config import mask, redact
    tool, _, what = str(card.get("last") or "").removeprefix("mcp__aiiq__").partition(" ")
    provider, _, model = str(card.get("model") or "").rsplit("/", 1)[-1].partition(":")
    trail = (who or {}).get("trail") or []
    if card.get("state") == "running" and trail and (at := next((t for t in reversed(trail) if t["ok"] is None), None)):
        tool, what = at["tool"], at["what"]
    over = card.get("state") in ("done", "error", "skipped")
    mind = mask(re.sub(r"\s*\n\s*", "\n", (who or {}).get("mind", "")).strip()) if card.get("state") == "running" else ""
    if len(mind) > MIND:
        mind = "… " + mind[-MIND:].partition(" ")[2]
    t0, t1 = card.get("started"), card.get("finished")
    return {"web": web or [], "files": list((who or {}).get("files") or {})[-8:], "mind": mind,
            "trail": [{"label": (finished if t["ok"] or over and t["ok"] is None else label)(t["tool"], lang), "what": t["what"],
                       "state": "bad" if t["ok"] is False else "ok" if t["ok"] or over else "busy"} for t in trail[-24:]],
            "secs": round((t1 or time.time()) - t0, 1) if t0 and (t1 or not over) else 0,
            "name": str(card.get("title") or "")[:60], "model": (model if len(model) > 4 else f"{provider}:{model}" if model else provider)[:60],
            "state": {"done": "ok", "error": "bad", "running": "busy", "skipped": "skip"}.get(card.get("state"), "wait"),
            "kind": ui_text(lang, f"kind_{card['kind']}", card["kind"]) if card.get("kind") not in (None, "", "other") else "",
            "after": [str(x)[:60] for x in card.get("after") or []][:5] if card.get("state") in ("queued", "skipped") else [],
            "tokens": int(card.get("tokens") or 0), "reporting": bool(card.get("handed")) and card.get("state") == "running",
            "why": redact(" ".join(str(card.get("report") or card.get("note") or "").split()))[:220] if card.get("state") in ("error", "skipped") else "",
            "steps": int(card.get("steps") or 0),
            "now": (label(tool, lang) + (f": {what}" if what else ""))[:120] if tool and card.get("state") == "running" else ""}


def _talk(row: dict) -> list[dict]:
    """What the members of a team told each other, the newest last."""
    from .config import redact
    return [{"from": str(m.get("from") or "")[:60], "to": "" if m.get("to") == "all" else str(m.get("to") or "")[:60],
             "text": textwrap.shorten(redact(str(m.get("text") or "")), 400, placeholder=" …")} for m in list(row.get("talk") or [])[-12:]]


def _jobs(row: dict) -> list[dict]:
    """The team's shared tasks beside its parts (those are the members themselves)."""
    from .config import redact
    return [{"text": redact(str(t.get("text") or ""))[:140], "who": str(t.get("owner") or "")[:60],
             "state": "ok" if t.get("status") == "done" else "busy" if t.get("status") == "in_progress" and row["ms"] is None else "wait"}
            for t in list(row.get("jobs") or [])[len(row["sub"]):][:12]]


def changed(data: dict, have: str) -> dict:
    """The card asks every two seconds: while nothing but the clock moved it gets one short line, not everything again."""
    plain = {**data, "secs": 0, "steps": [{**s, "secs": 0, "sub": [{**m, "secs": 0} for m in s["sub"]]} for s in data["steps"]]}
    ver = hashlib.sha256(json.dumps(plain, ensure_ascii=False, sort_keys=True, default=str).encode()).hexdigest()[:16]
    return {"same": True, "ver": ver} if have == ver else {**data, "ver": ver}


def state(tok: str, root: Path, base: str = "") -> dict | None:
    """What the live card and page draw; None for a token that is not known (any more)."""
    v = None if tok.startswith("#") else _lives.get(tok) or _lives.get("#" + _hash(tok))
    if not v:
        return None
    from . import mcp_files
    from .config import ui_lang
    lang, now, rows, borrowed = ui_lang(), time.time(), _steps(v), False
    if not rows and _over(v, rows, now) and (old := _last(v["session"])) and old is not v and v["at"] - old["at"] < BREAK * 6:
        v, rows = old, _steps(old)  # opened only to see the work before it; its own first step brings it back
        borrowed = True
    busy = any(r["ms"] is None for r in rows)
    newer = min(((o["at"], k) for k, o in list(_lives.items()) if o["at"] > v["at"] and _same(v, o)), default=None)
    made: dict[str, Path] = {}
    for r in rows:
        for p in [*(Path(f) for w in list(r["who"].values()) for f in list(w["files"])), *r["files"]]:
            made.pop(str(p), None)  # a model's file shows as soon as it is written, not when the whole call ends
            made[str(p)] = p
    done = v.get("done") or 0
    over = _over(v, rows, now)
    files = []
    for p in list(made.values())[-12:]:
        try:
            key = (str(p), p.stat().st_mtime, base)
        except OSError:
            continue  # deleted since
        if key not in v["cards"]:  # asked every few seconds: pages and lines are counted once per version of the file
            v["cards"][key] = mcp_files.card(p, root, base)
        if v["cards"][key]:
            files.append(v["cards"][key])
    web = _web(rows[-200:])
    steps = _joined([{"id": r["id"], "label": (finished if r["ms"] is not None and r["ok"] else label)(r["tool"], lang),
                      "kind": sign(r["tool"]), "what": r["what"],
                      "state": "busy" if r["ms"] is None else "ok" if r["ok"] else "bad",
                      "web": web[r["id"]],
                      "secs": round((now - r["at"]) if r["ms"] is None else r["ms"] / 1000, 1),
                      "talk": _talk(r), "jobs": _jobs(r),
                      "sub": [_sub(c if r["ms"] is None or c.get("state") in ("done", "error", "skipped") else
                                   {**c, "state": "done" if r["ok"] else "error"}, lang,
                                   r["who"].get(id(c)), web.get(id(c)))
                              for c in list(r["sub"])[:6]]} for r in rows[-200:]])[-100:]
    return {"title": v["title"], "state": "done" if over else "busy" if busy else "wait",
            "secs": round(_spent(v.get("from") or v["at"], rows, None if over else now, done), 1),
            "steps": steps, "count": len(rows), "hidden": len(rows) - len(steps), "files": files,
            "next": newer[1] if over and newer and not borrowed and newer[1][0] != "#" else ""}


_load()
atexit.register(lambda: _timer and _write())
