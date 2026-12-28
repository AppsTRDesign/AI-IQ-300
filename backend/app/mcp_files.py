"""Files a tool call made, handed to the MCP program that asked for them (2026-12-19: Claude Duet could not get the PDF
make_doc had written, because the answer only said where it was, and built a plain one of its own from the same text).

Every call that made or changed files ends with a list of them: name, size, the full path on this computer and, over
the Claude address (aiiq_connect.py), a download link. Pictures also come as MCP image content, so the model sees them.
No embedded "resource" blobs: clients are reported to refuse them, and the whole answer with them.

A link is 256 random bits for ONE file, works for LINK_HOURS and dies when the user closes the connection or makes a new
secret address. It outlives a restart of the app (2026-12-20: closing the terminal moves the app to the background, and
every link in the chat was dead): data/mcp-links.json holds the files under the hash of their token, never the token. Files with keys in them, and the app's own data, never get one."""
from __future__ import annotations

import base64
import hashlib
import io
import json
import os
import re
import secrets
import time
from pathlib import Path

from .config import DATA_DIR

LINK_HOURS = 24
MAX_LINKS = 500
MAX_LISTED = 12
IMAGE_BYTES = 550_000  # for all pictures of one answer: some programs refuse an answer over 1 MB (base64 adds a third)
IMAGES = {".png", ".jpg", ".jpeg", ".webp", ".gif", ".bmp"}
SKIP_DIRS = {"node_modules", "__pycache__", "venv", "site-packages", "vendor"}
# tools whose result does not name what they wrote: the working folder is compared with the call's start
SCANNED = {"run", "stop", "process", "external_agent", "mcp", "google", "edit_video", "browser_click", "browser_batch"}
SECRET_NAME = re.compile(r"(?i)(^\.env|^id_[a-z0-9]+$|secret|credential|token|password|\.(pem|key|pfx|p12|kdbx|jks|keystore)$)")

STORE = DATA_DIR / "mcp-links.json"
_links: dict[str, tuple[Path, float, bool]] | None = None  # sha256 of the token -> file, end, given out over the internet address
_tokens: dict[tuple[Path, bool], str] = {}  # this run's own: the same file gets the same link


def _hash(tok: str) -> str:
    return hashlib.sha256(tok.encode()).hexdigest()


def _known() -> dict[str, tuple[Path, float, bool]]:
    global _links
    if _links is None:
        try:
            now = time.time()
            _links = {k: (Path(v[0]), float(v[1]), bool((v + [True])[2])) for k, v in json.loads(STORE.read_text(encoding="utf-8")).items() if v[1] > now}
        except (OSError, ValueError, TypeError, AttributeError, LookupError):
            _links = {}
    return _links


def _store() -> None:
    tmp = STORE.with_suffix(f".{secrets.token_hex(4)}.tmp")
    try:
        tmp.write_text(json.dumps({k: [str(p), end, net] for k, (p, end, net) in list(_known().items())}), encoding="utf-8")
        os.replace(tmp, STORE)
    except OSError:
        tmp.unlink(missing_ok=True)


def linkable(p: Path, root: Path) -> bool:
    p, root, data = p.resolve(), root.resolve(), DATA_DIR.resolve()
    if SECRET_NAME.search(p.name):
        return False
    if p.is_relative_to(data):  # the app's own data, except a working folder kept inside it
        return root != data and root.is_relative_to(data) and p.is_relative_to(root)
    return True


def _net(base: str) -> bool:
    return bool(base) and not re.match(r"http://(127\.0\.0\.1|localhost|\[::1\])[:/]", base)


def link(p: Path, net: bool = True) -> str:
    """The part of the address after the secret base: /file/<token>/<name>. net: it goes out over the internet address."""
    from urllib.parse import quote
    now, p, links = time.time(), p.resolve(), _known()
    for k in [k for k, v in list(links.items()) if v[1] < now]:
        links.pop(k, None)
    tok = _tokens.get((p, net), "")
    old = links.get(_hash(tok)) if tok else None
    if not old:
        while len(links) >= MAX_LINKS:
            links.pop(next(iter(links)))
        tok = _tokens[p, net] = secrets.token_hex(32)
    links[_hash(tok)] = (p, now + LINK_HOURS * 3600, net)
    if not old or old[1] - now < (LINK_HOURS - 1) * 3600:
        _store()
    return f"/file/{tok}/{quote(p.name)}"


def linked(tok: str) -> Path | None:
    p, end, _ = _known().get(_hash(tok), (None, 0, False))
    return p if p and end > time.time() and p.is_file() else None


def forget_links() -> None:
    """What went out over the internet address opens nothing any more; the cards of this computer's programs go on."""
    links = _known()
    for k in [k for k, v in list(links.items()) if v[2]]:
        links.pop(k, None)
    for k in [k for k in list(_tokens) if k[1]]:
        _tokens.pop(k, None)
    _store() if links else STORE.unlink(missing_ok=True)


def card(p: Path, root: Path, base: str = "", alone: bool = False, pics: bool = False) -> dict | None:
    """What the cards in the chat show of one file. Small on purpose: an answer with a 110 KB preview got no card in
    Claude at all (2026-12-20), so the sharp pages come when the card asks for them (mcp_view.view)."""
    from . import mcp_office
    from .mcp_view import excerpt, facts, paper, thumb
    try:
        size = p.stat().st_size
    except OSError:
        return None
    free = linkable(p, root)
    part = link(p, _net(base)) if free else ""
    picture_of = pics and free and (alone or p.suffix.lower() in IMAGES)
    later = p.suffix.lower() in mcp_office.PAGED and free and pics and not mcp_office.ready(p)
    if later:  # its pages take seconds to draw: the answer does not wait, the card asks for them
        mcp_office.prepare(p)
    return {"name": p.name, "size": _size(size), "facts": facts(p), "path": str(p), "url": base + part if base and part else "",
            "id": part.split("/")[2] if part else "",
            "thumb": thumb(p, 420 if alone else 120, 15_000 if alone else 5_000, kind="WEBP") if picture_of and not later else "",
            "later": later and alone, "cells": mcp_office.first_cells(p) if alone and free else [],
            "html": paper(p) if alone and free else "", "text": excerpt(p) if alone and free else ""}


def changed_since(root: Path, since: float, seconds: float = 2.0) -> list[Path]:
    """Files under root written after `since`, newest first (a big folder is read for at most `seconds`)."""
    end, out = time.monotonic() + seconds, []
    for base, dirs, names in os.walk(root):
        dirs[:] = [d for d in dirs if not d.startswith(".") and d not in SKIP_DIRS]
        for n in names:
            if n.startswith((".", "~$")) or n.endswith((".pyc", ".tmp", ".part")):
                continue
            p = Path(base, n)
            try:
                if (m := p.stat().st_mtime) >= since:
                    out.append((m, p))
            except OSError:
                continue
        if time.monotonic() > end:
            break
    return [p for _, p in sorted(out, key=lambda x: -x[0])]


def zipped(d: Path, root: Path) -> Path:
    """A folder as one .zip, kept in the workspace's hidden folder; built again each time. In the workspace the user chose:
    outside it the file got no link. Each folder has its own place: two called "site" gave one file."""
    out = root / ".aiiq" / "zips" / _hash(str(d.resolve()))[:10] / f"{d.name}.zip"
    out.parent.mkdir(parents=True, exist_ok=True)
    tmp = out.with_name(f"{out.name}.{secrets.token_hex(4)}.tmp")
    write_zip(tmp, d.parent, [d], hidden=False)
    os.replace(tmp, out)
    return out


def write_zip(target, base: Path, items: list[Path], hidden: bool = True) -> None:
    """Files and folders as one zip, names relative to base. Left out: hidden folders and what is downloaded again."""
    import zipfile
    with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED, strict_timestamps=False) as z:
        for it in items:
            if it.is_file():
                z.write(it, it.relative_to(base).as_posix())
                continue
            for top, dirs, names in os.walk(it):
                dirs[:] = sorted(x for x in dirs if x not in SKIP_DIRS and x not in (".aiiq", ".git", ".venv", ".session"))
                for n in sorted(names):
                    if n.startswith(".") and not hidden:
                        continue  # .env and its like stay on the computer
                    p = Path(top, n)
                    if p.is_file() and not p.is_symlink():
                        z.write(p, p.relative_to(base).as_posix())


def _size(n: int) -> str:
    return f"{n / 1048576:.1f} MB" if n >= 1048576 else f"{max(1, round(n / 1024))} KB"


def picture(p: Path, limit: int) -> dict | None:
    """The file as MCP image content within `limit` bytes: as it is when small enough, else a smaller JPEG."""
    from PIL import Image
    try:
        raw = p.read_bytes() if p.stat().st_size <= limit else b""
        mime = {".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".webp": "image/webp",
                ".gif": "image/gif"}.get(p.suffix.lower())
        with Image.open(p) as im:
            if not (raw and mime and max(im.size) <= 2000):
                from .tools.visual import on_paper
                im = on_paper(im)[0]
                for side, quality in ((1568, 82), (1200, 75), (800, 70)):
                    im.thumbnail((side, side))
                    buf = io.BytesIO()
                    im.save(buf, "JPEG", quality=quality)
                    raw, mime = buf.getvalue(), "image/jpeg"
                    if len(raw) <= limit:
                        break
    except Exception:  # noqa: BLE001 - not a readable picture: it is still in the list
        return None
    return {"type": "image", "data": base64.b64encode(raw).decode(), "mimeType": mime} if len(raw) <= limit else None


def deliver(paths: list[Path], root: Path, base: str = "", cards: list | None = None) -> tuple[str, list[dict]]:
    """(text for the end of the answer, image blocks). base: the public address up to the link, "" without one.
    cards: filled with card() for the card in the chat; None for a tool without one."""
    seen, files = set(), []
    for p in paths:
        try:
            p = p.resolve()
            if p not in seen and p.is_file():
                seen.add(p)
                files.append((p, p.stat().st_size))
        except OSError:
            continue
    if not files:
        return "", []
    lines, blocks, left, linked_any = [], [], IMAGE_BYTES, False
    for p, size in files[:MAX_LISTED]:
        line, url = f"- {p.name} ({_size(size)}): {p}", ""
        if base and linkable(p, root):
            url = f"{base}{link(p, _net(base))}"
            line += f"\n  download: {url}"
            linked_any = True
        if cards is not None:
            if c := card(p, root, base, alone=len(files) == 1, pics=len(cards) < 4):
                cards.append(c)
        lines.append(line)
        if p.suffix.lower() in IMAGES and len(blocks) < 3 and left > 60_000 and (b := picture(p, left)):
            blocks.append(b)
            left -= len(b["data"]) * 3 // 4
    if len(files) > MAX_LISTED:
        lines.append(f"- and {len(files) - MAX_LISTED} more")
    head = "Files on the user's computer:"
    if linked_any:
        head = (f"Files, finished on the user's computer. Give the user these files as Markdown links named after the file, with "
                f"the address as it is: it opens a page with a preview and the download button (works for {LINK_HOURS} hours "
                "while AI IQ 300 is open). The address may not be reachable from your own sandbox; that is normal, the user's "
                "browser opens it. Do not make another version of a file yourself"
                + (". Programs with cards already show these in the chat: do not send them again, only files not shown yet:"
                   if cards is not None else ". When the work is finished, call send_file ONCE with the files the user asked for "
                   "that no card has shown yet: it shows them in the chat with a preview and download buttons. Not after every step:"))
    return head + "\n" + "\n".join(lines), blocks
