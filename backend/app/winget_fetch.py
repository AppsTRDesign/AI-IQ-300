"""The installer of a winget package, downloaded by the app itself (Settings > Modules > Update).

winget tells a program that calls it nothing while it downloads: a 2.1 GB Ollama update was only a turning circle for
twenty minutes (2026-12-23). The address and the SHA256 come from `winget show`; the file goes where winget keeps its own
downloads (%TEMP%\\WinGet\\<id>.<version>\\<sha256>). `winget upgrade` finds it there, checks the hash again and installs it
with the package's own switches (measured with winget 1.30: "Existing installer file hash matches"). When it picks another
installer than `show` named, it simply downloads that one itself.
"""
from __future__ import annotations

import asyncio
import hashlib
import os
import re
import shutil
import tempfile
import time
from collections.abc import Callable
from pathlib import Path

import httpx

SILENCE = 60  # seconds without a byte before the connection is made again
TRIES = 6  # connections in a row that brought nothing


class Cancelled(Exception):
    pass


def parse_show(text: str) -> dict:
    """{"url", "sha"} of the installer in `winget show` (the labels are in Windows' language: read by their form)."""
    lines = text.splitlines()
    at = next((i for i, ln in enumerate(lines) if re.search(r":\s*[0-9a-fA-F]{64}\s*$", ln)), -1)
    if at < 0:
        return {}
    url = next((m.group(1) for ln in reversed(lines[max(0, at - 4):at]) if (m := re.search(r"(https?://\S+)\s*$", ln))), "")
    return {"url": url, "sha": lines[at].split(":")[-1].strip().lower()} if url else {}


def target(wid: str, version: str, sha: str) -> Path:
    return Path(os.environ.get("TEMP") or tempfile.gettempdir()) / "WinGet" / f"{wid}.{version}" / sha


def keep(dest: Path) -> None:
    """winget deletes the installer when it did not end well: after a "No" in Windows' permission window 620 MB came down
    again (2026-12-24). A second name for the same file (no copy) stays until the update succeeded, one per package."""
    drop(dest)
    try:
        os.link(dest, _kept(dest))
    except OSError:
        pass  # the drive has no links, or the download was left to winget


def drop(dest: Path) -> None:
    for p in dest.parent.parent.glob(f"*.{'.'.join(dest.parent.name.split('.')[:2])}.aiiq"):
        p.unlink(missing_ok=True)


def _kept(dest: Path) -> Path:
    return dest.parent.parent / f"{dest.name}.{'.'.join(dest.parent.name.split('.')[:2])}.aiiq"


def _hash(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        while chunk := f.read(1 << 20):
            h.update(chunk)
    return h.hexdigest()


async def download(url: str, sha: str, dest: Path, step: Callable[[int, int, float], None], cancel: asyncio.Event) -> None:
    """`url` into `dest`, continued where it was left. Only silence ends it: a slow line may take as long as it needs."""
    if dest.is_file() and await asyncio.to_thread(_hash, dest) == sha:
        return
    dest.parent.mkdir(parents=True, exist_ok=True)
    part = dest.with_name(sha + ".part")
    if _kept(dest).is_file():
        os.replace(_kept(dest), part)
    empty, marks = 0, []
    async with httpx.AsyncClient(follow_redirects=True, timeout=httpx.Timeout(SILENCE, connect=20),
                                 headers={"User-Agent": "aiiq-updates"}) as c:
        while True:
            have = part.stat().st_size if part.is_file() else 0
            got = 0
            try:
                async with c.stream("GET", url, headers={"Range": f"bytes={have}-"} if have else {}) as r:
                    if r.status_code == 416:  # nothing after what is here: it is complete, or not this file
                        break
                    r.raise_for_status()
                    if have and r.status_code != 206:
                        have = 0  # the server does not continue a file
                    total = have + int(r.headers.get("content-length") or 0)
                    if total and shutil.disk_usage(dest.parent).free < (total - have) + 500e6:
                        raise OSError("not enough free disk space")
                    with open(part, "ab" if have else "wb") as f:
                        async for chunk in r.aiter_bytes(1 << 18):
                            if cancel.is_set():
                                raise Cancelled
                            await asyncio.to_thread(f.write, chunk)
                            got += len(chunk)
                            now = time.monotonic()
                            if not marks or now - marks[-1][0] >= 0.5:
                                marks = [m for m in marks if now - m[0] < 10] + [(now, got + have)]
                                span = marks[-1][0] - marks[0][0]
                                step(have + got, total, max(0.0, (marks[-1][1] - marks[0][1]) / span) if span else 0.0)
                    if not total or have + got >= total:
                        break
            except (httpx.TransportError, httpx.HTTPStatusError) as e:
                if isinstance(e, httpx.HTTPStatusError) and e.response.status_code < 500 and e.response.status_code != 429:
                    raise
            empty = 0 if got else empty + 1
            if empty >= TRIES:
                raise OSError("the download stopped: no data from the server")
            for _ in range(min(20, 2 * empty + 1)):  # the line dropped: again from here
                if cancel.is_set():
                    raise Cancelled
                await asyncio.sleep(1)
            marks = []
    if await asyncio.to_thread(_hash, part) != sha:
        part.unlink(missing_ok=True)
        raise OSError("checksum mismatch")
    os.replace(part, dest)
