"""What the chat's model last saw of the files, and what somebody else changed since.

A model gets the earlier tasks' tool calls again, so it knows every file as it wrote it. When Claude Code, a team member,
another chat or the user changed one of them afterwards, it went on from its own old copy: asked what had been added, the
next model guessed the query (2026-12-24). Kept per chat and reader ("api": the app's own models, which share the history;
each coding program has its own session). The difference goes once with the next request and stays in the history."""
from __future__ import annotations

import difflib
import json
import re
from pathlib import Path

from .. import changes, sessions
from .workmem import CODE_EXT, touched

KEEP = 3_000_000  # characters of texts kept per reader
TEXT_EXT = CODE_EXT | {".md", ".json", ".yml", ".yaml", ".toml", ".xml", ".gradle", ".kts", ".kt", ".java", ".txt", ".ini", ".sh", ".ps1"}
SKIP = ("package-lock.json", "yarn.lock", "pnpm-lock.yaml", "composer.lock")
WRITES = ("write_file", "edit_file", "append_file", "make_doc")
HEAD = "[Files of this chat you have not seen like this: another model, a program or the user wrote or changed them. From the app, exact, as they are on disk now; older copies above are out of date]"


def _file(session_id: str, who: str) -> Path:
    return sessions.path(session_id, create=False) / "trails" / f"seen-{who}.json"


def _load(session_id: str, who: str) -> dict:
    try:
        return json.loads(_file(session_id, who).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def _store(session_id: str, who: str, d: dict) -> None:
    try:
        f = _file(session_id, who)
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")
    except OSError:
        pass


def _texts(snap: changes.Snapshot) -> dict[str, str]:
    return {rel: t for rel, t in snap.texts.items() if t is not None and Path(rel).suffix.lower() in TEXT_EXT
            and Path(rel).name not in SKIP and not rel.endswith((".min.js", ".min.css")) and ".session" not in rel}


def _own(run, root: Path) -> tuple[set[str], set[str], set[str]]:
    """This task's own writes, its reads, and what its team members wrote."""
    from .workmem import _abs, _rel
    wrote, read, mates = set(), set(), set()
    for st in getattr(run, "steps", []) or []:
        d = st.get("data") or {}
        tool = d.get("tool")
        if tool in (*WRITES, "read_file") and st.get("status") == "done":
            p = str(d.get("path") or (d.get("args") or {}).get("path") or "")
            if p:
                (read if tool == "read_file" else wrote).add(_rel(root, _abs(root, p)))
        for m in d.get("members") or []:
            if isinstance(m, dict):
                mates |= {str(f).replace("\\", "/") for f in m.get("files") or []}
    return wrote, read, mates


def save(run, session_id: str, who: str, root: Path, changed: dict | None, traffic: list[dict] | None = None) -> None:
    """After a task: the files as its model knows them now. What members or a command wrote stays as it was before, so the
    next request tells it. traffic: the calls the chat keeps of this task; a long task that was summarized on the way or
    closed at its budget lost the calls that wrote its files, so those files are told again as well."""
    now = _texts(changes.take(root))
    old = _load(session_id, who)
    before = old.get("files") or {}
    wrote, read, mates = _own(run, root)
    told = set(getattr(run, "seen_told", ()) or ())
    if traffic is not None and wrote:
        calls = json.dumps([[m.get("tool_calls"), m.get("content")] for m in traffic if m.get("role") == "assistant"],
                           ensure_ascii=False, default=str).replace("\\\\", "/")
        for rel in [r for r in wrote if r not in calls]:
            wrote.discard(rel)
            told.add(rel)
            before.pop(rel, None)
            now.pop(rel, None)
    known = set(old.get("known") or []) | wrote | read | mates | told | set(touched(run, root, session_id))
    for item in (changed or {}).get("files") or []:
        rel = item["path"]
        if rel in mates or rel not in wrote:
            known.add(rel)
            if rel in before:
                now[rel] = before[rel]
            else:
                now.pop(rel, None)
    files, room = {}, KEEP
    for rel in sorted(now, key=lambda r: (r not in known, len(now[r]))):
        if len(now[rel]) <= room:
            files[rel] = now[rel]
            room -= len(now[rel])
    _store(session_id, who, {"files": files, "known": sorted(known), "root": str(root)})


def reader(model: str, native: bool) -> str:
    """Models with function calling share one history. A model that writes its calls as text gets only the tool calls it
    made itself (history._trail), so it has a record of its own."""
    return "api" if native else "text-" + re.sub(r"[^A-Za-z0-9]+", "-", model)[-60:]


def _rows(snap: changes.Snapshot, old: dict[str, str], known: set[str], room: int) -> tuple[list[str], list[str], set[str]]:
    """(the changes as text, names of files that only changed, every file told) between old and the folder now."""
    now = _texts(snap)
    parts, names, told = [], [], set()
    rows = [(rel, old.get(rel), now.get(rel)) for rel in sorted(set(old) | set(now)) if old.get(rel) != now.get(rel)]
    for rel, a, b in sorted(rows, key=lambda r: (r[0] not in known, len(r[2] or ""))):
        if b is None:
            if rel not in snap.files and not snap.partial:
                names.append(f"{rel} (deleted)")
                told.add(rel)
            continue
        n = b.count("\n") + 1
        diff = "" if a is None else "".join(difflib.unified_diff(a.splitlines(True), b.splitlines(True), "before", "now", n=2))
        whole = a is None or len(diff) > len(b) * 0.7
        body = b if whole else diff
        if (rel in known or (not whole and len(body) < 4000)) and len(body) <= room:
            room -= len(body)
            parts.append(f"{rel} ({n} lines), " + ("the whole file:" if whole else "changed:") + f"\n```\n{body.rstrip()}\n```")
        else:
            names.append(f"{rel} ({n} lines, {'new' if a is None else 'changed'})")
        told.add(rel)
    if names:
        parts.append("Changed too, read before you use them: " + ", ".join(names[:40])
                     + (f" and {len(names) - 40} more" if len(names) > 40 else ""))
    return parts, names, told


def texts(root: Path) -> dict[str, str]:
    return _texts(changes.take(root))


def since(root: Path, old: dict[str, str], room: int) -> str:
    """What changed in the folder since these texts were taken: for a team member whose part comes back to it."""
    parts, _, told = _rows(changes.take(root), old, set(old), room)
    return HEAD + "\n" + "\n".join(parts) if told else ""


def news(run, session_id: str, who: str, root: Path, room: int, messages: list[dict] | None = None) -> str:
    """What changed since, as text for the request; '' when nothing did. A model without a record here (it joins the chat
    now) is given the files this chat wrote, except those whose calls stand in its messages."""
    d = _load(session_id, who)
    if not d or d.get("root") != str(root):
        if messages is None or not (mine := touched(run, root, session_id)):
            return ""
        calls = json.dumps([[m.get("tool_calls"), m.get("content")] for m in messages if m.get("role") == "assistant"
                            and (m.get("tool_calls") or "<tool" in str(m.get("content")))], ensure_ascii=False, default=str)
        now = _texts(changes.take(root))
        d = {"files": {rel: t for rel, t in now.items() if rel not in mine or rel in calls}, "known": mine, "root": str(root)}
    snap = changes.take(root)
    now, old, known = _texts(snap), d.get("files") or {}, set(d.get("known") or []) | set(touched(run, root, session_id))
    parts, _, told = _rows(snap, old, known, room)
    if not told:
        return ""
    run.seen_told = told
    for rel in told:
        if rel in now:
            old[rel] = now[rel]
        else:
            old.pop(rel, None)
    _store(session_id, who, {**d, "files": old})
    return HEAD + "\n" + "\n".join(parts)
