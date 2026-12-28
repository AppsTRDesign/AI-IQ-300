"""Video programs, one module each (Settings > Modules, the installer): HyperFrames, Remotion, OpenMontage.

A program is downloaded from its own repository or npm into data/video/<id> when the user chooses the module; nothing of it is in this
app's own package. Models work with it through the app's own guide and tools (video_packs.py). Until v1.7.8 this file also installed
collections of skills by others; what was useful in them is in the app's own skills now (skills/seo.md, security.md, marketing.md,
app-design.md ..., credits in docs/SKILLS.md), and retire() clears what those packs left behind.

  python -m app.skillpacks install ID...     (in backend/; prints PROGRESS lines for the installer)
  python -m app.skillpacks remove ID...
  python -m app.skillpacks place             writes the guide of the installed programs again (the app does it at its start)
"""
from __future__ import annotations

import asyncio
import fnmatch
import io
import json
import os
import re
import shutil
import sys
import time
import zipfile
from pathlib import Path
from urllib.parse import quote

import httpx

from .config import DATA_DIR, ROOT, SKILLS_DIR

OLD_HOME = DATA_DIR / "skill_packs"  # skill packs of earlier versions
HOME = DATA_DIR / "video"
OLD_PACKS = ("web-guides", "security", "marketing", "seo", "geo-seo", "context7-skill", "aiq-claude-mem", "aiq-claude-setup", "hyperframes", "remotion")
TEXT = {".md", ".txt", ".json", ".yaml", ".yml", ".csv", ".html", ".css", ".js", ".mjs", ".ts", ".tsx", ".jsx", ".py", ".sh", ".toml", ".xml", ".svg"}
SKIP = {"evals", "tests", "test", "node_modules", "__pycache__", ".git", "screenshots"}
FILE_MAX = 400_000

# The list lies in skillpacks.json, which the installer reads too. items: glob patterns (in the repository) of the files that are one
# part each; extra: other files the parts name; mcp: the MCP server that does the same work; few: a few files of a large repository, fetched one by one; program: the whole
# repository, with its own Python environment and Node packages; what: the line every model reads.
PACKS: dict[str, dict] = json.loads(Path(__file__).with_suffix(".json").read_text(encoding="utf-8"))

def _json(p: Path) -> dict | list:
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def home(pid: str) -> Path:
    """Where a program is installed: data/video/<id>."""
    return HOME / pid


def meta(pid: str) -> dict:
    d = _json(home(pid) / "pack.json")
    return d if isinstance(d, dict) else {}


_INDEX: dict[str, tuple[float, dict]] = {}


def parts(pid: str) -> dict[str, dict]:
    """{part: {title, about, group, path, files}} of an installed pack (kept until the file changes)."""
    f = home(pid) / "index.json"
    try:
        at = f.stat().st_mtime
    except OSError:
        return {}
    if pid not in _INDEX or _INDEX[pid][0] != at:
        rows = _json(f)
        _INDEX[pid] = (at, rows if isinstance(rows, dict) else {})
    return _INDEX[pid][1]


def installed() -> list[str]:
    return [p for p in PACKS if (home(p) / "index.json").is_file()]


def _words(s: str) -> list[str]:
    return re.findall(r"[a-z0-9]+", s.lower())


def _pack_file(f: Path) -> bool:
    """A skill file a pack was written into, not one of the app's or the user's own."""
    try:
        return bool(re.search(r"^pack: ", f.read_text(encoding="utf-8", errors="replace").replace("\r\n", "\n").partition("\n---")[0], re.M))
    except OSError:
        return False


def retire() -> None:
    """Skill packs of earlier versions go: their files in the skill folder and their folders in data/skill_packs. An own skill of the
    same name (seo, security, marketing) stays, and so does everything the user wrote."""
    if DATA_DIR != ROOT / "data":  # another data folder (the tests): the real skill folder is not its business
        return
    for pid in OLD_PACKS:
        for f in [SKILLS_DIR / f"{pid}.md", *(SKILLS_DIR / pid).glob("*.md")]:
            if f.is_file() and _pack_file(f):
                f.unlink(missing_ok=True)
        folder = SKILLS_DIR / pid
        if folder.is_dir() and not any(folder.iterdir()):
            folder.rmdir()
        if (OLD_HOME / pid / "pack.json").is_file() and pid not in ("hyperframes", "remotion"):  # those two: video_packs.migrate
            shutil.rmtree(OLD_HOME / pid, ignore_errors=True)
    if OLD_HOME.is_dir() and not any(OLD_HOME.iterdir()):
        OLD_HOME.rmdir()


def place(pid: str = "") -> None:
    from . import video_packs
    video_packs.place_guide()


def place_all() -> None:
    """At the start: what older versions left is put right, and the guide of the installed programs is written in this version's form."""
    from . import video_packs
    if DATA_DIR == ROOT / "data":
        video_packs.migrate()
        retire()
    video_packs.place_guide()


# ---- install, update, remove --------------------------------------------------------------------------------------
def _headers() -> dict:
    from .agents.catalog import _gh_headers
    return _gh_headers()


async def latest(pid: str) -> dict:
    """{sha, date} of the newest commit of the pack's repository."""
    async with httpx.AsyncClient(timeout=30, follow_redirects=True, headers=_headers(), transport=httpx.AsyncHTTPTransport(retries=3)) as c:
        r = await c.get(f"https://api.github.com/repos/{PACKS[pid]['repo']}/commits", params={"per_page": 1})
        r.raise_for_status()
        top = r.json()[0]
    return {"sha": top["sha"], "date": top["commit"]["committer"]["date"][:10]}


def _about(text: str) -> tuple[str, str]:
    """(title, one line) of a part: its description, else the first sentence under its heading."""
    from .agents.catalog import _parse_text
    text = text.replace("\r\n", "\n")
    if re.match(r"(?:#.*\n|\s)*name:", text):  # a .yaml file: all of it is what stands between the lines of a .md file
        text = f"---\n{text}\n---\n"
    m = _parse_text(text)
    body = m.get("prompt") or text
    head = re.search(r"^#\s+(.+)$", body, re.M)
    about = m.get("description") or next((ln.strip() for ln in body.splitlines()
                                          if ln.strip() and not ln.startswith(("#", "```", "<", "|", "-", "*", "!", ">"))), "")
    about = re.sub(r"^(?:Use )?when(?:ever)? the user (?:wants|asks|needs)(?: you)? (?:to|for|about) ", "", about, flags=re.I)
    about = " ".join(re.sub(r"[*`]|\[([^\]]*)\]\([^)]*\)", lambda x: x.group(1) or "", about).split())
    cut = about[:120]
    if len(about) > 120:
        cut = (re.match(r".*[.!?](?=\s)", cut) or re.match(r".*(?=\s)", cut) or [cut])[0]
    return (head.group(1).strip() if head else m.get("title") or ""), cut


def _items(pid: str, names) -> list[str]:
    out = [pat[1:] for pat in PACKS[pid]["items"] if pat[0] == "!"]  # "!pattern": a test piece of its makers, no part to offer
    return [n for n in names if not any(fnmatch.fnmatchcase(n, x) for x in out) and any(fnmatch.fnmatchcase(n, pat) and n.count("/") == pat.count("/") for pat in PACKS[pid]["items"])]


def _choose(pid: str, sizes: dict[str, int]) -> list[str]:
    """Which files of the repository belong to the pack: its parts, what lies beside them, its licence."""
    items = _items(pid, sizes)
    take = set(items)
    for it in items:
        if it.endswith("/SKILL.md"):  # a folder of its own: what lies beside it belongs to it
            take |= {n for n in sizes if n.startswith(it[:-len("SKILL.md")])}
    take |= {n for n in sizes if any(fnmatch.fnmatchcase(n, pat) for pat in PACKS[pid].get("extra", ()))}
    if PACKS[pid].get("program"):  # its own files as they are, without its films and pictures of examples
        return sorted(n for n in sizes if ".." not in Path(n).parts and not SKIP & set(Path(n).parts[:-1]) and sizes[n] < 8_000_000
                      and not n.startswith((".git", "assets/", "docs/")))
    take |= {n for n in sizes if n.count("/") == 0 and n.upper().startswith(("LICENSE", "LICENCE", "NOTICE"))}
    return sorted(n for n in take if not SKIP & set(Path(n).parts[:-1]) and ".." not in Path(n).parts and sizes[n] <= FILE_MAX
                  and (not Path(n).suffix or Path(n).suffix.lower() in TEXT))


def _write(pid: str, files: dict[str, bytes], to: Path) -> dict[str, dict]:
    """The chosen files on disk, and the index of the parts."""
    root, kept, index = to.resolve(), [], {}
    for n, data in files.items():
        dest = to / n
        if not dest.resolve().is_relative_to(root):
            continue
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(data)
        kept.append(n)
    for it in sorted(_items(pid, kept)):
        p = Path(it)
        own = p.name == "SKILL.md"
        key = "-".join(_words(p.parent.name if own else p.stem))
        text = (to / it).read_text(encoding="utf-8", errors="replace")
        title, about = _about(text)
        if key in index:  # the same name in two folders
            key = f"{'-'.join(_words(p.parent.parent.name if own else p.parent.name))}-{key}"
        near = p.parent.as_posix() + "/"
        index[key] = {"title": title or key, "about": about, "group": "" if own else p.parent.name, "path": it,
                      "files": [n[len(near):] for n in kept if n.startswith(near) and n != it] if own else []}
    return index


async def _files(pid: str, sha: str, on) -> dict[str, bytes]:
    """The pack's files at a commit: from the repository's zip, or one by one when it is a few files of a large one."""
    spec = PACKS[pid]
    async with httpx.AsyncClient(timeout=httpx.Timeout(30, read=120), follow_redirects=True, headers={"User-Agent": "AI-IQ-300"},
                                 transport=httpx.AsyncHTTPTransport(retries=3)) as c:
        if spec.get("few"):
            r = await c.get(f"https://api.github.com/repos/{spec['repo']}/git/trees/{sha}", params={"recursive": "1"}, headers=_headers())
            r.raise_for_status()
            names = _choose(pid, {t["path"]: t.get("size") or 0 for t in r.json().get("tree") or [] if t.get("type") == "blob"})
            out, gate = {}, asyncio.Semaphore(8)

            async def one(n: str) -> None:
                async with gate:
                    r = await c.get(f"https://raw.githubusercontent.com/{spec['repo']}/{sha}/{quote(n)}")
                r.raise_for_status()
                out[n] = r.content
                if on:
                    on(0.9 * len(out) / len(names), f"{spec['name']} · {len(out)} / {len(names)}")
            await asyncio.gather(*map(one, names))
            return out
        data = bytearray()
        async with c.stream("GET", f"https://codeload.github.com/{spec['repo']}/zip/{sha}") as r:
            r.raise_for_status()
            async for chunk in r.aiter_bytes(1 << 16):
                data += chunk
                if on:
                    on(min(0.9, len(data) / (spec.get("zip_mb", spec["mb"]) * 1.2e6)) * (0.3 if spec.get("program") else 1), f"{spec['name']} · {len(data) / 1e6:.1f} MB")
    with zipfile.ZipFile(io.BytesIO(bytes(data))) as z:
        real = {i.filename.partition("/")[2]: i for i in z.infolist() if not i.is_dir()}
        return {n: z.read(real[n]) for n in _choose(pid, {n: i.file_size for n, i in real.items()})}


async def install(pid: str, on=None) -> dict:
    """The newest version of a pack, in place of the one that is there."""
    if pid not in PACKS:
        raise ValueError(f"unknown pack {pid}")
    if PACKS[pid].get("npm"):  # a program from npm (HyperFrames, Remotion): its own folder with its packages
        from . import video_packs
        return await video_packs.install_npm(pid, on)
    new = await latest(pid)
    old = meta(pid)
    pick = repr((PACKS[pid]["items"], PACKS[pid].get("extra")))  # a newer app may take other files of the same commit
    if old.get("sha") == new["sha"] and old.get("pick") == pick and parts(pid):
        return old
    files = await _files(pid, new["sha"], on)
    home(pid).parent.mkdir(parents=True, exist_ok=True)
    fresh = home(pid).parent / f".{pid}.new"
    shutil.rmtree(fresh, ignore_errors=True)
    fresh.mkdir()
    index = _write(pid, files, fresh)
    if not index:
        shutil.rmtree(fresh, ignore_errors=True)
        raise RuntimeError(f"{PACKS[pid]['repo']}: no skills found (its folders have changed)")
    now = {"id": pid, "repo": PACKS[pid]["repo"], "licence": PACKS[pid]["licence"], "parts": len(index), "at": int(time.time()), "pick": pick, **new}
    here = home(pid)
    if PACKS[pid].get("program"):  # what it installed and what the user made with it goes along to the new version
        for keep in KEEP:
            if (here / keep).exists() and not (fresh / keep).exists():
                (fresh / keep).parent.mkdir(parents=True, exist_ok=True)
                os.replace(here / keep, fresh / keep)
    remove(pid)
    os.replace(fresh, here)
    if PACKS[pid].get("program"):
        await _program(here, on, PACKS[pid]["name"])
    # last: a pack counts as installed from here on
    (here / "pack.json").write_text(json.dumps(now, indent=1), encoding="utf-8")
    (here / "index.json").write_text(json.dumps(index, ensure_ascii=False, indent=0), encoding="utf-8")
    _INDEX.pop(pid, None)
    place(pid)
    return now


KEEP = (".venv", "remotion-composer/node_modules", "projects", ".env")


async def _program(home: Path, on, name: str) -> None:
    """A pack that is a program: its own Python environment and Node packages, in its own folder."""
    py = home / ".venv" / ("Scripts/python.exe" if os.name == "nt" else "bin/python")

    async def step(at: float, what: str, *argv: str, cwd: Path = home) -> None:
        if on:
            on(at, f"{name} · {what}")
        p = await asyncio.create_subprocess_exec(*argv, cwd=str(cwd), stdin=asyncio.subprocess.DEVNULL, stdout=asyncio.subprocess.PIPE,
                                                 stderr=asyncio.subprocess.STDOUT, creationflags=0x08000000 if os.name == "nt" else 0,
                                                 env={**os.environ, "PIP_CONSTRAINT": os.devnull, "VIRTUAL_ENV": ""})
        out, _ = await asyncio.wait_for(p.communicate(), 1800)
        if p.returncode:
            raise RuntimeError(f"{what}: {out.decode('utf-8', 'replace').strip()[-300:]}")
    if not py.is_file():
        await step(0.32, "Python", sys.executable, "-m", "venv", str(home / ".venv"))
    await step(0.36, "Python packages", str(py), "-m", "pip", "install", "--disable-pip-version-check", "-q", "-r", "requirements.txt")
    npm = shutil.which("npm.cmd" if os.name == "nt" else "npm")
    if npm and (home / "remotion-composer" / "package.json").is_file():
        await step(0.7, "Node packages", npm, "install", "--no-audit", "--no-fund", "--loglevel=error", cwd=home / "remotion-composer")
    if not (home / ".env").exists() and (home / ".env.example").is_file():
        shutil.copy2(home / ".env.example", home / ".env")


def remove(pid: str) -> bool:
    if pid not in PACKS:
        return False
    d = home(pid)
    gone = d.is_dir()
    if gone:
        shutil.rmtree(d, onexc=lambda fn, path, _e: (os.chmod(path, 0o700), fn(path)))
    _INDEX.pop(pid, None)
    place(pid)  # after the folder: the guide of the video programs is written for those that are left
    return gone


def main(argv: list[str]) -> int:
    what, ids = (argv or [""])[0], argv[1:]
    bad = 0
    if what == "place":
        place()
        print(f"[OK] skills/video-production.md: {', '.join(installed()) or 'no program installed'}", flush=True)
        return 0
    for i, pid in enumerate(ids):
        try:
            if what == "remove":
                kept, own = "", home(pid) / "projects"
                if own.is_dir() and any(own.iterdir()):  # what the user made with it stays
                    to = DATA_DIR / "video_projects" / f"{pid}-{time.strftime('%Y%m%d-%H%M%S')}"
                    to.parent.mkdir(parents=True, exist_ok=True)
                    os.replace(own, to)
                    kept = f" · projects kept in {to}"
                print(f"[OK] {PACKS[pid]['name']}: {'removed' if remove(pid) else 'not there'}{kept}", flush=True)
                continue
            got = asyncio.run(install(pid, lambda f, d: print(f"PROGRESS {(i + f) / len(ids):.3f} {d}", flush=True)))
            print(f"[OK] {PACKS[pid]['name']}: " + (f"version {got['version']} in {home(pid)}" if got.get("version")
                  else f"{got['parts']} parts ({got['date']})"), flush=True)
        except Exception as e:  # noqa: BLE001 - one pack never stops the others
            bad += 1
            print(f"[ERROR] {pid}: {str(e)[:200]}", flush=True)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
