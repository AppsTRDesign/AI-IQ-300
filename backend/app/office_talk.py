"""A word with somebody at work: the answer comes at once and the work goes on (2026-12-24, finding 491).

Until now a question to the lead waited in the task's queue until the whole team was done, and one to a member until its next
step, minutes later on a slow model; its answer then cost the member a turn. Now the person answers beside its work: a short
call of its own model that gets what the app knows of the task (its part, its steps, the team, the files) and the talk so far.
The work itself hears of it only when the user wants something changed, which the answering model says in its last line.

    person's own model        first; when it is silent for WAIT seconds another free model of the pool is asked too, with the same facts
    an installed coding agent it would have to be started again for one sentence: the pool answers with what the app saw of it
    a local model             nothing leaves the computer: only that model is asked
    nobody can answer         the old way: the message goes to the work itself and is read with the next step

The team talks the same way (finding 501). A question to a teammate in the middle of a long step, or to the lead, is answered
beside the work (between). The lead can ask and tell the others while they work: when the user wants it, and when a part ends
while others go on (look). What it tells somebody goes into that one's work with the next step."""
from __future__ import annotations

import asyncio
import logging
import re
import time
import uuid
from pathlib import Path

from . import office
from .config import redact

log = logging.getLogger("aiiq.office")
WAIT, LIMIT = 6.0, 45.0  # seconds until a second model is asked too; until the message goes the old way
TOOLS = ("Your work is done elsewhere, not in this answer; there you have the tools of this app: files, commands and servers, a real browser, web search, reading pages, research, documents. So "
         "whatever the user asks you to do, also a small job that has nothing to do with your part or your role (look something up on the web, write a text), you take over: say so in one sentence and "
         "write WORK: yes. Never say that you have no tool or no access for it. ")  # one asked for a web search said it had no tool for it and nothing was done (finding 541)
ASKED = 3  # models that are asked the same question at most
_JOBS: set[asyncio.Task] = set()
_REACH = re.compile(r"^[\W_]*(ASK|TELL)\s+([^:\n]{1,60}?)\s*:\s*(.+)$", re.M)  # the lead's lines to the others
_CHECK = re.compile(r"^[\W_]*CHECK\s+(OK|WRONG)\b[\s*_:.,;–—-]*(.+)$", re.M)  # what the lead says of a part it has looked at
_USER = re.compile(r"^[\W_]*USER\s*:[ \t]*(.*(?:\n(?![\W_]*(?:ASK|TELL|USER|WORK)\b).*)*)", re.M)  # the lead's words to the user, next to its lines to the others
_DONE = re.compile(r"^[\W_]*DONE\s+([\d ,]+)[\W_]*$", re.M)  # numbers of the to-do list
_ORDER = re.compile(r"[ \t*_`'\"(\[-]*\bWORK\b[^\w\n]*(yes|no|aside)\b[^\w\n]*$", re.I | re.M)  # the app's own line; a model also writes it before its lines to the others (finding 528)


class Gone(Exception):
    """This task is over and nobody of it can be asked any more."""


def say(fid: str, pid: str, text: str) -> dict:
    """The user writes to one person ("lead" or its id) or to all members ("all"). The answers come as events."""
    floor = office.FLOORS.get(fid)
    text = text.strip()[:4000]
    if not floor or not text or floor["kind"] != "chat":
        raise Gone
    people = floor["people"]
    if pid == "all":
        # everybody means everybody: the lead and who has finished answer as well, each once (finding 530)
        who = list({p["person"] or i: p for i, p in sorted(people.items(), key=lambda x: x[1]["state"] in ("working", "waiting", "queued"))}.values())
    else:
        who = [p for p in people.values() if p["lead"] if pid in ("lead", p["id"])] or [p for i, p in people.items() if i == pid]
    if not who:
        raise Gone
    mid, now = uuid.uuid4().hex[:10], time.time()
    q = {"id": mid, "from": "user", "to": "all" if pid == "all" else who[0]["title"], "text": text, "ts": now, "user": True, "read": True}
    _show(floor, f"m:{mid}", "user", "all" if pid == "all" else who[0]["id"], text, now, sent="asked")
    for p in who:
        floor.setdefault("typing", set()).add(p["id"])
        task = asyncio.create_task(_answer(floor, p, dict(q)))
        _JOBS.add(task)
        task.add_done_callback(_JOBS.discard)
    return {"ok": True, "id": mid}


def _show(floor: dict, hid: str, frm: str, to: str, text: str, at: float, **more) -> None:
    floor["ids"].add(hid)
    floor.setdefault("extra", []).append({"id": hid, "kind": "message", "from": frm, "to": to, "files": [], "text": redact(text)[:4000], "at": at, **more})
    office._dirty[floor["id"]] = True


async def _answer(floor: dict, p: dict, q: dict) -> None:
    text, by, work, aside = "", "", True, False
    try:
        text, by = await _ask(floor, p, q["text"] + ("\n\n[Written to the whole team: everybody reads it and answers for themselves. Speak only for yourself"
                              + (" and send no ASK or TELL lines, unless it needs an order that only the lead can give.]" if p["lead"] else ".]") if q["to"] == "all" else ""))
        if m := list(_ORDER.finditer(text)):
            work, aside, text = m[-1][1].lower() != "no", m[-1][1].lower() == "aside", _ORDER.sub("", text).strip()
        elif text:
            work = await _wants_work(by, q["text"])
        if p["lead"] and text:
            text = await _hand_on(floor, p, q, text, by, work)
    except Exception:  # noqa: BLE001 - the message then goes to the work itself, nothing is lost
        log.exception("office: quick answer")
    floor["typing"].discard(p["id"])
    if aside and q["to"] == "all" and not p["lead"]:  # written to everybody it is no small job of one member: four took a piece of advice as one, and
        aside, work = False, True  # two of them, long finished, wrote into the files the others were writing (2026-12-25)
    if aside and text and not p["lead"] and _beside(floor, p, q):  # its first words stand at once, the result comes from there (they were dropped: "is writing" stood for up to 25 minutes)
        work, aside = False, False
        q["aside"] = True
    now, a = time.time(), None
    if text:
        a = {"id": f"{q['id']}-{p['id'][:8]}", "from": p["title"], "to": "user", "text": text[:3000], "ts": now, "by": by}
        _show(floor, f"m:{a['id']}", p["id"], "user", a["text"], now, by=by)
    sent = "aside" if q.get("aside") else ""
    if q["to"] == "all" and text and not p["lead"] and p["state"] not in ("working", "waiting", "queued"):
        work = False  # written to all: a finished part is opened again by the lead, not by every one of them
    if not sent and (work or not text):  # the user sees under the own message what became of it
        if not _running(floor):
            sent = "over" if text else "lost"
        elif _pass_on(floor, p, q, text):
            sent = "work" if text else "later"
        elif not text:
            sent = "lost"
    if sent:
        old = next((h for h in [*floor["handoffs"], *floor.get("extra", [])] if h["id"] == f"m:{q['id']}"), None)
        if old:
            floor.setdefault("extra", []).append({**old, "sent": sent})
    _keep(floor, p, q, a)
    office._dirty[floor["id"]] = True


async def _hand_on(floor: dict, lead: dict, q: dict, text: str, by: str, work: bool = True) -> str:
    """The lead's answer to the user may hold lines for the others. They go out, and when somebody was asked, the lead tells
    the user what came back."""
    lines, text = _lines(floor, text)
    if not work:  # a question of the user's is no order: asked how it goes, the lead sent somebody an order about a fault that did not exist (2026-12-25)
        lines = [x for x in lines if x[0]]
    if not lines:
        return text  # without the word USER: in front
    asked = any(a for a, _, _ in lines)
    if text and asked:
        _show(floor, f"m:{q['id']}-first", lead["id"], "user", text, time.time(), by=by)
    q["handed"] = ", ".join(dict.fromkeys(_person(x)["name"] for a, x, _ in lines if not a))
    heard = await _reach(floor, lines)
    if not asked:
        return text or " · ".join(dict.fromkeys(x for _, _, x in lines))
    said = "\n".join(f"- {n}: {a}" for n, a in heard) or "- (nobody could answer right now)"
    more, _ = await _ask(floor, lead, f"{q['text']}\n\n[You asked the team for this just now. They answered:\n{said}\nTell the user now what follows from it, in one to four sentences. No ASK lines this time; a TELL line only when something is to be done by somebody.]")
    orders, more = _lines(floor, _ORDER.sub("", more))
    if orders := [x for x in orders if work and not x[0] and _person(x[1])["name"] not in q["handed"].split(", ")]:  # not the same order twice
        q["handed"] = ", ".join(dict.fromkeys([*filter(None, q["handed"].split(", ")), *(_person(x)["name"] for _, x, _ in orders)]))
        await _reach(floor, orders)
    return more or said


def _lines(floor: dict, text: str) -> tuple[list[tuple[bool, dict, str]], str]:
    """([(a question?, person, words)], the text without these lines)."""
    here = [x for x in floor["people"].values() if not x["lead"]]
    out = []
    for m in _REACH.finditer(text):
        name = m[2].strip(" @*_").casefold()
        out += [(m[1] == "ASK", x, m[3].strip()) for x in here if name == "all" or name in (_person(x)["name"].casefold(), x["title"].casefold(), *(w.casefold() for w in _person(x).get("was") or []))]
    told = {x["id"] for ask, x, _ in out if not ask}
    out = [x for x in out if not x[0] or x[1]["id"] not in told]  # an order to somebody settles the question to the same one
    said = [x for m in _USER.finditer(text) if (x := m[1].strip().lstrip("*_ "))]
    return out[:8], "\n".join(said) if said else _REACH.sub("", text).strip()


def _of_file(people: list[dict], whole: dict, name: str) -> dict | None:
    low = name.replace("\\", "/").casefold()
    hits = [o for o in people if any(("/" + str(f).replace("\\", "/").casefold()).endswith("/" + low) for f in whole.get(o["id"]) or o["files"])]
    return hits[0] if len(hits) == 1 else None


def _to_owner(floor: dict, whole: dict, lines: list[tuple[bool, dict, str]]) -> list[tuple[bool, dict, str]]:
    """An order goes to whoever may write the files it names. The error of login.php went to Selin, whose part had just been checked; the page is Kaan's,
    and nobody but him can change it (2026-12-25). Only when the one named has none of these files."""
    people, out = [x for x in floor["people"].values() if not x["lead"]], []
    for ask, x, text in lines:
        owners = [o for f in dict.fromkeys(_NAMED.findall(text)) if (o := _of_file(people, whole, f))] if not ask else []
        if owners and all(o["id"] != x["id"] for o in owners):
            x = max(owners, key=lambda o: sum(p["id"] == o["id"] for p in owners))  # the first named one when it is even
        out.append((ask, x, text))
    return out


def _joined(lines: list[tuple[bool, dict, str]], most: int = 3) -> list[tuple[bool, dict, str]]:
    """Several orders to one person are one order. Two TELL lines to Ayşin were two rounds of work, and the checker was called back
    to look while she was still at the second (2026-12-25)."""
    out: dict = {}
    for ask, x, text in lines:
        out.setdefault((ask, x["id"]), (ask, x, []))[2].append(text)
    return [(ask, x, t[0] if len(t) == 1 else "\n\n".join(t) if any("\n" in s for s in t) else "\n".join(f"- {s}" for s in t)) for ask, x, t in out.values()][:most]


def _stamps(root, files) -> dict:
    out = {}
    for f in files:
        try:
            s = (root / f).stat()
            out[f] = (s.st_mtime_ns, s.st_size)
        except (OSError, TypeError):
            out[f] = None
    return out


def _leave(ctx, rows: list[tuple[str, list[str]]], first: bool = False) -> None:
    """Points the lead puts right itself when the team has ended, each with the files it is about as they were when it was found:
    the lead hears them while it works, and one whose files it has changed since is not given to it again at the end
    (finding 1417: a fixed mb_textLen() call came back as "still unfinished" after a Codex lead had put it right)."""
    if ctx is None or not rows:
        return
    root = Path(getattr(ctx, "root", "") or ".")
    kept = ctx.__dict__.setdefault("design_left_files", {})
    for text, files in rows:
        kept[text] = _stamps(root, [f for f in files if f])
    new = [t for t, _ in rows]
    old = getattr(ctx, "design_left", [])
    ctx.design_left = [*new, *old] if first else [*old, *new]


def _looks(people: list[dict], whole: dict, rows: list[str]) -> list[tuple[bool, dict, str]]:
    """What the look at the pages found, to whoever made them, whole. The lead was to pass it on in its own words: of twelve points
    two arrived (2026-12-25). One hand holds the style sheet and gets all of it; else each point goes to the maker of its page."""
    if not rows:
        return []
    from .office_team import _word
    made = {o["id"]: {f.replace("\\", "/").rsplit("/", 1)[-1].lower() for f in whole.get(o["id"]) or o["files"]} for o in people}
    style = [o for o in people if any(f.endswith((".css", ".scss")) for f in made[o["id"]])]
    page = [o for o in people if any(f.endswith((".php", ".html", ".htm", ".jsx", ".tsx", ".vue", ".xml", ".kt", ".dart")) for f in made[o["id"]])]
    to: dict = {}
    for r in rows:
        at = r.partition(": ")[0].lower()
        own = style[0] if len(style) == 1 else next((o for o in people if any(f in at for f in made[o["id"]])), (style or page or [None])[0])
        if own:
            to.setdefault(own["id"], (own, []))[1].append(r)
    return [(False, o, _word("ofw_look_rows") + "\n" + "\n".join(f"- {r}" for r in rs)) for o, rs in to.values()]


async def _reach(floor: dict, lines: list[tuple[bool, dict, str]], kind: str = "order", over=None) -> list[tuple[str, str]]:
    """The lead's words to the others: they are in the chat and in their work at once; who was asked answers beside the work. Who has
    finished gets the part back as work: the words alone were read by nobody (finding 506)."""
    from .agents import team
    run = _running(floor)
    if not run:
        return []

    async def one(ask: bool, x: dict, text: str) -> tuple[str, str] | None:
        hit = team._find(run.id, x["id"])
        if not hit:
            return None
        shared, at = hit[0]["shared"], hit[0]["board"][hit[1]]
        msg = {"from": "lead", "to": at["title"], "text": text[:6000], "ts": time.time(), **({} if ask else {"want": kind})}
        if not ask and at["state"] not in ("queued", "running"):
            if team.hand_back(run.id, x["id"], "lead", text, kind, over and (lambda ok: over(x["id"], ok))):
                return None
            if over:
                over(x["id"], False)
            msg["late"] = True
        shared.messages.append(msg)
        hit[0]["push"]()
        if not ask:
            return None
        floor.setdefault("typing", set()).add(x["id"])
        office._dirty[floor["id"]] = True
        try:
            said, by = await _ask(floor, x, text, _person(next(p for p in floor["people"].values() if p["lead"]))["name"] + ", who leads the team,")
        finally:
            floor["typing"].discard(x["id"])
            office._dirty[floor["id"]] = True
        if not (said := _ORDER.sub("", said).strip()):
            return None
        msg["said"] = said[:600]
        shared.messages.append({"from": at["title"], "to": "lead", "text": said[:1500], "ts": time.time(), "by": by})
        hit[0]["push"]()
        return _person(x)["name"], said
    return [r for r in await asyncio.gather(*(one(*x) for x in lines)) if r]


def _floor_of(run_id: str) -> dict | None:
    return next((f for f in office.FLOORS.values() if f["kind"] == "chat" and f.get("run_id") == run_id and f["status"] == "running"), None)


async def between(run_id: str, frm: str, to: str, text: str) -> tuple[str, str, bool]:
    """A teammate's question, answered beside the work of the one it goes to ("lead" or a part's title): (answer, model, is it work for them)."""
    floor = _floor_of(run_id)
    p = floor and next((x for x in floor["people"].values() if (x["lead"] if to == "lead" else x["title"] == to)), None)
    if not p:
        return "", "", False
    asker = next((x for x in floor["people"].values() if x["title"] == frm and not x["lead"]), None)
    floor.setdefault("typing", set()).add(p["id"])
    office._dirty[floor["id"]] = True
    try:
        said, by = await _ask(floor, p, text, f"{_person(asker)['name'] if asker else frm}, a teammate,")
        m = list(_ORDER.finditer(said))
        return _lines(floor, _ORDER.sub("", said))[1], by, bool(m) and m[-1][1].lower() != "no"
    except Exception:  # noqa: BLE001 - the question stays with the one who was asked
        log.exception("office: an answer between two")
        return "", "", False
    finally:
        floor["typing"].discard(p["id"])
        office._dirty[floor["id"]] = True


async def heard(run_id: str, frm: str, to: str, text: str) -> tuple[str, bool, str]:
    """A teammate's word that is no question to wait for, read beside the work at once: (what they say to it, is it work for them, model)."""
    floor = _floor_of(run_id)
    p = floor and next((x for x in floor["people"].values() if not x["lead"] and x["title"] == to), None)
    if not p:
        return "", False, ""
    asker = next((x for x in floor["people"].values() if x["title"] == frm and not x["lead"]), None)
    name = _person(asker)["name"] if asker else frm
    state = "You are at work on your part and read this again with your next step" if p["state"] in ("working", "waiting", "queued") else "Your part is finished; when this is work for you, it is opened again for exactly this"
    floor.setdefault("typing", set()).add(p["id"])
    office._dirty[floor["id"]] = True
    try:
        said, by = await _ask(floor, p, f"{text}\n\n[{state}. A question: answer it from what stands above; a name (function, key, column, class, address) that stands nowhere above you settle now in one word, and it holds from then on. Something that is to be done by you: say in one sentence what you will do, and WORK: yes. Only news: one short "
                              "sentence, what you make of it or that nothing follows from it for you, and WORK: no.]", f"{name}, a teammate,")
        m = list(_ORDER.finditer(said))
        return _lines(floor, _ORDER.sub("", said))[1], bool(m) and m[-1][1].lower() != "no", by
    except Exception:  # noqa: BLE001 - it is read with the next step then
        log.exception("office: a word between two")
        return "", False, ""
    finally:
        floor["typing"].discard(p["id"])
        office._dirty[floor["id"]] = True


def to_lead(run, h: dict) -> bool:
    """The user wrote in the chat itself while the team works. The lead's current step is the team call, so the message waited until the last
    member was done ("in the queue", for half an hour, 2026-12-25). Now the lead answers beside it, and what others must do reaches them."""
    from .agents import team
    floor = _floor_of(run.id) if team.LIVE.get(run.id) else None
    if not floor:
        return False
    task = asyncio.create_task(_lead_answers(floor, run, h))
    _JOBS.add(task)
    task.add_done_callback(_JOBS.discard)
    return True


async def _lead_answers(floor: dict, run, h: dict) -> None:
    from .agents import steering
    lead = next(p for p in floor["people"].values() if p["lead"])
    q = {"id": f"s{h['id']}", "from": "user", "to": lead["title"], "text": h["text"], "ts": h["at"], "user": True, "read": True}
    _show(floor, f"m:{q['id']}", "user", lead["id"], h["text"], h["at"])
    floor.setdefault("typing", set()).add(lead["id"])
    text, by, work = "", "", True
    try:
        text, by = await _ask(floor, lead, h["text"])
        if m := list(_ORDER.finditer(text)):
            work, text = m[-1][1].lower() != "no", _ORDER.sub("", text).strip()
        elif text:
            work = await _wants_work(by, h["text"])
        if text:
            text = await _hand_on(floor, lead, q, text, by, work)
    except Exception:  # noqa: BLE001 - it stays in the queue and is read as before
        log.exception("office: the lead's quick answer in the chat")
    finally:
        floor["typing"].discard(lead["id"])
        office._dirty[floor["id"]] = True
        if not text:  # no quick answer: the model itself reads it with its next step
            h.pop("beside", None)
            steering._tell(run)
    if text:
        _show(floor, f"m:{q['id']}-a", lead["id"], "user", text[:3000], time.time(), by=by)
        steering.answered(run, h, text[:3000], work, q.get("handed") or "")


def _own(run, files: list[str], others: set[str], card: str = "") -> list[str]:
    """What this one has made itself. A tester's try left a recipe in the others' veritabani.db: the database stood under the
    tester's name, the check went by as an ordinary part and its five faults stayed with the lead (finding 670)."""
    root = getattr(run.live_ctx, "root", None)
    from .agents import member_log
    wrote = "\n".join(str(s.get("what") or "") + " " + str(s.get("in") or "")[:300] for s in (member_log.steps(card, run.session["id"]) if card else []) if s.get("kind") in ("write", "edit", "doc", "media")).replace("\\", "/")

    def data(f: str) -> bool:
        try:
            with open(root / f, "rb") as h:
                return b"\0" in h.read(4000)
        except OSError:
            return False
    # a picture of the page is a proof, not a product; a page others made is this one's only when it really wrote in it
    return [f for f in files if not f.startswith("screenshots/") and not (f in others and card and f.rsplit("/", 1)[-1] not in wrote) and not (root and f in others and data(f))]


def _made(run, files: list[str], room: int = 24_000) -> str:
    """The files of a part as they are now, for the check: a report is only what its writer says."""
    root = getattr(run.live_ctx, "root", None)
    out, left = [], []
    for f in files if root else ():
        if room < 500:
            left.append(f)
            continue
        try:
            path = (root / f).resolve()
            if not path.is_relative_to(root.resolve()) or not path.is_file() or path.stat().st_size > 400_000 or b"\0" in (raw := path.read_bytes())[:4000]:
                continue
            text = raw.decode("utf-8", "replace")
        except OSError:
            continue
        cut = text if len(text) <= room else f"{text[:room * 2 // 3]}\n[... the middle is left out here ...]\n{text[-room // 3:]}"
        out.append(f"--- {f} ({len(text.splitlines())} lines)\n{cut}")
        room -= len(cut)
    if left:  # the lead sent back "missing" things that stood in a file it had not been shown (2026-12-26)
        out.append(f"[No room here for {', '.join(left[:30])}: these files are there. Judge nothing in them that you have not seen.]")
    return "\n\n".join(out)


_NAMED = re.compile(r"(?<![\w/\\.:-])((?:[\w-]+/){0,4}[\w-]+\.(?:php|html?|css|js|mjs|ts|tsx|jsx|vue|py|java|kt|xml|sql|db|sqlite|json|md|txt|docx|xlsx|pptx|pdf|csv|svg|png|jpe?g))(?![\w/]|\.\w)", re.I)


def _absent(run, task: str) -> list[str]:
    """Files a part's task names that nobody has made: five pages were handed in as done, their header.php, footer.php and
    styles.css stood in the same task and in no folder, and the check looked for the fault with a teammate (finding 675)."""
    root = getattr(run.live_ctx, "root", None)
    if not root:
        return []
    from .agents.checks import _on_disk
    # "Chart.js" without a folder is a library's name as often as a file; a planned file that is missing is found by fileplan
    return [n for n in dict.fromkeys(_NAMED.findall(task)) if not (n.lower().endswith(".js") and "/" not in n) and not _on_disk(root, n, strict=False)][:12]


async def _pages(floor: dict, run, x: dict) -> list[str]:
    """What the parts give together, opened in a real browser as soon as nobody is writing any more. The pages asked for
    menu.php and stil.css, the other member had put both into veritabani/: every page was broken, the lead read both sides
    and said OK, and the tester found it 190 s later (finding 609)."""
    people = [o for o in floor["people"].values() if not o["lead"]]
    ctx = run.live_ctx
    checks = x["kind"] in ("tests", "review") and any(o["files"] for o in people)  # a checker changes nothing: its part ended without a look at one page (2026-12-25)
    if not (x["files"] or checks) or ctx is None:
        return []
    from . import places
    if any(o["state"] == "working" and o["id"] != x["id"] for o in people):
        # Somebody still writes. What is ready by the file plan is opened all the same: Kaan's sign-in page ended in a PHP error as soon as Mert's common
        # files were there, and nobody saw it for the 20 minutes the last member still worked (2026-12-25)
        from .agents import team
        from .tools import pagewalk
        hit = team._find(run.id, x["id"])
        plan = hit and hit[0]["shared"].plan
        ready = plan.ready({k for k, c in enumerate(hit[0]["board"]) if c["state"] == "done"}) if plan else []
        if not any(Path(f).suffix.lower() in (".php", ".html", ".htm") for f in ready) or places.for_ctx(ctx):
            return []
        names = [*ready, *("/" for f in ready if Path(f).stem.lower() == "index" and "/" not in f)]
        return [r for r in await pagewalk.walk(ctx.root, ctx.owner, ready) if any(r.startswith((f"{n}:", f"{n}?", f"{n} ")) for n in names)]
    from .tools import pagewalk
    if places.for_ctx(ctx):
        return []
    look = await pagewalk.team_look(ctx, [*ctx.files_changed, *(f for o in people for f in o["files"])])
    wrong = ctx.pages_wrong
    if any(o["id"] != x["id"] and o["kind"] in ("tests", "review") and o["state"] in ("queued", "waiting") for o in people):
        return wrong  # whoever checks the work comes next: how the pages look belongs to that check (the user's order, 2026-12-25)
    again = getattr(ctx, "design_marks", None) is not None
    rows = await pagewalk.designed(ctx, look)
    if again:  # the makers had these points once: what is still there the lead puts right itself when the team has ended
        ctx.design_left = [*(r for r in getattr(ctx, "design_left", []) if r not in rows), *rows]
        return wrong
    return wrong + [f"(look) {r}" for r in rows]


async def look(run_id: str, card: str, stuck: str = "") -> list[int]:
    """The lead checks a part that has ended: its report and its files against the task. What it finds goes back to the maker at
    once, and what others must know goes to them; the user sees the finding in the chat (2026-12-24, finding 505: the lead gave the
    work out and sat until the last one was ready). stuck: a part at work that does not get on. Returns to-do numbers it calls done."""
    floor = None
    try:
        for _ in range(20):  # the page's state follows the team's by a moment
            floor = _floor_of(run_id)
            x = floor and floor["people"].get(card)
            if x and (stuck or x["state"] in ("done", "error", "stopped", "skipped")):
                break
            await asyncio.sleep(0.25)
        else:
            return []
        lead = next(p for p in floor["people"].values() if p["lead"])
        run, name = floor["run"], _person(x)["name"]
        floor["checks"] = name
        office._dirty[floor["id"]] = True
        if stuck:
            said, _ = await _ask(floor, lead, f"[This comes from the app, not from the user. {name}, at work on '{x['title']}', does not get on: {stuck}. As the lead, find out what is in the way or give the "
                                 "decision that is missing: write one ASK or one TELL line for that one, short and concrete. When what stands above shows that it is going well, answer only: OK]", "The app")
            await _reach(floor, _lines(floor, said)[0][:1])
            return []
        cards = {c["id"]: c for s in run.steps for c in (s.get("data") or {}).get("members") or [] if c.get("id")}
        report = office._said((cards.get(card) or {}).get("report"))
        # the page's list ends after six files: of a part with ten pages the lead never saw four (finding 610)
        whole = {k: office.paths(c.get("files")) for k, c in cards.items()}
        files = "" if _is_local(run.model) else await asyncio.to_thread(_made, run, whole.get(card) or x["files"], 60_000)
        # what the others have finished as well: "index.html calls ara() without a word, ara(metin) needs one" was found by the tester two rounds and four minutes later (finding 544)
        rest = [f for o in floor["people"].values() if files and not o["lead"] and o["id"] != card and o["state"] == "done" for f in whole.get(o["id"]) or o["files"] if f not in (whole.get(card) or x["files"])]
        near = await asyncio.to_thread(_made, run, list(dict.fromkeys(rest)), 16_000) if rest else ""
        steps, pages = _proof(run, x), await _pages(floor, run, x)
        looks, pages = [r[7:] for r in pages if r.startswith("(look) ")], [r for r in pages if not r.startswith("(look) ")]
        team_ = [o for o in floor["people"].values() if not o["lead"]]
        pages = [f"{r} [{at} is the file of {_person(o)['name']}]" if (o := _of_file(team_, whole, at := re.split(r"[?#]", r.partition(": ")[0])[0])) else r for r in pages]
        # whoever made nothing here checked what others made: a fault in it is theirs, and the check is done again after it (finding 559: it came back to the tester)
        theirs = {f for o in floor["people"].values() if not o["lead"] and o["id"] != card for f in whole.get(o["id"]) or o["files"]}
        makers = {} if (cards.get(card) or {}).get("kind") not in ("tests", "review", "analysis", "browser", "", None) or (cards.get(card) or {}).get("plan") or await asyncio.to_thread(_own, run, whole.get(card) or x["files"], theirs, card) else {o["id"]: o for o in floor["people"].values() if not o["lead"] and o["id"] != card and o["state"] == "done" and o["files"]}
        second = bool(makers) and (cards.get(card) or {}).get("returned", 0) > 0
        # what others are still to do is not missing here: a good text went back because the Word file, a later part, was not there yet (finding 572)
        mine = str((cards.get(card) or {}).get("task") or "")
        later = "\n".join(f"- {o['title']} ({_person(o)['name']}, {'at work' if o['state'] == 'working' else 'not begun'}): {str((cards.get(o['id']) or {}).get('task') or '')[:300]}"
                          for o in floor["people"].values() if not o["lead"] and o["id"] != card and o["state"] in ("queued", "waiting", "working"))
        todo = "; ".join(f"{n}. {str(t.get('content'))[:120]}" for n, t in enumerate(run.todos or [], 1) if t.get("status") != "completed")
        gone = await asyncio.to_thread(_absent, run, mine) if mine and x["state"] == "done" else []
        said, by = await _ask(floor, lead, f"[This comes from the app, not from the user. {name} has just ended the part '{x['title']}' ({x['state']}); the report stands {"above" if len(report) <= 700 else "below, whole"}. Check it now as the lead: has this part done "
                              "what it was given, rightly, and does it fit the user's task and what the user has asked for since?\n"
                              + (f"What this part was given:\n{mine}\n" if mine else "")
                              + (f"Named in what this part was given and not in the folder: {', '.join(gone)}. Whoever was to make a file has not made it.\n" if gone else "")
                              + (f"Parts of others that are still to come. What belongs to them is not missing here and is no fault of {name}:\n{later}\n" if later else "")
                              + (f"The report:\n{report[:9000]}\n" if len(report) > 700 else "")
                              + (f"What {name} has really run (from the app's record):\n{steps}\n" if steps else "") + (f"The files as they are now:\n{files}\n" if files else "") +
                              (("The app has just opened every page in a real browser, with what is finished up to now. This is broken:\n" + "\n".join(f"- {r}" for r in pages) + "\nFor each cause write one TELL <the one whose file must change>: "
                               "<file, what is wrong, what it should be, exactly>. It goes to nobody: you put it right yourself when the team has ended. Only what a part still to come will bring is no fault.\n") if pages else "")
                              + ("Every page was looked at on a computer, a tablet and a phone too. These points are kept for your own repair at the end, whole: do not repeat them; a TELL line about one only when you want it otherwise:\n"
                                 + "\n".join(f"- {r[:200]}" for r in looks) + "\n" if looks else "")
                              + (f"The finished files of the others. Look whether both sides fit: names, ids, the parameters each function is called with, who draws the page:\n{near}\n" if near else "") +
                              f"Answer in these lines only. The first is always there and starts with one of these two:\nCHECK OK: <one or two sentences for the team chat, in the user's language: what you have looked at and that it is right>\n"
                              f"CHECK WRONG: <the same, when something this part was given is missing or plainly wrong>\n"
                              f"TELL {name}: <only after CHECK WRONG: what exactly is wrong and what it should be. It goes to nobody: a note for you, you test the whole and put it right yourself when the team has ended. Never for taste, a wish of your own or "
                              "something you have not seen in what stands here>\n" +
                              (f"{name} has made no file: this part checks what the others made ({'; '.join(_person(o)['name'] + ': ' + ', '.join(o['files'][:6]) for o in makers.values())}). A check that found a fault is a good check: CHECK OK. "
                               f"For each real fault in it that the user's task does not allow write TELL <the one who made that file>: <what is wrong and what it should be>, never TELL {name}; {name} looks again by itself after it. "
                               "Small plain mistakes count too (a misspelt word, a missing picture the page promises). " + "What you name with TELL you put right yourself when the team has ended: nothing goes back to its maker. " +
                               "what you leave out here is right as it is, or a proposal beyond the task that you name to the user at the end and do not build.\n" if makers else
                               "TELL <another member>: <only when that one's part plainly does not fit this one (names, ids, parameters): a note for you as well, it goes to nobody>\n") +
                              "What lies in the task's folder reaches the user by itself: nobody has to deliver it.\n"
                              + (f"DONE <numbers>: <of the to-do list, only those this part has completed: {todo}>\n" if todo else "") +
                              "Who waited for this part starts by itself after your check and has the report and the files: do not tell anybody to begin. No WORK line.]", "The app", patient=True)
        # "CHECK OK: … fits. ASK Ece: … TELL Ada: …" on one line: the team chat showed the lines as the lead's words (finding 1421)
        said = re.sub(r"(?<=\S)[ \t]+((?:ASK|TELL)\s+[^:\n]{1,60}?\s*:)", r"\n\1", said)
        done = [int(n) for m in _DONE.finditer(re.sub(r"(?m)^([\W_]*DONE\s+[\d ,]+):.*$", r"\1", said)) for n in re.findall(r"\d+", m[1])]
        from .agents import team
        if m := _CHECK.search(said):
            if hit := team._find(run.id, card):  # in the task's record, so it is there when the task is opened again
                hit[0]["shared"].messages.append({"from": "lead", "to": hit[0]["board"][hit[1]]["title"], "text": m[2].strip()[:1200], "ts": time.time(), "kind": "check", "quiet": True, "by": by})
                hit[0]["push"]()
        lines = _to_owner(floor, whole, _lines(floor, _CHECK.sub("", said))[0])
        looked = _looks([o for o in floor["people"].values() if not o["lead"] and o["state"] == "done" and (o["files"] or whole.get(o["id"]))], whole, looks)
        if back := _joined([*(l for l in lines if not l[0] and l[1]["id"] in makers), *(l for l in looked if l[1]["id"] in makers)]):
            from . import office_team
            if second:  # found, handed out, looked at again and still not right: the lead does it itself (the user's order, 2026-12-25)
                _leave(run.live_ctx, [(f"{', '.join(o['files'][:4])}: {t}", whole.get(o["id"]) or o["files"]) for _, o, t in back], first=True)
                return done
            waits, fixed = {l[1]["id"] for l in back}, []
            root, before = getattr(run.live_ctx, "root", None), {}
            before = {l[1]["id"]: _stamps(root, whole.get(l[1]["id"]) or l[1]["files"]) for l in back}

            def over(pid: str, ok: bool) -> None:
                waits.discard(pid)
                now = next((office.paths(c.get("files")) for s in reversed(run.steps) for c in (s.get("data") or {}).get("members") or [] if c.get("id") == pid), [])
                if ok and _stamps(root, dict.fromkeys([*before[pid], *now])) != before[pid]:  # "that is no fault, I changed nothing": there is nothing to look at again
                    fixed.append(_person(makers[pid])["name"])
                if not waits and fixed:
                    team.hand_back(run.id, card, "lead", office_team._word("ofw_look_again").format(name=", ".join(dict.fromkeys(fixed))), again=True)
            # who has had a part back once is not sent it again: the lead puts it right at the end (finding 1317, the user's rule)
            spent = [r for r in back if team.sent_back(cards.values(), cards.get(r[1]["id"]) or {}) >= team.LEAD_RETURNS]
            if spent and run.live_ctx is not None:
                _leave(run.live_ctx, [(f"{_person(o)['name']} ({', '.join(o['files'][:4]) or o['title']}): {t}", whole.get(o["id"]) or o["files"]) for _, o, t in spent])
            if back := [r for r in back if r not in spent]:
                waits = {l[1]["id"] for l in back}
                await _reach(floor, back, "return", over)
            return done
        if not m or m[1].upper() == "OK":  # "TELL Ece: nothing is missing" sent a good part back (finding 509)
            busy = ("working", "waiting")  # a part that is right opens nobody's finished part again, and who has not begun has nothing to be asked (finding 537)
            lines = [x for x in lines if pages and not x[0] or x[1]["id"] != card and x[1]["state"] in (busy if x[0] else (*busy, "queued"))]
        elif not any(not a for a, _, _ in lines):  # it said what is wrong and forgot the line that sends it back. With a line for another one the fault
            # is that one's: "Can's part is complete, Ece's header.php is missing" sent both back (finding 675)
            lines = [(False, x, m[2].strip()), *lines]
        if pages and not later and not any(not a for a, _, _ in lines):  # nobody is left who would find it
            hit = next((o for r in pages for o in floor["people"].values() if not o["lead"] and any(f in r for f in whole.get(o["id"]) or o["files"])), x)
            lines = [(False, hit, "The app opened every page in a real browser. Put this right:\n" + "\n".join(pages)), *lines]
        rows = _joined([*lines, *looked])
        # nothing of the check reaches a member, finished or still at work: an ASK to Ece and a TELL to Ada went out as work
        # while they worked (user, 2026-12-27: "the lead checks, then puts right what is wrong"; finding 1421). Every point is
        # the lead's own, for its test and repair of the whole when the team has ended.
        if rows and run.live_ctx is not None:
            _leave(run.live_ctx, [(f"{_person(o)['name']} ({', '.join(o['files'][:4]) or o['title']}): {t}", whole.get(o["id"]) or o["files"]) for _, o, t in rows])
        return done
    except Exception:  # noqa: BLE001 - only a look: the work goes on
        log.exception("office: the lead's look")
        return []
    finally:
        if floor:
            floor.pop("checks", None)
            office._dirty[floor["id"]] = True


def _is_local(model) -> bool:
    from .llm import router
    return router.is_local(str(model or ""))


def _proof(run, x: dict) -> str:
    from .agents import member_log
    return "\n".join(f"- {s['tool']} {s['what'][:140]} -> {'ok' if s['ok'] else 'FAILED'}: {' '.join(s['out'].split())[:260]}" for s in member_log.steps(x["id"], run.session["id"])
                     if member_log.kind_of(s["tool"]) not in ("read", "look", "talk"))[-5000:]


def _running(floor: dict):
    from .agents.runstate import RUNS
    return RUNS.get(floor["run_id"]) if floor["status"] == "running" else None


def _beside(floor: dict, p: dict, q: dict) -> bool:
    """A small job next to the part, at once. "Is writing" stands only while an answer is really written, never for the length of a job."""
    from .agents import team

    return team.do_beside(floor["run_id"], p["id"], q["text"], lambda: office._dirty.update({floor["id"]: True}))


def _pass_on(floor: dict, p: dict, q: dict, answer: str) -> str:
    """The user wants something of the work: the one who does it hears it with its next step."""
    from .agents import steering, team
    run = _running(floor)
    if not run:
        return ""
    if p["lead"]:
        h = steering.add(run, q["text"], q["text"], beside=False)
        if answer:  # answered here already: it does not hang over the chat's message box
            steering.answered(run, h, answer, True, q.get("handed") or "")
        return "work"
    if team.tell_member(run.id, p["id"], q["text"], q["id"], answer):
        return "work"
    if team.hand_back(run.id, p["id"], "user", q["text"]):
        return "work"
    steering.add(run, for_one(_person(p)["name"], q["text"]), q["text"])  # the team's round is over, the lead still writes its result
    return "work"


def for_one(name: str, text: str) -> str:
    """The user's wish to one member, as the lead gets it when that member is not at work any more."""
    return (f"{text}\n\n[The user wrote this in the team chat to {name}, not to you. Give exactly this to {name} with the team tool, as one part for that member alone (no other parts, no check by others unless files of "
            f"the task change), and then tell the user what {name} has found or done. An answer that is only words needs no file.]")


def _keep(floor: dict, p: dict, q: dict, a: dict | None) -> None:
    """The talk belongs to the task's record: what was said is there when the task is opened again."""
    run = _running(floor)
    if not run:
        return
    if p["lead"]:
        from .agents.runstate import _step
        _step(run, "office", " ".join(q["text"].split())[:120], "done", a["text"] if a else "", {"tool": "office", "talk": [{**q, "to": ""}, *([{**a, "from": ""}] if a else [])]})
        return
    from .agents import team
    if hit := team._find(run.id, p["id"]):
        rows, push = hit[0]["shared"].messages, hit[0]["push"]
    else:
        step = next((s for s in reversed(run.steps) if any(c.get("id") == p["id"] for c in (s.get("data") or {}).get("members") or [])), None)
        if not step:
            return
        rows, push = step["data"].setdefault("messages", []), lambda: None
    if not any(m.get("id") == q["id"] for m in rows):
        rows.append({**q, "quiet": True})  # quiet: for the page and the record, no member reads it (team.Shared.inbox)
    if a:
        rows.append({**a, "quiet": True})
    push()


# ---- the answer ------------------------------------------------------------------------------------------------------
_HAN = re.compile(r"[\u3040-\u30ff\u3400-\u9fff\uac00-\ud7af]")


async def _ask(floor: dict, p: dict, text: str, asker: str = "The user", patient: bool = False) -> tuple[str, str]:
    from . import office_team
    from .llm import router
    messages = [{"role": "system", "content": _who(floor, p, asker)}, {"role": "user", "content": office_team.as_now(await asyncio.to_thread(_facts, floor, p)) + f"\n\n{asker} writes to you now:\n{office_team.as_now(text) if asker != 'The user' else text}"}]
    size = sum(len(m["content"]) for m in messages) // 3 + 1500
    run, own = floor["run"], _api_model(p["model"])
    if asker != "The user":  # "in the user's language" with nothing of the user's below it: the lead wrote its check in German (2026-12-25)
        from .tools.registry import _lang_name
        lang = getattr(run.live_ctx, "lang", "") or (getattr(run, "opts", None) or {}).get("ui_lang") or ""
        messages[1]["content"] += f"\n\n[Write your sentences in {_lang_name(lang)}.]" if lang else ""
    private = router.is_local(run.model or "") or getattr(run.live_ctx, "local_origin", False)
    cancel, jobs = asyncio.Event(), {}
    from . import external_agents
    itself = p["model"] if not own and (ext := external_agents.main_agent(p["model"] or "")) and ext[0] in external_agents.enabled() and not external_agents.used_up(ext[0]) else ""

    async def call(model: str) -> str:
        said = (await router.complete(model, messages, {"no_think": True, "max_tokens": 1500}, cancel)).strip()
        # "Ben协调 eder ve ..." (120B, 2026-12-25): a word of another script that nobody has used here is a slip; the next model answers
        return "" if _HAN.search(said) and not _HAN.search(messages[1]["content"]) else said

    async def another() -> str:
        """One more model with the same facts: first of a provider that has not been asked, the asked one may be busy with this very work."""
        if private:
            return ""
        tried = set(jobs.values()) | ({own} if own else set())
        busy = {m.partition(":")[0] for m in tried}
        near = {e["model"] for e in router.pool() if e["model"].partition(":")[0] in busy}
        for leave in (tried | near, tried):
            if model := (await router.pick(None, size, exclude=leave))[0]:
                return model
        return itself if itself not in tried else ""  # the coding agent that leads answers itself when no cloud model is there: the question stayed open (2026-12-26)
    end = time.monotonic() + LIMIT
    if own and (router.is_local(own) or router.availability(own)[0]):
        jobs[asyncio.create_task(call(own))] = own
    more = True
    try:
        while time.monotonic() < end:
            open_ = {j for j in jobs if not j.done()}
            if open_:
                done, open_ = await asyncio.wait(open_, timeout=min((WAIT * 2 if patient else WAIT) if more else LIMIT, end - time.monotonic()), return_when=asyncio.FIRST_COMPLETED)
                for j in done:
                    if not j.exception() and j.result():
                        return j.result(), jobs[j]
            if more:  # silent or failed: the next one
                other = await another() if len(jobs) < ASKED else ""
                if more := bool(other):
                    jobs[asyncio.create_task(call(other))] = other
            elif not open_:
                break
        return "", ""
    finally:
        cancel.set()
        for j in jobs:
            j.cancel()
        await asyncio.gather(*jobs, return_exceptions=True)


async def _wants_work(model: str, text: str) -> bool:
    """The answer came without its last line: the same model is asked for that one word. No word: the work hears of it, nothing is lost."""
    from .llm import router
    try:
        said = await asyncio.wait_for(router.complete(model, [{"role": "user", "content": "Somebody wrote this to a colleague who is at work. Is it an instruction to do, change, add or stop "
                                      f"something (yes), or only a question, a greeting or a remark (no)? Answer with one word, yes or no.\n\n{text[:1500]}"}], {"no_think": True, "max_tokens": 200}), 10)
    except Exception:  # noqa: BLE001
        return True
    return not re.search(r"\bno\b", said, re.I)


def _api_model(model: str) -> str:
    """The person's model when the app can ask it directly; "" for an installed coding agent."""
    from . import external_agents
    from .config import load_settings
    return model if model.partition(":")[0] in load_settings()["providers"] and not external_agents.main_agent(model) else ""


def _person(p: dict) -> dict:
    from . import office_team
    if p["lead"]:
        return {"name": office_team.lead()["name"], "job": "the lead of the team", "duties": []}
    hit = office_team.chosen([p["person"]]) if p["person"] else []
    return hit[0] if hit else {"name": p.get("name") or p["title"] or p["model"], "job": p["title"] if p.get("name") else p["role"], "duties": []}


def _who(floor: dict, p: dict, asker: str = "The user") -> str:
    from . import office_team
    me = _person(p)
    return (f"You are {me['name']}, {me.get('job') or 'a member'} in a team that is working for the user" + ("" if p["lead"] else f"; {office_team.lead()['name']} leads it") + f". {asker} writes to you "
            "in the team chat while the work goes on. Answer right away like a good colleague: one to four short sentences, in the language of the user's message, to the "  # noqa: E501
            "point and concrete (what is done, what you do now, what comes next, what is in the way). "
            "Advice, praise or a wish about how you all should work is no job: thank in a sentence and say what you take from it (WORK: no). "
            + TOOLS + "You know only what stands below: when something is not there, say that you do "
            "not know it yet, and never claim a check or a result that is not in it. This answer does nothing by itself: never say that you have told somebody, asked, checked or changed something unless your steps above show "
            "it; say what you will do. How long something will still take is known to nobody: give no time and ask nobody for one; say which steps are left, and how long the team's last tasks took when that stands below. "
            + ("If the user wants something changed, say that you take it over; you do it in your work, not in this answer. " if floor["status"] == "running" else
               "The work is over and nobody works on it now: answer questions about it. If the user wants something done or changed, that is WORK: yes as well; never say that you are doing it or have done it; say in one sentence what you will "
               "do as soon as the user has the work go on (the button for it stands under the user's own message), and do not give or guess the result here. ")
            + ("" if p["lead"] else "What is missing or wrong in the part of a teammate is not yours to add or repair: say that you give it back to that one, by name. ") +
            "No headings, no lists, no tool calls.\n"
            + ("" if not p["lead"] or floor["status"] != "running" or asker not in ("The user", "The app") else
               "You can ask or tell the members something right now. For each of them write one line of its own, exactly so: 'ASK <name>: <your question>' (the answer comes back to you in "
               "seconds) or 'TELL <name>: <what to do or to know>' (it goes into that one's work); 'all' instead of a name reaches everybody. The words in the user's language. Do it when "
               "you need something only they know, or when the user wants something from them; what stands below already you do not ask. A change in the part of somebody who has finished goes to that one "
               "with TELL as well: it comes back to them as work at once, you do not do it yourself. What the user wants done is a TELL, not an ASK: decide small things (a wording, a place) yourself "
               "and say them in it. "
               "Your answer to the user stands on a line of its own that starts with 'USER:'. It speaks to the user, never to a member, and names who does what. "
               "So the whole answer has this form and no other words:\n<TELL or ASK lines, only when needed>\nUSER: <your words to the user>\nWORK: <yes or no>\n") +
            f"After the answer write one last line for the app. 'WORK: yes' only when {'the user' if asker in ('The user', 'The app') else 'this message'} gives an instruction: something is to be done, looked up, changed, added or stopped. "
            + ("" if p["lead"] or floor["status"] != "running" else "'WORK: aside' instead, when the job leaves this task's files alone (look something up on the web, write or work out a little thing): it is done at once next to "
               "your part and the result comes from there, so do not give or guess it here. ") +
            "'WORK: no' for everything else: a question about how it goes, what you do or what you found, a greeting, thanks.")


def _ago(s: float) -> str:
    s = max(0, int(time.time() - s))
    return f"{s // 60} min {s % 60} s" if s >= 60 else f"{s} s"


def _whole(text: str, most: int = 1800) -> str:
    text = " ".join(str(text or "").split())
    return text if len(text) <= most else text[:most] + " [cut]"


def _facts(floor: dict, p: dict) -> str:
    from . import office_team
    from .agents import member_log
    run, people = floor["run"], floor["people"]
    name = {i: _person(x)["name"] for i, x in people.items()}
    cards = {c["id"]: c for s in run.steps for c in (s.get("data") or {}).get("members") or [] if c.get("id")}
    over = floor["status"] != "running"
    out = [f"The user's task (it {'is over' if over else 'has been running for ' + _ago(run.started)}):\n{floor['request'][:3000]}"]
    if not over and p["lead"] and (took := office_team.took()):
        out.append(f"The team's last tasks took: {took}")
    if run.todos:
        out.append("The to-do list:\n" + "\n".join(f"- [{t.get('status')}] {str(t.get('content'))[:200]}" for t in run.todos[:20]))

    def there(f: str) -> str:  # what the disk says, not what somebody remembers
        try:
            path = run.live_ctx.root / f
            return f"{f} ({len(path.read_bytes().splitlines())} lines)" if path.stat().st_size < 400_000 else f"{f} (there)"
        except (OSError, AttributeError, TypeError):
            return f

    def of(x: dict) -> str:
        c = cards.get(x["id"]) or {}
        state = {"working": f"at work for {_ago(x['since'])}", "waiting": f"waits ({x['waiting']})", "queued": "has not started"}.get(x["state"], x["state"])
        now = f", now: {x['act']} {x['what']}".rstrip() if x["state"] == "working" else ""
        if had := c.get("had"):  # it had been finished
            now += f"; this part HAD BEEN FINISHED and its files are there; it is open again because {had['by']} wants: {had['why'][:300]}\n  report from before: {office._said(had['report'])[:700]}"
        return (f"- {name[x['id']]}{' (you)' if x is p or x['id'] == p['id'] else ''}: {state}{now}; {x['steps']} steps" + (f"; files: {', '.join(there(f) for f in x['files'])}" if x["files"] else "")
                + (f"\n  part: {str(c.get('task'))[:400]}" if c.get("task") else "") + (f"\n  report: {office._said(c.get('report'))[:700]}" if c.get("report") else ""))
    out.append("The team now:\n" + "\n".join(of(x) for x in people.values()))
    if p["lead"]:
        rows = [f"- {s['kind']}: {str(s['title'])[:120]} [{s['status']}]" + (f" {str(s['detail'])[:200]}" if s["status"] == "error" else f" -> {_whole(s['detail'])}" if s["kind"] == "mcp" and s.get("detail") else "")
                for s in run.steps if s["kind"] not in ("thinking", "prepare")][-16:]
        if waits := floor["meta"].get("approvals"):
            rows.append(f"- waits for the user's approval: {'; '.join(a['what'] for a in waits)[:400]}")
        text = (run.text or "")[-1500:]
    else:
        steps = member_log.steps(p["id"], run.session["id"])
        # a price list was cut after 220 characters, and a teammate got "Keratin 16xx TL, the end is missing" for an answer (2026-12-26)
        fetched = [s for s in steps if s["out"] and s["ok"] and (member_log.kind_of(s["tool"]) in ("mcp", "open") or s["tool"] in ("web_search", "research", "read_document"))][-6:]
        rows = [f"- {_ago(s['at'])} ago: {s['tool']} {s['what'][:120]}" + ("" if s["ok"] else " FAILED") + (f" -> {_whole(s['out'], 1800 if s in fetched else 220)}" if s["out"] else "")
                for s in [*(s for s in fetched if s not in steps[-18:]), *steps[-18:]]]
        text = next((s["mind"] or s["said"] for s in reversed(steps) if s["mind"] or s["said"]), "")
        if (c := cards.get(p["id"])) and c.get("task"):
            out.append(f"Your part, whole:\n{str(c['task'])[:9000]}")
        # each line of the chat below is cut: a member's own list of names ended before the function somebody asked for, and the answer made up another name (2026-12-25)
        own = [str(m.get("text") or "") for s in run.steps for m in (s.get("data") or {}).get("messages") or [] if isinstance(m, dict) and m.get("from") == p["title"] and not m.get("auto")]
        told, room = [], 7000
        for x in reversed(own):
            if room <= 0:
                break
            told.append(x[:room])
            room -= len(x)
        if told:
            out.append("What you have told the team yourself, whole. It holds: never answer otherwise. When it says two different things, name the one your files have, else the newer one:\n" + "\n---\n".join(reversed(told)))
    if rows:
        out.append("Your last steps (where one says [cut], you do not know the rest: say that, never fill it in):\n" + "\n".join(rows))
    from . import mcp_client
    if servers := mcp_client.ready_servers():
        out.append(f"Connected MCP servers, open to you and to everybody in the team: {', '.join(servers[:12])}")
    if text.strip():
        out.append(f"Your last thoughts or words in the work:\n{text.strip()}")
    talk = [h for h in floor["handoffs"] if h["kind"] in ("message", "ask", "say", "decide", "check", "order", "return", "fixed")][-16:]
    if talk:
        who = lambda i: "The user" if i == "user" else "all" if i == "all" else name.get(i, "?")  # noqa: E731
        out.append("The team chat so far:\n" + "\n".join(f"- {who(h['from'])} -> {who(h['to'])}: {h['text'][:400]}" for h in talk))
    return redact("\n\n".join(out))
