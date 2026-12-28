"""/api/office: the virtual office's state, its team, its task board, and what the user does with one person in it
(office.py, office_team.py, agents/team.py)."""
from __future__ import annotations

import asyncio
import uuid

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, Field

from . import gone, office, office_team

router = APIRouter(prefix="/api/office")


@router.get("")
def state():
    return {**office.snapshot(), "resting": office.resting(), "able": office_team.able()}


def _gone(message: str = "This part is already over"):
    return HTTPException(409, {"code": "office_gone", "message": message})


@router.get("/person")
def person(floor: str, id: str):
    out = office.detail(floor, id)
    if not out:
        raise _gone()
    return out


@router.get("/mind")
def mind(floor: str = "", id: str = ""):
    """What the people of a floor (or one member) are thinking right now; the page asks while it shows them."""
    if floor:
        return {"minds": office.minds(floor, id)}
    from .agents import member_log
    m = member_log.mind(id)
    return {"minds": {id: m} if m else {}}


@router.get("/steps")
def steps(id: str, floor: str = "", sid: str = "", n: int = 0):
    """All steps of one member of a chat's task (sid), or with n what went in and out of one step."""
    from .agents import member_log
    try:
        out = {"steps": member_log.rows(id, sid)} if not n else office.step(floor, id, n) if floor else member_log.one(id, n, sid)
    except ValueError:
        out = None
    if not out:
        raise HTTPException(404, {"code": "not_found", "message": "This step was not kept"})
    return out


class PersonIn(BaseModel):
    floor: str
    id: str
    text: str = ""


@router.post("/stop")
async def stop(body: PersonIn):
    """Stops one member. The lead's stop is the task's own (/api/runs/<id>/cancel)."""
    from .agents import team
    hit = office._find(body.floor, body.id)
    if not hit or not team.stop_member(hit[1]["run"], body.id):
        raise _gone()
    return {"ok": True}


@router.post("/tell")
async def tell(body: PersonIn):
    """A word of the user to one person, to the lead ("lead") or to all members ("all"): it is answered at once, beside the work."""
    from . import office_talk
    try:
        return office_talk.say(body.floor, body.id, body.text)
    except office_talk.Gone:
        raise _gone() from None


# ---- the team ----
class TeamIn(BaseModel):
    people: list[dict] | None = None
    lead: dict | None = None
    project: str | None = None  # "" = every task on its own


@router.put("/team")
def save_team(body: TeamIn):
    return office_team.save_team(body.people, body.lead, body.project)


@router.post("/project")
def project():
    """The office's shared folder and memory, made now when there is none yet."""
    if not office_team.project_id():
        office_team.save_team(project="none")  # "every task on its own" was chosen before: now there is to be one
    return {"id": office_team.project_id(create=True)}


@router.put("/roles/{rid}")
@router.post("/roles")
def save_role(body: dict, rid: str = ""):
    rid = rid or "r" + uuid.uuid4().hex[:7]
    try:
        office_team.save_role(rid, body)
    except ValueError:
        raise HTTPException(400, {"code": "office_name", "message": "Give it a name"}) from None
    return {"id": rid}


@router.delete("/roles/{rid}")
def delete_role(rid: str):
    office_team.save_role(rid, None)
    return {"ok": True}


@router.put("/works/{wid}")
@router.post("/works")
def save_work(body: dict, wid: str = ""):
    wid = wid or "w" + uuid.uuid4().hex[:7]
    try:
        office_team.save_work(wid, body)
    except ValueError:
        raise HTTPException(400, {"code": "office_name", "message": "Give it a name"}) from None
    return {"id": wid}


@router.delete("/works/{wid}")
def delete_work(wid: str):
    office_team.save_work(wid, None)
    return {"ok": True}


@router.put("/crews/{cid}")
@router.post("/crews")
def save_crew(body: dict, cid: str = ""):
    cid = cid or "c" + uuid.uuid4().hex[:7]
    try:
        office_team.save_crew(cid, body)
    except ValueError:
        raise HTTPException(400, {"code": "office_name", "message": "Give it a name"}) from None
    return {"id": cid}


@router.delete("/crews/{cid}")
def delete_crew(cid: str):
    office_team.save_crew(cid, None)
    return {"ok": True}


# ---- the board ----
class TaskIn(BaseModel):
    text: str = ""
    title: str = ""
    who: list[str] | None = None
    as_: dict[str, str] | None = Field(None, alias="as")  # person -> another role for this task
    work: str = ""
    model: str = ""
    lang: str = ""
    state: str = ""  # todo | done (PATCH)
    start: str = ""  # now | queue: starts it with the same request
    at: float | None = None  # its moment in the calendar; none: now
    auto: bool | None = None  # it starts by itself then


def _asks(request: Request) -> bool:
    """A task given from a phone waits for approvals on risky steps, as one sent to a chat does."""
    if not request.scope.get("aiiq_remote"):
        return False
    from . import remote
    from .config import load_settings
    return bool(remote.conf().get("ask_mode")) and load_settings().get("permission_mode") != "full"


def _start(tid: str, how: str, request: Request, **more) -> dict:
    try:
        return office_team.start(tid, how, _asks(request), **more)
    except ValueError as e:
        if str(e) == "no_model":
            raise HTTPException(400, {"code": "no_model", "message": "No model selected"}) from None
        raise _gone() from None


_naming: set[asyncio.Task] = set()  # kept while they run


def _wrong(e: ValueError) -> HTTPException:
    return HTTPException(400, {"code": "office_past", "message": "This time is over. Choose one from now on"} if str(e) == "past" else {"code": "office_text", "message": "Write what should be done"})


@router.post("/tasks")
async def add_task(body: TaskIn, request: Request):
    try:
        t = office_team.add(body.text, body.title, {"who": body.who, "as": body.as_, "work": body.work}, body.model, lang=body.lang, at=body.at or 0, auto=bool(body.auto), mode="ask" if _asks(request) else "")
    except ValueError as e:
        raise _wrong(e) from None
    t = _start(t["id"], body.start, request) if body.start else t
    if not body.title.strip():
        task = asyncio.create_task(office_team.name_it(t["id"]))
        _naming.add(task)
        task.add_done_callback(_naming.discard)
    return t


@router.patch("/tasks/{tid}")
def edit_task(tid: str, body: TaskIn):
    try:
        t = office_team.edit(tid, text=body.text, title=body.title, who=body.who, model=body.model, state=body.state, work=body.work, at=body.at, auto=body.auto, **{"as": body.as_})
    except ValueError as e:
        raise _wrong(e) from None
    if not t:
        raise _gone("This task is no longer on the board")
    return t


class PlanIn(BaseModel):
    text: str = ""
    title: str = ""
    who: list[str] | None = None
    as_: dict[str, str] | None = Field(None, alias="as")
    work: str = ""
    model: str = ""
    when: dict | None = None
    on: bool = True


@router.get("/plans")
def plans():
    return office_team.schedules()


@router.get("/calendar")
def calendar(start: float, end: float):
    """The days planned work falls on, for the board's calendar."""
    return {"days": office_team.calendar(start, end)}


@router.post("/plans")
@router.put("/plans/{wid}")
def save_plan(body: PlanIn, request: Request, wid: str = ""):
    """Work for a time or again and again: an automation whose step is the team."""
    try:
        return office_team.schedule(body.text, body.title.strip(), {"who": body.who, "as": body.as_, "work": body.work}, office_team.check_when(body.when), body.model, on=body.on, wid=wid, mode="ask" if _asks(request) else "auto")
    except ValueError as e:
        raise HTTPException(400, {"code": "office_when", "message": str(e)}) from None


class OnIn(BaseModel):
    on: bool


@router.put("/plans/{wid}/on")
def switch_plan(wid: str, body: OnIn):
    if not office_team.switch(wid, body.on):
        raise _gone("This planned work is gone")
    return {"ok": True}


@router.delete("/plans/{wid}")
async def delete_plan(wid: str):
    """The plan with its history: the tasks it put on the board and their chats."""
    if not any(s["id"] == wid for s in office_team.schedules()):
        raise _gone("This planned work is gone")
    return {"ok": True, "gone": await gone.wipe(wids=[wid])}


@router.put("/routines/{rid}")
def routine(rid: str, body: OnIn, request: Request, lang: str = "", job: str = ""):
    try:
        return office_team.routine(rid, body.on, lang, job, "ask" if _asks(request) else "auto")
    except ValueError:
        raise _gone() from None


class StartIn(BaseModel):
    how: str = "now"  # now | queue | resume


@router.post("/tasks/{tid}/start")
async def start_task(tid: str, body: StartIn, request: Request):
    return _start(tid, body.how, request)


class AgainIn(BaseModel):
    sid: str
    text: str
    to: str = ""  # the person's id in the team, "" = the lead


@router.post("/again")
async def again(body: AgainIn, request: Request):
    """A finished task goes on with a wish the user wrote to somebody: the same chat, the same team."""
    t = office_team.of_session(body.sid)
    if not t or t["state"] in ("running", "queued") or not body.text.strip():
        raise _gone()
    name = next((p["name"] for p in office_team.people() if p["id"] == body.to), "")
    return _start(t["id"], "now", request, more=body.text.strip()[:4000], to=name)


@router.post("/tasks/{tid}/stop")
async def stop_task(tid: str):
    if not await office_team.stop(tid):
        raise _gone()
    return {"ok": True}


@router.delete("/tasks/{tid}")
async def delete_task(tid: str):
    """The task with its chat, its habits and the run that gave it. One that is at work is stopped first."""
    if not office_team.get(tid):
        raise _gone("This task is no longer on the board")
    return {"ok": True, "gone": await gone.wipe(tids=[tid])}


@router.post("/also")
def goes_along(body: dict):
    """What a delete takes along, for the question before it: {chats, tasks, plans, runs}."""
    return gone.also(body.get("sids") or (), body.get("tids") or (), body.get("wids") or (), {(x[0], x[1]) for x in body.get("runs") or []})


@router.get("/talk/{sid}")
def one_talk(sid: str):
    """The floor of a chat whose own floor has closed (office.KEEP_DONE), read from the chat's record: the history brings it back."""
    return {"floor": office.stored(sid)}


@router.get("/tasks/{tid}")
def one_task(tid: str, talk: bool = True):
    """A task in full, with the floor it was done on (read from its chat when that floor is closed)."""
    t = office_team.get(tid)
    if not t:
        raise _gone("This task is no longer on the board")
    live = office.FLOORS.get(f"chat:{t['run']}") if t["run"] else None
    return {**t, "floor": None if live or not talk or not t["session"] else office.stored(t["session"])}
