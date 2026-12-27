"""OpenMontage (installed in data/video/openmontage): whole productions in stages (research, script, footage, voice, edit, render).
Usage: pipelines                    (every pipeline with what it makes)
    stages <pipeline>                (its stages and the director file to read before each)
    py <args...>                     (runs OpenMontage's own Python with cwd in its folder, e.g. py render_demo.py --help)
    where                            (its folder, its Python, its guide)

OpenMontage is driven by reading its files: AGENT_GUIDE.md first, then pipeline_defs/<pipeline>.yaml and the stage director
skills/pipelines/<pipeline>/<stage>-director.md before each stage. Its tools run with its own Python (py ...). Keys it may need
(stock footage, voices) go into its .env.
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from _video import home, run  # noqa: E402


def python() -> Path:
    py = home("openmontage") / ".venv" / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    if not py.is_file():
        raise SystemExit(f"{py} is missing: install OpenMontage again in Settings > Modules")
    return py


def manifest(f: Path) -> dict:
    try:
        import yaml
        d = yaml.safe_load(f.read_text(encoding="utf-8", errors="replace"))
        return d if isinstance(d, dict) else {}
    except Exception as e:  # noqa: BLE001 - one broken manifest does not hide the others
        return {"description": f"(unreadable: {e})"}


def one_line(text) -> str:
    return " ".join(str(text or "").split())


def main(argv: list[str]) -> int:
    if not argv or argv[0] not in ("pipelines", "stages", "py", "where"):
        print(__doc__)
        return 2
    h = home("openmontage")
    if argv[0] == "where":
        print(f"folder: {h}\npython: {python()}\nguide: {h / 'AGENT_GUIDE.md'}\npipelines: {h / 'pipeline_defs'}\nkeys: {h / '.env'}")
        return 0
    if argv[0] == "py":
        return run([python(), *argv[1:]], h)
    defs = sorted((h / "pipeline_defs").glob("*.yaml"))
    if argv[0] == "pipelines":
        for f in defs:
            d = manifest(f)
            print(f"{f.stem:28} [{d.get('category', '')}/{d.get('stability', '')}] {one_line(d.get('description'))[:160]}")
        return 0
    if len(argv) < 2:
        print(__doc__)
        return 2
    f = h / "pipeline_defs" / f"{argv[1]}.yaml"
    if not f.is_file():
        print(f"no pipeline {argv[1]}; see `pipelines`")
        return 2
    d = manifest(f)
    print(f"{argv[1]}: {one_line(d.get('description'))}\nmanifest: {f}")
    if (lead := (d.get("orchestration") or {}).get("skill") if isinstance(d.get("orchestration"), dict) else None):
        print(f"lead: {h / 'skills' / (lead + '.md')}")
    for st in d.get("stages") or []:
        if not isinstance(st, dict):
            continue
        skill = h / "skills" / f"{st.get('skill', '')}.md" if st.get("skill") else None
        gate = " (the user approves)" if st.get("human_approval_default") or st.get("checkpoint_required") else ""
        print(f"- {st.get('name')}{gate}: makes {', '.join(map(str, st.get('produces') or [])) or '-'}"
              + (f"\n    read first: {skill}" if skill and skill.is_file() else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
