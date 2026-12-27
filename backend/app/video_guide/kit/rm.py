"""Remotion (installed in data/video/remotion): videos written as React components, rendered frame by frame to MP4.
Usage: new <name>                       (a project in data/video/remotion/projects/<name>, with a working first video)
    list <name>                          (its compositions: id, size, length)
    still <name> [--comp Main] [--frame 30] [--out still.png]   (one frame as a picture, to look at with inspect_media)
    render <name> [--comp Main] [--out videos/film.mp4] [--props '{"title":"..."}']

Projects live beside Remotion's own packages (data/video/remotion/projects/) so they need no npm install; write the scenes in
projects/<name>/Main.tsx (and more files beside it), render into the working folder with --out.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from _video import home, node_bin, opt, run  # noqa: E402

INDEX = "import {registerRoot} from 'remotion';\nimport {Root} from './Root';\n\nregisterRoot(Root);\n"
ROOT_TSX = """import {Composition} from 'remotion';
import {Main, mainSchema} from './Main';

// One <Composition> per video; durationInFrames = seconds x fps.
export const Root: React.FC = () => (
  <Composition id="Main" component={Main} schema={mainSchema} durationInFrames={180} fps={30} width={1920} height={1080}
    defaultProps={{title: 'Title', subtitle: 'One line more'}} />
);
"""
MAIN_TSX = """import {AbsoluteFill, Sequence, interpolate, spring, useCurrentFrame, useVideoConfig} from 'remotion';
import {z} from 'zod';

export const mainSchema = z.object({title: z.string(), subtitle: z.string()});

const Line: React.FC<{text: string; size: number}> = ({text, size}) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const rise = spring({frame, fps, config: {damping: 200}});
  return <div style={{fontSize: size, opacity: interpolate(frame, [0, 15], [0, 1]), transform: `translateY(${(1 - rise) * 40}px)`}}>{text}</div>;
};

export const Main: React.FC<z.infer<typeof mainSchema>> = ({title, subtitle}) => (
  <AbsoluteFill style={{background: '#0f1720', color: 'white', fontFamily: 'system-ui', justifyContent: 'center', alignItems: 'center', gap: 24}}>
    <Sequence from={0} layout="none"><Line text={title} size={120} /></Sequence>
    <Sequence from={20} layout="none"><Line text={subtitle} size={54} /></Sequence>
  </AbsoluteFill>
);
"""


def project(name: str) -> Path:
    if not re.fullmatch(r"[A-Za-z0-9][\w-]{0,60}", name):
        raise SystemExit("a project name is letters, digits, - and _")
    return home("remotion") / "projects" / name


def main(argv: list[str]) -> int:
    if len(argv) < 2 or argv[0] not in ("new", "list", "still", "render"):
        print(__doc__)
        return 2
    cmd, name, rest = argv[0], argv[1], argv[2:]
    p, rm, root = project(name), node_bin("remotion", "remotion"), home("remotion")
    entry = p.relative_to(root).as_posix() + "/index.ts"
    if cmd == "new":
        if p.exists():
            print(f"{p} is there already: change its files, or give another name")
            return 2
        p.mkdir(parents=True)
        for f, text in (("index.ts", INDEX), ("Root.tsx", ROOT_TSX), ("Main.tsx", MAIN_TSX)):
            (p / f).write_text(text, encoding="utf-8")
        print(f"project: {p}\nscenes: {p / 'Main.tsx'} (props in its schema; length and size in Root.tsx)\nnext: still {name}, then render {name} --out videos/{name}.mp4")
        return 0
    if not (p / "index.ts").is_file():
        print(f"no project {name}: make it with `new {name}`")
        return 2
    if cmd == "list":
        return run([rm, "compositions", entry], root)
    comp = opt(rest, "--comp", "Main")
    props = opt(rest, "--props", "")
    extra = []
    if props:
        try:
            json.loads(props)
        except ValueError:
            print("--props is one JSON object, e.g. '{\"title\": \"Spring sale\"}'")
            return 2
        extra = ["--props", props]
    if cmd == "still":
        out = Path(opt(rest, "--out", str(p / "still.png"))).resolve()
        code = run([rm, "still", entry, comp, str(out), "--frame", opt(rest, "--frame", "30"), *extra], root)
        if code == 0:
            print(f"\npicture: {out} (inspect_media looks at it)")
        return code
    out = Path(opt(rest, "--out", str(p / "out" / f"{name}.mp4"))).resolve()
    out.parent.mkdir(parents=True, exist_ok=True)
    code = run([rm, "render", entry, comp, str(out), *extra], root)
    if code == 0:
        print(f"\nrendered: {out}. Next: inspect_media on it, or edit_video to add voice-over, music and subtitles "
              '({"scenes": [{"src": the file}], ...})')
    return code


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
