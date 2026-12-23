"""Bringing in what other coding agents know: their memory and instruction files are Markdown, so every agent's notes come
in the same way - found on this computer, or picked by the user as .md files.

    Claude Code   ~/.claude/projects/<folder>/memory/*.md, ~/.claude/CLAUDE.md, CLAUDE.md, CLAUDE.local.md, .claude/rules/
    Codex         ~/.codex/AGENTS.md, ~/.codex/memories(_v2)/, AGENTS.md
    Gemini CLI    ~/.gemini/GEMINI.md, GEMINI.md
    others        Cursor, Windsurf, Copilot, Cline, Roo Code, Continue, Kiro, OpenCode, Junie, Aider

sources() lists what is there, preview() turns the chosen files into notes the user can look at, apply() saves the ones
that were kept. Nothing is changed in the other program's files. Keys and passwords never come along."""
from __future__ import annotations

import re
from pathlib import Path

from . import memory

HOME = Path.home()
MAX_FILE = 400_000
MAX_FILES = 400
MAX_ITEMS = 400
# (agent, title key, folder or file relative to the home folder)
USER_FILES = (
    ("Claude Code", ".claude/CLAUDE.md"), ("Claude Code", ".claude/rules"),
    ("Codex", ".codex/AGENTS.override.md"), ("Codex", ".codex/AGENTS.md"),
    ("Codex", ".codex/memories"), ("Codex", ".codex/memories_v2"),
    ("Gemini CLI", ".gemini/GEMINI.md"),
    ("Windsurf", ".codeium/windsurf/memories/global_rules.md"),
    ("Cline", "Documents/Cline/Rules"), ("Cline", ".cline/rules"), ("Cline", "Cline/Rules"),
    ("Roo Code", ".roo/rules"), ("Continue", ".continue/rules"), ("Kiro", ".kiro/steering"),
    ("OpenCode", ".config/opencode/AGENTS.md"), ("GitHub Copilot", ".copilot/copilot-instructions.md"),
)
# the same, relative to the project's folder
PROJECT_FILES = (
    ("Claude Code", "CLAUDE.md"), ("Claude Code", ".claude/CLAUDE.md"), ("Claude Code", "CLAUDE.local.md"),
    ("Claude Code", ".claude/rules"), ("Codex", "AGENTS.override.md"), ("Codex", "AGENTS.md"),
    ("Gemini CLI", "GEMINI.md"), ("Cursor", ".cursor/rules"), ("Cursor", ".cursorrules"),
    ("Windsurf", ".windsurf/rules"), ("Windsurf", ".windsurfrules"),
    ("GitHub Copilot", ".github/copilot-instructions.md"), ("GitHub Copilot", ".github/instructions"),
    ("Cline", ".clinerules"), ("Cline", ".cline/rules"), ("Cline", "memory-bank"), ("Roo Code", ".roo/rules"),
    ("Continue", ".continue/rules"), ("Kiro", ".kiro/steering"), ("Junie", ".junie/guidelines.md"), ("Aider", "CONVENTIONS.md"),
)
TEXT = (".md", ".mdc", ".markdown", ".txt")


def _files(p: Path) -> list[Path]:
    try:
        if p.is_file():
            return [p]
        if p.is_dir():
            return sorted(f for f in p.rglob("*") if f.is_file() and f.suffix.lower() in TEXT and ".trash" not in f.parts)[:MAX_FILES]
    except OSError:
        pass
    return []


def _claude_name(folder: Path) -> str:
    """The name Claude Code gives a folder in ~/.claude/projects: every sign that is no letter or digit is a dash."""
    return re.sub(r"[^A-Za-z0-9]", "-", str(folder))


def _all(root: Path) -> dict[str, dict]:
    """id -> source. The ids are made here, so a request can only name a place on this list, never a path."""
    out: dict[str, dict] = {}

    def add(sid: str, agent: str, where: str, path: Path, label: str) -> None:
        if files := _files(path):
            newest = max((f.stat().st_mtime for f in files), default=0)
            out[sid] = {"id": sid, "agent": agent, "where": where, "label": label, "path": str(path), "files": len(files),
                        "updated": newest}
    for i, (agent, rel) in enumerate(PROJECT_FILES):
        add(f"p{i}", agent, "project", root / rel, rel)
    mine = _claude_name(root).casefold()
    base = HOME / ".claude" / "projects"
    if base.is_dir():
        for d in sorted(base.iterdir()):
            if (d / "memory").is_dir():
                same = d.name.casefold() == mine
                add(f"c-{d.name}", "Claude Code", "project" if same else "other", d / "memory", d.name)
    # notes that older versions of this app kept for every chat: the user takes them where they belong
    add("old", "AI IQ 300", "user", memory.MEM_DIR / "global", "data/memory/global")
    for i, (agent, rel) in enumerate(USER_FILES):
        add(f"u{i}", agent, "user", HOME / rel, "~/" + rel)
    return out


def sources(root: Path) -> list[dict]:
    order = {"project": 0, "user": 1, "other": 2}
    return sorted(_all(root).values(), key=lambda s: (order[s["where"]], -s["updated"]))


# --- Markdown -> notes ------------------------------------------------------------------------------------------------
def _sections(text: str) -> list[tuple[str, str]]:
    """(heading, text) at the document's top headings; a # inside a code block is no heading."""
    lines, fence = text.splitlines(), False
    marks: list[tuple[int, int, str]] = []
    for i, ln in enumerate(lines):
        if ln.lstrip().startswith(("```", "~~~")):
            fence = not fence
        elif not fence and (m := re.match(r"(#{1,3})\s+(\S.*)$", ln)):
            name = m[2].rstrip()
            marks.append((i, len(m[1]), name.rstrip("#").rstrip() or name[0]))
    if not marks:
        return [("", text)]
    # a single title on top is the document's name: its parts are the level below
    top = min(lv for _, lv, _ in marks)
    if sum(lv == top for _, lv, _ in marks) == 1 and any(lv > top for _, lv, _ in marks):
        top = min(lv for _, lv, _ in marks if lv > top)
    cuts = [m for m in marks if m[1] <= top]
    out = [("", "\n".join(lines[:cuts[0][0]]))]
    for (i, _, name), nxt in zip(cuts, [c[0] for c in cuts[1:]] + [len(lines)], strict=True):
        out.append((name, "\n".join(lines[i + 1:nxt])))
    return [(h, t.strip()) for h, t in out if t.strip()]


def _pieces(text: str) -> list[str]:
    """A text longer than a note holds, cut between paragraphs."""
    if len(text) <= memory.MAX_BODY:
        return [text]
    out, cur = [], ""
    for para in re.split(r"\n\s*\n", text):
        while len(para) > memory.MAX_BODY:
            out, para = [*out, *([cur] if cur else []), para[:memory.MAX_BODY]], para[memory.MAX_BODY:]
            cur = ""
        if cur and len(cur) + len(para) + 2 > memory.MAX_BODY:
            out, cur = [*out, cur], para
        else:
            cur = f"{cur}\n\n{para}" if cur else para
    return [*out, cur] if cur.strip() else out


def _title(stem: str) -> str:
    return " ".join(re.sub(r"[-_]+", " ", stem).split()) or "note"


def parse(name: str, text: str, agent: str, lines: dict[str, str] | None = None) -> list[dict]:
    """The notes of one Markdown file. lines: what the index said about each file (file name -> text)."""
    p = Path(name.replace("\\", "/"))
    meta, body = memory.head_fields(text.replace("\r\n", "\n"))
    end = body.rfind("-->") + 3  # nothing after the last end mark is a comment: thousands of open ones are not searched
    body = (re.sub(r"<!--.*?-->", "", body[:end], flags=re.S) + body[end:] if end > 2 else body).strip()
    if not body:
        return []
    rules = p.stem.upper() in ("CLAUDE", "CLAUDE.LOCAL", "AGENTS", "AGENTS.OVERRIDE", "GEMINI") or "rule" in name.lower() or "instruction" in name.lower()
    if p.name == memory.INDEX and "](" in body:
        # an index: its entries describe the note files; what stands there without a file is a note itself
        rest = [ln for ln in body.splitlines() if not re.match(r"\s*[-*]\s*\[[^\]]*\]\([^)]+\.md\)", ln)]
        body = "\n".join(rest).strip()
        if not re.sub(r"(?m)^#.*$", "", body).strip():
            return []
    typ = meta.get("type") if meta.get("type") in memory.TYPES else "feedback" if rules else "project"
    if "name" in meta and ("type" in meta or "description" in meta):
        rows = [(meta["name"] if " " in meta["name"] else _title(meta["name"]), body)]
    elif meta:  # a rule file with a header of its own (Cursor .mdc: description, globs)
        rows = [(_title(p.stem), body)]
    else:
        rows = [(h or _title(p.stem), t) for h, t in _sections(body)]
    out = []
    for title, part in rows:
        title = re.sub(r"[*_`]+", "", title).strip()[:110]
        pieces = _pieces(part)
        for k, piece in enumerate(pieces):
            clean, hidden = memory.hide_secrets(piece)
            desc = (meta.get("description") if len(rows) == 1 else "") or (lines or {}).get(p.name, "") or memory.one_line(piece)
            out.append({"name": title + (f" ({k + 1}/{len(pieces)})" if len(pieces) > 1 else ""), "type": typ,
                        "description": memory.hide_secrets(desc)[0][:300], "body": clean, "hidden": hidden, "source": agent, "from": p.name})
    return out


def _index_lines(text: str) -> dict[str, str]:
    return {Path(m[1]).name: m[2].strip() for m in re.finditer(r"(?m)^[^\S\n]*[-*]\s*\[[^\]]*\]\(([^)]+\.md)\)[^\S\n]*[—–:-]*[^\S\n]*(.*)$", text)}


def _read(p: Path) -> str:
    try:
        return p.read_text(encoding="utf-8-sig", errors="replace") if p.stat().st_size <= MAX_FILE else ""
    except OSError:
        return ""


def preview(root: Path, ids: list[str], files: list[dict], known: list[dict]) -> dict:
    """{items, skipped}: the notes of the chosen places and files. An item that is here already says so."""
    batches: list[tuple[str, list[tuple[str, str]]]] = []
    places = _all(root)
    for i in ids[:60]:
        if s := places.get(str(i)):
            base = Path(s["path"])
            batches.append((s["agent"], [(f.relative_to(base).as_posix() if f != base else f.name, _read(f)) for f in _files(base)]))
    if files:
        picked = [(str(f.get("name") or "note.md")[:200], str(f.get("text") or "")) for f in files[:MAX_FILES]]
        batches.append(("Markdown", [(n, t if len(t) <= MAX_FILE else "") for n, t in picked if Path(n).suffix.lower() in TEXT]))
    bodies = {" ".join(n["body"].split()) for n in known}
    names = {n["name"].casefold() for n in known}
    items, skipped, seen = [], [], set()
    for agent, texts in batches:
        lines: dict[str, str] = {}
        for n, t in texts:
            if Path(n).name == memory.INDEX:
                lines |= _index_lines(t)
        for n, t in texts:
            if not t.strip():
                skipped.append(n)
                continue
            for it in parse(n, t, agent, lines):
                flat = " ".join(it["body"].split())
                if flat in seen:
                    continue  # the same file reached by two ways
                seen.add(flat)
                it["state"] = "same" if flat in bodies else "update" if it["name"].casefold() in names else "new"
                it["key"] = len(items)
                items.append(it)
    if len(items) > MAX_ITEMS:
        skipped.append(f"+{len(items) - MAX_ITEMS}")
    return {"items": items[:MAX_ITEMS], "skipped": skipped[:50]}


def apply(items: list[dict], scope: str) -> dict:
    """Saves the notes the user kept. {saved, failed: [{name, why}]}"""
    saved, failed, used = 0, [], set()
    for it in reversed(items[:MAX_ITEMS]):  # the newest note is listed first: the first one of the list is saved last
        name, body = str(it.get("name") or ""), memory.hide_secrets(str(it.get("body") or ""))[0]
        base, k = name, 2
        while name.casefold() in used:  # two sections with one heading ("Notes") are two notes
            name, k = f"{base} ({k})", k + 1
        used.add(name.casefold())
        try:
            memory.save(name, body, memory.hide_secrets(str(it.get("description") or ""))[0], str(it.get("type") or ""), scope,
                        by="user", source=str(it.get("source") or "")[:40])
            saved += 1
        except (ValueError, OSError) as e:
            failed.append({"name": base, "why": str(e)[:200]})
    return {"saved": saved, "failed": failed}
