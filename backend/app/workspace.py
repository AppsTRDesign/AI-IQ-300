"""Projects, per-session workspace folders, PROJECT_STATE.md and git time machine."""
from __future__ import annotations

import asyncio
import os
import re
import shutil
import time
import uuid
from pathlib import Path

from . import db
from .config import WORKSPACE_DIR
from .sessions import CHAT_DIR, SESSION
from .errors import AppError

IGNORED = {".git", "node_modules", ".venv", "__pycache__", ".aiiq", SESSION, "dist", "vendor", ".pytest_cache", ".mypy_cache",
           ".ruff_cache",
           # what build tools make: 25 of the 60 lines a model got of a Flutter project were these (2026-12-26)
           ".dart_tool", ".gradle", ".idea", ".kotlin", ".cxx", "Pods", ".next", ".nuxt", ".expo", ".flutter-plugins-dependencies", ".metadata"}
MADE = {"build": ("pubspec.yaml", "build.gradle", "build.gradle.kts", "package.json", "CMakeLists.txt", "setup.py", "pyproject.toml"),
        "target": ("Cargo.toml", "pom.xml"), "bin": ("*.csproj",), "obj": ("*.csproj",)}  # a folder of that name beside its build file


def build_output(parent: Path | str, name: str) -> bool:
    """A folder a build tool fills, by its name beside its build file (bin/obj next to a .csproj): no one's own work,
    never judged, listed or counted as a change (dotnet's obj/ was "46 files changed" and an empty marker file
    turned a passing run into "Tool failed", 2026-12-27)."""
    return name in MADE and any(any(Path(parent).glob(f)) for f in MADE[name])


# Projects created without choosing a folder live next to the chats.
PROJECTS_DIR = CHAT_DIR / "projects"


def slugify(name: str) -> str:
    s = re.sub(r"[^\w\-]+", "-", name.strip(), flags=re.UNICODE).strip("-")
    return s[:60] or "project"


def create_project(name: str, folder: str | None = None) -> dict:
    """A chosen local folder becomes the project root (outputs are written there);
    otherwise a new folder is created under chat/projects/."""
    pid = uuid.uuid4().hex[:10]
    if folder:
        path = Path(folder).expanduser().resolve()
        if not path.is_dir():
            raise AppError("folder_not_found", f"Folder not found: {folder}")
        if path == Path.home().resolve() or path == Path(path.anchor):
            raise AppError("folder_too_broad", "The home folder or a drive root cannot be a project folder")
    else:
        path = PROJECTS_DIR / f"{slugify(name)}-{pid[:4]}"
        path.mkdir(parents=True, exist_ok=True)
    db.execute("INSERT INTO projects(id,name,path,created) VALUES(?,?,?,?)", (pid, name, str(path), time.time()))
    return {"id": pid, "name": name, "path": str(path)}


def get_project(project_id: str | None) -> dict | None:
    if not project_id:
        return None
    rows = db.query("SELECT * FROM projects WHERE id=?", (project_id,))
    return rows[0] if rows else None


def session_root(session: dict | None = None, project_id: str | None = None) -> Path:
    """Project chats work in the project folder; a chat without a project works in its own folder chat/<chat id>
    (its record is the hidden .session inside), so one chat never sees another chat's files or the project folders."""
    proj = get_project((session or {}).get("project_id") or project_id)
    if proj:
        return Path(proj["path"])
    if sid := (session or {}).get("id"):
        root = CHATS_DIR / re.sub(r"[^\w-]", "", str(sid))
        root.mkdir(parents=True, exist_ok=True)
        return root
    return CHATS_DIR / "_new"  # before the chat exists: no folder yet (the file view says so)


CHATS_DIR = CHAT_DIR


def migrate_layout() -> list[str]:
    """Once, at start: the old layout (workspace/chats/<id> + chat/<id>-session, workspace/<project>) moves into
    chat/<id>/ (+ .session) and chat/projects/; project paths in the database follow. Nothing is deleted: a name
    that already exists at the target stays where it was. workspace/ is removed when it is empty."""
    moved: list[str] = []

    def move(src: Path, dst: Path) -> None:
        if not src.exists():
            return
        if not dst.exists():
            dst.parent.mkdir(parents=True, exist_ok=True)
            try:
                shutil.move(str(src), str(dst))
                moved.append(f"{src} -> {dst}")
            except OSError:
                pass
            return
        if src.is_dir() and dst.is_dir():  # merge folder contents
            for c in list(src.iterdir()):
                move(c, dst / c.name)
            try:
                src.rmdir()
            except OSError:
                pass

    for old in CHAT_DIR.glob("*-session"):
        sid = old.name[:-len("-session")]
        if re.fullmatch(r"[0-9a-f]{6,32}", sid) and old.is_dir():
            move(old, CHAT_DIR / sid / SESSION)
    old_chats = WORKSPACE_DIR / "chats"
    if old_chats.is_dir():
        for d in old_chats.iterdir():
            if d.is_dir() and re.fullmatch(r"[0-9a-f]{6,32}", d.name):
                move(d, CHAT_DIR / d.name)
        _drop_empty(old_chats / "_new")
        _drop_empty(old_chats)
    if WORKSPACE_DIR.is_dir():
        for d in WORKSPACE_DIR.iterdir():
            if not d.is_dir():
                continue
            target = PROJECTS_DIR / d.name
            rows = db.query("SELECT id, path FROM projects")
            move(d, target)
            if target.exists() and not d.exists():
                for r in rows:
                    try:
                        if Path(r["path"]).resolve() == d.resolve():
                            db.execute("UPDATE projects SET path=? WHERE id=?", (str(target), r["id"]))
                    except OSError:
                        pass
        _drop_empty(WORKSPACE_DIR, ignore=(".gitkeep",))
    return moved


def _drop_empty(d: Path, ignore: tuple = ()) -> None:
    try:
        if d.is_dir() and all(c.name in ignore for c in d.iterdir()):
            for c in d.iterdir():
                c.unlink()
            d.rmdir()
    except OSError:
        pass


def remove_chat_root(sid: str) -> None:
    """Deleting a chat without a project also deletes its working folder."""
    root = CHATS_DIR / re.sub(r"[^\w-]", "", str(sid))
    if sid and root.parent == CHATS_DIR and root.is_dir() and root != PROJECTS_DIR:
        from .config import rmtree_long
        rmtree_long(root)


def tree(root: Path, max_entries: int = 2000) -> list[dict]:
    out: list[dict] = []

    def walk(d: Path, depth: int) -> None:
        if len(out) >= max_entries or depth > 8:
            return
        try:
            entries = sorted(d.iterdir(), key=lambda p: (p.is_file(), p.name.lower()))
        except OSError:
            return
        for p in entries:
            if p.name in IGNORED:
                continue
            out.append({"path": p.relative_to(root).as_posix(), "dir": p.is_dir()})
            if p.is_dir():
                walk(p, depth + 1)

    walk(root, 0)
    return out


def list_dirs(path: str | None) -> dict:
    """Folder browser for the project dialog. Empty path lists drives (Windows) or '/'."""
    import os
    import string
    if not path:
        if os.name == "nt":
            drives = [f"{d}:\\" for d in string.ascii_uppercase if Path(f"{d}:\\").exists()]
            return {"path": "", "parent": None, "dirs": [{"name": d, "path": d} for d in drives],
                    "home": str(Path.home())}
        path = "/"
    p = Path(path).expanduser().resolve()
    try:
        dirs = sorted((c for c in p.iterdir() if c.is_dir() and not c.name.startswith((".", "$"))),
                      key=lambda c: c.name.lower())
    except OSError as e:
        raise ValueError(str(e))
    parent = None if p.parent == p else str(p.parent)
    if os.name == "nt" and p.parent == p:
        parent = ""
    return {"path": str(p), "parent": parent, "dirs": [{"name": c.name, "path": str(c)} for c in dirs[:500]],
            "home": str(Path.home())}


def summarize_tree(root: Path, limit: int = 150) -> str:
    """The working folder for the prompt. Entries are chosen shallow-first (the root's files and folders always
    fit before a deep package fills the limit) and each folder lists its own files before its subfolders: with
    folders first, the root's ISSUE.md / pytest.ini came last, indented under "📁 tests", and a model read
    tests/ISSUE.md, tests/QUESTIONS.md, tests/pytest.ini - three failed calls - while tests/test_erp.py was cut
    by the limit (benchmark 2026-12-10, l6_large_repo)."""
    chosen: dict[Path, bool] = {}
    level = [root]
    for _depth in range(9):
        nxt = []
        for d in level:
            try:
                entries = sorted(d.iterdir(), key=lambda p: (p.is_dir(), p.name.lower()))
            except OSError:
                continue
            for p in entries:
                if p.name in IGNORED or p.name in (".tmp", ".doc-sources") or len(chosen) >= limit or p.name in MADE and any(any(d.glob(f)) for f in MADE[p.name]):
                    continue
                chosen[p] = p.is_dir()
                if chosen[p]:
                    nxt.append(p)
        if not nxt or len(chosen) >= limit:
            break
        level = nxt
    lines: list[str] = []

    def emit(d: Path) -> None:
        kids = sorted((p for p in chosen if p.parent == d), key=lambda p: (chosen[p], p.name.lower()))
        for p in kids:
            lines.append(("📁 " if chosen[p] else "   ") + p.relative_to(root).as_posix())
            if chosen[p]:
                emit(p)
    emit(root)
    return "\n".join(lines) or "(empty)"


def write_state(state: Path, root: Path, name: str, last: str, files: list[str], commands: list[str],
                status: str = "ok") -> None:
    """state: the PROJECT_STATE.md file (kept in the chat's session folder); root: the working folder."""
    history = ""
    if state.exists():
        old = state.read_text(encoding="utf-8", errors="replace")
        # Section names are language-neutral English (the file goes into the system prompt, which is English);
        # the Turkish names of older files are still read.
        m = re.search(r"## (?:History|Geçmiş)\n(.*)", old, re.S)
        history = m.group(1) if m else ""
        # Files from earlier turns stay listed, so "continue" knows everything the task already produced.
        prev = re.search(r"## (?:Changed files|Değişen Dosyalar)\n(.*?)\n\n", old, re.S)
        earlier = re.findall(r"^- `([^`]+)`", prev.group(1), re.M) if prev else []
        files = list(dict.fromkeys(earlier + list(files)))
    stamp = time.strftime("%Y-%m-%d %H:%M")
    entry = f"- {stamp} [{status}] {last[:200]}\n"
    # Each file once, and a file not on disk any more marked as deleted (it was listed twice, as if it existed).
    files = list(dict.fromkeys(str(f).replace("\\", "/") for f in files))

    def row(f: str) -> str:
        p = Path(f) if Path(f).is_absolute() else root / f
        return f"- `{f}`" + ("" if p.exists() else " (deleted)") + "\n"
    body = (f"# {name} - PROJECT_STATE.md\n\n## Current state\n- **Date:** {stamp}\n- **Last task:** {last}\n"
            f"- **Status:** {status}\n\n## Changed files\n" + "".join(row(f) for f in files[-50:])
            + "\n## Commands run\n" + "".join(f"- `{c[:160]}`\n" for c in commands[-30:])
            + "\n## File tree\n```\n" + summarize_tree(root, 80) + "\n```\n\n## History\n"
            + entry + "".join(history.splitlines(keepends=True)[:200]))
    state.write_text(body, encoding="utf-8")


async def _git(root: Path, *args: str) -> tuple[int, str]:
    if not shutil.which("git"):
        return 127, "git not installed"
    p = await asyncio.create_subprocess_exec("git", *args, cwd=str(root), stdout=asyncio.subprocess.PIPE,
                                             stderr=asyncio.subprocess.STDOUT)
    out, _ = await p.communicate()
    return p.returncode or 0, out.decode(errors="replace")


async def git_snapshot(root: Path, message: str) -> str | None:
    """Commit everything in a project folder. Never in the user's home, and never into a git repository
    the user already owns (only repos this app initialised, marked by .aiiq/git_owned)."""
    marker = root / ".aiiq" / "git_owned"
    if root.resolve() == Path.home().resolve():
        return None
    if (root / ".git").exists() and not marker.exists():
        return None
    if not (root / ".git").exists():
        await _git(root, "init", "-q")
        marker.parent.mkdir(parents=True, exist_ok=True)
        marker.write_text("1", encoding="utf-8")
        (root / ".gitignore").exists() or (root / ".gitignore").write_text(
            "node_modules/\n.venv/\n__pycache__/\n.aiiq/\n", encoding="utf-8")
    await _git(root, "add", "-A")
    code, _ = await _git(root, "-c", "user.name=AI IQ 300", "-c", "user.email=aiiq@localhost",
                         "commit", "-q", "-m", message[:200])
    if code != 0:
        return None
    _, sha = await _git(root, "rev-parse", "--short", "HEAD")
    return sha.strip()


async def git_history(root: Path, limit: int = 50) -> list[dict]:
    code, out = await _git(root, "log", f"-{limit}", "--pretty=format:%h|%ct|%s")
    if code != 0:
        return []
    return [dict(zip(("sha", "ts", "message"), l.split("|", 2))) for l in out.splitlines() if l.count("|") >= 2]


async def git_rollback(root: Path, sha: str) -> str | None:
    """Restore the tree to a snapshot as a NEW commit, so the rollback itself can be undone."""
    if not re.fullmatch(r"[0-9a-f]{4,40}", sha):
        raise ValueError("invalid sha")
    code, out = await _git(root, "restore", f"--source={sha}", "--staged", "--worktree", "--", ".")
    if code != 0:
        raise RuntimeError(out)
    return await git_snapshot(root, f"rollback to {sha}")


OUTPUT_EXTS = {".png", ".jpg", ".jpeg", ".gif", ".webp", ".svg", ".bmp", ".ico", ".html", ".htm",
               ".mp3", ".wav", ".ogg", ".m4a", ".flac", ".mp4", ".webm", ".mov", ".mkv"}  # media gets a player card


def output_files(root: Path) -> dict[str, float]:
    """Images, web pages, audio and video in root with their mtimes (bounded walk, dependency folders skipped).
    Taken before and after a task: the difference is what the task produced, also files written by scripts."""
    found: dict[str, float] = {}
    seen = 0

    def walk(d: Path, depth: int) -> None:
        nonlocal seen
        if depth > 5 or seen > 4000:
            return
        try:
            entries = list(d.iterdir())
        except OSError:
            return
        for p in entries:
            seen += 1
            if p.name in IGNORED or p.name.startswith("."):
                continue
            try:
                if p.is_dir():
                    walk(p, depth + 1)
                elif p.suffix.lower() in OUTPUT_EXTS:
                    found[p.relative_to(root).as_posix()] = p.stat().st_mtime
            except OSError:
                continue

    if root.is_dir():
        walk(root, 0)
    return found


def stamps(root: Path) -> dict[str, tuple[int, int]]:
    """Size and time of every file of a folder (bounded walk; hidden and dependency folders are left out): two of these
    tell what a command has made."""
    found: dict[str, tuple[int, int]] = {}
    for d, dirs, files in os.walk(root):
        dirs[:] = [x for x in dirs if x not in IGNORED and not x.startswith(".")]
        for name in files:
            if name.startswith((".", "~$")) or name.endswith(("-shm", "-wal", "-journal")):  # an open database's side files are nobody's result
                continue
            p = Path(d) / name
            try:
                st = p.stat()
            except OSError:
                continue
            found[p.relative_to(root).as_posix()] = (st.st_size, st.st_mtime_ns)
        if len(found) > 6000:
            break
    return found


def files_since(root: Path, exts: tuple[str, ...], since: float, names: set[str] | None = None) -> list[str]:
    """Files with one of `exts` (() = any file; or, with `names`, of those base names) written at/after `since` (bounded walk).
    The proof a task really produced the PDF/Excel/... it was asked for."""
    found: list[str] = []
    seen = 0
    low = {n.lower() for n in names or ()}

    def walk(d: Path, depth: int, hidden: bool) -> None:
        nonlocal seen
        if depth > 5 or seen > 6000 or len(found) > 20:
            return
        try:
            entries = list(d.iterdir())
        except OSError:
            return
        for p in entries:
            seen += 1
            if p.name in IGNORED or (p.name.startswith(".") and not (hidden and p.is_dir())):
                continue
            try:
                if p.is_dir():
                    walk(p, depth + 1, hidden)
                elif (p.name.lower() in low if low else not exts or p.suffix.lower() in exts) and p.stat().st_mtime >= since:
                    found.append(p.relative_to(root).as_posix())
            except OSError:
                continue

    if root.is_dir():
        walk(root, 0, False)
        if not found:
            # A file the task really made in a dot folder (.doc-sources/X.pdf) is still made: without this second
            # look the app said "PDF NOT created" for a PDF that was on disk (2026-12-09).
            seen = 0
            walk(root, 0, True)
    return found


# One icon in all the sizes a phone wants: nine Flutter logos stood under a finished app as its results (2026-12-25)
ICON_SET = re.compile(r"(?:^|/)(?:mipmap-[\w-]+|drawable-\w*dpi[\w-]*|[\w ]+\.(?:appiconset|imageset)|web/icons)/|(?:^|/)web/favicon\.png$|(?:^|/)windows/runner/resources/", re.I)


def new_outputs(before: dict[str, float], root: Path, limit: int = 12) -> list[str]:
    """Files created or changed since the `before` snapshot, newest first."""
    after = output_files(root)
    changed = [p for _, p in sorted(((m, p) for p, m in after.items() if before.get(p) != m), reverse=True)]
    icons = [p for p in changed if ICON_SET.search(p)]
    # Gradle's own reports and the page Flutter puts beside every app (web/index.html, its loader) are nothing to look at
    changed = [p for p in changed if not re.search(r"(?:^|/)build/reports/", p) and not (p.endswith("web/index.html") and (root / p).parent.parent.joinpath("pubspec.yaml").is_file())]
    rest = [p for p in changed if p not in icons]
    if not rest and icons:  # an icon was the task: its largest size
        rest = [max(icons, key=lambda p: (root / p).stat().st_size if (root / p).is_file() else 0)]
    return rest[:limit]


# --- project memory ----------------------------------------------------------------------------------------
# Lasting rules of a project ("use Tailwind", "answer in English", "PHP 8.2, no frameworks") live in AIIQ.md at the
# project root: visible, editable in any editor and versioned with the project. Every chat of the project gets them.
RULES_FILE = "AIIQ.md"
RULES_MAX = 6000


def rules_path(project: dict) -> Path:
    return Path(project["path"]) / RULES_FILE


def read_rules(project: dict | None) -> str:
    if not project:
        return ""
    try:
        return rules_path(project).read_text(encoding="utf-8", errors="replace")[:RULES_MAX]
    except OSError:
        return ""


def write_rules(project: dict, text: str) -> None:
    p = rules_path(project)
    text = text.strip()
    if not text:
        p.unlink(missing_ok=True)
        return
    p.write_text(text[:RULES_MAX] + "\n", encoding="utf-8")


def read_folder_rules(folder) -> str:
    """AIIQ.md of any working folder (a chat without a project has its own)."""
    try:
        return (Path(folder) / RULES_FILE).read_text(encoding="utf-8", errors="replace")[:RULES_MAX] if folder else ""
    except OSError:
        return ""


def write_folder_rules(folder, text: str) -> Path:
    p = Path(folder) / RULES_FILE
    text = text.strip()
    if not text:
        p.unlink(missing_ok=True)
        return p
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text[:RULES_MAX] + "\n", encoding="utf-8")
    return p




def add_rule(text: str, rule: str, heading: str = "") -> str:
    """Append one bullet, skipping exact duplicates; a fresh file gets the heading (in the user's language)."""
    rule = " ".join(rule.split()).lstrip("-* ").strip()
    lines = text.strip().splitlines()
    if any(l.lstrip("-* ").strip().lower() == rule.lower() for l in lines):
        return text
    head = [heading, ""] if heading and not lines else []
    return "\n".join(head + lines + [f"- {rule}"]) + "\n"
