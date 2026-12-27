"""What the agents of a team learned in a project, and what their work turned out to be worth.

Each role (coder, tester, researcher ...) keeps a short list of lessons per project, or per chat without a project,
beside that space's memory: memory/<space>/agents/<role>.md, one line a lesson. A lesson comes from the work itself, never
from an extra model call: the member writes "LESSON: ..." under its report, or the app saw a command fail and another one
do the same job. The next member of that role gets the few that are about its part. A lesson given to parts that ended
well moves up, one given to parts that failed goes away.

settle() looks back at the end of a task: the part whose files the lead had to repair was no success, the part under a
passed check was one (llm/modelstats grades the models by it)."""
from __future__ import annotations

import logging
import re
import threading
import time
import uuid
from pathlib import Path

from .. import memory
from ..llm import modelstats

log = logging.getLogger("aiiq.experience")
FOLDER, SHARED = "agents", "all"
MAX_LESSONS = 30  # per role; the least useful one goes when a new one comes
MAX_GIVEN, MAX_CHARS = 6, 1200  # what one member gets
_LOCK = threading.Lock()
_ROW = re.compile(r"^- (.*?)\s*<!-- id=(\w+) good=(\d+) bad=(\d+) at=(\d+)(?: by=(.*?))?(?: chat=(\w+))? -->$")
_OUTDATED = re.compile(r"(?mi)^\W{0,4}OUTDATED\W{0,3}:\s*\W{0,3}([0-9a-f]{8})\b.*$")
_LESSON = re.compile(r"(?mi)^\W{0,4}LESSON\W{0,3}:\s*(.{12,500})$")
ASK = ("If this part taught you something about this project that would have saved you time and that the files do not show "
       "(a command that works here, a trap, a rule; not how one of the app's own tools behaves), add one line at the very end: LESSON: <one sentence>. At most two; none "
       "when there is nothing. If a lesson you were given is wrong now, add: OUTDATED: <its id>.")


def _of_app(text: str) -> bool:
    """A lesson about one of the app's own tools (make_doc, inspect_media): its description says how it works, and the lesson
    stays when the tool has changed. Members took finished documents apart because of such lines (2026-12-26)."""
    from ..tools.registry import TOOLS
    return any("_" in w and w in TOOLS for w in re.findall(r"\w+", text))


def _on(ctx) -> bool:
    from .. import environment
    return getattr(ctx, "grant", None) is None and environment.auto_memory()


def _scope(ctx) -> str:
    return memory.own_scope(*memory.space_of(ctx))


def _file(scope: str, role: str) -> Path:
    return memory._dir(scope) / FOLDER / f"{memory.slug(role)}.md"


def _read(scope: str, role: str) -> list[dict]:
    try:
        text = _file(scope, role).read_text(encoding="utf-8")
    except (OSError, ValueError):
        return []
    return [{"text": m[1], "id": m[2], "good": int(m[3]), "bad": int(m[4]), "at": int(m[5]), "by": m[6] or "", "chat": m[7] or "", "role": role}
            for line in text.splitlines() if (m := _ROW.match(line.strip()))]


def _save(scope: str, role: str, rows: list[dict]) -> None:
    memory._open(scope)  # a deleted chat or project gets no new files
    path = _file(scope, role)
    if not rows:
        path.unlink(missing_ok=True)
        return
    memory._write(path, f"# {role}\n\n" + "".join(
        f"- {r['text']} <!-- id={r['id']} good={r['good']} bad={r['bad']} at={int(r['at'])} by={r['by']}{' chat=' + r['chat'] if r.get('chat') else ''} -->\n" for r in rows))


def _worth(r: dict) -> float:
    return (r["good"] + 1) / (r["good"] + r["bad"] + 2)


def _words(text: str) -> set[str]:
    return set(re.findall(r"\w{3,}", text.casefold()))


def add(scope: str, role: str, text: str, by: str = "", chat: str = "") -> str:
    """Saves a lesson; one that says the same as an old one takes its place and keeps its record. '' = not saved."""
    chat = chat if re.fullmatch(r"\w{6,40}", chat or "") else ""  # the task it was learned in: the office groups by it
    text = " ".join(text.replace("<!--", "").replace("-->", "").split())[:400].strip(" *")
    if not scope or not _words(text) or memory.has_secret(text) or _of_app(text):
        return ""
    with _LOCK:
        rows = _read(scope, role)
        mine = _words(text)
        for r in rows:
            other = _words(r["text"])
            if len(mine & other) >= 0.7 * max(len(mine), len(other)):
                r.update(text=text, at=int(time.time()), by=by.replace("--", "-")[:80], chat=chat or r["chat"])
                _save(scope, role, rows)
                return r["id"]
        if len(rows) >= MAX_LESSONS:
            rows.remove(min(rows, key=lambda r: (_worth(r), r["at"])))
        new = {"text": text, "id": uuid.uuid4().hex[:8], "good": 0, "bad": 0, "at": int(time.time()), "by": by.replace("--", "-")[:80], "chat": chat}
        _save(scope, role, [*rows, new])
        return new["id"]


def listing(scope: str) -> list[dict]:
    """Every lesson of a space, the proven ones first (the Memory window)."""
    try:
        files = sorted((memory._dir(scope) / FOLDER).glob("*.md"))
    except (OSError, ValueError):
        return []
    return sorted((r for f in files for r in _read(scope, f.stem)), key=lambda r: (-_worth(r), -r["at"]))


def remove(scope: str, role: str, lesson_id: str) -> bool:
    with _LOCK:
        rows = _read(scope, role)
        left = [r for r in rows if r["id"] != lesson_id]
        if len(left) == len(rows):
            return False
        _save(scope, role, left)
    return True


def for_member(ctx, role: str, task: str, card: dict) -> str:
    """The lessons this part gets: of its role and those for everybody, the ones about its task first (a part of no
    known kind, role SHARED, gets them from every role). Their ids stay on the card, so the end of the part tells what they were worth."""
    if not _on(ctx) or not (scope := _scope(ctx)):
        return ""
    rows = listing(scope) if role == SHARED else [r for k in dict.fromkeys((role, SHARED)) for r in _read(scope, k)]
    rows = [r for r in rows if not _of_app(r["text"])]
    if not rows:
        return ""
    notes = [{"name": "", "description": "", "file": "", "body": r["text"], "updated": r["at"], "row": r} for r in rows]
    near = [n["row"]["id"] for n in memory.ranked(task, notes)]
    rows.sort(key=lambda r: (near.index(r["id"]) if r["id"] in near else len(near), -_worth(r), -r["at"]))
    given, size = [], 0
    for r in rows[:MAX_GIVEN]:
        if size + len(r["text"]) > MAX_CHARS:
            break
        given.append(r)
        size += len(r["text"])
    card["lessons"] = [[r["role"], r["id"]] for r in given]
    return ("\n\n# What agents learned in this project before (use it; the files as they are now win)\n"
            + "\n".join(f"- [{r['id']}] {r['text']}" for r in given)) if given else ""


def take(ctx, role: str, report: str, by: str, card: dict) -> str:
    """The report without its LESSON and OUTDATED lines: the first go to the role's list, the second take a lesson this
    part was given off it."""
    found, old = _LESSON.findall(report or ""), set(_OUTDATED.findall(report or ""))
    if not found and not old:
        return report
    if _on(ctx) and (scope := _scope(ctx)):
        for of, lesson in list(card.get("lessons") or []):
            if lesson in old:
                remove(scope, of, lesson)
                card["lessons"].remove([of, lesson])
        for text in found[:2]:
            try:
                add(scope, role, text, by, memory.space_of(ctx)[1] or "")
            except (OSError, ValueError):
                log.exception("saving a lesson")
    return _OUTDATED.sub("", _LESSON.sub("", report)).rstrip()


# What a shell or a runtime says when the command itself is the trouble, not the program it was to test
_CANNOT_RUN = re.compile(r"is not recognized|command not found|No module named|Cannot find module|No such file or directory|ENOENT|"
                         r"is not installed|cannot find the (?:path|file)|Permission denied|EACCES|UnicodeEncodeError", re.I)


def _error_line(output: str) -> str:
    rows = [x.strip() for x in (output or "").splitlines() if x.strip() and not x.startswith("[")]
    return next((x for x in reversed(rows) if re.search(r"(?i)error|not found|not recognized|cannot|denied", x)), rows[-1] if rows else "")[:140]


def from_steps(ctx, steps: list[dict]) -> None:
    """A command this computer or project could not run, and the one that then did the same job without a file changed in
    between: known from the exit codes, so nobody runs into it again."""
    if not _on(ctx) or not (scope := _scope(ctx)):
        return
    from .checks import ui_text
    failed: list[tuple[str, str]] = []
    for s in steps:
        cmd = " ".join(str(d.get("command") or s.get("title") or "").split()) if (d := s.get("data") or {}) else ""
        if d.get("tool") in ("write_file", "edit_file"):
            failed.clear()
        elif d.get("tool") == "run" and cmd:
            if s.get("status") == "error":
                if _CANNOT_RUN.search(d.get("output") or ""):
                    failed.append((cmd, _error_line(d["output"])))
                continue
            for old, why in failed:
                a, b = _words(old), _words(cmd)
                if old != cmd and len(a & b) >= max(1, 0.5 * len(a)) and len(old) < 200 and len(cmd) < 200:
                    try:
                        add(scope, SHARED, ui_text(ctx.lang, "ai_lesson_command",
                                                   bad=old, why=why, good=cmd), "app", memory.space_of(ctx)[1] or "")
                    except (OSError, ValueError):
                        log.exception("saving a lesson")
            failed = [f for f in failed if not _words(f[0]) & _words(cmd)]


def _judge(scope: str, given: list, good: bool) -> None:
    with _LOCK:
        for role in {g[0] for g in given}:
            ids = {g[1] for g in given if g[0] == role}
            rows = _read(scope, role)
            for r in rows:
                if r["id"] in ids:
                    r["good" if good else "bad"] += 1
            _save(scope, role, [r for r in rows if not (r["bad"] >= 3 and r["bad"] > r["good"])])


_CHANGES = {"write_file", "edit_file", "delete_file"}


def settle(ctx, steps: list[dict], proof: str = "") -> None:
    """At the end of a task that had a team: what each part was really worth. proof: "yes" when the task's own checks
    passed last. A part counts as repaired when the lead changed one of its files after something had failed; the lead
    joining the parts together changes files too, and says nothing against them."""
    try:
        for i, step in enumerate(steps):
            if step.get("kind") != "team":
                continue
            repaired, failed = set(), False
            for s in steps[i + 1:]:
                if s.get("kind") == "team":
                    break
                d = s.get("data") or {}
                if s.get("status") == "error":
                    failed = True
                elif failed and d.get("tool") in _CHANGES and (d.get("path") or (d.get("args") or {}).get("path")):
                    repaired.add(str(d.get("path") or d["args"]["path"]).replace("\\", "/").lstrip("./"))
            for c in (step.get("data") or {}).get("members") or []:
                if c.get("settled") or c.get("resumed") or c.get("state") not in ("done", "error"):
                    continue
                files = {str(f).replace("\\", "/").lstrip("./") for f in c.get("files") or []}
                worth = "error" if c["state"] == "error" else "fixed" if files & repaired else \
                    "verified" if proof == "yes" and files else ""
                c["settled"] = worth or "ok"
                if c.get("mark") and worth in ("fixed", "verified"):
                    modelstats.remark(c["mark"][0], c["mark"][1], c["mark"][2], worth)
                if c.get("lessons") and _on(ctx) and (scope := _scope(ctx)):
                    _judge(scope, c["lessons"], worth in ("", "verified"))
    except Exception:  # noqa: BLE001 - looking back never breaks a finished task
        log.exception("settling a team's work")
