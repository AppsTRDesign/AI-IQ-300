"""Task-owned shell scratch. Never recursively remove a directory supplied by a caller."""
import os
import re
import tempfile
from pathlib import Path


def identity(path):
    st = path.lstat()
    return st.st_dev, st.st_ino, st.st_ctime_ns, st.st_size


def directory(ctx):
    if not getattr(ctx, "scratch", None):
        parent = (ctx.session_dir or ctx.root / ".aiiq") / "scripts"
        parent.mkdir(parents=True, exist_ok=True)
        path = Path(tempfile.mkdtemp(prefix="task-", dir=parent)).resolve()
        from ..policy import SCRATCH
        SCRATCH.add(path)
        ctx.scratch = {"path": str(path), "owner": ctx.run_id, "id": identity(path)[:2], "files": {}}
    path = Path(ctx.scratch["path"])
    if path.resolve() != path or identity(path)[:2] != ctx.scratch["id"] or ctx.scratch["owner"] != ctx.run_id:
        raise PermissionError("Task temp directory changed")
    return path


def holds(ctx, target) -> bool:
    """A file in this task's temporary folder: gone when the task ends, so no result to list or to open later."""
    where = (getattr(ctx, "scratch", None) or {}).get("path")
    if str(target).replace("\\", "/").removeprefix(str(ctx.root).replace("\\", "/")).lstrip("/").startswith(".tmp/"):
        return True  # the project's own place for trying things out: emptied when the task ends (runstate.clear_tries)
    try:
        return bool(where) and (Path(ctx.root) / str(target)).resolve().is_relative_to(Path(where).resolve())
    except (OSError, ValueError):
        return False


def own(ctx, target: Path) -> Path | None:
    """A file in the temporary folder this task's commands get as TEMP and AIIQ_TASK_TEMP. The commands show that path, so the models write
    their trial scripts there: the write rule allowed it, the path check before it said "Path escapes workspace" every time
    (2026-12-25). A folder of an earlier task of this chat, gone by now, means the one of this task."""
    if getattr(ctx, "scratch", None):
        mine = Path(ctx.scratch["path"])
        if target == mine or mine in target.parents:
            return target
    if not getattr(ctx, "session_dir", None):
        return None
    parent = (Path(ctx.session_dir) / "scripts").resolve()
    if parent not in target.parents:
        return None
    first, *rest = target.relative_to(parent).parts
    if not first.startswith("task-") or not rest:
        return None
    from ..policy import SCRATCH
    return target if parent / first in SCRATCH and target.parent.is_dir() else directory(ctx).joinpath(*rest)


def trial(ctx, rel: str, target: Path) -> Path | None:
    """A trial file a model puts into the computer's temp folder (/tmp/fixhash.php): commands of this task have a temp folder of
    their own, and the file tools now mean the same one. Before, the write was turned away as "outside the workspace" although
    the command that wanted the file would have looked for it there. None: another place."""
    if os.name != "nt":
        return None  # there /tmp in a command is the computer's own
    temp = Path(tempfile.gettempdir()).resolve()
    if temp not in target.parents:
        return None
    inside = target.relative_to(temp)
    if not str(rel).replace("\\", "/").startswith("/tmp/") and (temp / inside.parts[0]).exists():
        return None  # a folder that is really there belongs to somebody
    return directory(ctx) / inside


def script(ctx, content, suffix, encoding):
    parent = directory(ctx)
    with tempfile.NamedTemporaryFile(mode="w", dir=parent, suffix=suffix, encoding=encoding,
                                     newline="\n", delete=False) as f:
        f.write(content)
    path = Path(f.name)
    ctx.scratch["files"][path.name] = identity(path)
    return path


def cleanup(ctx):
    """Delete only our own unchanged script files. Leave foreign/replaced entries alone."""
    if not getattr(ctx, "scratch", None):
        return
    try:
        parent = directory(ctx)
        for name, stamp in ctx.scratch["files"].items():
            path = parent / name
            try:
                if path.parent == parent and path.is_file() and not path.is_symlink() and identity(path) == stamp:
                    path.unlink()
            except OSError:
                continue
        parent.rmdir()  # only if empty
    except OSError:
        pass


def unsafe_cleanup(command):
    # A model often invents a shared C:\temp_wrap and then recursively cleans it.
    # Restrict that destructive shorthand; never rewrite or execute an altered command. TEMP, TMP and /tmp are the task's own folder here.
    return bool(re.search(
        r"""(?ix)(?:^|[;&|\n])\s*(?:remove-item|rmdir|rd|rm|del|erase)\b[^;&|\n]*?"""
        r"""(?<![\w./\\])(?:[a-z]:[\\/](?:temp|tmp)(?:[_-][\w.-]+)?)"""
        r"""(?=[\\/'"\s*]|$)""", command or ""))
