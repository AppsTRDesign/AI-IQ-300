"""What is really inside a package a command just built (Sorun 51, 2026-12-19).

"ws is included now" was said about a .vsix built with --no-dependencies that held no ws. The archive is opened: its
contents are listed, and for a VS Code extension (which nobody runs `npm install` for after it is installed) every
runtime dependency its code really requires must be in it."""
from __future__ import annotations

import json
import os
import re
import zipfile
from pathlib import Path

EXTS = (".vsix", ".zip", ".jar", ".whl")
SKIP = {"node_modules", ".git", ".venv", "venv", "__pycache__", ".session", ".aiiq", ".gradle"}


def new_packages(root: Path, since: float, limit: int = 3) -> list[Path]:
    out: list[Path] = []
    seen = 0
    for d, dirs, files in os.walk(root):
        dirs[:] = [x for x in dirs if x not in SKIP]
        for f in files:
            seen += 1
            p = Path(d) / f
            try:
                if p.suffix.lower() in EXTS and p.stat().st_mtime >= since - 1:
                    out.append(p)
            except OSError:
                continue
        if seen > 20000:
            break
    return sorted(out, key=lambda p: p.stat().st_mtime)[-limit:]


def missing_dependencies(z: zipfile.ZipFile) -> list[str]:
    """Declared runtime dependencies a .vsix neither carries in node_modules nor has bundled into its code."""
    names = set(z.namelist())
    if "extension/package.json" not in names:
        return []
    deps = list((json.loads(z.read("extension/package.json").decode("utf-8", "replace")).get("dependencies") or {}))
    absent = [d for d in deps if not any(n.startswith(f"extension/node_modules/{d}/") for n in names)]
    if not absent:
        return []
    code = ""
    for n in names:
        if n.endswith((".js", ".cjs", ".mjs")) and "/node_modules/" not in n and z.getinfo(n).file_size < 5_000_000:
            code += z.read(n).decode("utf-8", "replace") + "\n"
    # a bundler writes the dependency into the file; only one still loaded by its name at run time is missing
    return [d for d in absent if re.search(rf"""(?:require\(|from\s+|import\(|import\s+)\s*["']{re.escape(d)}(?:/[^"']*)?["']""", code)]


def describe(path: Path, root: Path) -> tuple[str, list[str]]:
    """(a line on the package's contents, its missing runtime dependencies)."""
    try:
        with zipfile.ZipFile(path) as z:
            files = [i for i in z.infolist() if not i.is_dir()]
            missing = missing_dependencies(z) if path.suffix.lower() == ".vsix" else []
    except (OSError, ValueError, zipfile.BadZipFile, RuntimeError) as e:
        return f"{path.name}: cannot be opened as an archive ({type(e).__name__})", []
    top: dict[str, int] = {}
    for i in files:
        parts = i.filename.split("/")
        key = "/".join(parts[:2]) + ("/" if len(parts) > 2 else "")
        top[key] = top.get(key, 0) + 1
    shown = ", ".join(k + (f" ({n} files)" if n > 1 else "") for k, n in sorted(top.items(), key=lambda x: -x[1])[:15])
    line = f"{path.name}: {len(files)} files, {path.stat().st_size:,} bytes - {shown}"
    if missing:
        line += (f". NOT in the package: {', '.join(missing)} (a runtime dependency the code loads). The extension fails "
                 "with 'Cannot find module' after it is installed; package it with its dependencies or bundle them")
    return line, missing


def note(ctx, since: float) -> str:
    """The contents of the packages this command built; what is missing stays open until a later build has it."""
    rows = []
    open_rows = ctx.__dict__.setdefault("package_gaps", {})
    for p in new_packages(Path(ctx.root), since):
        line, missing = describe(p, Path(ctx.root))
        if missing or "cannot be opened" in line:  # what a good package holds is no news: 30 lists of jar files went to a model that had only started a build (2026-12-26)
            rows.append(line)
        for k in [k for k in open_rows if Path(k).suffix == p.suffix and Path(k).parent == p.parent]:
            open_rows.pop(k)  # rebuilt, also under a new version's name
        if missing:
            open_rows[str(p)] = missing
    return "\n[App: package contents]\n" + "\n".join(rows) if rows else ""
