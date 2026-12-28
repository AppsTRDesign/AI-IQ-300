"""The three video programs inside the Video Studio: HyperFrames' ready parts, Remotion's compositions, OpenMontage's tools.

The studio runs the same ready tools the models run (backend/app/video_guide/kit: hf.py, rm.py, om.py), so what a person can do by
hand here and what a model does with skills/video-production is one and the same thing. Everything made lands in the working folder
(videos/parts) and is an ordinary clip or scene from there on.
"""
from __future__ import annotations

import asyncio
import json
import os
import re
import sys
from pathlib import Path

from . import video_packs
from .config import DATA_DIR, SKILLS_DIR

KIT = video_packs.SOURCE / "kit"
_ONE = asyncio.Semaphore(1)  # one render at a time: each starts its own browser


class ProgramError(RuntimeError):
    pass


READY = SKILLS_DIR / "video-studio" / "kit"


async def kit(tool: str, *args: str, cwd: Path | None = None, timeout: float = 1800) -> str:
    env = {**os.environ, "AIIQ_DATA": str(DATA_DIR), "PYTHONUTF8": "1", "PYTHONDONTWRITEBYTECODE": "1"}
    p = await asyncio.create_subprocess_exec(sys.executable, str((READY if tool in ("motion", "templates") else KIT) / f"{tool}.py"), *args, cwd=str(cwd or KIT), env=env,
                                             stdin=asyncio.subprocess.DEVNULL, stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE,
                                             creationflags=0x08000000 if os.name == "nt" else 0)
    try:
        out, err = await asyncio.wait_for(p.communicate(), timeout)
    except BaseException as e:  # the time is over or the window was closed: nothing goes on in the background
        from .process_manager import kill_tree
        await asyncio.shield(asyncio.to_thread(kill_tree, p.pid))
        if isinstance(e, asyncio.TimeoutError):
            raise ProgramError(f"{tool}: no answer in {timeout:.0f} s") from None
        raise
    text, said = out.decode("utf-8", "replace"), err.decode("utf-8", "replace").strip()
    if p.returncode:
        last = [x for x in (said or text).splitlines() if x.strip() and not x.startswith(("$ ", "@hf-"))]
        raise ProgramError(" ".join(last[-6:])[-700:] or f"{tool} stopped with code {p.returncode}")
    return text


async def data(tool: str, *args: str, timeout: float = 300):
    text = await kit(tool, *args, "--json", timeout=timeout)
    return json.loads(text[min(i for i in (text.find("["), text.find("{")) if i >= 0):])


def programs() -> dict:
    have = video_packs.installed()
    return {"ready": {"installed": True, "version": ""}} | {p: {"installed": p in have, "version": video_packs.version(p) if p in have and p in video_packs.NPM else ""} for p in video_packs.PROGRAMS}


def free(root: Path, name: str, ext: str) -> Path:
    base = re.sub(r"[^\w-]+", "-", name).strip("-")[:60] or "video"
    n, d = 1, root / "videos" / "parts"
    while (f := d / f"{base}{'' if n == 1 else f'-{n}'}{ext}").exists():
        n += 1
    d.mkdir(parents=True, exist_ok=True)
    return f


async def part(root: Path, name: str, values: dict, texts: dict, seconds: float, size: str, files: dict | None = None) -> Path:
    out = free(root, name, ".webm")
    args = ["make", name, "--out", str(out), "--vars", json.dumps(values, ensure_ascii=False), "--texts", json.dumps(texts, ensure_ascii=False)]
    files = {k: v for k, v in (files or {}).items() if v}
    if any(not (root / str(v)).resolve().is_relative_to(root) for v in files.values()):
        raise ProgramError("a picture is outside the working folder")
    if files:
        args += ["--files", json.dumps(files, ensure_ascii=False)]
    if seconds:
        args += ["--seconds", f"{seconds:g}"]
    if re.fullmatch(r"\d{2,4}x\d{2,4}", size or ""):
        args += ["--size", size]
    async with _ONE:
        await kit("hf", *args, cwd=root)
    return out


def _texts(values: dict, root: Path) -> list[str]:
    """--field=value for the ready kit; files only from the working folder."""
    out = []
    for k, v in values.items():
        if not re.fullmatch(r"[a-z]{1,12}", str(k)) or isinstance(v, (dict, list)) or v in (None, ""):
            continue
        if k in ("image", "logo", "words", "media", "music"):
            for f in str(v).split("|"):
                if (k != "music" or "." in f) and not (root / f.strip()).resolve().is_relative_to(root):
                    raise ProgramError("a file is outside the working folder")
        out.append(f"--{k}={v}")
    return out


async def moving(root: Path, name: str, values: dict, solid: bool) -> Path:
    """One of the app's own moving parts (skills/video-studio/kit/motion.py)."""
    out = free(root, name, ".mp4" if solid else ".webm")
    async with _ONE:
        await kit("motion", "make", name, str(out), *_texts(values, root), cwd=root)
    return out


async def template(root: Path, name: str, values: dict) -> dict:
    """A whole project from a ready template: {project, seconds, notes}; the studio opens it like any other."""
    n, d = 1, root / "videos"
    while (d / f"{name}{'' if n == 1 else f'-{n}'}.timeline.json").exists() or (d / f"{name}{'' if n == 1 else f'-{n}'}.mp4").exists():
        n += 1
    out = f"videos/{name}{'' if n == 1 else f'-{n}'}.mp4"
    d.mkdir(parents=True, exist_ok=True)
    async with _ONE:
        text = await kit("templates", "make", name, out, *_texts(values, root), "--json", cwd=root)
    lines = text.strip().splitlines()
    return {**json.loads(lines[-1]), "notes": [x for x in lines[:-1] if x.strip()]}


async def composition(root: Path, project: str, comp: str, props: dict) -> Path:
    out = free(root, f"{project}-{comp}", ".mp4")
    async with _ONE:
        await kit("rm", "render", project, "--comp", comp, "--out", str(out), "--props", json.dumps(props, ensure_ascii=False), cwd=root)
    return out


async def tool(root: Path, name: str, inputs: dict) -> dict:
    """One of OpenMontage's tools on a file of the working folder; a missing output path is chosen here."""
    row = next((t for t in await data("om", "tools") if t["name"] == name), None)
    if not row:
        raise ProgramError(f"OpenMontage has no tool {name} that works on this computer")
    props = (row.get("input_schema") or {}).get("properties") or {}
    for k, v in inputs.items():  # a studio form reaches only the working folder
        if k.endswith("path") and isinstance(v, str) and v and not (root / v).resolve().is_relative_to(root):
            raise ProgramError(f"{k} is outside the working folder")
    if "output_path" in props and not inputs.get("output_path"):
        src = str(inputs.get("input_path") or "video.mp4")
        inputs = {**inputs, "output_path": free(root, f"{Path(src).stem}-{name}", Path(src).suffix or ".mp4").relative_to(root).as_posix()}
    async with _ONE:
        text = await kit("om", "use", name, json.dumps(inputs, ensure_ascii=False), cwd=root)
    got = json.loads(text[text.rindex("\nresult: ") + 9:] if "\nresult: " in text else text[text.index("result: ") + 8:])
    files = []
    for f in [inputs.get("output_path"), *(got.get("files") or [])]:
        p = (root / f).resolve() if f else None
        if p and p.is_file() and p.is_relative_to(root) and p.relative_to(root).as_posix() not in files:
            files.append(p.relative_to(root).as_posix())
    return {"files": files, "data": got.get("data") or {}, "seconds": got.get("seconds")}
