"""wsl_env: the PHP / MySQL test server in WSL2 (Ubuntu + Apache + PHP + MySQL/MariaDB + phpMyAdmin + Composer).
The logic is in wsl.py (shared with the installer); this file is the model's door to it."""
from __future__ import annotations

import json
import re

from .. import policy
from .registry import S, ToolResult, gate, tool
from . import wsl

ACTIONS = ["status", "setup", "start", "stop", "site", "unsite", "run", "db", "sql", "test", "logs"]


def _j(d) -> str:
    return json.dumps(d, ensure_ascii=False, indent=1)


def _owner(ctx) -> str:
    """Whose sites this call may see: the chat's project, or the chat itself (as the Environment panel keys them)."""
    from .. import environment
    return environment.owner_key(getattr(ctx, "project", None), (getattr(ctx, "owner", "") or "").split(":")[0])


@tool("wsl_env", '<tool name="wsl_env" action="status"></tool>',
      "PHP / MySQL test server in WSL2 on Windows: Ubuntu + Apache + PHP 8 + MySQL (or the MariaDB already there) + "
      "phpMyAdmin + Composer. Use it for every PHP, Laravel, WordPress or MySQL site you build or test. "
      "action=status (what is installed, urls, the database user and password, served sites, rules: read it first) | "
      "setup (installs only what is missing, once: WSL itself, Ubuntu, the packages; 5-20 min) | start / stop "
      "(Apache + MySQL) | site (path=project folder: served on its own port, returns the url; copy=true serves a copy "
      "inside Linux: faster and writable) | unsite (name=) | run (body = bash command, cwd=folder: composer, php "
      "artisan, phpunit, apt...) | db (name=: creates a utf8mb4 database, returns the DSN and credentials) | sql "
      "(db=, body = SQL; or path=dump.sql to import) | test (path= and/or url=: php -l on every file, PHPUnit/Pest "
      "when present, the page requested and PHP errors in it and in the Apache log) | logs (name=site). "
      "Open the site url with the browser tools to click through it.",
      {"action": S("Action", enum=ACTIONS), "path": S("Project folder (Windows path) or .sql file"),
       "cwd": S("Folder for action=run"), "name": S("Site name (unsite, logs, test) or database name (db)"),
       "db": S("Database for action=sql"), "url": S("Page to request for action=test"),
       "copy": {"type": "boolean", "description": "site: serve a copy inside Linux (faster, writable)"},
       "command": S("Bash command for action=run (or the SQL for action=sql)"),
       "timeout": {"type": "integer", "description": "run: seconds (default 900)"}},
      main="command", required=("action",))
async def wsl_env(ctx, args, body):
    action = (args.get("action") or "status").strip().lower()
    text = (args.get("command") or body or args.get("sql") or args.get("query") or args.get("cmd") or "").strip()
    # A closing tag of the call that ended up inside the command ("bash: syntax error near `</tool>'", live run).
    text = re.sub(r"(?:\n[ \t]*</(?:tool|tools|parameter|command|wsl_env|function|invoke)>[ \t]*)+\s*$", "", text).strip()
    # The command / SQL wrapped in a tag of its own (<sql>CREATE TABLE ...</sql>): MariaDB got the tags as SQL.
    if (w := re.fullmatch(r"<(sql|query|command|cmd|body|code|script|bash)>\s*(.*?)\s*</\1>", text, re.S | re.I)):
        text = w.group(2)
    owner = _owner(ctx)
    try:
        if action == "status":
            return ToolResult(True, _j(await wsl.status(owner, ctx.root)))
        if action == "setup":
            if msg := await gate(ctx, {"tool": "wsl_env", "command": "WSL: install Ubuntu + Apache + PHP + MySQL + phpMyAdmin"},
                                 policy.decide_command("apt-get install apache2 php mysql-server phpmyadmin", ctx.mode)):
                return ToolResult(False, msg)
            last, sid = [-1.0], [None]

            def meter(frac: float, detail: str) -> None:
                # one step in the chat, updated in place: percent and what is being installed
                if ctx.live and (frac - last[0] >= 0.01 or frac >= 1):
                    last[0] = frac
                    sid[0] = ctx.live("note", f"WSL PHP/MySQL setup {int(frac * 100)}% · {detail}",
                                      "done" if frac >= 1 else "running", {"tool": "wsl_env", "frac": round(frac, 3)}, sid[0])
            try:
                st = await wsl.setup(meter=meter)
            except wsl.NeedsRestart as e:
                return ToolResult(False, f"RESTART NEEDED: {e} Tell the user; nothing else can be done before it.")
            st.pop("rules", None)
            return ToolResult(True, "PHP/MySQL server ready: " + _j(st) + "\nNext: wsl_env action=site path=<project>.")
        if action in ("start", "stop"):
            return ToolResult(True, await wsl.services(action == "start"))
        if action == "site":
            path = args.get("path") or str(ctx.shell_cwd or ctx.root)
            target = policy.resolve_in(ctx.root, path, allow_outside=True)
            if not target.is_dir():
                return ToolResult(False, f"not a folder: {target}")
            return ToolResult(True, _j(await wsl.site(str(target), copy=str(args.get("copy", "")).lower() in ("true", "1", "yes"),
                                                       name=args.get("name"), owner=owner)))
        if action == "unsite":
            wsl.own_site(args.get("name") or "", owner, ctx.root)
            return ToolResult(True, _j(await wsl.site_down(args.get("name") or "")))
        if action == "run":
            if not text:
                return ToolResult(False, "action=run needs the bash command as the body")
            if msg := await gate(ctx, {"tool": "wsl_env", "command": text}, policy.decide_command(text, ctx.mode)):
                return ToolResult(False, msg)
            cwd = args.get("cwd")
            cwd = (str(policy.resolve_in(ctx.root, cwd, allow_outside=True)) if cwd and (not cwd.startswith("/") or cwd.startswith("/mnt/"))
                   else cwd or str(ctx.shell_cwd or ctx.root))
            from .. import environment  # the project's variables (Environment panel) for composer / artisan / phpunit
            exports = environment.wsl_exports(environment.get_env(
                environment.owner_key(ctx.project, (ctx.owner or "").split(":")[0])))
            code, out = await wsl.run(exports + text, cwd, timeout=float(args.get("timeout") or 900))
            ctx.commands.append(f"wsl: {text}")
            return ToolResult(code == 0, f"exit {code}\n{out[-5000:]}")
        if action == "db":
            name = args.get("name") or args.get("db") or ""
            if not name and (m := re.search(r"[\"']?(?:name|db|database)[\"']?\s*[:=]\s*[\"']?([A-Za-z0-9_]+)", text)):
                name = m.group(1)  # the name written into the body ({"name": "shop"} or name=shop)
            elif not name and re.fullmatch(r"[A-Za-z0-9_]{1,64}", text):
                name = text
            return ToolResult(True, _j(await wsl.db(name)))
        if action == "sql":
            path = args.get("path") or args.get("file") or args.get("source") or args.get("sql_file")
            # The file named instead of SQL: sql="db/schema.sql", or a "SOURCE /mnt/e/.../schema.sql;" line (the
            # mysql client then could not open a guessed path, or the name itself went to MariaDB as SQL: 550B live).
            if not path and (m := re.fullmatch(r"(?:(?:SOURCE|\\\.)\s+)?['\"]?([^\s'\";]+\.sql)['\"]?\s*;?", text, re.I)):
                path, text = m.group(1), ""
            if path:
                p = policy.resolve_in(ctx.root, path, allow_outside=True)
                if not p.exists() and (alt := ctx.root / p.name).exists():
                    p = alt
                if not p.exists():
                    hits = [str(h.relative_to(ctx.root)).replace("\\", "/") for h in ctx.root.rglob(p.name)][:5]
                    given = "/" + path.replace("\\", "/").lower().lstrip("/")
                    same = [h for h in hits if given.endswith("/" + h.lower())]
                    if len(same) == 1:  # a guessed absolute path of this very file (/mnt/e/<another folder>/db/x.sql)
                        p = ctx.root / same[0]
                if not p.exists():
                    return ToolResult(False, f"SQL file not found: {path}. Paths are relative to the task folder"
                                      + (f"; files with that name: {', '.join(hits)}" if hits else "") + ".")
                path = str(p)
            elif not text:
                return ToolResult(False, "action=sql needs the SQL as the body, or path=dump.sql")
            if re.search(r"\b(drop\s+database|drop\s+user)\b", text, re.I):
                if msg := await gate(ctx, {"tool": "wsl_env", "command": text[:300]},
                                     policy.Decision("allow" if ctx.mode == "full" else "ask", "dangerous", ["drops a database or user"])):
                    return ToolResult(False, msg)
            code, out = await wsl.sql(text, args.get("db") or "", path or "")
            return ToolResult(code == 0, out[-5000:] or ("done" if code == 0 else f"exit {code}"))
        if action == "test":
            path = args.get("path")
            if path:
                path = str(policy.resolve_in(ctx.root, path, allow_outside=True))
            if not (path or args.get("url") or args.get("name")):
                path = str(ctx.root)
            wsl.own_site(args.get("name") or "", owner, ctx.root)
            res = await wsl.test(path or "", args.get("url") or "", args.get("name") or "", owner, ctx.root)
            return ToolResult(bool(res.get("ok")), _j(res))
        if action == "logs":
            wsl.own_site(args.get("name") or "", owner, ctx.root)
            return ToolResult(True, (await wsl.logs(args.get("name") or ""))[-5000:])
        return ToolResult(False, f"unknown action {action}; one of: {', '.join(ACTIONS)}")
    except wsl.WslError as e:
        return ToolResult(False, f"{e}")

