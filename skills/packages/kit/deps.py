"""A project's packages in one look: what is declared but not installed, what is outdated, and known security holes, for npm
(package.json), pip (requirements.txt / pyproject.toml, in the project's .venv) and Composer (composer.json).
Usage: <project folder> [--no-audit]
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

for stream in (sys.stdout, sys.stderr):
    try:
        stream.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass


def run(argv: list[str], cwd: Path, timeout: int = 180) -> tuple[int, str]:
    exe = shutil.which(argv[0]) or argv[0]
    try:
        p = subprocess.run([exe, *argv[1:]], cwd=str(cwd), capture_output=True, text=True, encoding="utf-8", errors="replace",
                           timeout=timeout, stdin=subprocess.DEVNULL)
        return p.returncode, p.stdout or p.stderr
    except (OSError, subprocess.SubprocessError) as e:
        return -1, str(e)


def as_json(text: str):
    i = min([x for x in (text.find("{"), text.find("[")) if x >= 0], default=-1)
    try:
        return json.loads(text[i:]) if i >= 0 else None
    except ValueError:
        return None


def npm(d: Path, audit: bool) -> list[str]:
    pkg = json.loads((d / "package.json").read_text(encoding="utf-8"))
    declared = {**pkg.get("dependencies", {}), **pkg.get("devDependencies", {})}
    missing = [n for n in declared if not (d / "node_modules" / n / "package.json").exists()]
    out = [f"npm: {len(declared)} declared" + (f", NOT INSTALLED: {', '.join(missing[:20])} (run the install)" if missing else ", all installed")]
    _, text = run(["npm", "outdated", "--json"], d)
    old = as_json(text) or {}
    if isinstance(old, dict) and old:
        rows = [f"{n} {v.get('current', '-')} -> {v.get('wanted', '?')} (latest {v.get('latest', '?')})" for n, v in list(old.items())[:25]]
        out.append(f"  outdated ({len(old)}): " + "; ".join(rows))
    if audit and (d / "package-lock.json").exists():
        _, text = run(["npm", "audit", "--json"], d)
        a = as_json(text) or {}
        v = (a.get("metadata") or {}).get("vulnerabilities") or {}
        found = {k: n for k, n in v.items() if n and k != "total"}
        if found:
            names = [f"{n} ({x.get('severity')})" for n, x in list((a.get("vulnerabilities") or {}).items())[:12]]
            out.append("  security: " + ", ".join(f"{n} {k}" for k, n in found.items()) + " - " + ", ".join(names)
                       + ". `npm audit fix` fixes what needs no major version change")
        else:
            out.append("  security: no known holes")
    return out


def venv_python(d: Path) -> Path | None:
    for v in (".venv", "venv", "env"):
        py = d / v / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
        if py.exists():
            return py
    return None


def wanted_here(line: str) -> str:
    """The package name of a requirement line, or "" when it is a comment, an option or for another system
    (`; sys_platform != "win32"` and the like, judged for the Python running this tool)."""
    line = line.split(" #")[0].strip()
    if not line or line.startswith(("#", "-")):
        return ""
    try:
        from packaging.requirements import Requirement
        r = Requirement(line)
        return r.name if not r.marker or r.marker.evaluate() else ""
    except Exception:  # noqa: BLE001 - no packaging or an odd line: the name before the version
        return re.split(r"[<>=!~\[; ]", line, maxsplit=1)[0]


def pip(d: Path, audit: bool) -> list[str]:
    text = (d / "requirements.txt").read_text(encoding="utf-8", errors="replace") if (d / "requirements.txt").exists() else ""
    if (d / "pyproject.toml").exists():
        m = re.search(r"(?s)dependencies\s*=\s*\[(.*?)\]", (d / "pyproject.toml").read_text(encoding="utf-8", errors="replace"))
        text += "\n" + "\n".join(re.findall(r"\"([^\"]+)\"", m.group(1))) if m else ""
    declared = [name for ln in text.splitlines() if (name := wanted_here(ln))]
    py = venv_python(d)
    if not py:
        return [f"pip: {len(declared)} declared, no .venv in the project: python -m venv .venv, then .venv's pip install"]
    _, listed = run([str(py), "-m", "pip", "list", "--format=json"], d)
    have = {x["name"].lower().replace("_", "-"): x["version"] for x in (as_json(listed) or [])}
    missing = [n for n in declared if n.lower().replace("_", "-") not in have]
    out = [f"pip ({py}): {len(declared)} declared" + (f", NOT INSTALLED: {', '.join(missing[:20])}" if missing else ", all installed")]
    _, text = run([str(py), "-m", "pip", "list", "--outdated", "--format=json"], d)
    old = [x for x in (as_json(text) or []) if x["name"].lower().replace("_", "-") in {n.lower().replace("_", "-") for n in declared}]
    if old:
        out.append(f"  outdated ({len(old)}): " + "; ".join(f"{x['name']} {x['version']} -> {x['latest_version']}" for x in old[:25]))
    if audit:
        code, text = run([str(py), "-m", "pip_audit", "-f", "json", "--progress-spinner", "off"], d, 300)
        a = as_json(text)
        if isinstance(a, dict):
            bad = [f"{x['name']} {x['version']} ({', '.join(v['id'] for v in x.get('vulns', [])[:3])})" for x in a.get("dependencies", []) if x.get("vulns")]
            out.append("  security: " + ("; ".join(bad) if bad else "no known holes"))
        else:
            out.append("  security: pip-audit is not in this .venv (`.venv python -m pip install pip-audit` adds it)")
    return out


def composer(d: Path, audit: bool) -> list[str]:
    c = json.loads((d / "composer.json").read_text(encoding="utf-8"))
    declared = [n for n in {**c.get("require", {}), **c.get("require-dev", {})} if "/" in n]
    missing = [n for n in declared if not (d / "vendor" / n).is_dir()]
    out = [f"composer: {len(declared)} declared" + (f", NOT INSTALLED: {', '.join(missing[:20])} (composer install)" if missing else ", all installed")]
    if not shutil.which("composer"):
        return out + ["  composer is not on PATH: outdated and audit need it"]
    _, text = run(["composer", "outdated", "--direct", "--format=json"], d)
    old = (as_json(text) or {}).get("installed") or []
    if old:
        out.append(f"  outdated ({len(old)}): " + "; ".join(f"{x['name']} {x['version']} -> {x.get('latest')}" for x in old[:25]))
    if audit:
        _, text = run(["composer", "audit", "--format=json"], d)
        adv = (as_json(text) or {}).get("advisories") or {}
        out.append("  security: " + ("; ".join(f"{n} ({len(v)})" for n, v in adv.items()) if adv else "no known holes"))
    return out


def main(argv: list[str]) -> int:
    if not argv:
        print(__doc__)
        return 2
    d = Path(argv[0]).resolve()
    audit = "--no-audit" not in argv
    lines = []
    if (d / "package.json").exists():
        lines += npm(d, audit)
    if (d / "requirements.txt").exists() or (d / "pyproject.toml").exists():
        lines += pip(d, audit)
    if (d / "composer.json").exists():
        lines += composer(d, audit)
    print("\n".join(lines) if lines else f"{d}: no package.json, requirements.txt, pyproject.toml or composer.json")
    return 0 if lines else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
