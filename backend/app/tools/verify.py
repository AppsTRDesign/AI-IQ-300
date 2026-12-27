"""Checks that files really are what their name says: an .mp4 that is a 1 KB text file, an empty PDF, a .docx that
is not a zip, an image Pillow cannot open, JSON that does not parse. Used after commands (files they created or
changed) and before write_file (text into a binary format is never a real file)."""
from __future__ import annotations

import asyncio
import json
import os
import shutil
import time
import uuid
import zipfile
from pathlib import Path

MEDIA = {".mp4", ".m4v", ".mkv", ".webm", ".mov", ".avi", ".flv", ".wmv", ".mpg", ".mpeg",
         ".mp3", ".wav", ".m4a", ".aac", ".ogg", ".oga", ".opus", ".flac", ".wma"}
IMAGES = {".png", ".jpg", ".jpeg", ".gif", ".webp", ".bmp", ".tif", ".tiff", ".ico", ".avif"}
ZIPS = {".zip", ".docx", ".xlsx", ".pptx", ".odt", ".ods", ".odp", ".epub", ".jar", ".apk", ".whl", ".xlsm"}
OTHER_BINARY = {".pdf", ".exe", ".dll", ".so", ".dylib", ".bin", ".7z", ".rar", ".gz", ".tgz", ".bz2", ".xz",
                ".doc", ".xls", ".ppt", ".psd", ".ttf", ".otf", ".woff", ".woff2", ".sqlite", ".db", ".pyc", ".class",
                ".wasm", ".heic", ".mid", ".midi"}
BINARY = MEDIA | IMAGES | ZIPS | OTHER_BINARY
SKIP_DIRS = {".git", "node_modules", ".venv", "venv", "__pycache__", ".aiiq", ".doc-sources", "dist", "build", ".next"}

# How each binary format is really produced (told to a model that tried to write one as text).
MAKERS = {
    "media": "run ffmpeg / yt-dlp (or a Python library) to produce it",
    "image": "a picture for a page: an .svg file you draw; a photo: stock_photo (real photos, saved into the folder you name, several in one call); "
             "a new picture: generate_image; a chart or drawing: run (shell=python, Pillow/matplotlib)",
    "office": "make_doc (pdf, docx, pptx, xlsx) or a Python library via run",
    "other": "the program or library that writes this format, via run",
}


def kind(path: Path) -> str:
    s = path.suffix.lower()
    if s in MEDIA:
        return "media"
    if s in IMAGES:
        return "image"
    if s in {".pdf", ".docx", ".xlsx", ".pptx", ".odt", ".ods", ".odp", ".xlsm", ".doc", ".xls", ".ppt"}:
        return "office"
    return "other"


def is_binary_name(path: Path) -> bool:
    return path.suffix.lower() in BINARY


def text_into_binary(path: Path) -> str:
    """The refusal for write_file: plain text saved under a binary format's name is a broken file."""
    return (f"{path.name} is a binary format ({path.suffix.lower()}): text written into it would only be a broken file "
            f"with the right name. Produce it for real - {MAKERS[kind(path)]} - then check the result.")


def _ffprobe() -> str | None:
    return shutil.which("ffprobe")


async def _probe(path: Path) -> str | None:
    exe = _ffprobe()
    if not exe:
        return None
    try:
        p = await asyncio.create_subprocess_exec(exe, "-v", "error", "-show_entries", "format=duration:stream=codec_type",
                                                 "-of", "json", str(path), stdout=asyncio.subprocess.PIPE,
                                                 stderr=asyncio.subprocess.PIPE)
        out, err = await asyncio.wait_for(p.communicate(), 20)
    except (OSError, asyncio.TimeoutError):
        return None
    try:
        data = json.loads(out or b"{}")
    except ValueError:
        data = {}
    streams = [s.get("codec_type") for s in data.get("streams", [])]
    if p.returncode != 0 or not streams:
        why = (err or b"").decode("utf-8", "replace").strip().splitlines()
        return "not a playable media file" + (f" (ffprobe: {why[-1][:160]})" if why else "")
    return None


EMPTY_OK = {"__init__.py", ".gitkeep", ".keep", "py.typed", ".nojekyll", ".gitignore", ".env", "conftest.py",
            "requirements.txt", "__main__.py"}


def _looks_text(head: bytes) -> bool:
    if not head or b"\x00" in head:
        return False
    try:
        head.decode("utf-8")
    except UnicodeDecodeError:
        return False
    return True


async def problem(path: Path) -> str | None:
    """What is wrong with this file (None when it looks real)."""
    try:
        size = path.stat().st_size
    except OSError:
        return None
    s = path.suffix.lower()
    if size == 0:
        # empty by convention: a package marker or a folder keeper is not a broken output ("touch shop/__init__.py"
        # was reported as an invalid file)
        # and what a tool keeps for itself: a successful `flutter create` and every `flutter pub get` were shown as failed and
        # opened a debug round over ios/Flutter/ephemeral/.swift_pm.lock (2026-12-25)
        if path.name.lower() in EMPTY_OK or path.name.startswith(".") or not s or s in {".lock", ".log", ".pid", ".stamp", ".tmp", ".d"}:
            return None
        return "empty (0 bytes)"
    try:
        with path.open("rb") as f:
            head = f.read(4096)
    except OSError:
        return None
    # .bin says nothing about what is inside: a file downloaded as it is was called not valid, and its model went looking for a fault (2026-12-26)
    if s in BINARY and s != ".bin" and _looks_text(head):
        return f"plain text ({size} bytes), not real {s} data"
    try:
        if s == ".pdf":
            if not head.startswith(b"%PDF"):
                return "not a PDF (no %PDF header)"
            with path.open("rb") as f:
                f.seek(max(0, size - 2048))
                if b"%%EOF" not in f.read():
                    return "truncated PDF (no %%EOF)"
        elif s in ZIPS:
            if not zipfile.is_zipfile(path):
                return f"not a valid {s} (it is not a zip package)"
        elif s in IMAGES and s not in {".avif", ".heic"}:
            from PIL import Image
            try:
                with Image.open(path) as im:
                    im.verify()
            except Exception as e:  # noqa: BLE001 - any Pillow error means the image is broken
                return f"broken image ({str(e)[:120]})"
        elif s in MEDIA:
            return await _probe(path)
        elif s == ".json" and size < 20_000_000:
            json.loads(path.read_text(encoding="utf-8-sig"))
    except ValueError as e:
        return f"invalid JSON ({str(e)[:120]})"
    except OSError:
        return None
    return None


DATA_EXT = {".db", ".sqlite", ".sqlite3", ".json", ".jsonl", ".csv"}


def data_snapshot(root: Path, limit: int = 4000) -> dict[str, tuple[float, int]]:
    """The project's data files (databases, JSON, CSV) with their mtime and size, before a check runs."""
    snap, seen = {}, 0
    for dirpath, dirs, files in os.walk(root):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS and not d.startswith(".")]
        for name in files:
            seen += 1
            if seen > limit:
                return snap
            if os.path.splitext(name)[1].lower() in DATA_EXT:
                p = os.path.join(dirpath, name)
                try:
                    st = os.stat(p)
                    snap[p] = (st.st_mtime, st.st_size)
                except OSError:
                    continue
    return snap


def data_changed(root: Path, before: dict[str, tuple[float, int]]) -> list[str]:
    """Data files that existed before the check and were changed by it (relative paths)."""
    out = []
    for p, (mt, size) in before.items():
        try:
            st = os.stat(p)
        except OSError:
            continue
        if (st.st_mtime, st.st_size) != (mt, size):
            try:
                out.append(Path(p).relative_to(root).as_posix())
            except ValueError:
                out.append(Path(p).name)
    return out


GUARD_FILE_MAX = 5 * 1024 * 1024   # a data file larger than this is not copied (the note still names it)
GUARD_TOTAL_MAX = 30 * 1024 * 1024  # all copies before one check command together


def guard_copy(guard_dir: Path, before: dict[str, tuple[float, int]]) -> dict[str, Path]:
    """FINDINGS2 D1: the content of the data files as they are right before a check command (bounded), so a file the
    check changes can be put back. Returns path -> copy."""
    out, total = {}, 0
    pre = guard_dir / "pre"
    for p, (_mt, size) in before.items():
        if size > GUARD_FILE_MAX or total + size > GUARD_TOTAL_MAX:
            continue
        try:
            pre.mkdir(parents=True, exist_ok=True)
            dst = pre / f"{len(out)}_{uuid.uuid4().hex[:12]}_{Path(p).name}"
            shutil.copy2(p, dst)
        except OSError:
            continue
        out[p] = dst
        total += size
    return out


def guard_record(guard: dict, before: dict[str, tuple[float, int]], copies: dict[str, Path]) -> list[str]:
    """After a check command: each pre-existing data file it changed is guarded with its pre-check content. A file
    changed by checks in a row keeps the copy from before the first of them; one changed by anything else in between
    (its stamp before this check is not the one the last check left) starts over. Unused copies are removed."""
    changed = []
    for p, stamp in before.items():
        try:
            st = os.stat(p)
        except OSError:
            continue
        now = (st.st_mtime, st.st_size)
        if now == stamp:
            continue
        g = guard.get(p)
        if g and g["after"] == stamp:
            g["after"] = now  # the same run of checks: the content from before the first one stays the backup
        elif p in copies:
            guard[p] = {"backup": copies[p], "after": now}
        else:
            continue
        changed.append(p)
    used = {g["backup"] for g in guard.values()}
    for c in copies.values():
        if c not in used:
            try:
                c.unlink()
            except OSError:
                pass
    return changed


def guard_restore(guard: dict, root: Path, guard_dir: Path) -> list[str]:
    """At the end of a task: a data file whose last change was made by a check command is put back as it was before
    that check. Its changed version is kept next to the copies, so nothing is lost. A file changed by anything else
    after the check (a write, a migration, another command) is left as it is."""
    restored = []
    for p, g in list(guard.items()):
        try:
            st = os.stat(p)
        except OSError:
            continue
        if (st.st_mtime, st.st_size) != g["after"] or os.path.exists(p + "-wal") or os.path.exists(p + "-journal"):
            continue  # changed since, or a database with a live journal: copying the main file alone could break it
        try:
            kept = guard_dir / "after_check"
            kept.mkdir(parents=True, exist_ok=True)
            shutil.copy2(p, kept / Path(p).name)
            shutil.copy2(g["backup"], p)
        except OSError:
            continue
        guard.pop(p, None)
        try:
            restored.append(Path(p).relative_to(root).as_posix())
        except ValueError:
            restored.append(Path(p).name)
    return restored


def changed_since(root: Path, t0: float, limit: int = 4000) -> list[Path]:
    """Files under root created or modified at/after t0 (a quick bounded walk)."""
    from ..workspace import build_output
    found, seen = [], 0
    for dirpath, dirs, files in os.walk(root):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS and not d.startswith(".") and not build_output(dirpath, d)]
        for name in files:
            seen += 1
            if seen > limit:
                return found
            p = Path(dirpath) / name
            try:
                if p.stat().st_mtime >= t0 - 1:
                    found.append(p)
            except OSError:
                continue
    return found


async def check_outputs(root: Path, t0: float, max_files: int = 25) -> str:
    """A note listing broken files a command left behind ("" when all look real)."""
    t = time.monotonic()
    bad = []
    for p in changed_since(root, t0)[:max_files]:
        if time.monotonic() - t > 30:
            break
        try:  # a file written just before the command is not the command's output
            if p.stat().st_mtime < t0:
                continue
        except OSError:
            continue
        if why := await problem(p):
            try:
                rel = p.relative_to(root).as_posix()
            except ValueError:
                rel = p.name
            bad.append(f"{rel}: {why}")
    if not bad:
        return ""
    return ("\n[File check] These files were written by this command but are NOT valid - do not report them as done; "
            "fix the command (codec/format/options) and produce them again:\n- " + "\n- ".join(bad))
