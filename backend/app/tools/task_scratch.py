"""Task-owned shell scratch. Never recursively remove a directory supplied by a caller."""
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
        ctx.scratch = {"path": str(path), "owner": ctx.run_id, "id": identity(path)[:2], "files": {}}
    path = Path(ctx.scratch["path"])
    if path.resolve() != path or identity(path)[:2] != ctx.scratch["id"] or ctx.scratch["owner"] != ctx.run_id:
        raise PermissionError("Task temp directory changed")
    return path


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
    # Restrict that destructive shorthand; never rewrite or execute an altered command.
    return bool(re.search(
        r"""(?ix)(?:^|[;&|\n])\s*(?:remove-item|rmdir|rd|rm|del|erase)\b[^;&|\n]*?"""
        r"""(?<![\w./\\])(?:[a-z]:[\\/](?:temp|tmp)(?:[_-][\w.-]+)?|/tmp|%temp%|\$env:temp|\$tmpdir)"""
        r"""(?=[\\/'"\s*]|$)""", command or ""))
