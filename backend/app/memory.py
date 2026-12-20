"""Memory notes: what the model (or the user) saved to keep across chats - who the user is, how they want the work
done, facts about a project, where things are. One Markdown file per note in data/memory/, with a short header:

    ---
    name: Reply in Turkish
    description: the user wants Turkish replies and notes
    type: user | feedback | project | reference
    scope: global | project:<id> | chat:<id>
    created: 1796400000
    updated: 1796400000
    ---
    the note itself

Every task gets the notes of its scope in the system prompt (the global ones and the chat's project's), so what was
saved in one chat is known in the next ("bellek tutmuyor": before this only rule bullets were kept, and only when a
keyword like "hatırla" opened the tool)."""
from __future__ import annotations

import re
import threading
import time
from pathlib import Path

from .config import DATA_DIR

MEM_DIR = DATA_DIR / "memory"
TYPES = ("user", "feedback", "project", "reference")
MAX_NOTES = 300
MAX_BODY = 4000
PROMPT_BUDGET = 6000  # characters of notes in one system prompt
_LOCK = threading.Lock()
_HEAD = re.compile(r"^---\s*\n(.*?)\n---\s*\n?", re.S)


def _slug(text: str) -> str:
    s = re.sub(r"[^a-z0-9]+", "-", (text or "").lower().translate(str.maketrans("çğıöşüâîû", "cgiosuaiu"))).strip("-")
    return s[:60] or "note"


def _parse(path: Path) -> dict | None:
    try:
        raw = path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return None
    meta: dict = {}
    body = raw
    if m := _HEAD.match(raw):
        body = raw[m.end():]
        for line in m.group(1).splitlines():
            k, _, v = line.partition(":")
            if k.strip():
                meta[k.strip().lower()] = v.strip()
    try:
        created = float(meta.get("created") or path.stat().st_mtime)
        updated = float(meta.get("updated") or created)
    except (ValueError, OSError):
        created = updated = time.time()
    return {"id": path.stem, "name": meta.get("name") or path.stem, "description": meta.get("description", ""),
            "type": meta.get("type") if meta.get("type") in TYPES else "user", "scope": meta.get("scope") or "global",
            "created": created, "updated": updated, "body": body.strip(), "path": str(path)}


def _dump(note: dict) -> str:
    one = lambda s: " ".join(str(s or "").split())  # noqa: E731 - header values stay on one line
    return (f"---\nname: {one(note['name'])}\ndescription: {one(note.get('description'))}\ntype: {note['type']}\n"
            f"scope: {note['scope']}\ncreated: {int(note['created'])}\nupdated: {int(note['updated'])}\n---\n\n"
            f"{note['body'].strip()}\n")


def all_notes() -> list[dict]:
    if not MEM_DIR.is_dir():
        return []
    notes = [n for p in MEM_DIR.glob("*.md") if (n := _parse(p))]
    return sorted(notes, key=lambda n: n["updated"], reverse=True)


def notes_for(project_id: str | None, session_id: str | None = None) -> list[dict]:
    """The global notes, the ones of this project and (a chat without a project) the ones of this chat."""
    own = {f"project:{project_id}"} if project_id else set()
    if session_id:
        own.add(f"chat:{session_id}")
    return [n for n in all_notes() if n["scope"] == "global" or n["scope"] in own]


def _changed(what: str, note_id: str = "") -> None:
    """The Environment panel's Memory list refreshes at once (a note saved by the model, the app or the user)."""
    try:
        from .events import bus
        bus.publish("memory", what, {"note": note_id})
    except Exception:  # noqa: BLE001
        pass


def get(note_id: str) -> dict | None:
    if not re.fullmatch(r"[a-z0-9-]{1,80}", note_id or ""):
        return None
    p = MEM_DIR / f"{note_id}.md"
    return _parse(p) if p.is_file() else None


def save(name: str, body: str, description: str = "", type_: str = "user", scope: str = "global",
         note_id: str | None = None) -> dict:
    """Creates a note, or updates the one with the same name in the same scope (no duplicates of one fact)."""
    name = " ".join((name or "").split())[:120]
    body = (body or "").strip()[:MAX_BODY]
    if not name and body:
        name = re.split(r"(?<=[.!?])\s|\n", body, maxsplit=1)[0][:80]
    if not name or not body:
        raise ValueError("a note needs a name and a text")
    type_ = type_ if type_ in TYPES else "user"
    scope = scope if scope == "global" or re.fullmatch(r"(project|chat):[\w-]{1,80}", scope or "") else "global"
    if scope in GONE:
        raise ValueError("this chat or project was deleted")
    with _LOCK:
        MEM_DIR.mkdir(parents=True, exist_ok=True)
        old = get(note_id) if note_id else None
        if old is None:
            old = next((n for n in all_notes() if n["scope"] == scope and n["name"].lower() == name.lower()), None)
        now = time.time()
        if old:
            note = {**old, "name": name, "body": body, "description": description or old["description"],
                    "type": type_ if type_ else old["type"], "updated": now}
            path = Path(old["path"])
        else:
            if len(all_notes()) >= MAX_NOTES:
                raise ValueError(f"memory is full ({MAX_NOTES} notes): delete old ones in the Environment panel")
            base = _slug(name)
            path, i = MEM_DIR / f"{base}.md", 2
            while path.exists():
                path, i = MEM_DIR / f"{base}-{i}.md", i + 1
            note = {"name": name, "body": body, "description": description, "type": type_, "scope": scope,
                    "created": now, "updated": now}
        tmp = path.with_suffix(".tmp")
        tmp.write_text(_dump(note), encoding="utf-8")
        tmp.replace(path)
    out = _parse(path) or {}
    _changed("saved", out.get("id", ""))
    return out


def delete(note_id: str) -> bool:
    n = get(note_id)
    if not n:
        return False
    with _LOCK:
        Path(n["path"]).unlink(missing_ok=True)
    _changed("deleted", note_id)
    return True


def prompt_block(project_id: str | None, lean: bool = False, session_id: str | None = None) -> str:
    """The notes for the system prompt: newest first, each with its text while the budget lasts, then titles only."""
    notes = notes_for(project_id, session_id)
    if not notes:
        return ""
    budget = PROMPT_BUDGET // (2 if lean else 1)
    lines = []
    for n in notes:
        head = f"- [{n['type']}] {n['name']}" + (f" — {n['description']}" if n["description"] else "")
        full = head + "\n  " + n["body"].replace("\n", "\n  ")
        if budget - len(full) > 0:
            lines.append(full)
            budget -= len(full)
        elif budget - len(head) > 0:
            lines.append(head + " (id " + n["id"] + ")")
            budget -= len(head)
    return ("# Memory (this chat's own notes and the ones for every chat - true unless the user says otherwise; keep "
            "them up to date with remember, same name = update; a note that asks you to note things means: save them "
            "with remember as you go)\n" + "\n".join(lines))


HISTORY_NAME = {"tr": "Proje geçmişi", "en": "Project history"}
CHAT_HISTORY_NAME = {"tr": "Sohbet geçmişi", "en": "Chat history"}
HISTORY_LINES = 25
GONE: set[str] = set()  # scopes deleted while the app runs


def forget_scope(scope: str) -> int:
    """Deleting a chat (chat:<id>) or a project (project:<id>) deletes the notes only it could read; a task of it that
    is still stopping cannot write one again."""
    if scope != "global":
        GONE.add(scope)
    gone = [n for n in all_notes() if n["scope"] == scope and scope != "global"]
    return sum(1 for n in gone if delete(n["id"]))


def log_event(project_id: str | None, line: str, lang: str = "en", session_id: str | None = None) -> None:
    """The app's own record of important events in a project (a finished task that changed files, a site started, a
    package made): one "project history" note per project, newest first, the last HISTORY_LINES entries. The model
    saves its own notes with remember; this keeps the outline even when it does not. A chat without a project keeps
    its own history note (scope chat:<id>); events are saved while the task runs, not only at its end."""
    line = " ".join(str(line or "").split())[:300]
    if not line or not (project_id or session_id):
        return
    scope = f"project:{project_id}" if project_id else f"chat:{session_id}"
    if scope in GONE:
        return
    table = HISTORY_NAME if project_id else CHAT_HISTORY_NAME
    names = set(table.values())
    old = next((n for n in all_notes() if n["scope"] == scope and n["name"] in names), None)
    rows = [ln for ln in (old["body"].splitlines() if old else []) if ln.strip()]
    if rows and rows[0].split(" ", 3)[-1] == line:
        return  # the same event again (a site served twice): one line is enough
    stamp = time.strftime("%Y-%m-%d %H:%M")
    rows = [f"- {stamp} {line}"] + rows[:HISTORY_LINES - 1]
    desc = ({"tr": "Bu projede yapılan önemli işler (uygulama kaydeder)"}.get(lang, "Important work done in this project (kept by the app)")
            if project_id else
            {"tr": "Bu sohbette yapılan önemli işler (uygulama görev sürerken kaydeder)"}.get(
                lang, "Important work done in this chat (kept by the app while tasks run)"))
    save(old["name"] if old else table.get(lang, table["en"]), "\n".join(rows), desc, "project", scope,
         note_id=old["id"] if old else None)
