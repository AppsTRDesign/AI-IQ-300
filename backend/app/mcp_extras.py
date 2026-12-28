"""MCP extras for Settings > MCP: connector logos, installing a server from a file, finding servers on this computer.

Logos: a connector's own icon (catalog `icon`), else its site's icon (apple-touch-icon / <link rel=icon> / favicon),
else Google's favicon service; fetched once into data/icons and served from there. A server the user added gets the
logo of its website (MCP serverInfo.websiteUrl) or of its address' domain.

Files: an MCP bundle (.mcpb / .dxt: a zip with manifest.json, the format Claude Desktop installs), a zip of a Python
(pyproject.toml) or Node (package.json) MCP server, or a Blender extension zip (blender_manifest.toml: it installs into
Blender, which then opens a local port the app connects to). Staged first, installed after the user confirms.

This computer: llama.cpp-style "connect to the port a server opened": common local ports are asked for an MCP
`initialize` (Streamable HTTP /mcp, legacy /sse) and the ones that answer are offered with one click.
"""
from __future__ import annotations

import asyncio
import hashlib
import json
import os
import re
import secrets
import shutil
import sys
import time
import zipfile
from pathlib import Path
from urllib.parse import urljoin, urlsplit

from .config import DATA_DIR, load_settings

ICON_DIR = DATA_DIR / "icons"
BUNDLE_DIR = DATA_DIR / "mcp_bundles"
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131 Safari/537.36"
_DOMAIN = re.compile(r"^(?=.{3,120}$)[a-z0-9-]+(\.[a-z0-9-]+)+$")
_MISS: dict[str, float] = {}  # icons that could not be fetched: not asked again for an hour
_LOCKS: dict[str, asyncio.Lock] = {}


# ---------------------------------------------------------------------------------------------------------- logos
def root_domain(host: str) -> str:
    """mcp.notion.com -> notion.com; api.githubcopilot.com -> githubcopilot.com (the brand's site, not the API's)."""
    host = (host or "").lower().strip(".")
    parts = host.split(".")
    if len(parts) <= 2:
        return host
    two = ".".join(parts[-2:])
    if re.fullmatch(r"(co|com|org|net|gov|ac|edu)\.[a-z]{2}", two):
        return ".".join(parts[-3:])
    return two


def _target(key: str = "", domain: str = "", gh: str = "", src: str = "", sid: str = "") -> tuple[str, str] | None:
    """What to fetch: ("url", <image url>) or ("site", <domain>)."""
    from .mcp_catalog import entry
    if sid:
        from . import mcp_client
        e = entry(sid)
        if e:
            key = sid
        else:
            cfg = (load_settings().get("mcp_servers") or {}).get(sid) or {}
            if cfg.get("managed") == "google":  # google-calendar: the product's own logo (all nine gave a 404, 2026-12-28)
                e = entry(sid.removeprefix("google-"))
                return ("url", e["icon"]) if e and e.get("icon") else ("site", (e or {}).get("domain") or "workspace.google.com")
            s = mcp_client._servers.get(sid)
            info = (s.cfg.get("_server_info") if s else None) or {}
            icons = [i for i in info.get("icons") or [] if isinstance(i, dict) and str(i.get("src", "")).startswith("https://")]
            if icons:
                return ("url", icons[0]["src"])
            site = info.get("websiteUrl") or cfg.get("url") or ""
            host = urlsplit(site).hostname or ""
            if host and host not in ("localhost", "127.0.0.1") and not re.fullmatch(r"[\d.]+", host):
                domain = root_domain(host) if not info.get("websiteUrl") else host
            elif m := re.search(r"@([a-z0-9-]+)/", " ".join(cfg.get("args") or [])):
                gh = m[1]  # an npm scope is usually the GitHub organisation of the same name
            else:
                return None
    if key:
        e = entry(key)
        if not e:
            return None
        if e.get("icon"):
            return ("url", e["icon"])
        domain = e.get("domain") or ""
    if gh:
        return ("url", f"https://github.com/{gh}.png?size=96") if re.fullmatch(r"[A-Za-z0-9-]{1,39}", gh) else None
    if src:
        return ("url", src) if src.startswith("https://") and len(src) < 500 else None
    domain = domain.lower().strip()
    return ("site", domain) if _DOMAIN.match(domain) else None


def about(sid: str, cfg: dict, tools: list, lang: str) -> str:
    """One line on what a server is for, for the lists where the user picks one: the catalog's words, the server's own, or its tools."""
    from . import mcp_client
    from .mcp_catalog import CATALOG, entry
    url = str(cfg.get("url") or "").rstrip("/")
    e = entry(sid.removeprefix("google-") if cfg.get("managed") == "google" else sid) or (url and next((x for x in CATALOG if str(x.get("url") or "").rstrip("/") == url), None))
    if e and (text := (e.get("desc") or {}).get(lang) or (e.get("desc") or {}).get("en")):
        return text
    s = mcp_client._servers.get(sid)
    info = (s.cfg.get("_server_info") if s else None) or {}
    said = str(cfg.get("description") or info.get("description") or (s.cfg.get("_instructions") if s else "") or "")
    line = next((x.strip(" #*") for x in said.splitlines() if len(x.strip(" #*")) > 12), "")
    if line:
        return line if len(line) <= 160 else line[:159].rsplit(" ", 1)[0] + "…"
    names = [str(x.get("name") or "").replace("_", " ") for x in tools if isinstance(x, dict)]
    return ", ".join(names[:5]) + (f" +{len(names) - 5}" if len(names) > 5 else "") if names else str(info.get("title") or "")


async def _get_image(c, url: str) -> tuple[bytes, str] | None:
    try:
        r = await c.get(url)
    except Exception:  # noqa: BLE001
        return None
    ct = r.headers.get("content-type", "").split(";")[0].strip().lower()
    if r.status_code != 200 or len(r.content) < 80 or len(r.content) > 600_000:
        return None
    if not ct.startswith("image/"):
        head = r.content[:200].lstrip()
        if head.startswith(b"<svg") or (head.startswith(b"<?xml") and b"<svg" in r.content[:600]):
            ct = "image/svg+xml"
        elif r.content[:4] in (b"\x00\x00\x01\x00", b"\x89PNG"):
            ct = "image/png" if r.content[:4] == b"\x89PNG" else "image/x-icon"
        else:
            return None
    return r.content, ct


async def _site_icon(c, domain: str) -> tuple[bytes, str] | None:
    """The best icon the site itself names (apple-touch-icon, the largest rel=icon, an SVG), then /favicon.ico."""
    cands: list[tuple[int, str]] = []
    for base in (f"https://{domain}/", f"https://www.{domain}/"):
        try:
            r = await c.get(base)
        except Exception:  # noqa: BLE001
            continue
        if r.status_code >= 400 or "html" not in r.headers.get("content-type", ""):
            continue
        html = r.text[:400_000]
        for tag in re.findall(r"<link\b[^>]*>", html, re.I):
            rel = (re.search(r'rel\s*=\s*["\']?([^"\'>]+)', tag, re.I) or [None, ""])[1].lower()
            href = (re.search(r'href\s*=\s*["\']?([^"\'\s>]+)', tag, re.I) or [None, ""])[1]
            if "icon" not in rel or not href or href.startswith("data:"):
                continue
            sizes = (re.search(r'sizes\s*=\s*["\']?(\d+)', tag, re.I) or [None, "0"])[1]
            size = int(sizes or 0)
            score = (180 if "apple-touch" in rel else 0) + (120 if href.lower().endswith(".svg") else min(size, 256))
            if "mask-icon" in rel:
                continue
            cands.append((score, urljoin(str(r.url), href.replace("&amp;", "&"))))
        break
    for _, u in sorted(cands, reverse=True)[:4]:
        if img := await _get_image(c, u):
            return img
    return await _get_image(c, f"https://{domain}/favicon.ico")


async def icon(link: str = "", **kw) -> tuple[bytes, str] | None:
    """The logo bytes and type for /api/mcp-icon (cached on disk; misses are not asked again for an hour).
    link: a link's site in a chat. "seen" only looks at what is stored; "own" asks that site and nobody else."""
    import httpx
    tgt = _target(**kw)
    if not tgt:
        return None
    h = hashlib.sha1(f"{tgt[0]}:{tgt[1]}".encode()).hexdigest()[:20]
    meta = ICON_DIR / f"{h}.json"
    if meta.is_file():
        try:
            m = json.loads(meta.read_text("utf-8"))
            return (ICON_DIR / f"{h}.img").read_bytes(), m["type"]
        except (OSError, ValueError, KeyError):
            pass
    if link == "seen" or time.time() - _MISS.get(h, 0) < 3600:
        return None
    async with _LOCKS.setdefault(h, asyncio.Lock()):
        if meta.is_file():
            return await icon(link, **kw)
        async with httpx.AsyncClient(timeout=8, follow_redirects=True, headers={"User-Agent": UA}) as c:
            img = await _get_image(c, tgt[1]) if tgt[0] == "url" else await _site_icon(c, tgt[1])
            if not img and tgt[0] == "site" and not link:
                img = await _get_image(c, f"https://www.google.com/s2/favicons?domain={tgt[1]}&sz=128")
        if not img:
            _MISS[h] = time.time()
            return None
        ICON_DIR.mkdir(parents=True, exist_ok=True)
        (ICON_DIR / f"{h}.img").write_bytes(img[0])
        meta.write_text(json.dumps({"type": img[1], "target": list(tgt), "at": time.time()}), "utf-8")
        return img


_WARMED = False


async def warm_icons() -> None:
    """Fetch every connector logo once (8 at a time), so the gallery's first opening shows them at once."""
    global _WARMED
    if _WARMED:
        return
    _WARMED = True
    from .mcp_catalog import CATALOG
    sem = asyncio.Semaphore(8)

    async def one(cid: str) -> None:
        async with sem:
            try:
                await icon(key=cid)
            except Exception:  # noqa: BLE001  offline: the UI shows initials
                pass
    await asyncio.gather(*(one(e["id"]) for e in CATALOG))


def icon_url_for(item: dict) -> str:
    """The /api/mcp-icon address of a registry / npm / GitHub search result."""
    from urllib.parse import quote
    if item.get("icon_src"):
        return "/api/mcp-icon?src=" + quote(item["icon_src"], safe="")
    for u in (item.get("website") or "", item.get("url") or ""):
        host = urlsplit(u).hostname or ""
        if host and "smithery" not in host:
            return "/api/mcp-icon?domain=" + root_domain(host)
    m = re.search(r"github\.com/([A-Za-z0-9-]+)/", (item.get("homepage") or "") + "/")
    if m:
        return "/api/mcp-icon?gh=" + m[1]
    if item.get("source") == "github" and "/" in item.get("name", ""):
        return "/api/mcp-icon?gh=" + item["name"].split("/")[0]
    return ""


# ---------------------------------------------------------------------------------------------------------- files
_STAGED: dict[str, dict] = {}
MAX_UNPACKED = 600 * 1024 * 1024


class BundleError(Exception):
    pass


def _unzip(data_path: Path, target: Path) -> Path:
    """Extract safely (no paths outside target, size and count limits) and return the package root."""
    with zipfile.ZipFile(data_path) as z:
        infos = z.infolist()
        if len(infos) > 30000 or sum(i.file_size for i in infos) > MAX_UNPACKED:
            raise BundleError("the archive is too large to install")
        base = target.resolve()
        for i in infos:
            dest = (target / i.filename).resolve()
            if base != dest and base not in dest.parents:
                raise BundleError(f"unsafe path in the archive: {i.filename}")
        z.extractall(target)
    entries = [p for p in target.iterdir() if p.name not in ("__MACOSX",)]
    if len(entries) == 1 and entries[0].is_dir() and not any(
            (target / n).exists() for n in ("manifest.json", "pyproject.toml", "package.json", "blender_manifest.toml")):
        return entries[0]
    return target


def _slug(text: str) -> str:
    return re.sub(r"[^a-z0-9_-]+", "-", (text or "").lower()).strip("-")[:32] or "mcp"


def _which(cmd: str) -> str | None:
    return shutil.which(cmd) or shutil.which(cmd, path=os.path.dirname(sys.executable))


def _analyze(root: Path, filename: str) -> dict:
    """What the package is and how it runs."""
    man = root / "manifest.json"
    if man.is_file():
        try:
            m = json.loads(man.read_text("utf-8"))
        except ValueError as e:
            raise BundleError(f"manifest.json is not valid JSON: {e}") from None
        if isinstance(m, dict) and (m.get("server") or m.get("manifest_version") or m.get("dxt_version")):
            srv = m.get("server") or {}
            cfg = dict(srv.get("mcp_config") or {})
            over = ((cfg.pop("platform_overrides", None) or {}).get("win32" if sys.platform == "win32" else sys.platform)) or {}
            cfg.update(over)
            if not cfg.get("command"):
                kind, entry = srv.get("type", ""), srv.get("entry_point", "")
                cfg = ({"command": "node", "args": ["${__dirname}/" + entry]} if kind == "node" else
                       {"command": "uv", "args": ["run", "--directory", "${__dirname}", entry]} if kind in ("uv", "python") else
                       {"command": "${__dirname}/" + entry, "args": []})
            fields = []
            for k, f in (m.get("user_config") or {}).items():
                if isinstance(f, dict):
                    fields.append({"key": k, "title": f.get("title") or k, "description": f.get("description") or "",
                                   "type": f.get("type") or "string", "required": bool(f.get("required")),
                                   "sensitive": bool(f.get("sensitive")), "multiple": bool(f.get("multiple")),
                                   "default": f.get("default")})
            author = m.get("author") or {}
            return {"kind": "mcpb", "name": m.get("display_name") or m.get("name") or root.name,
                    "id": _slug(m.get("name") or root.name), "version": str(m.get("version") or ""),
                    "description": m.get("description") or "", "author": author.get("name") if isinstance(author, dict) else str(author),
                    "fields": fields, "mcp_config": cfg, "icon": m.get("icon") or "",
                    "tools": [t.get("name") for t in m.get("tools") or [] if isinstance(t, dict)][:40]}
    bm = root / "blender_manifest.toml"
    if bm.is_file():
        import tomllib
        try:
            b = tomllib.loads(bm.read_text("utf-8"))
        except (ValueError, OSError):
            b = {}
        return {"kind": "blender_addon", "name": b.get("name") or "Blender add-on", "id": _slug(b.get("id") or "blender"),
                "version": str(b.get("version") or ""), "description": b.get("tagline") or "",
                "author": b.get("maintainer") or "", "blender_min": b.get("blender_version_min") or "", "fields": []}
    pp = root / "pyproject.toml"
    if pp.is_file():
        import tomllib
        try:
            p = tomllib.loads(pp.read_text("utf-8")).get("project") or {}
        except ValueError:
            p = {}
        scripts = list((p.get("scripts") or {}).keys())
        if scripts:
            script = next((s for s in scripts if "mcp" in s), scripts[0])
            return {"kind": "python", "name": p.get("name") or root.name, "id": _slug(p.get("name") or root.name),
                    "version": str(p.get("version") or ""), "description": p.get("description") or "", "fields": [],
                    "mcp_config": {"command": "uv", "args": ["run", "--directory", "${__dirname}", script]}}
    pj = root / "package.json"
    if pj.is_file():
        try:
            p = json.loads(pj.read_text("utf-8"))
        except ValueError:
            p = {}
        b = p.get("bin")
        entry = (next(iter(b.values())) if isinstance(b, dict) and b else b if isinstance(b, str) else p.get("main") or "")
        if entry:
            return {"kind": "node", "name": p.get("name") or root.name, "id": _slug((p.get("name") or root.name).split("/")[-1]),
                    "version": str(p.get("version") or ""), "description": p.get("description") or "", "fields": [],
                    "npm_install": bool(p.get("dependencies")) and not (root / "node_modules").is_dir(),
                    "mcp_config": {"command": "node", "args": ["${__dirname}/" + entry.lstrip("./")]}}
    for script in ("server.py", "main.py", "mcp_server.py"):
        f = root / script
        if f.is_file() and re.search(r"\b(mcp|fastmcp)\b", f.read_text("utf-8", errors="replace")[:20000]):
            return {"kind": "python", "name": root.name, "id": _slug(root.name), "version": "", "description": "", "fields": [],
                    "mcp_config": {"command": "uv", "args": ["run", "--with", "mcp", "${__dirname}/" + script]}}
    raise BundleError(f"'{filename}' is not an MCP package: no manifest.json (MCP bundle), pyproject.toml, package.json "
                      "or MCP server script was found in it")


def stage(filename: str, tmp: Path) -> dict:
    """Unpack an uploaded file into a staging folder and say what it is (nothing is installed yet)."""
    for k in [k for k, v in _STAGED.items() if time.time() - v["at"] > 3600]:
        shutil.rmtree(_STAGED.pop(k)["dir"], ignore_errors=True)
    if not zipfile.is_zipfile(tmp):
        raise BundleError("the file is not a zip / .mcpb archive")
    token = secrets.token_urlsafe(9)
    d = BUNDLE_DIR / "_staging" / token
    d.mkdir(parents=True, exist_ok=True)
    try:
        root = _unzip(tmp, d)
        info = _analyze(root, filename)
    except (BundleError, zipfile.BadZipFile, OSError) as e:
        shutil.rmtree(d, ignore_errors=True)
        raise BundleError(str(e)) from None
    if info["kind"] == "blender_addon":
        # the zip itself is what Blender installs: kept next to the app's bundles, its folder can be opened
        keep = BUNDLE_DIR / "_addons"
        keep.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(tmp, keep / Path(filename).name)
        shutil.rmtree(d, ignore_errors=True)
        info["file"] = str(keep / Path(filename).name)
        return {**info, "token": ""}
    _STAGED[token] = {"dir": d, "root": root, "info": info, "at": time.time()}
    cfg = info.get("mcp_config") or {}
    preview = " ".join([cfg.get("command") or "", *(cfg.get("args") or [])]).replace("${__dirname}", "<folder>")
    need = os.path.basename(_subst(cfg.get("command") or "", str(root), {}))
    return {**{k: v for k, v in info.items() if k != "mcp_config"}, "token": token, "command": preview,
            "missing_program": "" if (_which(need) or Path(_subst(cfg.get("command") or "", str(root), {})).is_file()) else need}


def _subst(text: str, dirname: str, values: dict) -> str:
    home = Path.home()
    rep = {"__dirname": dirname, "HOME": str(home), "DESKTOP": str(home / "Desktop"), "DOCUMENTS": str(home / "Documents"),
           "DOWNLOADS": str(home / "Downloads"), "pathSeparator": os.sep, "/": os.sep}

    def f(m: re.Match) -> str:
        k = m[1]
        if k.startswith("user_config."):
            v = values.get(k[12:], "")
            return " ".join(map(str, v)) if isinstance(v, list) else str(v)
        return rep.get(k, m[0])
    text = str(text)
    end = text.rfind("}") + 1
    return re.sub(r"\$\{([^}]+)\}", f, text[:end]) + text[end:]


async def install(token: str, sid: str, values: dict) -> dict:
    """Move a staged package to data/mcp_bundles/<sid> and return its server settings (+ secret env)."""
    st = _STAGED.get(token)
    if not st:
        raise BundleError("this upload expired: choose the file again")
    info = st["info"]
    for f in info.get("fields") or []:
        if f["required"] and values.get(f["key"]) in (None, "", []):
            raise BundleError(f"'{f['title']}' is required")
    target = BUNDLE_DIR / sid
    if target.exists():
        shutil.rmtree(target, ignore_errors=True)
    shutil.move(str(st["root"]), str(target))
    shutil.rmtree(st["dir"], ignore_errors=True)
    _STAGED.pop(token, None)
    if info.get("npm_install"):
        npm = _which("npm")
        if not npm:
            raise BundleError("this package needs npm (Node.js) to install its dependencies")
        p = await asyncio.create_subprocess_exec(npm, "install", "--omit=dev", "--no-audit", "--no-fund", cwd=str(target),
                                                 stdout=asyncio.subprocess.DEVNULL, stderr=asyncio.subprocess.PIPE,
                                                 creationflags=0x08000000 if sys.platform == "win32" else 0)
        try:
            _, err = await asyncio.wait_for(p.communicate(), 600)
        except asyncio.TimeoutError:
            p.kill()
            raise BundleError("npm install took longer than 10 minutes") from None
        if p.returncode:
            raise BundleError("npm install failed: " + err.decode(errors="replace")[-300:])
    cfg = info.get("mcp_config") or {}
    vals = {k: v for k, v in (values or {}).items()}
    for f in info.get("fields") or []:
        if f["key"] not in vals and f.get("default") is not None:
            vals[f["key"]] = f["default"]
    args: list[str] = []
    for a in cfg.get("args") or []:
        m = re.fullmatch(r"\$\{user_config\.([^}]+)\}", str(a))
        if m and isinstance(vals.get(m[1]), list):
            args += [_subst(str(x), str(target), {}) for x in vals[m[1]]]
        else:
            a2 = _subst(a, str(target), vals)
            args.append(os.path.normpath(a2) if a2.startswith(str(target)) else a2)  # one kind of slash in a path
    env = {k: _subst(v, str(target), vals) for k, v in (cfg.get("env") or {}).items()}
    command = _subst(cfg.get("command") or "", str(target), vals)
    if command == "python" and not _which("python"):
        command = sys.executable
    return {"cfg": {"name": info["name"], "transport": "stdio", "command": command, "args": args, "url": "",
                    "cwd": str(target), "enabled": True, "bundle": {"kind": info["kind"], "version": info.get("version", ""),
                                                             "description": (info.get("description") or "")[:400]}},
            "env": {k: v for k, v in env.items() if v != ""}}


def remove_bundle(sid: str) -> None:
    d = BUNDLE_DIR / sid
    if d.is_dir() and re.fullmatch(r"[a-z0-9_-]{1,32}", sid):
        shutil.rmtree(d, ignore_errors=True)


# ---------------------------------------------------------------------------------------------------------- local scan
LOCAL_PORTS = [3000, 3001, 3002, 3333, 4000, 5000, 5005, 6274, 7000, 7777, 8000, 8001, 8002, 8008, 8010, 8080, 8081,
               8088, 8090, 8099, 8765, 8808, 8888, 9000, 9090, 9999, 10000, 11000]


async def scan_local(skip: set[int]) -> list[dict]:
    """MCP servers listening on this computer (a port opened by Blender's MCP server, a dev server...)."""
    import httpx
    hello = {"jsonrpc": "2.0", "id": 1, "method": "initialize",
             "params": {"protocolVersion": "2025-06-18", "capabilities": {}, "clientInfo": {"name": "AI IQ 300", "version": "1"}}}
    known = {(load_settings().get("mcp_servers") or {}).get(k, {}).get("url", "") if isinstance(
        (load_settings().get("mcp_servers") or {}).get(k), dict) else "" for k in (load_settings().get("mcp_servers") or {})}
    found: list[dict] = []

    async def one(c, port: int) -> None:
        for path in ("/mcp", "/mcp/", "/sse"):
            url = f"http://127.0.0.1:{port}{path}"
            try:
                if path == "/sse":
                    async with c.stream("GET", url, headers={"Accept": "text/event-stream"}) as r:
                        if r.status_code == 200 and "event-stream" in r.headers.get("content-type", ""):
                            found.append({"url": url, "port": port, "transport": "sse", "name": "", "version": ""})
                            return
                    continue
                r = await c.post(url, json=hello, headers={"Content-Type": "application/json",
                                                           "Accept": "application/json, text/event-stream"})
            except (httpx.HTTPError, OSError):
                return  # nothing listens on this port
            if r.status_code in (401, 403) and "resource_metadata" in r.headers.get("www-authenticate", ""):
                found.append({"url": url, "port": port, "transport": "http", "name": "", "version": "", "auth": True})
                return
            m = re.search(r'"serverInfo"\s*:\s*(\{[^{}]*\})', r.text[:20000]) if r.status_code == 200 else None
            if m:
                try:
                    si = json.loads(m[1])
                except ValueError:
                    si = {}
                found.append({"url": url, "port": port, "transport": "http", "name": si.get("title") or si.get("name") or "",
                              "version": str(si.get("version") or "")})
                return

    async with httpx.AsyncClient(timeout=httpx.Timeout(2.5, connect=0.6)) as c:
        await asyncio.gather(*(one(c, p) for p in LOCAL_PORTS if p not in skip))
    for f in found:
        f["added"] = f["url"] in known or f["url"].replace("127.0.0.1", "localhost") in known
    return sorted(found, key=lambda x: x["port"])
