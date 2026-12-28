"""Remotion (installed in data/video/remotion): videos written as React components, rendered frame by frame to MP4.
Usage: new <name>                       (a project in data/video/remotion/projects/<name>, with a working first video)
    list [<name>] [--json]               (all projects; with a name its compositions: id, size, length, props)
    still <name> [--comp Main] [--frame 30] [--out still.png]   (one frame as a picture, to look at with inspect_media)
    render <name> [--comp Main] [--out videos/film.mp4] [--props '{"title":"..."}'] [--rows data.json|data.csv]
    (--rows: one video per row, the row's fields are the props: --out "videos/{title}.mp4")

Projects live beside Remotion's own packages (data/video/remotion/projects/) so they need no npm install; write the scenes in
projects/<name>/Main.tsx (and more files beside it), render into the working folder with --out.
"""
from __future__ import annotations

import csv
import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from _video import ENV, home, node_bin, opt, run  # noqa: E402

COMPS = """const {createRequire} = require('module');
const req = createRequire(process.cwd() + '/node_modules/@remotion/cli/package.json');
(async () => {
  const {bundle} = req('@remotion/bundler');
  const {getCompositions, ensureBrowser} = req('@remotion/renderer');
  await ensureBrowser();
  const serveUrl = await bundle({entryPoint: process.cwd() + '/' + process.argv[2], webpackOverride: (c) => c});
  const c = await getCompositions(serveUrl, {inputProps: {}});
  console.log('COMPS ' + JSON.stringify(c.map(({id, width, height, fps, durationInFrames, defaultProps}) => ({id, width, height, fps, durationInFrames, defaultProps}))));
  require('fs').rmSync(serveUrl, {recursive: true, force: true});
  process.exit(0);
})().catch((e) => { console.error(e && e.message || e); process.exit(1); });
"""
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


def comps(entry: str, root: Path) -> list[dict]:
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        js = Path(tmp) / "comps.cjs"
        js.write_text(COMPS, encoding="utf-8")
        p = subprocess.run([shutil.which("node") or "node", str(js), entry], cwd=str(root), env=ENV, stdin=subprocess.DEVNULL, capture_output=True,
                           text=True, encoding="utf-8", errors="replace", timeout=240)
    line = next((x for x in p.stdout.splitlines() if x.startswith("COMPS ")), "")
    if not line:
        raise SystemExit(f"the compositions could not be read: {(p.stderr or p.stdout).strip()[-600:]}")
    return json.loads(line[6:])


def rows_of(f: Path) -> list[dict]:
    if f.suffix.lower() == ".csv":
        with f.open(encoding="utf-8-sig", newline="") as h:
            return [dict(r) for r in csv.DictReader(h)]
    d = json.loads(f.read_text(encoding="utf-8"))
    d = d.get("rows") if isinstance(d, dict) else d
    if not isinstance(d, list) or not all(isinstance(r, dict) for r in d):
        raise SystemExit("--rows is a JSON list of objects or a CSV with a header line")
    return d


def main(argv: list[str]) -> int:
    as_json = "--json" in argv and argv[0] == "list"
    if as_json:
        argv = [a for a in argv if a != "--json"]
    if argv == ["list"]:
        root = home("remotion")
        names = [p.name for p in sorted((root / "projects").glob("*")) if (p / "index.ts").is_file()]
        print(json.dumps(names) if as_json else "\n".join(names) or "no project yet: new <name>")
        return 0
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
    if as_json:
        print(json.dumps(comps(entry, root), ensure_ascii=False))
        return 0
    if cmd == "list":
        return run([rm, "compositions", entry], root)
    comp = opt(rest, "--comp", "Main")
    props = opt(rest, "--props", "")
    if cmd == "render" and (data := opt(rest, "--rows", "")):
        name_of, bad = opt(rest, "--out", f"videos/{name}-{{n}}.mp4"), 0
        for n, row in enumerate(rows_of(Path(data).resolve()), 1):
            safe = {k: re.sub(r"[^\w .-]+", "_", str(v)).strip(" .")[:60] or "_" for k, v in row.items()}
            to = Path(re.sub(r"\{(\w+)\}", lambda m: str(n) if m.group(1) == "n" else safe.get(m.group(1), m.group(0)), name_of)).resolve()
            to.parent.mkdir(parents=True, exist_ok=True)
            pf = to.with_suffix(".props.json")
            pf.write_text(json.dumps(row, ensure_ascii=False), encoding="utf-8")
            code = run([rm, "render", entry, comp, str(to), "--props", str(pf)], root)
            pf.unlink(missing_ok=True)
            bad += code != 0
            print(f"{'made' if code == 0 else 'FAILED'}: {to}")
        return 1 if bad else 0
    extra = []
    if props:
        try:
            json.loads(props)
        except ValueError:
            print("--props is one JSON object, e.g. '{\"title\": \"Spring sale\"}'")
            return 2
        pf = Path(tempfile.mkdtemp(prefix="rm-props-")) / "props.json"  # a file: quotes in an argument break on Windows
        pf.write_text(props, encoding="utf-8")
        extra = ["--props", str(pf)]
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
