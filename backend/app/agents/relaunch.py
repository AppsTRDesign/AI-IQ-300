"""Start a chat's finished project again: "Live preview" on the factory board, "Start again" under Servers.

A task's own server ends with the task (or with the app). What starts the project again is known, best first: the command
that really served its pages in this chat, then the README's run line in the folder its own "cd" names, then the project's
files. Each one counts only when its first page answers; "php -S localhost:8000" run in the project folder instead of
public/ answered 404 on every page and was shown as the running site (2026-12-24)."""
from __future__ import annotations

import json
import os
import re
import sys
from pathlib import Path

RUN_LINE = re.compile(r"^\s*(?:\$\s*|>\s*)?((?:npm (?:start|run (?:dev|start|serve))|node \S+\.m?js(?: -[\w-]+)*|"
                      r"python3? (?:\S+\.py)(?: (?:runserver|-[\w-]+))*|php -S \S+(?: -t \S+)?(?: \S+\.php)?|php artisan serve|flask run|"
                      r"uvicorn \S+(?: -[\w-]+(?: (?!-)\S+)?)*))\s*(?:#.*)?$")
CD_LINE = re.compile(r"^\s*(?:\$\s*|>\s*)?cd\s+[\"']?([^\"'&;|]+?)[\"']?\s*$")
WEB_DIRS = ("public", "web", "www", "htdocs", "public_html", ".", "src")
SKIP = {"node_modules", "vendor", "dist", "release", "__pycache__", "venv", "docs", "tests", "database"}


def _from_chat(sid: str) -> list[dict]:
    """The servers this chat's tasks started that answered with a page, newest first."""
    from .. import db
    out = []
    for r in db.query("SELECT meta FROM messages WHERE session_id=? AND role='assistant' ORDER BY id DESC LIMIT 12", (sid,)):
        try:
            steps = json.loads(r["meta"] or "{}").get("steps") or []
        except (TypeError, ValueError):
            continue
        for s in reversed(steps):
            d = s.get("data") or {}
            if s.get("kind") != "process" or d.get("tool") != "start" or not (d.get("listening") and 200 <= int(d.get("http_status") or 0) < 400):
                continue
            args = d.get("args") or {}
            cmd = str(s.get("title") or "").strip()
            if cmd and not cmd.endswith("…") and "\n" not in cmd:
                out.append({"command": cmd, "cwd": str(args.get("cwd") or "."), "shell": str(args.get("shell") or "")})
    return out


def _from_readme(root: Path) -> list[dict]:
    out = []
    for base in (root, *(d for d in _below(root))):
        for name in ("README.md", "readme.md", "README.txt"):
            p = base / name
            try:
                text = p.read_text(encoding="utf-8", errors="replace")[:60_000] if p.is_file() else ""
            except OSError:
                continue
            folder = base
            for line in text.splitlines():
                if line.strip().startswith("```"):
                    folder = base  # each block of commands begins in the project folder
                elif m := CD_LINE.match(line):
                    there = folder / m.group(1).strip()
                    folder = there if there.is_dir() else folder  # "cd my-project": that is the folder we stand in
                elif m := RUN_LINE.match(line.split(" && ")[-1] if line.count(" && ") else line):
                    where = folder
                    for part in line.split(" && ")[:-1]:
                        if (c := CD_LINE.match(part)) and (where / c.group(1).strip()).is_dir():
                            where = where / c.group(1).strip()
                    out.append({"command": m.group(1).strip(), "cwd": str(where)})
            if text:
                break
    return out


def _below(root: Path) -> list[Path]:
    try:
        return sorted(d for d in root.iterdir() if d.is_dir() and d.name not in SKIP and not d.name.startswith("."))[:12]
    except OSError:
        return []


def _from_files(root: Path) -> list[dict]:
    out = []
    for base in (root, *_below(root)):
        try:
            pkg = json.loads((base / "package.json").read_text(encoding="utf-8")) if (base / "package.json").is_file() else {}
        except (OSError, ValueError):
            pkg = {}
        scripts = pkg.get("scripts") or {}
        for name in ("start", "dev", "serve"):
            if name in scripts:
                out.append({"command": "npm start" if name == "start" else f"npm run {name}", "cwd": str(base)})
        out += [{"command": f"node {js}", "cwd": str(base)} for js in ("server.js", "app.js", "index.js", "server.mjs")
                if (base / js).is_file() and ".listen(" in (base / js).read_text("utf-8", "replace")]  # a page's own script serves nothing
        if (base / "manage.py").is_file():
            out.append({"command": "python manage.py runserver", "cwd": str(base)})
        out += [{"command": f"python {py}", "cwd": str(base)} for py in ("run.py", "app.py", "main.py", "server.py") if (base / py).is_file()]
    php = next((d for base in (root, *_below(root)) for x in WEB_DIRS if (d := base / x).is_dir() and (d / "index.php").is_file()), None)
    if php:
        out.append({"command": "php -S 127.0.0.1:8090", "cwd": str(php.resolve())})
    from ..tools.pagewalk import _templates
    # pages a program fills in (Flask's templates/) are no site of their own: served as files they showed their tags and no style (finding 1411)
    html = next((d for base in (root, *_below(root)) for x in WEB_DIRS if (d := base / x).is_dir() and (d / "index.html").is_file() and not _templates(d)), None)
    if html:
        out.append({"command": f'"{sys.executable}" -m http.server 8090 --bind 127.0.0.1', "cwd": str(html.resolve()), "shown": "http.server"})
    return out


def candidates(sid: str, root: Path) -> list[dict]:
    seen, out = set(), []
    for c in (*_from_chat(sid), *_from_readme(root), *_from_files(root)):
        cwd = Path(c["cwd"]) if Path(c["cwd"]).is_absolute() else root / c["cwd"]
        key = (c["command"], os.path.normcase(str(cwd)))
        if key not in seen and cwd.is_dir():
            seen.add(key)
            out.append({**c, "cwd": str(cwd)})
    return out[:8]


async def start(ctx, sid: str, root: Path) -> dict:
    """{url, command} of the project's server, running and answering; else {error: what the last try printed}."""
    from ..process_manager import manager
    from ..tools import ports
    from ..tools.shell_tools import _port_busy, _port_of
    from ..tools.shell_tools import start as start_tool
    said, second = "", None
    for c in candidates(sid, root):
        cmd = c["command"]
        if (port := _port_of(cmd)) and _port_busy(port):
            cmd = re.sub(rf"(?<!\d){port}(?!\d)", str(ports.free(port)), cmd)  # another project holds it: beside it, not in its place
        shell = c.get("shell") or ("powershell" if os.name == "nt" else "bash")
        res = await start_tool(ctx, {"lifetime": "session", "shell": shell, "cwd": c["cwd"]}, f"& {cmd}" if cmd.startswith('"') and shell == "powershell" else cmd)
        info = manager.procs.get((res.data or {}).get("process_id") or "")
        status = int((res.data or {}).get("http_status") or 0)
        if info is not None:
            info.label = c.get("shown") or cmd
        if res.ok and info is not None and info.port:
            here = {"url": f"http://localhost:{info.port}/", "command": cmd, "id": info.id}
            if 200 <= status < 400 or status in (401, 403):
                if second:
                    await manager.stop(second["id"])
                return here
            if status >= 500 and not second:  # it runs and says what is wrong with it: better than nothing
                second = here
                continue
        said = (res.output or "")[-800:]
        if info is not None:
            await manager.stop(info.id)
    return second or {"error": said}
