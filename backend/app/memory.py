"""Memory: what was learned in one conversation and is needed in the next, laid out like Claude Code's auto memory.

Every space has a folder of its own with one Markdown file per note and an index the app writes from them:

    data/memory/projects/<id>/     a project: shared by all chats of the project
    chat/<id>/.session/memory/     a chat without a project: seen by that chat only, gone with it
    data/memory/mcp/               programs connected over MCP (they have no chat here)
        MEMORY.md                  the index: one line per note
        history.md                 the app's own record of finished work (not a note of the model)
        <note>.md                  one note: a short header (name, description, type, who wrote it) and the text

The place decides who sees a note, not its header, so a model cannot publish one to every chat by naming a scope
(2026-12-21: two notes of one chat were readable in all chats because the model had written scope=global)."""
from __future__ import annotations

import logging
import math
import re
import shutil
import threading
import time
from collections import Counter
from pathlib import Path

from .config import DATA_DIR, swap_in

log = logging.getLogger("aiiq.memory")
MEM_DIR = DATA_DIR / "memory"
TYPES = ("user", "feedback", "project", "reference")
MAX_NOTES = 300  # per space
MAX_BODY = 12_000
INDEX, HISTORY, TRASH = "MEMORY.md", "history.md", ".trash"
# What one prompt carries, in characters (lean: small windows and local models): the index has room for about 200
# lines, as Claude Code's; the texts of the notes come with it while their own room lasts, the rest is read on demand.
INDEX_ROOM = {False: 8_000, True: 2_500}  # characters; the notes past it are found with recall
TEXT_ROOM = {False: 6_000, True: 3_000}
HISTORY_SHOWN = {False: 8, True: 4}
HISTORY_LINES = 40
_LOCK = threading.RLock()  # held over read + change + write: chats of one project save at the same time
_HEAD = re.compile(r"^\ufeff?---[^\S\n]*\n(.*?)\n---\s*\n?", re.S)
GONE: set[str] = set()  # spaces deleted while the app runs
SECRET = re.compile(r"(sk-[A-Za-z0-9_-]{16,}|nvapi-[A-Za-z0-9_-]{16,}|gsk_[A-Za-z0-9]{16,}|AIza[0-9A-Za-z_-]{20,}|"
                    r"gh[pousr]_[A-Za-z0-9]{20,}|xox[abprs]-[A-Za-z0-9-]{10,}|AKIA[0-9A-Z]{16}|"
                    r"-----BEGIN [A-Z ]*PRIVATE KEY-----.*?(?:-----END [A-Z ]*PRIVATE KEY-----|\Z)|"
                    # a value, not a sentence about passwords ("Password: at least 8 characters"): the only word there, or one with a digit or sign in it
                    r"(?:password|passwd|parola|[şs]ifre)[^\S\n]*[:=][^\S\n]*(?:[^\s,;]+(?=[^\S\n]*(?:[,;\n]|\Z))|(?=[^\s,;]*[\d!@#$%^&*_+=])[^\s,;]{6,}|[\"'`][^\"'`\n]{4,}[\"'`]))",
                    re.I | re.S)


# --- spaces -----------------------------------------------------------------------------------------------------
def _dir(scope: str) -> Path:
    """The folder of a space: mcp | project:<id> | chat:<id>; global: what older versions kept for every chat (read by
    the import only: every chat and project has its own memory, the user's decision of 2026-12-21). ValueError for anything else."""
    kind, _, ident = (scope or "").partition(":")
    if scope in ("global", "mcp"):
        return MEM_DIR / scope
    if kind == "project" and re.fullmatch(r"[\w-]{1,80}", ident):
        return MEM_DIR / "projects" / ident
    if kind == "chat":
        from . import sessions
        return sessions.path(ident, create=False) / "memory"
    raise ValueError(f"no such memory: {scope}")


def _open(scope: str) -> Path:
    """The folder of a space to write in. ValueError when its chat or project was deleted."""
    d = _dir(scope)
    gone = scope in GONE
    if scope.startswith("chat:") and not gone:
        from . import sessions
        try:
            sessions.path(scope[5:])
        except FileNotFoundError:
            gone = True
    if gone:
        raise ValueError("this chat or project was deleted")
    return d


def _key(scope: str) -> str:
    kind, _, ident = scope.partition(":")
    return {"global": "g", "mcp": "m"}.get(scope) or f"{kind[0]}-{ident}"


def _scope_of(key: str) -> str:
    if key in ("g", "m"):
        return "global" if key == "g" else "mcp"
    kind = {"p": "project", "c": "chat"}.get(key[:1])
    if not kind or key[1:2] != "-":
        raise ValueError("no such memory")
    return f"{kind}:{key[2:]}"


def own_scope(project_id: str | None, session_id: str | None) -> str:
    """Where a new note of this conversation goes."""
    if session_id == "mcp-server":
        return "mcp"
    if project_id:
        return f"project:{project_id}"
    return f"chat:{session_id}" if session_id else ""


def scopes_for(project_id: str | None, session_id: str | None = None) -> list[str]:
    """What this conversation reads, nearest first. A chat keeps its own notes when it is moved into a project."""
    if session_id == "mcp-server":
        return ["mcp"]
    out = [f"project:{project_id}"] if project_id else []
    if session_id:
        out.insert(0, f"chat:{session_id}")
    return out


def space_of(ctx) -> tuple[str | None, str | None]:
    """(project id, chat id) of a tool call."""
    sid = (getattr(ctx, "owner", "") or "").split(":")[0]
    if not re.fullmatch(r"[0-9a-f]{6,32}|mcp-server", sid):
        sid = ""
    return (ctx.project or {}).get("id") if ctx.project else None, sid or None


# --- files ------------------------------------------------------------------------------------------------------
def slug(text: str) -> str:
    s = re.sub(r"[^a-z0-9]+", "-", (text or "").lower().translate(str.maketrans("çğıöşüâîû", "cgiosuaiu"))).strip("-")
    return s[:60].strip("-") or "note"


def one_line(text: str, limit: int = 160) -> str:
    """The first sentence of a text, for the index line of a note without a description."""
    flat = " ".join(re.sub(r"[*`#>]+|(?<!\w)_+|_+(?!\w)", "", text or "").split())
    first = re.split(r"(?<=[.!?])\s", flat, maxsplit=1)[0]
    return first if len(first) <= limit else first[:limit - 1].rstrip() + "…"


def head_fields(raw: str) -> tuple[dict, str]:
    """(header fields, text) of a note file. One level of nesting is flattened (Claude Code's `metadata:` block)."""
    m = _HEAD.match(raw)
    if not m:
        return {}, raw.lstrip("\ufeff")
    meta: dict = {}
    for line in m.group(1).splitlines():
        k, sep, v = line.partition(":")
        v = v.strip()
        if len(v) > 1 and v[0] == v[-1] and v[0] in "\"'":
            v = v[1:-1].replace('\\"', '"')
        if sep and k.strip() and v:
            meta.setdefault(k.strip().lower(), v)
    return meta, raw[m.end():]


def _parse(path: Path, scope: str) -> dict | None:
    try:
        raw = path.read_text(encoding="utf-8", errors="replace")
        mtime = path.stat().st_mtime
    except OSError:
        return None
    meta, body = head_fields(raw)

    def num(k: str, default: float) -> float:
        try:
            return float(meta[k])
        except (KeyError, ValueError):
            return default
    created = num("created", mtime)
    kept = path.name == HISTORY
    return {"id": f"{_key(scope)}.{path.stem}", "file": path.stem, "name": meta.get("name") or path.stem,
            "description": meta.get("description", ""), "type": meta.get("type") if meta.get("type") in TYPES else
            "project" if kept else "user", "scope": scope, "created": created, "updated": num("updated", created),
            "by": meta.get("by", ""), "source": meta.get("source", ""), "chat": meta.get("chat", ""),
            "history": kept, "body": body.strip(), "path": str(path)}


def _write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(text, encoding="utf-8")
    swap_in(tmp, path)


def _dump(note: dict) -> str:
    one = lambda s: " ".join(str(s or "").split())  # noqa: E731 - header values stay on one line
    rows = [("name", one(note["name"])), ("description", one(note.get("description"))), ("type", note["type"]),
            ("created", int(note["created"])), ("updated", int(note["updated"])), ("by", one(note.get("by"))),
            ("source", one(note.get("source"))), ("chat", one(note.get("chat")))]
    return "---\n" + "".join(f"{k}: {v}\n" for k, v in rows if v != "") + f"---\n\n{note['body'].strip()}\n"


def _notes(scope: str, history: bool = False) -> list[dict]:
    """The notes of one space, newest first."""
    _ready()
    try:
        d = _dir(scope)
    except ValueError:
        return []
    if not d.is_dir():
        return []
    out = [n for p in d.glob("*.md") if p.name != INDEX and (history or p.name != HISTORY) and (n := _parse(p, scope))]
    return sorted(out, key=lambda n: (-n["updated"], n["file"]))


def _index(scope: str) -> None:
    """MEMORY.md, written from the notes themselves after every change, so it never names a note that is gone."""
    d = _dir(scope)
    notes = _notes(scope)
    if not notes:
        (d / INDEX).unlink(missing_ok=True)
        return
    _write(d / INDEX, "# Memory index\n\n<!-- Written by AI IQ 300 from the note files; edit the notes, not this list. -->\n"
           + "".join(f"- [{n['name']}]({n['file']}.md) — {n['description'] or one_line(n['body'])}\n" for n in notes))


def _changed(what: str, note_id: str = "") -> None:
    """The Environment panel's Memory list refreshes at once (a note saved by the model, the app or the user)."""
    try:
        from .events import bus
        bus.publish("memory", what, {"note": note_id})
    except Exception:  # noqa: BLE001
        pass


# --- reading ----------------------------------------------------------------------------------------------------
def notes_for(project_id: str | None, session_id: str | None = None, history: bool = True) -> list[dict]:
    """The notes this conversation reads: its own, its project's, the ones for every chat."""
    return [n for s in scopes_for(project_id, session_id) for n in _notes(s, history)]


def indexes(scopes: list[str]) -> list[dict]:
    """The MEMORY.md of each space, for the "Note list" entry of the Memory window."""
    _ready()
    out = []
    for s in scopes:
        try:
            p = _dir(s) / INDEX
            out.append({"scope": s, "path": str(p), "updated": p.stat().st_mtime,
                        "body": re.sub(r"<!--.*?-->\s*", "", p.read_text(encoding="utf-8", errors="replace"), flags=re.S).partition("\n")[2].strip()})
        except (OSError, ValueError):
            continue
    return out


def space_notes(scope: str) -> list[dict]:
    return _notes(scope)


def all_scopes() -> list[str]:
    _ready()
    from . import sessions
    out = [s for s in ("global", "mcp") if (MEM_DIR / s).is_dir()]
    if (MEM_DIR / "projects").is_dir():
        out += [f"project:{p.name}" for p in (MEM_DIR / "projects").iterdir() if p.is_dir()]
    return out + [f"chat:{p.parent.parent.name}" for p in sessions.CHAT_DIR.glob(f"*/{sessions.SESSION}/memory") if p.is_dir()]


def all_notes() -> list[dict]:
    return sorted((n for s in all_scopes() for n in _notes(s, True)), key=lambda n: n["updated"], reverse=True)


def get(note_id: str) -> dict | None:
    _ready()
    key, _, stem = (note_id or "").partition(".")
    if not re.fullmatch(r"[a-z0-9-]{1,80}", stem):
        return None
    try:
        scope = _scope_of(key)
        p = _dir(scope) / f"{stem}.md"
    except ValueError:
        return None
    return _parse(p, scope) if p.is_file() else None


def find(name: str, scopes: list[str]) -> dict | None:
    """A note by its file name, its title or its id, in the first of these spaces that has it. A model that means a
    note also names it by its description, or by its whole line "title — description" (120B, 2026-12-21: a second note
    of the same subject came out of it)."""
    flat = lambda t: " ".join((t or "").split()).casefold()  # noqa: E731
    want = flat(name).removesuffix(".md")
    if not want:
        return None
    for s in scopes:
        notes = _notes(s, True)
        for n in notes:
            if want in (n["file"], flat(n["name"]), n["id"]):
                return n
        for n in notes:
            if want == flat(n["description"]) or want.startswith((flat(n["name"]) + " — ", n["file"] + " — ")):
                return n
    return None


def _terms(text: str) -> list[str]:
    return [w for w in re.findall(r"\w+", (text or "").casefold()) if len(w) > 2]


def _same(want: str, word: str) -> bool:
    """One word in two forms: "tünelinde" and "tünel", "düzeltme" and "düzeltiyor"; not "cloudflare" and "cloud"."""
    if want == word:
        return True
    k = 0
    for a, b in zip(want, word):  # noqa: B905 - up to the end of the shorter one
        if a != b:
            break
        k += 1
    return k >= 4 and (k >= 0.75 * len(want) or (k == len(word) and len(want) - k <= 4))


def search(query: str, scopes: list[str]) -> list[dict]:
    """The saved notes of these spaces about the query, best first."""
    return ranked(query, [n for s in scopes for n in _notes(s, True)])


def ranked(query: str, notes: list[dict]) -> list[dict]:
    """Notes about the query, best first. A word few notes have counts more than one that stands in all of them, one in
    the title more than one in the text; a word is found in its other forms too."""
    words = set(_terms(query))
    if not words or not notes:
        return []
    raw = [Counter(_terms(f"{n['name']} {n['description']} {n['file']} " * 3 + n["body"])) for n in notes]  # the title counts three times
    forms = {v: {w for w in words if _same(w, v)} for v in set().union(*raw)}
    texts = []
    for r in raw:
        t: Counter = Counter()
        for v, times in r.items():
            for w in forms[v]:
                t[w] += times
        texts.append((t, sum(r.values()) or 1))
    mean = sum(size for _, size in texts) / len(texts)
    rows = []
    for n, (t, size) in zip(notes, texts, strict=True):  # BM25: a long note does not win by holding every common word
        hit = 0.0
        for w in words & t.keys():
            k = sum(w in other for other, _ in texts)
            hit += math.log(1 + (len(notes) - k + 0.5) / (k + 0.5)) * t[w] * 2.2 / (t[w] + 1.2 * (0.25 + 0.75 * size / mean))
        if hit:
            rows.append((hit, n["updated"], n))
    return [n for _, _, n in sorted(rows, key=lambda r: (-r[0], -r[1]))]


def passages(n: dict, query: str, limit: int = 1500) -> str:
    """A note as an answer to a search: whole when it is short, else its paragraphs and lines about the query."""
    if len(n["body"]) <= limit:
        return as_text(n)
    words = set(_terms(query))
    lines = [ln for ln in n["body"].splitlines() if ln.strip()]
    score = {i: sum(any(_same(w, v) for v in _terms(ln)) for w in words) for i, ln in enumerate(lines)}
    take, used = set(), 0
    for i in sorted(score, key=lambda i: -score[i]):
        if not score[i] or used + len(lines[i]) > limit:
            continue
        take.add(i)
        used += len(lines[i])
    return as_text({**n, "body": "\n".join(lines[i][:limit] for i in sorted(take)) or n["body"][:limit]}) \
        + f"\n(parts of a longer note; all of it: recall note=\"{n['file']}\")"


HOW = ("notes saved in earlier conversations, each with the time it was saved: a note saved after something was said in "
       "this chat is the newer truth; the files on disk and the user's newest message win over a note. A reason that no note, file or message gives is unknown: say so. Learned something "
       "lasting: save it with remember (the same file name or title = update, delete=true = it is no longer right)")


def _last_answer(session_id: str | None) -> float:
    """When this chat last answered (0: a new chat)."""
    if not session_id or session_id == "mcp-server":
        return 0
    from . import db
    row = db.query("SELECT MAX(created) AS t FROM messages WHERE session_id=? AND role='assistant'", (session_id,))
    return float(row[0]["t"] or 0) if row else 0


def prompt_block(project_id: str | None, lean: bool = False, session_id: str | None = None) -> str:
    """The memory section of a prompt: the notes in full while there is room (rules and preferences first), every other
    one as its index line, and the last finished work."""
    notes = notes_for(project_id, session_id, history=False)
    order = {"user": 0, "feedback": 0, "project": 1, "reference": 2}
    texts, room = set(), TEXT_ROOM[lean]
    # A decision changed in another chat of the project: this chat's own older messages still say the old one, and the
    # model repeated it (2026-12-21: "port 5055" after it had become 6060 elsewhere).
    since = _last_answer(session_id)
    news = {n["id"] for n in notes if since and n["updated"] > since
            and (n["by"] == "user" or (n["chat"] != session_id and n["scope"] != f"chat:{session_id}"))}
    for n in sorted(notes, key=lambda n: order[n["type"]]):  # stable: newest first inside a kind
        if len(n["body"]) + 80 <= room:
            texts.add(n["id"])
            room -= len(n["body"]) + 80
    out, left, closed, unlisted = [], INDEX_ROOM[lean], 0, 0
    where = {"mcp": "programs connected over MCP"}
    for scope in dict.fromkeys(n["scope"] for n in notes):
        rows = []
        for n in (x for x in notes if x["scope"] == scope):
            if n["id"] in texts:
                when = time.strftime("%Y-%m-%d %H:%M", time.localtime(n["updated"]))
                line = f"- {n['name']} (file {n['file']}, {n['type']}, saved {when})" + (f": {n['description']}" if n["description"] else "")
                rows.append(line + "\n  " + n["body"].replace("\n", "\n  "))
                continue
            line = f"- {n['name']} (file {n['file']}, {n['type']}): {one_line(n['description'] or n['body'], 130)}"
            closed += 1
            if len(line) <= left:
                left -= len(line) + 1
                rows.append(line)
            else:
                unlisted += 1
        if rows:
            out.append(f"## {where.get(scope) or ('this project' if scope.startswith('project') else 'this chat')}\n" + "\n".join(rows))
    done = sorted((ln for s in scopes_for(project_id, session_id) if (h := _history(s))
                   for ln in h["body"].splitlines() if ln.strip()), key=lambda ln: ln[:18], reverse=True)[:HISTORY_SHOWN[lean]]  # each line starts with its date
    if done:
        out.append("## Finished work (written by the app, newest first)\n" + "\n".join(done))
    if fresh := [n for n in notes if n["id"] in news][:5]:
        out.append("## Changed after your last answer in this chat (made in another chat or by the user). Your earlier answers "
                   "above about these are OUT OF DATE; answer with this:\n"
                   + "\n".join(f"- {n['name']}: {n['body'][:400]}" for n in fresh))
    if not out:
        return ""
    return (f"# Memory ({HOW})\n"
            + ("A line without a saved date is a note you have not read: before work it is about, open it with recall "
               "note=\"file-name\".\n" if closed else "")
            + (f"{unlisted} more notes are not in this list: recall query=\"words\" searches all of them.\n" if unlisted else "") + "\n".join(out))


def has_closed(project_id: str | None, lean: bool, session_id: str | None) -> bool:
    """True when the prompt cannot hold every note: the recall tool is offered from the start."""
    return sum(len(n["body"]) + 80 for n in notes_for(project_id, session_id, history=False)) > TEXT_ROOM[lean]


def as_text(n: dict) -> str:
    when = time.strftime("%Y-%m-%d", time.localtime(n["updated"]))
    return f"## {n['name']} (file {n['file']}, {n['type']}, saved {when})\n" + (f"{n['description']}\n" if n["description"] else "") + n["body"]


# --- writing ----------------------------------------------------------------------------------------------------
def has_secret(text: str) -> bool:
    return bool(SECRET.search(text or ""))


def hide_secrets(text: str) -> tuple[str, int]:
    """(text with keys and passwords taken out, how many)."""
    return SECRET.subn(lambda m: re.split(r"[:=]", m[0], maxsplit=1)[0] + ": •••" if re.match(r"(?i)pass|parola|[şs]ifre", m[0]) else "•••", text or "")


def save(name: str, body: str, description: str = "", type_: str = "", scope: str = "",
         note_id: str | None = None, by: str = "user", source: str = "", chat: str = "") -> dict:
    """Creates a note, or updates the one with the same name (or file name) in the same space: one note per subject."""
    name = " ".join((name or "").split())[:120]
    body = (body or "").strip()[:MAX_BODY]
    if not name and body:
        name = one_line(body, 80)
    if not name or not body:
        raise ValueError("a note needs a name and a text")
    _ready()
    d = _open(scope)
    with _LOCK:
        old = get(note_id) if note_id else None
        if old and old["scope"] != scope:  # the user moved it to another space
            _drop(old)
            old, note_id = {**old, "path": ""}, None
        if old is None:
            old = find(name, [scope])
            old = None if old and old["history"] else old
        now = time.time()
        if old and old["path"]:
            path = Path(old["path"])
            note = {**old, "chat": chat or old["chat"]}
        else:
            if len(_notes(scope)) >= MAX_NOTES:
                raise ValueError(f"this memory is full ({MAX_NOTES} notes): delete old ones in the Memory window")
            base = slug(name)
            if base in ("memory", "history"):
                base += "-note"
            path, i = d / f"{base}.md", 2
            while path.exists():
                path, i = d / f"{base}-{i}.md", i + 1
            note = {"created": (old or {}).get("created") or now, "source": source or (old or {}).get("source", ""),
                    "chat": chat}
        if not description and old and old["body"] == body:
            description = old["description"]  # else the old line would go on telling what is no longer right
        note.update(name=name, body=body, description=" ".join(description.split())[:300],
                    type=type_ if type_ in TYPES else (old or {}).get("type") or "user", updated=now, by=by or "user")
        _write(path, _dump(note))
        _index(scope)
        out = _parse(path, scope) or {}
    _changed("saved", out.get("id", ""))
    return out


def _drop(n: dict) -> None:
    """A deleted note goes to the space's .trash folder (the last 30 stay), so a wrong delete can be undone by hand."""
    path = Path(n["path"])
    trash = path.parent / TRASH
    try:
        trash.mkdir(parents=True, exist_ok=True)
        path.replace(trash / f"{path.stem}-{int(time.time())}.md")
        for old in sorted(trash.glob("*.md"), key=lambda p: p.stat().st_mtime)[:-30]:
            old.unlink(missing_ok=True)
    except OSError:
        path.unlink(missing_ok=True)


def delete(note_id: str) -> bool:
    n = get(note_id)
    if not n:
        return False
    with _LOCK:
        _drop(n)
        _index(n["scope"])
    _changed("deleted", note_id)
    return True


def copy_chat(old: str, new: str) -> None:
    """A forked chat takes its notes along."""
    try:
        src, dst = _dir(f"chat:{old}"), _dir(f"chat:{new}")
        if src.is_dir() and not dst.exists():
            shutil.copytree(src, dst)
    except (OSError, ValueError):
        log.exception("copying the chat's memory")


def forget_scope(scope: str) -> int:
    """Deleting a chat (chat:<id>) or a project (project:<id>) deletes its memory; a task of it that is still stopping
    cannot write one again."""
    if scope in ("global", "mcp"):
        return 0
    GONE.add(scope)
    n = len(_notes(scope, True))
    try:
        with _LOCK:
            shutil.rmtree(_dir(scope), ignore_errors=True)
    except ValueError:
        return 0
    if n:
        _changed("deleted")
    return n


# --- the app's record of finished work ----------------------------------------------------------------------------


def _history(scope: str) -> dict | None:
    _ready()
    try:
        p = _dir(scope) / HISTORY
    except ValueError:
        return None
    return _parse(p, scope) if p.is_file() else None


def _stop_line() -> re.Pattern:
    from .agents.checks import ui_text
    from .config import LANG_DIR
    said = {ui_text(f.stem, "ai_mem_left").split("{list}")[0] for f in LANG_DIR.glob("*.json")}
    return re.compile("|".join(re.escape(s).replace(r"\{done\}", r"\d+").replace(r"\{n\}", r"\d+") for s in said))


def log_event(project_id: str | None, line: str, lang: str = "en", session_id: str | None = None) -> None:
    """The app's own record of important events (a finished task that changed files, a site started, a package made):
    history.md of the project or the chat, newest first. It is kept even when the model saves nothing."""
    line = " ".join(str(line or "").split())[:300]
    if not line or not (project_id or session_id):
        return
    scope = own_scope(project_id, session_id)
    from .i18n import text
    key = "ai_history_project" if project_id else "ai_history_chat"
    with _LOCK:
        try:
            d = _open(scope)
        except ValueError:
            return
        old = _history(scope)
        rows = [ln for ln in (old["body"].splitlines() if old else []) if ln.strip()]
        if rows and rows[0].split(" ", 3)[-1] == line:
            return  # the same event again (a site served twice): one line is enough
        # "Stopped at 0/8, still open: ..." is true until the next thing happens; beside "3 stages done" it only confused
        gone = _stop_line()
        rows = [r for r in rows if not gone.match(r.split(" ", 3)[-1])]
        rows = [f"- {time.strftime('%Y-%m-%d %H:%M')} {line}"] + rows[:HISTORY_LINES - 1]
        now = time.time()
        _write(d / HISTORY, _dump({"name": old["name"] if old else text(lang, key), "type": "project",
                                   "created": old["created"] if old else now, "updated": now, "by": "app",
                                   "body": "\n".join(rows)}))
    _changed("saved", f"{_key(scope)}.history")


# --- notes of versions before 1.6 -----------------------------------------------------------------------------------
_moved = False


def _ready() -> None:
    """Before 1.6 every note lay in data/memory/ with its scope in the header: each goes to the folder of its space."""
    global _moved
    if _moved:
        return
    with _LOCK:
        if _moved:
            return
        _moved = True
        try:
            old = [p for p in MEM_DIR.glob("*.md")] if MEM_DIR.is_dir() else []
        except OSError:
            old = []
        touched = set()
        from .i18n import texts
        names = texts("ai_history_project") | texts("ai_history_chat")
        for p in old:
            try:
                meta, body = head_fields(p.read_text(encoding="utf-8", errors="replace"))
                scope = meta.get("scope") or "global"
                if scope == "chat:mcp-server":
                    scope = "mcp"
                d = _dir(scope)
                if scope.startswith("chat:") and not d.parent.parent.is_dir():
                    d = MEM_DIR / "projects" / f"deleted-chat-{scope[5:]}"  # listed as leftovers in Settings > General
                    scope = f"project:{d.name}"
                target = d / (HISTORY if meta.get("name") in names else p.name)
                n = 2
                while target.exists():
                    target, n = d / f"{p.stem}-{n}.md", n + 1
                now = p.stat().st_mtime
                _write(target, _dump({"name": meta.get("name") or p.stem, "description": meta.get("description", ""),
                                      "type": meta.get("type") if meta.get("type") in TYPES else "user",
                                      "created": float(meta.get("created") or now), "updated": float(meta.get("updated") or now),
                                      "by": "app" if target.name == HISTORY else "", "body": body}))
                p.unlink()
                touched.add(scope)
            except Exception:  # noqa: BLE001 - one odd file never blocks the memory; it stays where it is
                log.exception("moving the note %s", p.name)
        for s in touched:
            _index(s)
