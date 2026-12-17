"""AI IQ 300 MCP in the other AI programs of this computer with one click (Settings > MCP > AI IQ 300 MCP > Programs).

Each client keeps its MCP servers in its own configuration: Claude Desktop, Cursor, VS Code, Windsurf and Gemini CLI in a
JSON file, Codex CLI in config.toml, Claude Code through its own `claude mcp add/remove` (its ~/.claude.json is written by
the program itself and only read here). Adding merges one entry named aiiq-300 into the file and keeps every other entry;
the file is copied to <name>.aiiq-backup once before the first change, a file that cannot be read is never overwritten,
and the write is atomic. When the token or the address changes, every client the app added is updated (refresh_added).
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

HOME = Path.home()
NAME = "aiiq-300"
TOML_NAME = "aiiq_300"  # a bare TOML key (Codex reads [mcp_servers.aiiq_300])


def _appdata() -> Path:
    if sys.platform == "win32":
        return Path(os.environ.get("APPDATA") or HOME / "AppData" / "Roaming")
    if sys.platform == "darwin":
        return HOME / "Library" / "Application Support"
    return Path(os.environ.get("XDG_CONFIG_HOME") or HOME / ".config")


def _clients() -> list[dict]:
    app = _appdata()
    return [
        {"id": "claude_desktop", "label": "Claude Desktop", "kind": "json", "key": "mcpServers", "style": "stdio",
         "path": app / "Claude" / "claude_desktop_config.json", "probe": app / "Claude"},
        {"id": "claude_code", "label": "Claude Code", "kind": "cli", "path": HOME / ".claude.json", "probe": None},
        {"id": "codex", "label": "Codex CLI", "kind": "toml", "path": HOME / ".codex" / "config.toml", "probe": HOME / ".codex"},
        {"id": "cursor", "label": "Cursor", "kind": "json", "key": "mcpServers", "style": "url",
         "path": HOME / ".cursor" / "mcp.json", "probe": HOME / ".cursor"},
        {"id": "vscode", "label": "VS Code", "kind": "json", "key": "servers", "style": "vscode",
         "path": app / "Code" / "User" / "mcp.json", "probe": app / "Code" / "User"},
        {"id": "windsurf", "label": "Windsurf", "kind": "json", "key": "mcpServers", "style": "windsurf",
         "path": HOME / ".codeium" / "windsurf" / "mcp_config.json", "probe": HOME / ".codeium" / "windsurf"},
        {"id": "gemini", "label": "Gemini CLI", "kind": "json", "key": "mcpServers", "style": "gemini",
         "path": HOME / ".gemini" / "settings.json", "probe": None},
    ]


def _claude_cli() -> str:
    try:
        from . import external_agents
        return external_agents.find("claude") or shutil.which("claude") or ""
    except Exception:  # noqa: BLE001
        return shutil.which("claude") or ""


def _installed(c: dict) -> bool:
    if c["id"] == "claude_code":
        return bool(_claude_cli())
    if c["id"] == "gemini":
        return bool(shutil.which("gemini")) or c["path"].is_file()
    if c["id"] == "codex":
        try:
            from . import external_agents
            if external_agents.find("codex"):
                return True
        except Exception:  # noqa: BLE001
            pass
    return bool(c["probe"] and c["probe"].is_dir())


def entry(style: str, url: str, token: str, python: str = "", proxy: str = "") -> dict:
    auth = {"Authorization": f"Bearer {token}"}
    if style == "stdio":
        return {"command": python, "args": [proxy, url], "env": {"AIIQ_MCP_TOKEN": token}}
    if style == "vscode":
        return {"type": "http", "url": url, "headers": auth}
    if style == "windsurf":
        return {"serverUrl": url, "headers": auth}
    if style == "gemini":
        return {"httpUrl": url, "headers": auth}
    return {"url": url, "headers": auth}


def toml_block(url: str, token: str) -> str:
    return (f'[mcp_servers.{TOML_NAME}]\nurl = "{url}"\nhttp_headers = {{ "Authorization" = "Bearer {token}" }}\n'
            "tool_timeout_sec = 3600\n")


_SECTION = re.compile(rf"^\[mcp_servers\.{TOML_NAME}(\.[^\]]*)?\]\s*$", re.M)


def _toml_without(text: str) -> str:
    """The config without our [mcp_servers.aiiq_300] section (and its sub-tables), everything else as it was."""
    out, skip = [], False
    for line in text.splitlines(keepends=True):
        s = line.strip()
        if s.startswith("["):
            skip = bool(_SECTION.match(s))
        if not skip:
            out.append(line)
    return "".join(out).rstrip() + ("\n" if out else "")


def _backup(path: Path) -> None:
    b = path.with_name(path.name + ".aiiq-backup")
    if path.is_file() and not b.exists():
        shutil.copy2(path, b)


def _write(path: Path, text: str) -> None:
    from .config import atomic_write
    path.parent.mkdir(parents=True, exist_ok=True)
    _backup(path)
    atomic_write(path, text)


def _read_json(path: Path) -> dict:
    if not path.is_file():
        return {}
    raw = path.read_text(encoding="utf-8-sig").strip()
    if not raw:
        return {}
    # VS Code and Gemini files may hold // comments: those are kept out of our parse only if the file has none
    data = json.loads(raw)
    if not isinstance(data, dict):
        raise ValueError("the file is not a JSON object")
    return data


def _current(c: dict) -> dict | None:
    """Our entry in this client's configuration (None when absent)."""
    try:
        if c["kind"] == "toml":
            text = c["path"].read_text(encoding="utf-8") if c["path"].is_file() else ""
            m = re.search(rf"^\[mcp_servers\.{TOML_NAME}\]\s*$(.*?)(?=^\[|\Z)", text, re.M | re.S)
            if not m:
                return None
            body = m.group(1)
            url = re.search(r'^url\s*=\s*"([^"]*)"', body, re.M)
            tok = re.search(r'Bearer ([^"]+)"', body)
            return {"url": url.group(1) if url else "", "token": tok.group(1) if tok else ""}
        data = _read_json(c["path"])
        if c["kind"] == "cli":
            e = (data.get("mcpServers") or {}).get(NAME)
        else:
            e = (data.get(c["key"]) or {}).get(NAME)
        if not isinstance(e, dict):
            return None
        url = e.get("url") or e.get("serverUrl") or e.get("httpUrl") or ((e.get("args") or [None, ""])[-1])
        tok = (e.get("env") or {}).get("AIIQ_MCP_TOKEN") or str((e.get("headers") or {}).get("Authorization") or "").removeprefix("Bearer ")
        return {"url": url or "", "token": tok or ""}
    except (OSError, ValueError):
        return {"unreadable": True}


def status(url: str, token: str) -> list[dict]:
    out = []
    for c in _clients():
        cur = _current(c)
        out.append({"id": c["id"], "label": c["label"], "installed": _installed(c), "path": str(c["path"]),
                    "method": c["kind"], "added": bool(cur and not cur.get("unreadable")),
                    "unreadable": bool(cur and cur.get("unreadable")),
                    "current": bool(cur and cur.get("url") == url and cur.get("token") == token)})
    return out


def _run_claude(args: list[str]) -> tuple[int, str]:
    exe = _claude_cli()
    if not exe:
        raise RuntimeError("Claude Code was not found on this computer")
    p = subprocess.run([exe, *args], capture_output=True, text=True, timeout=60,
                       creationflags=0x08000000 if os.name == "nt" else 0)
    return p.returncode, (p.stdout + p.stderr).strip()


def add(cid: str, url: str, token: str, python: str, proxy: str) -> None:
    c = next((x for x in _clients() if x["id"] == cid), None)
    if not c:
        raise ValueError(f"Unknown program: {cid}")
    if c["kind"] == "cli":
        if _current(c):
            _run_claude(["mcp", "remove", "--scope", "user", NAME])
        code, out = _run_claude(["mcp", "add", "--scope", "user", "--transport", "http", NAME, url,
                                 "--header", f"Authorization: Bearer {token}"])
        if code:
            raise RuntimeError(out[-400:] or f"claude mcp add exited with {code}")
        return
    if c["kind"] == "toml":
        text = c["path"].read_text(encoding="utf-8") if c["path"].is_file() else ""
        rest = _toml_without(text)
        _write(c["path"], (rest + "\n" if rest.strip() else "") + toml_block(url, token))
        return
    try:
        data = _read_json(c["path"])
    except ValueError as e:
        raise RuntimeError(f"{c['path']} could not be read ({e}); it was left as it is") from e
    servers = data.get(c["key"]) if isinstance(data.get(c["key"]), dict) else {}
    servers[NAME] = entry(c["style"], url, token, python, proxy)
    data[c["key"]] = servers
    _write(c["path"], json.dumps(data, indent=2, ensure_ascii=False) + "\n")


def remove(cid: str) -> None:
    c = next((x for x in _clients() if x["id"] == cid), None)
    if not c:
        raise ValueError(f"Unknown program: {cid}")
    if c["kind"] == "cli":
        code, out = _run_claude(["mcp", "remove", "--scope", "user", NAME])
        if code and "not found" not in out.lower():
            raise RuntimeError(out[-400:] or f"claude mcp remove exited with {code}")
        return
    if not c["path"].is_file():
        return
    if c["kind"] == "toml":
        _write(c["path"], _toml_without(c["path"].read_text(encoding="utf-8")))
        return
    data = _read_json(c["path"])
    if isinstance(data.get(c["key"]), dict) and NAME in data[c["key"]]:
        data[c["key"]].pop(NAME)
        _write(c["path"], json.dumps(data, indent=2, ensure_ascii=False) + "\n")


def refresh_added(url: str, token: str, python: str, proxy: str) -> list[str]:
    """The new token / address written into every client that already has AI IQ 300 (after a renewal)."""
    done = []
    for s in status(url, token):
        if s["added"] and not s["current"]:
            try:
                add(s["id"], url, token, python, proxy)
                done.append(s["id"])
            except Exception:  # noqa: BLE001 - the Programs list shows it as out of date
                pass
    return done


def codex_has_us() -> bool:
    """Codex reads ~/.codex/config.toml also when this app starts it: its copy of AI IQ 300 is switched off there."""
    p = HOME / ".codex" / "config.toml"
    try:
        return p.is_file() and bool(_SECTION.search(p.read_text(encoding="utf-8")))
    except OSError:
        return False
