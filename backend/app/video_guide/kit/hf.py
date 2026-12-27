"""HyperFrames (installed in data/video/hyperframes): a video written as an HTML page with timed animation, rendered to MP4.
Usage: new <folder> [--resolution landscape|portrait|square] [--example blank]
    check <folder>              (lint, runtime, layout, motion and contrast in one go)
    snapshot <folder> [--frames 6]  (PNG frames to look at with inspect_media)
    render <folder> [--out videos/intro.mp4] [--quality draft|looks|delivery] [--format mp4|webm|mov|gif]
    docs [topic]                (HyperFrames' own reference in the terminal: docs, docs gsap, docs captions ...)

The project is an ordinary folder (index.html + assets) in the working folder; its programs come from data/video/hyperframes.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from _video import home, node_bin, opt, run  # noqa: E402


def main(argv: list[str]) -> int:
    if not argv or argv[0] not in ("new", "check", "snapshot", "render", "docs"):
        print(__doc__)
        return 2
    cmd, rest = argv[0], argv[1:]
    hf = node_bin("hyperframes", "hyperframes")
    if cmd == "docs":
        return run([hf, "docs", *rest], home("hyperframes"))
    if not rest:
        print(__doc__)
        return 2
    folder = Path(rest.pop(0)).resolve()
    if cmd == "new":
        if folder.exists() and any(folder.iterdir()):
            print(f"{folder} is not empty: give a new folder")
            return 2
        folder.parent.mkdir(parents=True, exist_ok=True)
        code = run([hf, "init", folder.name, "--non-interactive", "--skip-skills", "--example", opt(rest, "--example", "blank"),
                    "--resolution", opt(rest, "--resolution", "landscape")], folder.parent)
        if code == 0:
            for f in ("AGENTS.md", "CLAUDE.md", "package.json"):  # notes for its makers' skills and npx scripts of another version
                (folder / f).unlink(missing_ok=True)
            print(f"\nproject: {folder}\nwrite the scenes in {folder / 'index.html'}, then: check, snapshot, render")
        return code
    if not (folder / "index.html").is_file():
        print(f"no index.html in {folder}: make the project with `new` first")
        return 2
    if cmd == "check":
        return run([hf, "check", str(folder)], folder)
    if cmd == "snapshot":
        out = folder / "snapshots"
        code = run([hf, "snapshot", str(folder), "--frames", opt(rest, "--frames", "6"), "--output", str(out)], folder)
        if code == 0:
            print(f"\nframes in {out}: look at them with inspect_media")
        return code
    out = opt(rest, "--out", "")
    argv2 = [hf, "render", str(folder), "--quality", opt(rest, "--quality", "looks"), "--format", opt(rest, "--format", "mp4")]
    if out:
        Path(out).resolve().parent.mkdir(parents=True, exist_ok=True)
        argv2 += ["--output", str(Path(out).resolve())]
    code = run(argv2, folder)
    if code == 0:
        print(f"\nrendered{': ' + str(Path(out).resolve()) if out else ' into ' + str(folder / 'renders')}. Next: inspect_media on it, "
              "or edit_video to add voice-over, music and subtitles ({\"scenes\": [{\"src\": the file}], ...})")
    return code


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
