"""Finds every test suite of a project and runs it, the output live, then one summary: passed, failed, and each failing test with its place.
Usage: <project folder> [--list] [--only pytest,npm,go,cargo,phpunit,dotnet,gradle,maven] [--timeout 900] [-- extra args for the runner]

Looks in the folder and one level down (backend/, frontend/, server/...): pytest (pytest.ini, pyproject, conftest, tests/test_*.py; the
project's own .venv first), npm test when package.json has a real test script (CI=1, no watch), go test ./..., cargo test, phpunit,
dotnet test, gradlew test, mvn test; plain unittest when pytest is missing. --list only shows what would run.
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

WIN = sys.platform == "win32"


def python_of(d: Path) -> str:
    for v in (".venv", "venv", "env"):
        p = d / v / ("Scripts/python.exe" if WIN else "bin/python")
        if p.is_file():
            return str(p)
    return sys.executable


def find(root: Path) -> list[tuple[str, Path, list[str]]]:
    out = []
    dirs = [root] + [d for d in sorted(root.iterdir()) if d.is_dir() and not d.name.startswith(".") and d.name not in ("node_modules", "venv", "dist", "build", "vendor", "target")]
    for d in dirs:
        py = python_of(d) if d == root else python_of(d) if python_of(d) != sys.executable else python_of(root)
        if any((d / n).is_file() for n in ("pytest.ini", "conftest.py", "tox.ini")) or "[tool.pytest" in _read(d / "pyproject.toml") \
                or any(d.glob("tests/test_*.py")) or any(d.glob("test/test_*.py")) or (d == root and any(d.glob("test_*.py"))):
            has = subprocess.run([py, "-c", "import pytest"], capture_output=True).returncode == 0
            out.append(("pytest", d, [py, "-m", "pytest", "-q", "-rfE", "--tb=short", "--color=no", "-p", "no:cacheprovider"] if has
                        else [py, "-m", "unittest", "discover", "-v"]))
        pj = d / "package.json"
        if pj.is_file():
            try:
                script = (json.loads(pj.read_text(encoding="utf-8")).get("scripts") or {}).get("test", "")
            except ValueError:
                script = ""
            if script and "no test specified" not in script:
                out.append(("npm", d, ["npm", "test", "--silent", "--", *(["--run"] if "vitest" in script else [])]))
        if (d / "go.mod").is_file():
            out.append(("go", d, ["go", "test", "./..."]))
        if (d / "Cargo.toml").is_file():
            out.append(("cargo", d, ["cargo", "test"]))
        if (d / "vendor/bin/phpunit").exists() or (d / "phpunit.xml").is_file() or (d / "phpunit.xml.dist").is_file():
            out.append(("phpunit", d, [str(d / "vendor/bin/phpunit") + (".bat" if WIN else "") if (d / "vendor/bin").is_dir() else "phpunit"]))
        if list(d.glob("*.sln")) or list(d.glob("*Tests*/*.csproj")) or list(d.glob("*.Tests.csproj")):
            out.append(("dotnet", d, ["dotnet", "test", "--nologo"]))
        if (d / "gradlew").exists() or (d / "build.gradle").is_file() or (d / "build.gradle.kts").is_file():
            g = d / ("gradlew.bat" if WIN else "gradlew")
            out.append(("gradle", d, [str(g) if g.exists() else "gradle", "test", "--console=plain"]))
        elif (d / "pom.xml").is_file():
            out.append(("maven", d, ["mvn", "-q", "test"]))
    seen, uniq = set(), []
    for k, d, cmd in out:
        if (k, d) not in seen:
            seen.add((k, d))
            uniq.append((k, d, cmd))
    return uniq


def _read(p: Path) -> str:
    try:
        return p.read_text(encoding="utf-8", errors="ignore")
    except OSError:
        return ""


def summary(kind: str, text: str, code: int) -> tuple[str, list[str]]:
    t = re.sub(r"\x1b\[[0-9;]*m", "", text)
    fails: list[str] = []
    if kind == "pytest":
        line = next((x for x in reversed(t.splitlines()) if re.search(r"\d+ (passed|failed|error)", x)), "")
        fails = [x.strip() for x in t.splitlines() if x.startswith(("FAILED ", "ERROR "))]
        if not line and "Ran " in t:  # unittest
            line = next((x for x in t.splitlines() if x.startswith("Ran ")), "") + " " + next((x for x in reversed(t.splitlines()) if x.startswith(("OK", "FAILED"))), "")
            fails = [x for x in t.splitlines() if x.endswith(("... FAIL", "... ERROR"))]
    elif kind == "npm":
        line = next((x.strip() for x in t.splitlines() if re.match(r"\s*Tests?:?\s+.*\d", x)), "")
        fails = [x.strip() for x in t.splitlines() if re.match(r"\s*(●|FAIL|×|✗|\d+\) )", x)][:40]
    elif kind == "go":
        fails = [x.strip() for x in t.splitlines() if x.startswith(("--- FAIL", "FAIL\t"))]
        line = f"{sum(1 for x in t.splitlines() if x.startswith('ok '))} packages ok, {sum(1 for x in t.splitlines() if x.startswith('FAIL'))} failed"
    elif kind == "cargo":
        line = "; ".join(x.strip() for x in t.splitlines() if x.startswith("test result:"))
        fails = [x.strip() for x in t.splitlines() if x.endswith("... FAILED")]
    else:
        line = next((x.strip() for x in reversed(t.splitlines()) if re.search(r"(Tests|tests|Passed|Failed|BUILD|OK \(|FAILURES)", x)), "")
        fails = [x.strip() for x in t.splitlines() if re.search(r"(FAILED|Failed |✗|\[FAIL\])", x)][:40]
    return (line or ("passed" if code == 0 else f"exit code {code}")), fails


def main(argv: list[str]) -> None:
    if not argv or argv[0].startswith("-"):
        print(__doc__)
        raise SystemExit(2)
    extra = argv[argv.index("--") + 1:] if "--" in argv else []
    argv = argv[:argv.index("--")] if "--" in argv else argv
    root = Path(argv[0]).resolve()
    only = set(argv[argv.index("--only") + 1].split(",")) if "--only" in argv else None
    timeout = int(argv[argv.index("--timeout") + 1]) if "--timeout" in argv else 900
    suites = [s for s in find(root) if only is None or s[0] in only]
    if not suites:
        print(f"no test suite found in {root} (pytest, npm test, go, cargo, phpunit, dotnet, gradle, maven)")
        raise SystemExit(0)
    for k, d, cmd in suites:
        print(f"{k} in {d.relative_to(root) if d != root else '.'}: {' '.join(cmd + extra)}")
    if "--list" in argv:
        return
    env = {**os.environ, "CI": "1", "FORCE_COLOR": "0", "NO_COLOR": "1", "PYTHONIOENCODING": "utf-8"}
    results = []
    for k, d, cmd in suites:
        print(f"\n===== {k} ({d.name}) =====", flush=True)
        t0, buf = time.monotonic(), []
        exe = shutil.which(cmd[0]) or cmd[0]
        try:
            p = subprocess.Popen([exe, *cmd[1:], *extra], cwd=d, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                                 encoding="utf-8", errors="replace")
            for line in p.stdout:
                print(line, end="", flush=True)
                buf.append(line)
                if time.monotonic() - t0 > timeout:
                    p.kill()
                    buf.append(f"\nstopped after {timeout} s\n")
                    break
            code = p.wait()
        except OSError as e:
            code, buf = -1, [f"{cmd[0]} could not start: {e}"]
            print(buf[0])
        line, fails = summary(k, "".join(buf), code)
        results.append((k, d, code, line, fails, time.monotonic() - t0))
    print("\n===== SUMMARY =====")
    bad = 0
    for k, d, code, line, fails, secs in results:
        state = "PASSED" if code == 0 else "FAILED"
        bad += code != 0
        print(f"{state}  {k} ({d.name}, {secs:.0f} s): {line}")
        for f in fails[:30]:
            print(f"    {f}")
    raise SystemExit(1 if bad else 0)


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    main(sys.argv[1:])
