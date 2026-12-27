"""The video programs (HyperFrames, Remotion, OpenMontage): installed whole into data/video/<id>, told of by the app's own guide.

A user who picks one of them in the installer or in Settings > Modules gets the program itself, ready to render: HyperFrames and
Remotion with their npm packages (and Remotion's headless browser), OpenMontage as its repository with its own Python environment
(skillpacks.install). None of the skills their makers wrote goes into the skill list (user, 2026-12-27): the app's own guide does,
skills/video-production.md with its tools in skills/video-production/kit, written from backend/app/video_guide/ for exactly the
programs that are installed, and gone when the last one is removed. Every way a model works reads skills through the catalog, so the
guide reaches a single chat, a team, the office, the coding agents and MCP programs alike.
"""
from __future__ import annotations

import asyncio
import json
import os
import re
import shutil
import sys
import time
from pathlib import Path

from .config import DATA_DIR, ROOT, SKILLS_DIR

HOME = DATA_DIR / "video"
SOURCE = Path(__file__).with_name("video_guide")
NAME = "video-production"
PROGRAMS = ("hyperframes", "remotion", "openmontage")
KIT_OF = {"hyperframes": ("hf.py",), "remotion": ("rm.py",), "openmontage": ("om.py",)}  # files of the kit each program brings
REMOTION_ROOT = """import {Composition} from 'remotion';
import {Title} from './Title';

// Every video of this folder is one <Composition>; projects/<name>/ hold the others (rm.py new <name>).
export const RemotionRoot: React.FC = () => (
  <Composition id="Title" component={Title} durationInFrames={150} fps={30} width={1920} height={1080}
    defaultProps={{text: 'AI IQ 300'}} />
);
"""
REMOTION_TITLE = """import {AbsoluteFill, interpolate, spring, useCurrentFrame, useVideoConfig} from 'remotion';

export const Title: React.FC<{text: string}> = ({text}) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const rise = spring({frame, fps, config: {damping: 200}});
  return (
    <AbsoluteFill style={{background: '#101418', justifyContent: 'center', alignItems: 'center'}}>
      <h1 style={{color: 'white', fontFamily: 'system-ui', fontSize: 120, opacity: interpolate(frame, [0, 20], [0, 1]),
        transform: `translateY(${(1 - rise) * 60}px)`}}>{text}</h1>
    </AbsoluteFill>
  );
};
"""
NPM = {
    "hyperframes": {"package": {"name": "aiiq-hyperframes", "private": True, "type": "module", "devDependencies": {"hyperframes": "latest"}},
                    "bin": "hyperframes", "check": ["--version"], "after": [["browser", "ensure"]]},
    "remotion": {"package": {"name": "aiiq-remotion", "private": True, "scripts": {"studio": "remotion studio src/index.ts"},
                             "dependencies": {"remotion": "latest", "@remotion/cli": "latest", "react": "^19", "react-dom": "^19", "zod": "^4"},
                             "devDependencies": {"typescript": "^5", "@types/react": "^19"}},
                 "bin": "remotion", "check": ["versions"],
                 "files": {"src/index.ts": "import {registerRoot} from 'remotion';\nimport {RemotionRoot} from './Root';\n\nregisterRoot(RemotionRoot);\n",
                           "src/Root.tsx": REMOTION_ROOT, "src/Title.tsx": REMOTION_TITLE,
                           "remotion.config.ts": "import {Config} from '@remotion/cli/config';\n\nConfig.setVideoImageFormat('jpeg');\nConfig.setOverwriteOutput(true);\n",
                           "tsconfig.json": json.dumps({"compilerOptions": {"target": "ES2022", "module": "ES2022", "moduleResolution": "bundler", "jsx": "react-jsx",
                                                                            "strict": False, "skipLibCheck": True, "esModuleInterop": True}}, indent=1)},
                 "after": [["browser", "ensure"]]},
}


def installed() -> list[str]:
    from . import skillpacks
    return [p for p in PROGRAMS if p in skillpacks.installed()]


def binary(pid: str) -> Path:
    return HOME / pid / "node_modules" / ".bin" / (NPM[pid]["bin"] + (".cmd" if os.name == "nt" else ""))


async def _run(argv: list[str], cwd: Path, what: str, on, at: float, timeout: float = 1800) -> str:
    if on:
        on(at, what)
    p = await asyncio.create_subprocess_exec(*argv, cwd=str(cwd), stdin=asyncio.subprocess.DEVNULL, stdout=asyncio.subprocess.PIPE,
                                             stderr=asyncio.subprocess.STDOUT, creationflags=0x08000000 if os.name == "nt" else 0,
                                             env={**os.environ, "DO_NOT_TRACK": "1", "HYPERFRAMES_SKIP_SKILLS": "1", "CI": "1"})
    out, _ = await asyncio.wait_for(p.communicate(), timeout)
    text = out.decode("utf-8", "replace")
    if p.returncode:
        raise RuntimeError(f"{what}: {text.strip()[-400:]}")
    return text


async def install_npm(pid: str, on=None) -> dict:
    """HyperFrames or Remotion with its packages in data/video/<id>; what the user made there (projects/, renders/) stays."""
    spec = NPM[pid]
    npm = shutil.which("npm.cmd" if os.name == "nt" else "npm")
    if not npm:
        raise RuntimeError("Node.js (npm) is not installed: it comes with the app's base modules")
    here = HOME / pid
    here.mkdir(parents=True, exist_ok=True)
    (here / "package.json").write_text(json.dumps(spec["package"], indent=1), encoding="utf-8")
    for rel, text in (spec.get("files") or {}).items():
        f = here / rel
        if not f.exists():
            f.parent.mkdir(parents=True, exist_ok=True)
            f.write_text(text, encoding="utf-8")
    (here / "projects").mkdir(exist_ok=True)
    (here / "package-lock.json").unlink(missing_ok=True)  # "latest" again: an update gets the newest version
    await _run([npm, "install", "--no-audit", "--no-fund", "--loglevel=error"], here, f"{pid} · npm install", on, 0.2)
    for extra in spec.get("after") or ():
        await _run([str(binary(pid)), *extra], here, f"{pid} · {' '.join(extra)}", on, 0.7)
    await _run([str(binary(pid)), *spec["check"]], here, f"{pid} · check", on, 0.9, 120)  # the program answers: it is installed whole
    from . import skillpacks
    now = {"id": pid, "name": skillpacks.PACKS[pid]["name"], "licence": skillpacks.PACKS[pid]["licence"], "parts": 0,
           "at": int(time.time()), "date": time.strftime("%Y-%m-%d"), "sha": "npm", "version": version(pid)}
    (here / "pack.json").write_text(json.dumps(now, indent=1), encoding="utf-8")
    (here / "index.json").write_text("{}", encoding="utf-8")  # installed from here on
    place_guide()
    return now


def version(pid: str) -> str:
    """The installed version of the program's npm package."""
    try:
        return str(json.loads((HOME / pid / "node_modules" / pid / "package.json").read_text(encoding="utf-8")).get("version") or "")
    except (OSError, ValueError):
        return ""


async def check(pid: str) -> dict:
    """For the updates page: the installed version and the newest one on npm."""
    have = version(pid)
    if not have:
        return {"found": False}
    latest = ""
    try:
        import httpx
        async with httpx.AsyncClient(timeout=20, follow_redirects=True) as c:
            r = await c.get(f"https://registry.npmjs.org/{pid}/latest")
            r.raise_for_status()
            latest = str(r.json().get("version") or "")
    except Exception:  # noqa: BLE001 - offline: the installed version alone
        pass
    return {"found": True, "installed": have, "latest": latest, "source": f"npm {pid}"}


def migrate() -> None:
    """Video programs an older version put into data/skill_packs move to data/video: OpenMontage (the whole program) is moved;
    HyperFrames and Remotion were only their makers' skill texts, so the programs are installed in their place (in the
    background) and the old texts go once that worked."""
    import threading
    old = DATA_DIR / "skill_packs"
    for pid in PROGRAMS:
        src, dst = old / pid, HOME / pid
        if not src.is_dir() or dst.exists():
            continue
        if pid == "openmontage":
            try:
                HOME.mkdir(parents=True, exist_ok=True)
                os.replace(src, dst)
            except OSError:
                pass
            continue

        def again(pid=pid, src=src):
            try:
                asyncio.run(install_npm(pid))
            except Exception:  # noqa: BLE001 - offline or no Node.js: Settings > Modules installs it later
                return
            shutil.rmtree(src, ignore_errors=True)
        threading.Thread(target=again, daemon=True, name=f"video-{pid}").start()


def _sections(text: str, have: set[str]) -> str:
    """The guide with the parts of programs that are not installed taken out (<!-- pack:id --> ... <!-- /pack -->)."""
    def keep(m: re.Match) -> str:
        ids = set(m.group(1).split(","))
        return m.group(2) if ids & have else ""
    return re.sub(r"<!-- pack:([\w,]+) -->\n?(.*?)<!-- /pack -->\n?", keep, text, flags=re.S)


def place_guide() -> None:
    """skills/video-production.md and its kit for the installed programs; none installed: both go. Only for the app's own data:
    a test with another data folder knows no program and would empty the real skill folder."""
    card, folder = SKILLS_DIR / f"{NAME}.md", SKILLS_DIR / NAME
    if DATA_DIR != ROOT / "data" and not os.environ.get("AIIQ_VIDEO_GUIDE_ANY_DATA"):
        return
    have = set(installed())
    if not have:
        card.unlink(missing_ok=True)
        shutil.rmtree(folder, ignore_errors=True)
        return
    text = _sections((SOURCE / "guide.md").read_text(encoding="utf-8"), have)
    names = ", ".join(n for n in ("HyperFrames", "Remotion", "OpenMontage") if n.lower() in have)
    text = text.replace("{PROGRAMS}", names).replace("{HOME}", str(HOME))
    card.write_text(text, encoding="utf-8")
    kit = folder / "kit"
    shutil.rmtree(kit, ignore_errors=True)
    kit.mkdir(parents=True, exist_ok=True)
    for pid in sorted(have):
        for f in KIT_OF[pid]:
            shutil.copy2(SOURCE / "kit" / f, kit / f)
    shutil.copy2(SOURCE / "kit" / "_video.py", kit / "_video.py")


if __name__ == "__main__":  # python -m app.video_packs place
    if sys.argv[1:] == ["place"]:
        place_guide()
        print(f"{NAME}: {', '.join(installed()) or 'no program installed'}")
