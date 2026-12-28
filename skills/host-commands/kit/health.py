"""How this computer is doing: processor, memory, disks, what uses the most, how long it runs, and what is near its limit; or the biggest folders of a place.
Usage: [--top 8]   |   big <folder> [--top 20] [--old 365]

big: the largest folders and files, caches that may be emptied by their own program (npm, pip, Docker ...), with --old files nobody opened for that many days.
Reads only: deleting is the user's decision, file by file or by the program's own command.
"""
from __future__ import annotations

import os
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "_lib"))
import webkit as wk  # noqa: E402

CLEAN = {"node_modules": "npm ci brings it back", ".venv": "made again from requirements", "npm-cache": "npm cache clean --force", "_cacache": "npm cache clean --force", "pip": "pip cache purge", ".gradle": "gradle caches, fetched again", "__pycache__": "made again by itself", ".next": "made again by the build",
         "target": "cargo clean / mvn clean", "Temp": "temporary files", "docker": "docker system prune", "DerivedData": "Xcode builds it again", ".cache": "caches of programs", "huggingface": "downloaded models"}


def gb(n: float) -> str:
    return f"{n / 1024 ** 3:.1f} GB" if n >= 1024 ** 3 / 10 else f"{n / 1024 ** 2:.0f} MB"


def big(root: Path, o: dict) -> None:
    top, since = int(o.get("top", 20)), time.time() - int(o.get("old", 0)) * 86400
    dirs: dict[str, int] = {}
    files, old, no = [], [], 0

    def walk(p: str, deep: int) -> int:
        nonlocal no
        total = 0
        try:
            it = list(os.scandir(p))
        except OSError:
            no += 1
            return 0
        for e in it:
            try:
                if e.is_symlink() or getattr(e, "is_junction", lambda: False)():
                    continue
                if e.is_dir(follow_symlinks=False):
                    total += walk(e.path, deep + 1) if deep < 60 else 0
                else:
                    st = e.stat(follow_symlinks=False)
                    total += st.st_size
                    if st.st_size > 50 << 20:
                        files.append((st.st_size, e.path))
                        if o.get("old") and max(st.st_atime, st.st_mtime) < since:
                            old.append((st.st_size, e.path))
            except OSError:
                no += 1
        dirs[p] = total
        return total
    whole = walk(str(root), 0)
    print(f"{root}: {gb(whole)}" + (f" ({no} places not readable)" if no else "") + "\n\nFOLDERS")
    shown: list[str] = []
    for p, n in sorted(dirs.items(), key=lambda x: -x[1])[1:]:
        if len(shown) >= top or n < 20 << 20:
            break
        kids = [dirs[c] for c in dirs if os.path.dirname(c) == p]
        if max(kids, default=0) > 0.9 * n:  # only a way to the real one
            continue
        shown.append(p)
        print(f"{gb(n):>9}  {p}" + (f"   ({CLEAN[Path(p).name]})" if Path(p).name in CLEAN else ""))
    print("\nFILES\n" + "\n".join(f"{gb(n):>9}  {p}" for n, p in sorted(files, reverse=True)[:top]))
    if old:
        print(f"\nNOT TOUCHED FOR {o['old']} DAYS\n" + "\n".join(f"{gb(n):>9}  {p}" for n, p in sorted(old, reverse=True)[:top]))


def main(argv: list[str]) -> None:
    plain, o = wk.args(argv)
    if plain[:1] == ["big"]:
        if len(plain) < 2 or not Path(plain[1]).is_dir():
            raise SystemExit("which folder?")
        big(Path(plain[1]).resolve(), o)
        return
    import psutil
    top, warn = int(o.get("top", 8)), []
    psutil.cpu_percent()
    procs = []
    for p in psutil.process_iter(["name", "memory_info"]):
        try:
            p.cpu_percent()
            procs.append(p)
        except psutil.Error:
            pass
    time.sleep(1.5)
    cpu, m, s = psutil.cpu_percent(), psutil.virtual_memory(), psutil.swap_memory()
    up = (time.time() - psutil.boot_time()) / 3600
    print(f"processor {cpu:.0f} % of {psutil.cpu_count()} threads; memory {gb(m.used)} of {gb(m.total)} ({m.percent:.0f} %), free for use {gb(m.available)}; swap {gb(s.used)} of {gb(s.total)}; running for {up / 24:.1f} days")
    if m.available < m.total * 0.1:
        warn.append(f"only {gb(m.available)} memory free: things get slow or are stopped")
    if cpu > 90:
        warn.append("the processor is full")
    for d in psutil.disk_partitions():
        try:
            u = psutil.disk_usage(d.mountpoint)
        except OSError:
            continue
        if u.total > 1 << 30:
            print(f"disk {d.mountpoint} {gb(u.free)} free of {gb(u.total)}")
            if u.free < min(10 << 30, u.total * 0.05):
                warn.append(f"disk {d.mountpoint} is nearly full")
    by: dict[str, list[float]] = {}
    for p in procs:
        try:
            r = by.setdefault(p.info["name"] or "?", [0, 0, 0])
            r[0] += p.cpu_percent() / psutil.cpu_count()
            r[1] += p.info["memory_info"].rss if p.info["memory_info"] else 0
            r[2] += 1
        except psutil.Error:
            pass
    by.pop("System Idle Process", None)
    for say, k in (("MOST PROCESSOR", 0), ("MOST MEMORY", 1)):
        print(f"\n{say}\n" + "\n".join(f"{r[0]:5.1f} %  {gb(r[1]):>8}  {n}" + (f" x{r[2]}" if r[2] > 1 else "") for n, r in sorted(by.items(), key=lambda x: -x[1][k])[:top]))
    if warn:
        print("\nNEAR THE LIMIT\n- " + "\n- ".join(warn))


if __name__ == "__main__":
    wk.utf8()
    main(sys.argv[1:])
