"""This computer as a command writer needs it: exact system, shells with versions, what each program answers, where it lies, what the PATH hides.
Usage: [program ...] [--all]

Without names: system, shells and the usual tools. With names (node ffmpeg psql): every copy found, the one that runs first, its version. Reads only.
"""
from __future__ import annotations

import os
import platform
import re
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "_lib"))
import webkit as wk  # noqa: E402

USUAL = "git node npm pnpm yarn bun deno python py uv pip php composer java javac gradle mvn dotnet go cargo ruby docker wsl ffmpeg magick psql mysql mongosh redis-cli gh ssh curl winget choco brew apt adb flutter code".split()
FLAG = {"java": ["-version"], "javac": ["-version"], "ssh": ["-V"], "go": ["version"], "ffmpeg": ["-version"], "adb": ["version"], "wsl": ["--version"], "magick": ["-version"]}
WIN = sys.platform == "win32"


def ask(exe: str, name: str) -> str:
    if WIN and "WindowsApps" in exe and Path(exe).exists() and not Path(exe).stat().st_size and name.startswith("python"):
        return "only the Store's stand-in, no Python"
    try:
        cmd = [exe, *FLAG.get(name, ["--version"])]
        r = subprocess.run(cmd, capture_output=True, timeout=12, stdin=subprocess.DEVNULL, shell=WIN and exe.lower().endswith((".cmd", ".bat")), creationflags=0x08000000 if WIN else 0)
        raw = r.stdout or r.stderr
        text = raw.decode("utf-16-le" if b"\x00" in raw[:20] else "utf-8", "replace")
        ln = next((x.strip() for x in text.splitlines() if re.search(r"\d+\.\d", x)), text.strip().split("\n")[0])
        return ln[:90] or f"answers nothing (exit {r.returncode})"
    except (OSError, subprocess.TimeoutExpired) as e:
        return f"does not run: {type(e).__name__}"


def copies(name: str) -> list[str]:
    out, seen = [], set()
    ext = [e.lower() for e in os.environ.get("PATHEXT", ".EXE;.CMD;.BAT").split(";")] if WIN else [""]
    for d in os.environ.get("PATH", "").split(os.pathsep):
        for e in ext:
            f = Path(d or ".") / f"{name}{e}"
            try:
                if f.is_file() and str(f).lower() not in seen and (WIN or os.access(f, os.X_OK)):
                    seen.add(str(f).lower())
                    out.append(str(f))
                    break
            except OSError:
                pass
    return out


def main(argv: list[str]) -> None:
    plain, o = wk.args(argv)
    print(f"{platform.system()} {platform.release()} {platform.version()} {platform.machine()}" + (f", {platform.freedesktop_os_release().get('PRETTY_NAME')}" if sys.platform == "linux" else f", macOS {platform.mac_ver()[0]}" if sys.platform == "darwin" else ""))
    names = plain or USUAL
    if not plain:
        shells = {"powershell": ["powershell", "-NoProfile", "-Command", "$PSVersionTable.PSVersion.ToString()"], "pwsh": ["pwsh", "-NoProfile", "-Command", "$PSVersionTable.PSVersion.ToString()"], "bash": ["bash", "--version"], "zsh": ["zsh", "--version"]}
        for n, c in shells.items():
            if exe := shutil.which(n):
                try:
                    v = subprocess.run([exe, *c[1:]], capture_output=True, text=True, timeout=20, stdin=subprocess.DEVNULL).stdout.strip().split("\n")[0]
                except (OSError, subprocess.TimeoutExpired):
                    v = "?"
                print(f"shell {n}: {v[:70]}" + ("  (WSL's, not Git Bash)" if WIN and n == "bash" and "system32" in exe.lower() else ""))
        if WIN:
            import winreg
            try:
                with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"SYSTEM\CurrentControlSet\Control\FileSystem") as k:
                    print("paths over 260 characters: " + ("allowed" if winreg.QueryValueEx(k, "LongPathsEnabled")[0] else "NOT allowed (short folder names for deep projects)"))
            except OSError:
                pass
    have = {n: copies(n) for n in names}
    with ThreadPoolExecutor(8) as ex:
        said = dict(zip([n for n in names if have[n]], ex.map(lambda n: ask(have[n][0], n), [n for n in names if have[n]])))
    print()
    for n in names:
        if have[n]:
            print(f"{n}: {said[n]}  {have[n][0]}")
            for c in have[n][1:] if plain or "all" in o else []:
                print(f"    also {ask(c, n)}  {c}")
    if gone := [n for n in names if not have[n]]:
        print(f"\nnot on the PATH: {', '.join(gone)}")
        if WIN and plain:
            for n in gone:
                for root in filter(None, (os.environ.get("ProgramFiles"), os.environ.get("ProgramFiles(x86)"), os.environ.get("LOCALAPPDATA"))):
                    if hit := next((f for d in ("*", "*/*", "*/*/*") for f in Path(root).glob(f"{d}/{n}.exe")), None):
                        print(f"    {n} lies in {hit}: call it by this path")
                        break


if __name__ == "__main__":
    wk.utf8()
    main(sys.argv[1:])
