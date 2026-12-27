"""Progress signals for the loop guards: what really changed between two tool rounds.

Testing, verifying and debugging are not loops: test -> edit -> test changes the code between the tests. A loop is
the same calls on the same state. "The same state" is the real content of the files the task changed, not a counter
of writes (fs_epoch): a model that rewrote a file with the same content, or flipped it A -> B -> A, kept bumping the
counter and was never caught, while a real fix-and-retest was counted as a loop when nothing else differed.

Strong progress: fewer failing checks, a check that passes now, a syntax error gone. Weak: a file changed. None:
the same content written again, the same error again, a file back to a content it had before (A -> B -> A).
"""
from __future__ import annotations

import hashlib
import time
from pathlib import Path

MAX_FILES = 300
MAX_BYTES = 4_000_000


_SHA: dict[str, tuple[int, int, bytes]] = {}  # path -> (size, time, digest): 300 unchanged files were read again after every reply


def state_fingerprint(root, paths) -> str:
    """sha1 over the current content of the task's changed files (bounded): equal = the code is the same."""
    h = hashlib.sha1()
    total = 0
    for rel in sorted(dict.fromkeys(str(p) for p in paths))[-MAX_FILES:]:
        h.update(rel.encode("utf-8", errors="replace"))
        p = Path(root) / rel
        try:
            if p.is_file():
                stat = p.stat()
                if stat.st_size > MAX_BYTES - total:
                    h.update(f"stat:{stat.st_size}:{stat.st_mtime_ns}".encode())
                    continue
                was = _SHA.get(str(p))
                # a file changed in the last 2 s is read again: two writes of the same size in one tick of the file
                # clock have the same size and time, and A -> B -> A was taken for "no change" (flaky test, 2026-12-26)
                if was and was[:2] == (stat.st_size, stat.st_mtime_ns) and time.time_ns() - stat.st_mtime_ns > 2_000_000_000:
                    total += stat.st_size
                    h.update(was[2])
                    continue
                with p.open("rb") as stream:
                    data = stream.read(min(stat.st_size, MAX_BYTES - total))
                if len(_SHA) > 5000:
                    _SHA.clear()
                _SHA[str(p)] = (stat.st_size, stat.st_mtime_ns, hashlib.sha1(data).digest())
            else:
                data = b"<absent>"
        except OSError:
            data = b"<unreadable>"
        total += len(data)
        h.update(hashlib.sha1(data).digest())
    return h.hexdigest()


class FileHistory:
    """Content hashes each file had during the task: a write that brings back an earlier content (A -> B -> A) or
    repeats the current one is no progress."""

    def __init__(self) -> None:
        self.seen: dict[str, list[str]] = {}

    def note(self, rel: str, data: bytes) -> str:
        """Records the file's new content; returns "same" (unchanged), "back" (an earlier content again) or "new"."""
        digest = hashlib.sha1(data).hexdigest()
        hist = self.seen.setdefault(rel, [])
        verdict = "same" if hist and hist[-1] == digest else "back" if digest in hist else "new"
        if verdict != "same":
            hist.append(digest)
        return verdict


def failure_key(signature: str, count: int | None) -> str:
    """The same error only if its failure count is the same too: "3 failed" -> "1 failed" is progress."""
    return f"{signature}#{'' if count is None else count}"


def state_block(run, changes: int) -> str:
    """Where the task stands, built from the engine's own records (never from a model's summary), so it survives
    every trim and summary unchanged: checks with their verified state, to-do items with their verified state, files
    written and files read. A model summary once sent the agent back to finished items and called failing tests
    passed."""
    from .tooling import todo_states  # late: tooling imports this module's neighbours
    lines = []
    ev = getattr(run, "evidence", None)
    if ev is not None and ev.checks:
        s = ev.summary(changes)
        lines.append(f"Checks (engine-verified, overall {s['overall']}):")
        lines += [f"- {r['state']}: {r['command'][:160]}" for r in s["checks"][-12:]]
    if run.todos:
        lines.append("To-do items (pending / in_progress / completed):")
        lines += [f"- [{t['state']}] {t['content'][:160]}" for t in todo_states(run, changes)]
    done = getattr(run, "done_calls", []) or []
    wrote = list(dict.fromkeys(d.split(" ", 1)[1] for d in done
                               if d.startswith(("write_file ", "edit_file ")) and " " in d))
    read = [p for p in dict.fromkeys(d.split(" ", 1)[1] for d in done if d.startswith("read_file ") and " " in d)
            if p not in wrote]
    if wrote:
        lines.append(f"Files written in this task ({len(wrote)}), they exist on disk: " + ", ".join(wrote[-120:]))
    if read:
        lines.append(f"Files read in this task ({len(read)}): " + ", ".join(read[-60:]))
    return ("[Task state - kept by the app from its own records, exact]\n" + "\n".join(lines)) if lines else ""
