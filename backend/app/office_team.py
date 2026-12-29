"""The office's own team and its task board (2026-12-24, findings 474-480). Kept in data/office.json.

    people     the user's named team: who they are, which agent does their work (a cloud model or an installed coding agent;
               never a model of this computer), their role and how they work. Until the user changes something the list is
               made from the agents that are switched on
    roles      what a person is there for: a name and duties. The lead hands the parts out by them. Ready ones come with the app
               (their texts in languages/*.json: ofr_<id>, ofr_<id>_d, one duty per line); the user changes them and adds own ones
    works      kinds of job ("web site", "research"): the roles such a job needs, so choosing one puts the team together
    crews      named teams of these people ("Site team"): one is chosen for a chat or a task, another for the next
    tasks      the board. A task runs as an ordinary task of a chat (Multi-agent mode), so approvals, files, resuming,
               memory and notifications are the app's own. The chat belongs to the office's project: one folder, one memory

A task's state follows its chat: office.py passes the start and the end of every chat task on (began, ended)."""
from __future__ import annotations

import asyncio
import hashlib
import json
import logging
import re
import shutil
import threading
import time
import uuid
from pathlib import Path

from .config import DATA_DIR, atomic_write, load_settings, read_to_save, redact, ui_lang
from .events import bus

log = logging.getLogger("aiiq.office")
FILE = DATA_DIR / "office.json"
NAMES = ["Rıfkı", "Ece", "Can", "Deniz", "Ada", "Mert", "Selin", "Kaan", "Derya", "Umut", "Melis", "Zeynep", "Emre"]
ABROAD = ["Richard", "Emma", "Leo", "Mia", "Ada", "Mark", "Sofia", "Kevin", "Nora", "Owen", "Elise", "Zoe", "Adam"]  # the same faces when the app is not in Turkish


def named(i: int) -> str:
    """The name a face has until the user gives one, in the app's language (an English office had Ece and Rıfkı, 2026-12-28)."""
    return (NAMES if ui_lang() == "tr" else ABROAD)[i % len(NAMES)]


LOOKS = len(NAMES)
MAX_PEOPLE, FIRST, MAX_TASKS, SHOWN = 40, 8, 400, 150
# id: (kind of work, icon, color, the specialist agent whose way of working goes along). Icons by name, see office/looks.js
ROLES = {"frontend": ("code", "layout", "#4470c9", "coder"), "backend": ("code", "server", "#3f9b87", "coder"),
         "designer": ("code", "palette", "#c8506f", ""), "mobile": ("code", "phone", "#2f8fa3", "coder"),
         "tester": ("tests", "flask", "#e0a43c", "tester"), "reviewer": ("review", "search", "#8a63d2", "reviewer"),
         "researcher": ("research", "globe", "#46617d", "researcher"), "analyst": ("analysis", "chart", "#5f8f4f", ""),
         "writer": ("writing", "pen", "#e2725b", "writer"), "translator": ("translation", "languages", "#5a6b86", ""),
         "marketer": ("writing", "megaphone", "#d9574c", ""), "documenter": ("documents", "file", "#7b7f8c", "")}
# The skills a role works by until the user chooses others (Office > Team); a part gets them when the lead assigns none.
ROLE_SKILLS = {"frontend": ["web-design"], "designer": ["web-design", "graphics"], "mobile": ["mobile-app-test"], "tester": ["site-test"], "reviewer": ["code-review"],
               "researcher": ["web-research"], "writer": ["docs"], "documenter": ["docs"], "marketer": ["social-media"]}
WORKS = {"website": ("globe", ["designer", "frontend", "backend", "tester"]), "app": ("phone", ["designer", "mobile", "backend", "tester"]),
         "fix": ("wrench", ["backend", "tester", "reviewer"]), "research": ("search", ["researcher", "analyst", "writer", "reviewer"]),
         "content": ("megaphone", ["researcher", "writer", "marketer", "designer"]), "data": ("chart", ["analyst", "backend", "documenter"]),
         "docs": ("file", ["writer", "documenter", "reviewer"]), "translate": ("languages", ["translator", "reviewer"]), "social": ("share", ["researcher", "analyst", "marketer", "designer"])}
OPEN = ("todo", "queued", "running")


def newcomers(n: int) -> list[dict]:
    """Names and faces for the members of a team that is not the office's own (multi-agent mode of a chat): none that the user's
    people have, no two alike. Every screen shows these (the chat had the part's title and one face for all, the office
    the model's name or one of the user's people, 2026-12-24)."""
    from .llm import router
    whole = router.CHOSEN.set(None)  # inside a team only its chosen models are the pool: the office's own Ada was not known there and two Adas stood in the room (2026-12-25)
    try:
        used = {str(x.get("name") or "").casefold() for x in (lead(), *people())}
    except Exception:  # noqa: BLE001 - a name is never a reason to stop a team
        used = set()
    finally:
        router.CHOSEN.reset(whole)
    free = [i for i in range(len(NAMES)) if i and named(i).casefold() not in used] or list(range(1, len(NAMES)))
    return [{"name": named(free[k % len(free)]) + (f" {k // len(free) + 1}" if k >= len(free) else ""), "look": free[k % len(free)]} for k in range(n)]
_lock = threading.RLock()
_waiting: dict[str, asyncio.Event] = {}  # task id -> an automation that waits for its end
_results: dict[str, dict] = {}


_kept: tuple = (None, {})


def _read() -> dict:
    """The file as it is now; read again only when it changed (the office asks several times a second). Not to be changed."""
    global _kept
    try:
        st = FILE.stat()
        if _kept[0] != (st.st_mtime_ns, st.st_size):
            d = json.loads(FILE.read_text(encoding="utf-8-sig"))
            _kept = ((st.st_mtime_ns, st.st_size), d if isinstance(d, dict) else {})
        return _kept[1]
    except (OSError, ValueError):
        return {}


class _change:
    """with _change() as d: the file read, changed and written while nobody else does."""

    def __enter__(self) -> dict:
        _lock.acquire()
        try:
            self.d = read_to_save(FILE)
        except BaseException:
            _lock.release()
            raise
        return self.d

    def __exit__(self, kind, *_):
        try:
            if kind is None:
                FILE.parent.mkdir(parents=True, exist_ok=True)
                atomic_write(FILE, json.dumps(self.d, ensure_ascii=False, indent=1))
        finally:
            _lock.release()


# --- people ---------------------------------------------------------------------------------------------------------
def _old_names() -> dict:
    return {str(k): v for k, v in ((load_settings().get("office") or {}).get("names") or {}).items() if v}


def agents() -> list[str]:
    """Every agent that can be a member now: the installed coding agents and the pool's cloud models."""
    from . import external_agents
    from .llm import router
    return list(dict.fromkeys([*external_agents.enabled(), *(e["model"] for e in router.pool() if not router.is_local(e["model"]))]))


def _first_team() -> list[dict]:
    names = _old_names()
    start = ["frontend", "backend", "tester", "researcher", "designer", "writer", "reviewer", "analyst"]
    return [{"id": "p" + hashlib.sha1(a.encode()).hexdigest()[:8], "name": names.get(str(i + 1)) or named(i + 1), "role": start[i % len(start)], "agent": a,
             "note": "", "look": (i + 1) % LOOKS, "on": True, "effort": ""} for i, a in enumerate(agents()[:FIRST])]


def _skills(names) -> list[str]:
    from .tools.agent_tools import skill_keys
    return skill_keys(names if isinstance(names, list) else [], 6)


def _mcp(names) -> list[str]:
    return list(dict.fromkeys(str(n).strip()[:60] for n in names if str(n).strip()))[:4] if isinstance(names, list) else []


def _person(p: dict, i: int) -> dict | None:
    from .llm import router
    name = " ".join(str(p.get("name") or "").split())[:30]
    agent = str(p.get("agent") or "").strip()[:200]
    if not name or router.is_local(agent):
        return None
    try:
        look = int(p.get("look"))
    except (TypeError, ValueError):
        look = i + 1
    level = str(p.get("effort") or "")
    return {"id": str(p.get("id") or "p" + uuid.uuid4().hex[:8])[:20], "name": name, "role": str(p.get("role") or "")[:20], "agent": agent, "note": str(p.get("note") or "").strip()[:1500],
            "look": look % LOOKS, "on": bool(p.get("on", True)), "effort": level if level in router.EFFORT_LEVELS else "",
            "was": [str(w)[:30] for w in p.get("was") or [] if str(w).casefold() != name.casefold()][-5:],  # its names before: old titles and orders still find it
            "skills": _skills(p.get("skills")),  # its own; none = those of its role
            "mcp": _mcp(p.get("mcp")),  # the MCP servers it works with; none = those of its role
            "voice": str(p.get("voice") or "").strip()[:200]}  # the voice it speaks with in the office ("" = the app's default one)


def people() -> list[dict]:
    saved = _read().get("people")
    return saved if isinstance(saved, list) else _first_team()


def as_now(text: str) -> str:
    """A title or a report written before somebody was renamed, with the name that person has now."""
    everyone = [lead(), *people()]
    names = {p["name"] for p in everyone}
    for p in everyone:
        for old in p.get("was") or []:
            if old and old not in names and old in text:
                text = re.sub(rf"(?<!\w){re.escape(old)}(?!\w)", lambda _m, n=p["name"]: n, text)
    return text


def _word(key: str, lang: str = "") -> str:
    from .agents.checks import ui_text
    return ui_text(lang or load_settings().get("language") or "en", key, "")


def roles(lang: str = "") -> dict[str, dict]:
    """Every role by id. name and duties are filled for the models (lang); the page reads the ready ones' texts itself."""
    own, out = _read().get("roles") or {}, {}
    for rid, (kind, icon, color, spec) in ROLES.items():
        out[rid] = {"id": rid, "ready": True, "kind": kind, "icon": icon, "color": color, "spec": spec, "name": "", "duties": None, "skills": ROLE_SKILLS.get(rid, []), **(own.get(rid) or {})}
    out.update({rid: {"spec": "", "skills": [], **r, "id": rid, "ready": False} for rid, r in own.items() if rid not in ROLES})
    if lang:
        for rid, r in out.items():
            r["name"] = r["name"] or _word(f"ofr_{rid}", lang) or rid
            if r["duties"] is None:
                r["duties"] = [x for x in _word(f"ofr_{rid}_d", lang).splitlines() if x.strip()]
    return out


def works() -> list[dict]:
    own = _read().get("works") or {}
    ready = [{"id": w, "ready": True, "icon": icon, "roles": list(need), "name": "", **(own.get(w) or {})} for w, (icon, need) in WORKS.items()]
    return ready + [{**w, "id": wid, "ready": False} for wid, w in own.items() if wid not in WORKS]


def save_role(rid: str, body: dict | None) -> None:
    """A role changed or added; None: an own one is deleted, a ready one is as it came."""
    from .llm import modelstats
    with _change() as d:
        own = d.setdefault("roles", {})
        if body is None:
            own.pop(rid, None)
            if rid not in ROLES:
                for p in d.get("people") or []:
                    if p.get("role") == rid:
                        p["role"] = ""
                for w in (d.get("works") or {}).values():
                    w["roles"] = [x for x in w["roles"] if x != rid]
        else:
            name = " ".join(str(body.get("name") or "").split())[:40]
            if rid not in ROLES and not name:
                raise ValueError("name")
            duties = body.get("duties")
            own[rid] = {"name": name, "icon": str(body.get("icon") or "star")[:20], "color": str(body.get("color") or "#5a6b86")[:9],
                        "kind": body.get("kind") if body.get("kind") in modelstats.KINDS else "",
                        **({"skills": _skills(body["skills"])} if isinstance(body.get("skills"), list) else {}),
                        **({"mcp": _mcp(body["mcp"])} if isinstance(body.get("mcp"), list) else {}),
                        "duties": None if duties is None and rid in ROLES else [" ".join(str(x).split())[:300] for x in duties or [] if str(x).strip()][:12]}
    _tell_team()


def save_work(wid: str, body: dict | None) -> None:
    have = roles()
    with _change() as d:
        own = d.setdefault("works", {})
        if body is None:
            own.pop(wid, None)
        else:
            name = " ".join(str(body.get("name") or "").split())[:40]
            if wid not in WORKS and not name:
                raise ValueError("name")
            own[wid] = {"name": name, "icon": str(body.get("icon") or "star")[:20], "roles": [r for r in dict.fromkeys(body.get("roles") or []) if r in have][:6]}
    _tell_team()


def crews() -> list[dict]:
    """The named teams, without people who are gone."""
    have = {p["id"] for p in people()}
    return [{**c, "who": [x for x in c.get("who") or [] if x in have]} for c in _read().get("crews") or []]


def save_crew(cid: str, body: dict | None) -> None:
    """A named team made or changed; None: deleted (its people stay)."""
    row = None
    if body is not None:
        name, cast = " ".join(str(body.get("name") or "").split())[:40], _cast(body)
        if not name or not cast["who"]:
            raise ValueError("name")
        row = {"id": cid, "name": name, "who": cast["who"], "as": cast["as"]}
    with _change() as d:
        rows = d.setdefault("crews", [])
        at = next((i for i, c in enumerate(rows) if c["id"] == cid), len(rows))
        rows[at:at + 1] = [row] if row else []
    _tell_team()


def for_chat(ids: list[str], as_: dict, model: str = "") -> dict:
    """What a chat task needs to work with people of the office: those who can be members of its lead, and their agents."""
    staff = usable(chosen(ids, as_), model or str(load_settings().get("active_model") or ""))
    return {"team_people": [p["id"] for p in staff], "team_as": as_, "team_all": True, "team_members": list(dict.fromkeys(p["agent"] for p in staff if p["agent"]))}


def lead() -> dict:
    d = _read().get("lead") or {}
    return {"name": d.get("name") or _old_names().get("0") or named(0), "look": int(d.get("look") or 0) % LOOKS, "voice": str(d.get("voice") or ""), "was": d.get("was") or []}


def public() -> dict:
    d = _read()
    return {"people": people(), "lead": lead(), "project": d.get("project"), "stats": d.get("stats") or {},
            "roles": list(roles().values()), "works": works(), "crews": crews(), "own": isinstance(d.get("people"), list)}


def _tell_team() -> dict:
    out = public()
    bus.publish("office", "team", out)
    return out


def save_team(new: list[dict] | None = None, boss: dict | None = None, project: str | None = None) -> dict:
    before, boss_before = {p["id"]: p for p in people()}, lead()["name"]
    with _change() as d:
        if new is not None:
            rows, ids, names = [], set(), set()
            for i, p in enumerate(new[:MAX_PEOPLE]):
                row = _person(p, i) if isinstance(p, dict) else None
                if not row or row["id"] in ids:
                    continue
                base, n = row["name"], 2
                while row["name"].casefold() in names:  # a part is handed to a name: two of one name could not be told apart
                    row["name"], n = f"{base[:26]} {n}", n + 1
                ids.add(row["id"])
                names.add(row["name"].casefold())
                if (old := before.get(row["id"])):
                    row["was"] = [w for w in dict.fromkeys([*(old.get("was") or []), *([old["name"]] if old["name"] != row["name"] else [])]) if w.casefold() != row["name"].casefold()][-5:]
                rows.append(row)
            d["people"] = rows
        if boss is not None:
            name = " ".join(str(boss.get("name") or "").split())[:30]
            old = [*((d.get("lead") or {}).get("was") or []), *([boss_before] if name and name != boss_before else [])]
            d["lead"] = {"name": name, "was": [w for w in dict.fromkeys(old) if w != name][-5:], "look": int(boss.get("look") or 0) % LOOKS,
                         "voice": str(boss["voice"] if "voice" in boss else (d.get("lead") or {}).get("voice") or "").strip()[:200]}
        if project is not None:
            d["project"] = project
    if new is not None or boss is not None:
        from .agents import team
        keep = ("id", "name", "job", "kind", "duties", "skills", "mcp", "spec", "agent", "effort", "note", "look", "voice", "was")
        team.people_changed({p["id"]: {k: p.get(k) for k in keep} for p in chosen([p["id"] for p in people()]) if p != before.get(p["id"])}, lead()["name"], boss_before)
    return _tell_team()


def chosen(ids, as_: dict | None = None, lang: str = "") -> list[dict]:
    """The people a task may use (all that are switched on when nobody was named), each with its role's name, duties and kind
    of work. as_: another role for this task only."""
    ids, have = [str(x) for x in ids or []], roles(lang or load_settings().get("language") or "en")
    out = []
    for p in people():
        if p["id"] in ids if ids else p["on"]:
            r = have.get((as_ or {}).get(p["id"]) or p.get("role") or "") or {}
            out.append({**p, "role": r.get("id", ""), "job": r.get("name", ""), "kind": r.get("kind", ""), "duties": r.get("duties") or [], "skills": p.get("skills") or r.get("skills") or [], "mcp": p.get("mcp") or r.get("mcp") or [], "spec": r.get("spec", "")})
    return out


def usable(staff: list[dict], lead_model: str) -> list[dict]:
    """Without those who cannot be members of this lead: its own program with the same model, one that is switched off. Another
    model of the lead's program can (Claude Code with Opus leads, Haiku works; user, 2026-12-24), and so can the lead's own cloud
    model: every member is a talk of its own."""
    from . import external_agents
    from .llm import router
    me, mine = external_agents.main_agent(lead_model or "") or ("", "")
    on = external_agents.enabled()
    out = []
    for p in staff:
        who = _program(p["agent"])
        if who and (who == me and _model(p["agent"]) in ("", mine) or who not in on) or not who and p["agent"] and router.is_local(p["agent"]):
            continue
        out.append(p)
    return out


def able() -> dict[str, dict]:
    """Who can take part in the next task: {person: {ok, why: "" | lead | off | limit}}."""
    from . import external_agents
    from .llm import router
    model = str(load_settings().get("active_model") or "")
    fit = {p["id"] for p in usable(people(), model)}
    out = {}
    for p in people():
        why = "" if p["id"] in fit else "lead" if not _program(p["agent"]) or _program(p["agent"]) in agents() else "off"
        if not why and p["agent"] and (external_agents.used_up(_program(p["agent"])) if _program(p["agent"]) else not router.availability(p["agent"])[0]):
            why = "limit"
        out[p["id"]] = {"ok": not why, "why": why}
    return out


def _program(agent: str) -> str:
    from .agents.team import external_of
    return (external_of(agent) or ("",))[0] if agent else ""


def _model(agent: str) -> str:
    """The model of a member that is an installed coding agent; "" = the one chosen in the settings."""
    from .agents.team import external_of
    return (external_of(agent) or ("", ""))[1]


def match(agent: str, taken: set[str] = frozenset()) -> dict | None:
    """The person behind a card's model ("Codex CLI · gpt-6", "nvidia:x"), for tasks that were started without the office."""
    from . import external_agents
    raw = str(agent or "").split(" · ")[0].strip()
    who = next((k for k, v in external_agents.NAMES.items() if raw.casefold() == str(v).casefold()), "") or _program(raw)
    for p in sorted(people(), key=lambda p: not (_model(p["agent"]) and _model(p["agent"]) in str(agent))):  # two members of one program: the one with this model
        if p["id"] not in taken and p["agent"] and (who and _program(p["agent"]) == who or p["agent"] == raw):
            return p
    return None


def introduce(p: dict, kind: str = "") -> str:
    """What a member is told about itself. kind: the kind of work of this part; duties of another kind of work stay out of it."""
    duties = p.get("duties") if not kind or not p.get("kind") or kind == p["kind"] else []
    return (f"\n\nIn this team your name is {p['name']}." + (f" Your role: {p['job']}." if p.get("job") else "")
            + ("\nYour duties, as far as your part touches them:\n" + "\n".join(f"- {x}" for x in duties) if duties else "")
            + (f"\nHow the user wants you to work:\n{p['note']}" if p.get("note") else ""))


# --- the office's project: one folder and one memory for the team ------------------------------------------------------
def project_id(create: bool = False, lang: str = "") -> str:
    """The project the office's tasks belong to; "" when the user wants every task on its own."""
    from . import workspace
    want = _read().get("project")
    if want == "" or want and workspace.get_project(want):
        return want
    if not create:
        return ""
    from .agents.checks import ui_text
    from . import db
    name = first = ui_text(lang or load_settings().get("language") or "en", "office", "Office")
    n, taken = 1, {r["name"] for r in db.query("SELECT name FROM projects")}
    while name in taken:  # two projects of one name could not be told apart in any list
        n += 1
        name = f"{first} {n}"
    proj = workspace.create_project(name)
    save_team(project=proj["id"])
    return proj["id"]


# --- the board --------------------------------------------------------------------------------------------------------
def _short(t: dict) -> dict:
    return {**t, "text": t["text"][:900], "answer": (t.get("answer") or "")[:500]}


def board() -> list[dict]:
    rows = _read().get("tasks") or []
    live = [t for t in rows if t["state"] in OPEN]
    rest = sorted((t for t in rows if t["state"] not in OPEN), key=lambda t: -(t.get("ended") or t["created"]))
    return [_short(t) for t in live + rest[:max(0, SHOWN - len(live))]]


def get(tid: str) -> dict | None:
    return next((t for t in _read().get("tasks") or [] if t["id"] == tid), None)


def of_session(sid: str) -> dict | None:
    return next((t for t in _read().get("tasks") or [] if sid and t.get("session") == sid), None)


def others_here(sid: str) -> str:
    """The files earlier tasks left in the folder the office's tasks share. Without a word about them a new page was written
    over the last one: every task's page wants to be index.html (2026-12-24, finding 496)."""
    from . import db, workspace
    me = of_session(sid)
    pid = _read().get("project") if me else ""
    if not pid:
        return ""
    old = [t for t in _read().get("tasks") or [] if t["id"] != me["id"] and t.get("files") and t.get("session")]
    old = sorted(old, key=lambda t: -(t.get("ended") or t["created"]))[:12]
    home = {r["id"]: r["project_id"] for r in db.query(f"SELECT id,project_id FROM sessions WHERE id IN ({','.join('?' * len(old))})", tuple(t["session"] for t in old))} if old else {}
    root, seen, rows = workspace.session_root(None, pid), set(), []
    for t in old:
        mine = [f for f in t["files"] if home.get(t["session"]) == pid and f not in seen and (root / f).is_file()]
        seen.update(mine)
        if mine:
            rows.append(f"- {t['title'][:80]}: {', '.join(mine[:8])}")
    return ("\n\n[This folder also holds the finished work of the team's earlier tasks:\n" + "\n".join(rows) + "\nWhen this task goes on with one of them, work in its files. "
            "Something new gets a folder of its own with a short name, and every part is told that folder: never write over another task's files.]") if rows else ""


def _put(tid: str, **fields) -> dict | None:
    with _change() as d:
        t = next((t for t in d.get("tasks") or [] if t["id"] == tid), None)
        if t:
            t.update(fields)
            t = dict(t)
    if t:
        bus.publish("office", "task", _short(t))
    return t


def _title(text: str) -> str:
    line = next((x.strip() for x in text.splitlines() if x.strip()), "")
    return line if len(line) <= 90 else line[:89].rsplit(" ", 1)[0] + "…"


def _cast(new: dict) -> dict:
    """Who does a task and as what: {"who": [person], "as": {person: role}, "work": kind of job}."""
    have, known = {p["id"] for p in people()}, roles()
    return {"who": [x for x in dict.fromkeys(new.get("who") or []) if x in have],
            "as": {k: v for k, v in (new.get("as") or {}).items() if k in have and v in known} if isinstance(new.get("as"), dict) else {},
            "work": str(new.get("work") or "")[:20]}


def add(text: str, title: str = "", cast: dict | None = None, model: str = "", mode: str = "", lang: str = "", flow: str = "", by: str = "", deep: int = 0, at: float = 0, auto: bool = False, job: str = "") -> dict:
    """at: its place in the calendar (nothing chosen: this moment). auto: it starts by itself then. job: the task it belongs to."""
    text, now = str(text or "").strip()[:20_000], time.time()
    if not text:
        raise ValueError("empty")
    _not_past(_moment(at), now)
    t = {"id": "t" + uuid.uuid4().hex[:9], "title": " ".join(str(title or "").split())[:90] or _title(text), "text": text, **_cast(cast or {}),
         "model": model, "mode": mode, "lang": lang, "state": "todo", "created": now, "at": _moment(at) or now, "auto": bool(auto and _moment(at) > now), "job": job, "started": 0, "ended": 0, "session": "", "run": "",
         "error": "", "answer": "", "files": [], "did": [], "flow": flow, "by": by, "deep": deep}
    with _change() as d:
        rows = d.setdefault("tasks", [])
        rows.append(t)
        if len(rows) > MAX_TASKS:  # the oldest finished ones make room; their chats stay
            old = {x["id"] for x in sorted((x for x in rows if x["state"] not in OPEN), key=lambda x: x.get("ended") or 0)[:len(rows) - MAX_TASKS]}
            d["tasks"] = [x for x in rows if x["id"] not in old]
    bus.publish("office", "task", _short(t))
    return t


async def name_it(tid: str) -> None:
    """A task given without a name gets a short one that says what it is: many begin with the same words."""
    from . import db
    from .agents.orchestrator import short_title
    t = get(tid)
    if not t:
        return
    title = await short_title(t["model"] or str(load_settings().get("active_model") or ""), t["text"], "", t["lang"] or load_settings().get("language") or "en")
    new = get(tid)
    if title and new and new["title"] == t["title"]:  # not renamed by the user meanwhile
        _put(tid, title=title)
        from .workflows import store
        for wf in store.all_workflows():  # its habits carry its name
            if (step := _step_of(wf)) and step["params"].get("job") == tid and t["title"][:40] in wf["name"]:
                store.save({**wf, "name": f"{wf['name'].split(':')[0]}: {title}"[:90]})
        _tell_plans()
        if new["session"]:
            db.execute("UPDATE sessions SET title=? WHERE id=? AND title=?", (title, new["session"], t["title"][:60]))
            bus.publish("run", "title", {"session_id": new["session"], "title": title})


def _moment(at) -> float:
    """A date the page sent, as seconds; 0 when there is none or it is no date of this calendar."""
    try:
        at = float(at or 0)
    except (TypeError, ValueError):
        return 0.0
    return at if 0 < at < 7_258_118_400 else 0.0  # up to the year 2200


def _not_past(at: float, was: float = 0) -> None:
    """Work is planned for now or later; a day that is over only shows what was done (a minute's grace: the dialog was open)."""
    if at and at < time.time() - 120 and abs(at - was) > 1:
        raise ValueError("past")


def edit(tid: str, **new) -> dict | None:
    t = get(tid)
    if not t:
        return None
    out = {k: str(new[k]).strip()[:n] for k, n in (("title", 90), ("text", 20_000)) if str(new.get(k) or "").strip()}
    if new.get("who") is not None:
        out.update(_cast(new))
    if new.get("model"):
        out["model"] = str(new["model"])[:200]
    if t["state"] not in ("running", "queued") and (new.get("at") is not None or new.get("auto") is not None):  # moved in the calendar
        at = _moment(new.get("at")) or t.get("at") or t["created"]
        _not_past(at, t.get("at") or t["created"])
        out.update(at=at, auto=bool(new["auto"] if new.get("auto") is not None else t.get("auto")) and at > time.time(), missed=False)
    if (state := new.get("state")) in ("todo", "done") and t["state"] != "running":  # ticked off, or opened again
        out.update(state=state, error="", ended=(t["ended"] or time.time()) if state == "done" else t["ended"], ticked=state == "done")
    return _put(tid, **out)


def drop_tasks(tids) -> None:
    """Off the board; whoever deletes a task goes through gone.wipe, which takes its chat, its habits and its run along."""
    if not tids:
        return
    with _change() as d:
        d["tasks"] = [t for t in d.get("tasks") or [] if t["id"] not in tids]
    for tid in tids:
        _finish(tid, "cancelled", "")  # an automation that waits for it
        bus.publish("office", "task", {"id": tid, "gone": True})


def _spent(t: dict) -> float:
    """How long a task was worked on so far; one that goes on counts its earlier rounds too, not the time between."""
    return (t.get("spent") or 0) + max(0.0, (t.get("ended") or 0) - (t.get("started") or 0))


def took(n: int = 3) -> str:
    """How long the last finished tasks were worked on: the only thing on record that says something about "when is it ready"."""
    done = sorted((t for t in _read().get("tasks") or [] if t["state"] == "done" and _spent(t) >= 1), key=lambda t: -(t.get("ended") or 0))[:n]
    return "; ".join(f"{t['title'][:60]}: {int(_spent(t) // 60)} min {int(_spent(t) % 60)} s" for t in done)


def busy() -> bool:
    """A task at work, or one that waits for its plan's limit and goes on by itself: a calendar or automation start beside it
    would work in the same folder (finding 1325)."""
    from .agents import quota_resume
    return any(t["state"] == "running" or t.get("session") and t["state"] == "failed" and quota_resume.pending(t["session"])
               for t in _read().get("tasks") or [])


def start(tid: str, how: str = "now", ask: bool = False, more: str = "", to: str = "") -> dict:
    """how: now | queue (after the one that runs) | resume (goes on where it stopped). ask: every risky step is asked (a task
    given from a phone). more: the user wants something more of a finished task; the same chat goes on with the same team, and the
    one it was written to (to: a name) does it. Called on the event loop."""
    from . import db
    from .agents import orchestrator
    from .agents.checks import ui_text
    from .agents.continuity import resumable_checkpoint
    t = get(tid)
    if not t or t["state"] == "running":
        raise ValueError("gone")
    if ask:
        t = _put(tid, mode="ask") or t
    if how == "queue" and busy():
        return _put(tid, state="queued", queued=time.time(), error="", auto=False, missed=False) or t
    model = t["model"] or str(load_settings().get("active_model") or "")
    if not model:
        raise ValueError("no_model")
    lang = t["lang"] or load_settings().get("language") or "en"
    sid, text, resume, shown = t["session"], t["text"], False, ""
    rows = db.query("SELECT * FROM sessions WHERE id=?", (sid,)) if sid else []
    on = how == "resume" and bool(rows)  # the same work goes on, in its own chat
    if on:  # a coding agent leaves no checkpoint: its own session and the chat know the work, so the word alone is enough
        resume, text = bool(resumable_checkpoint(sid)), ui_text(lang, "ofc_continue", "Continue")
    elif more and rows:
        from .office_talk import for_one
        text, shown = for_one(to, more) if to else more, more
    else:
        sid, now = uuid.uuid4().hex[:12], time.time()
        db.execute("INSERT INTO sessions(id,project_id,title,created,updated,title_auto) VALUES(?,?,?,?,?,0)",
                   (sid, _home(t) or project_id(create=True, lang=lang) or None, t["title"][:60], now, now))
        rows = db.query("SELECT * FROM sessions WHERE id=?", (sid,))
    if t.get("job") and not (more or on) and (job := get(t["job"])):  # a habit of one task: how that one stands now
        text, shown = text + _about(job), text
    staff = usable(chosen(t["who"], t.get("as"), lang), model)
    opts = {"model": model, "text": text, "display_text": shown or text, "ui_lang": lang, "resume": resume, "attachments": [], "images": None,
            "permission_mode": t["mode"] or load_settings().get("permission_mode"), "team_mode": True, "team_people": [p["id"] for p in staff], "team_as": t.get("as") or {},
            "team_members": list(dict.fromkeys(p["agent"] for p in staff if p["agent"])), "team_all": bool(t["who"])}
    _put(tid, state="running", auto=False, missed=False, again=bool(more), session=sid, started=t["started"] if on else time.time(), ended=0, error="", ticked=False,
         first=(t.get("first") or t["started"]) if more or on else 0, spent=_spent(t) if more or on else 0)
    try:
        run = orchestrator.start_run({**dict(rows[0]), "context_used": 0}, text, opts)
    except Exception as e:
        _put(tid, state="failed", error=str(e)[:300], ended=time.time())
        raise
    bus.publish("office", "chats", {"session": sid})  # the side bar has a new chat
    return _put(tid, run=run.id) or t


LATE = 600  # seconds: a task whose time passed longer ago (the app was closed) does not start by itself any more
_held = False


def due() -> None:
    """Tasks of the calendar whose time has come and that start by themselves. Called often by office.watch."""
    global _held
    from . import keepawake
    now, wait = time.time(), False
    for t in _read().get("tasks") or []:
        if not t.get("auto") or t["state"] != "todo":
            continue
        if t["at"] > now:
            wait = True
        elif now - t["at"] > LATE:
            _put(t["id"], auto=False, missed=True)
        else:
            try:
                start(t["id"], "queue")
            except Exception as e:  # noqa: BLE001 - it says why it could not start, the others go on
                log.exception("office calendar")
                _put(t["id"], state="failed", auto=False, error=str(e)[:300], ended=now)
    if wait != _held:  # the computer stays awake for it, as for a timed automation (the same setting)
        _held = wait
        keepawake.set_reason("timed:office", wait)


def next_up() -> None:
    """The next one of the queue, when nothing of the office runs."""
    if busy():
        return
    for t in sorted((t for t in _read().get("tasks") or [] if t["state"] == "queued"), key=lambda t: t.get("queued") or 0):
        try:
            start(t["id"])
            return
        except Exception as e:  # this one cannot start: it says why, the next one gets its turn
            log.exception("office queue")
            _put(t["id"], state="failed", error=str(e)[:300], ended=time.time())
            _finish(t["id"], "error", "")


async def stop(tid: str) -> bool:
    t = get(tid)
    if not t:
        return False
    if t["state"] == "queued":
        _put(tid, state="todo")
        _finish(tid, "cancelled", "")
        return True
    from .agents import orchestrator
    return await orchestrator.cancel_run(t["run"]) if t["state"] == "running" else False


# --- what office.py hears ----------------------------------------------------------------------------------------------
def began(sid: str, run_id: str) -> None:
    t = of_session(sid)
    if t and (t["state"] != "running" or t["run"] != run_id):
        _put(t["id"], state="running", run=run_id, ended=0, error="", ticked=False)


def ended(sid: str, run, p: dict, error: str = "") -> None:
    t = of_session(sid)
    if not t:
        return
    status = str(p.get("status") or "ok")
    cards = [c for s in p.get("steps") or [] for c in (s.get("data") or {}).get("members") or [] if c.get("id")]
    # what the lead wrote itself counts too: "outputs" keeps only the page of a page with its style and script
    own = [s["data"]["path"] for s in p.get("steps") or [] if s.get("kind") in ("file", "edit") and s.get("status") == "done" and (s.get("data") or {}).get("path")]
    from .office import paths
    made = paths([*(p.get("outputs") or []), *(d if isinstance(d, str) else (d or {}).get("path") or "" for d in p.get("docs") or []), *(f for c in cards for f in c.get("files") or []), *own])
    from . import db, workspace
    row = db.query("SELECT id,project_id FROM sessions WHERE id=?", (sid,))
    root = workspace.session_root(dict(row[0]) if row else {"id": sid})
    # what somebody made and deleted again (a trial) is no result of the task
    files = [f for f in dict.fromkeys([*t.get("files", []), *made]) if (root / f).is_file()][-20:]
    did = list(dict.fromkeys([*t.get("did", []), *(c["person"] for c in cards if c.get("person"))]))
    if p.get("goes_on"):  # the round that puts the found points right follows at once: the task is not over
        _put(t["id"], files=files, did=did)
        _count(cards)
        return
    _put(t["id"], state={"ok": "done", "budget": "failed", "cancelled": "stopped"}.get(status, "failed"), ended=time.time(), files=files, did=did,
         answer=redact(str(p.get("text") or ""))[:4000], error=redact(error)[:300], resumable=bool(p.get("resumable")))
    _count(cards)
    _finish(t["id"], status, str(p.get("text") or ""), files, error)
    from .agents import quota_resume
    if not quota_resume.pending(sid):  # it goes on by itself when the plan's limit resets: two tasks never work in one folder
        next_up()


def _count(cards: list[dict]) -> None:
    """What each person has done so far: parts, files and time, for their card."""
    rows = [c for c in cards if c.get("person") and not c.get("meet") and c.get("state") in ("done", "error") and not c.get("resumed") and not c.get("stopped")]
    if not rows:
        return
    with _change() as d:
        stats = d.setdefault("stats", {})
        for c in rows:
            s = stats.setdefault(c["person"], {"done": 0, "failed": 0, "files": 0, "secs": 0, "last": 0})
            s["done" if c["state"] == "done" else "failed"] += 1
            s["files"] += len(c.get("files") or [])
            s["secs"] += round(max(0, (c.get("finished") or 0) - (c.get("started") or 0)))
            s["last"], s["title"] = round(c.get("finished") or time.time()), str(c.get("title") or "")[:60]
    _tell_team()


def recover() -> None:
    """At the start of the app: what was running when it ended. A task that goes on by itself comes back through began()."""
    go_on, cut = bool((load_settings().get("agent") or {}).get("auto_resume")), False
    for t in _read().get("tasks") or []:
        if t["state"] == "running":
            cut = True
            _put(t["id"], state="stopped", ended=time.time(), resumable=True)
        elif t["state"] == "queued" and not go_on:  # nothing starts by itself unless the user switched that on
            _put(t["id"], state="todo")
    if go_on and not cut:  # else the task that was cut off comes first (auto_resume.go calls the queue after it)
        next_up()


# --- planned work: automations with one step, "the team does this" ------------------------------------------------------------
# What a full-time office does by itself, when the user switches it on: (trigger, everybody takes part?)
ROUTINES = {"shift": {"kind": "interval", "minutes": 120}, "morning": {"kind": "daily", "time": "09:00", "days": [1, 2, 3, 4, 5]},
            "evening": {"kind": "daily", "time": "18:00", "days": [1, 2, 3, 4, 5]}, "weekly": {"kind": "daily", "time": "16:00", "days": [5]}}
KINDS = ("interval", "daily", "monthly", "once", "cron")


def _step_of(wf: dict) -> dict | None:
    return next((n for n in wf.get("nodes") or [] if n["type"] == "team"), None)


def schedules() -> list[dict]:
    """Every automation that gives the team work, wherever it was made."""
    from .workflows import nodes, store
    out = []
    for wf in store.all_workflows():
        if step := _step_of(wf):
            p, last = step["params"], wf.get("last_run") or {}
            out.append({"id": wf["id"], "name": wf["name"], "on": wf["enabled"], "when": (nodes.trigger_of(wf) or {}).get("params") or {}, "next": wf.get("next_at") if wf["enabled"] else None,
                        "text": str(p.get("task") or ""), "job": p.get("job") or "", "who": p.get("who") or [], "as": p.get("as") or {}, "model": p.get("model") or "",
                        "routine": step["id"].removeprefix("office_") if step["id"].startswith("office_") else "", "steps": len(wf["nodes"]),
                        "last": {"status": last.get("status") or "", "at": last.get("ended") or last.get("started") or 0} if last else None})
    return out


def calendar(start: float, end: float) -> list[dict]:
    """When the planned work comes between two moments: one row for each plan and day with the first time and how often."""
    import datetime as dt

    from .workflows import schedule as clock
    out, end = [], min(end, start + 100 * 86400)
    for s in schedules():
        if not s["on"]:
            continue
        t, days = s["next"] or clock.next_due(s["when"], time.time()), {}
        if s["when"].get("kind") == "interval" and t and t < start:
            step = max(1.0, float(s["when"].get("minutes") or 60)) * 60
            t += step * int((start - t) // step)
        for _ in range(3000):
            if not t or t >= end:
                break
            day = dt.datetime.fromtimestamp(t).date()
            if t >= start:
                row = days.setdefault(day, {"plan": s["id"], "at": t, "n": 0})
                row["n"] += 1
                if row["n"] >= 99:  # every minute: the day is full, on to the next one
                    t = dt.datetime.combine(day + dt.timedelta(days=1), dt.time()).timestamp() - 1
            t = clock.next_due(s["when"], t)
        out += days.values()
    return sorted(out, key=lambda r: r["at"])


def check_when(when) -> dict:
    """A trigger the scheduler can keep, or ValueError with what is wrong."""
    from .workflows import schedule as clock
    if not isinstance(when, dict) or when.get("kind") not in KINDS:
        raise ValueError('when needs a kind, e.g. {"kind":"daily","time":"09:00"}')
    when = {k: when[k] for k in ("kind", "minutes", "time", "days", "day", "at", "cron") if when.get(k) not in (None, "", [])}
    if when["kind"] == "interval":
        when["minutes"] = max(5, min(10080, int(float(when.get("minutes") or 60))))
    try:
        due = clock.next_due(when, time.time())
    except (ValueError, TypeError, OverflowError) as e:
        raise ValueError(f"this time cannot be read ({e})") from None
    if not due:
        raise ValueError("this time is over")
    return when


def when_text(when: dict) -> str:
    k = when.get("kind")
    return {"interval": f"every {when.get('minutes') or 60} minutes", "once": f"once at {when.get('at')}", "monthly": f"monthly, day {when.get('day') or 1}, {when.get('time') or '09:00'}",
            "daily": f"at {when.get('time') or '09:00'}" + (f" on days {when['days']}" if when.get("days") else " every day"), "cron": f"cron {when.get('cron')}"}.get(k, "by hand")


def schedule(text: str, title: str, cast: dict, when: dict, model: str = "", mode: str = "auto", on: bool = True, wid: str = "", routine: str = "", job: str = "") -> dict:
    """A new planned work, or a changed one (wid). Only what this page knows is changed in an automation with more steps."""
    from .workflows import api, nodes, store
    text = str(text or "").strip()
    if not text:
        raise ValueError("the task is empty")
    params = {"task": text[:20_000], **_cast(cast), "model": model, **({"job": job} if job else {})}
    old = store.get(wid) if wid else None
    if old and (step := _step_of(old)):
        trig = nodes.trigger_of(old)
        step["params"].update(params)
        if trig:
            trig["params"] = {**when}
        wf = {**old, "name": title or old["name"], "enabled": on}
    else:
        wf = store.save({"id": store.new_id(), "name": title or _title(text), "enabled": False, "permission_mode": mode or "auto", "nodes": [
            {"id": "trigger", "type": "trigger", "params": when, "pos": {"x": 80, "y": 60}},
            {"id": f"office_{routine}" if routine else "office", "type": "team", "label": "", "params": params, "timeout": 7200, "pos": {"x": 80, "y": 220}}],
            "edges": [{"from": "trigger", "to": f"office_{routine}" if routine else "office"}]}, keep_state=False)
        wf["enabled"] = on
    wf = api.update(wf["id"], wf)
    _tell_plans()
    return next(s for s in schedules() if s["id"] == wf["id"])


def switch(wid: str, on: bool) -> bool:
    from .workflows import api, store
    if not (wf := store.get(wid)) or not _step_of(wf):
        return False
    api.switch(wid, api.SwitchIn(on=on))
    _tell_plans()
    return True


def _tell_plans() -> None:
    bus.publish("office", "plans", {"plans": schedules()})
    bus.publish("lists", "changed", {"what": "workflows"})


def routine(rid: str, on: bool, lang: str = "", job: str = "", mode: str = "auto") -> dict:
    """One of the office's habits on or off, for one task of the board (job) or for the whole board. It is an ordinary automation: the user changes its time and text like any other."""
    if rid not in ROUTINES:
        raise ValueError("unknown")
    if have := next((s for s in schedules() if s["routine"] == rid and s["job"] == job), None):
        switch(have["id"], on)
        return next(s for s in schedules() if s["id"] == have["id"])
    if job:
        t = get(job)
        if not t:
            raise ValueError("gone")
        return schedule(_word(f"ofw_{rid}_j", lang), f"{_word(f'ofw_{rid}', lang)}: {t['title']}"[:90], t, dict(ROUTINES[rid]), t["model"], mode, on=on, routine=rid, job=job)
    return schedule(_word(f"ofw_{rid}_t", lang), _word(f"ofw_{rid}", lang), {}, dict(ROUTINES[rid]), mode=mode, on=on, routine=rid)


# --- an automation's step ------------------------------------------------------------------------------------------------
def _finish(tid: str, status: str, text: str, files=(), error: str = "") -> None:
    if ev := _waiting.get(tid):
        _results[tid] = {"status": status, "text": text, "files": list(files), "error": error}
        ev.set()


def _home(t: dict) -> str:
    """The project of the job a habit belongs to: its files are there. The office's own project may be another one by now,
    and the habit then found none of them (finding 564)."""
    from . import db, workspace
    job = get(t["job"]) if t.get("job") else None
    row = db.query("SELECT project_id FROM sessions WHERE id=?", (job["session"],)) if job and job.get("session") else []
    pid = row[0]["project_id"] if row else ""
    return pid if pid and workspace.get_project(pid) else ""


def _about(job: dict) -> str:
    """What a habit of one job is told about it, as it stands now."""
    return (f"\n\n[This is about one job of the team only: {job['title']}\nWhat the user asked for:\n{job['text'][:4000]}"
            + (f"\nIts files: {', '.join(job['files'][:20])}" if job.get("files") else "") + (f"\nWhat came out last:\n{job['answer'][:1500]}" if job.get("answer") else "\nNobody has worked on it yet.")
            + "\nWork on this job and on its files, on nothing else.]")


async def work(text: str, cast: dict, model: str, mode: str, lang: str, cancel: asyncio.Event, flow: str, into: Path, name: str = "") -> dict:
    """One task for the team, from its place on the board to its result (workflow step "team"). It waits its turn while the
    office works on something else: two teams would write into one folder."""
    from . import workspace
    job = get(str(cast.get("job") or "")) or {}
    t = add(text, title=name, cast=cast, model=model, mode=mode, lang=lang, flow=flow, job=job.get("id", ""))
    ev = _waiting[t["id"]] = asyncio.Event()
    try:
        start(t["id"], "queue")
        halt, end = asyncio.ensure_future(cancel.wait()), asyncio.ensure_future(ev.wait())
        try:
            await asyncio.wait({halt, end}, return_when=asyncio.FIRST_COMPLETED)
        finally:
            over = ev.is_set()
            halt.cancel()
            end.cancel()
            if not over:  # the run was stopped, or its time is over
                await stop(t["id"])
        r = _results.get(t["id"]) or {"status": "cancelled", "text": "", "files": [], "error": ""}
    finally:
        _waiting.pop(t["id"], None)
        _results.pop(t["id"], None)
    if r["status"] != "ok":
        raise RuntimeError(r["error"] or r["text"][:300] or r["status"])
    copies: list = []
    row = get(t["id"]) or {}
    from . import db
    chat = db.query("SELECT id,project_id FROM sessions WHERE id=?", (row.get("session"),))
    root = workspace.session_root(dict(chat[0]) if chat else {"id": row.get("session")})  # where the task worked: a habit stays in its first project

    def bring() -> None:  # the steps after this one read files from the automation's own folder
        for f in r["files"]:
            src = root / f
            if src.is_file() and src.resolve().is_relative_to(root.resolve()) and src.stat().st_size < 200 << 20:
                (into / f).parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(src, into / f)
                copies.append(f)
    await asyncio.to_thread(bring)
    return {"output": r["text"], "files": copies, **({"file": copies[0]} if copies else {}), "task": t["id"], "session": row.get("session") or ""}
