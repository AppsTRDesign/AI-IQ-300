"""Slow disk work off the server's own loop, and background tasks that cannot be lost.

Unpacking a JDK, Gradle or the Android tools (and deleting an old Flutter, ~100,000 files) ran inside async functions:
the whole app stood still until it was over - no page, no progress, no chat (found 2026-12-22)."""
from __future__ import annotations

import asyncio
import shutil
import tarfile
import zipfile
from pathlib import Path

_TASKS: set = set()


def _unpack(archive: Path, to: Path) -> None:
    if archive.suffix == ".zip":
        with zipfile.ZipFile(archive) as z:
            z.extractall(to)
    else:
        with tarfile.open(archive) as t:
            t.extractall(to, filter="data")


async def unpack(archive: Path, to: Path) -> None:
    await asyncio.to_thread(_unpack, Path(archive), Path(to))


async def remove(folder: Path) -> None:
    await asyncio.to_thread(shutil.rmtree, folder, True)


def background(coro) -> asyncio.Task:
    """asyncio keeps only a weak reference to a task: one nobody holds can disappear while it waits."""
    task = asyncio.ensure_future(coro)
    _TASKS.add(task)
    task.add_done_callback(_TASKS.discard)
    return task
