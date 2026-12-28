"""The end of a started program, whatever it left running behind it."""
from __future__ import annotations

import asyncio


async def ended(proc) -> int:
    """proc.wait() of asyncio returns only when every pipe of the program is closed too. A build leaves a Gradle or Kotlin daemon
    behind that keeps the error pipe: Codex had ended with 0 and its chat said "working" for good (2026-12-28)."""
    while proc.returncode is None:
        await asyncio.sleep(0.05)
    return proc.returncode


async def said(proc, more: float = 3) -> tuple[bytes, bytes]:
    """communicate() for a program without input, that ends with the program and not with what it left running."""
    parts: tuple[list, list] = ([], [])

    async def pump(pipe, into) -> None:
        while pipe and (chunk := await pipe.read(65536)):
            into.append(chunk)
    pumps = [asyncio.ensure_future(pump(p, into)) for p, into in ((proc.stdout, parts[0]), (proc.stderr, parts[1]))]
    try:
        await ended(proc)
        await asyncio.wait(pumps, timeout=more)  # what it still had to say
    finally:
        for p in pumps:
            p.cancel()
    return b"".join(parts[0]), b"".join(parts[1])
