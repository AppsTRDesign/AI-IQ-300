"""OpenMontage (installed in data/video/openmontage): whole productions in stages (research, script, footage, voice, edit, render).
Usage: pipelines                    (every pipeline with what it makes)
    stages <pipeline>                (its stages and the director file to read before each)
    tools [words] [--json]           (its tools that work here now: cut silences, reframe to 9:16, clean sound, grade, stitch, captions ...)
    tool <name>                      (what one tool takes)
    use <name> '{"input_path": "videos/a.mp4", "output_path": "videos/b.mp4"}'   (runs it; paths are of the working folder)
    py <args...>                     (runs OpenMontage's own Python with cwd in its folder, e.g. py render_demo.py --help)
    where                            (its folder, its Python, its guide)

OpenMontage is driven by reading its files: AGENT_GUIDE.md first, then pipeline_defs/<pipeline>.yaml and the stage director
skills/pipelines/<pipeline>/<stage>-director.md before each stage. Its tools run with its own Python (py ...). Keys it may need
(stock footage, voices) go into its .env.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from _video import ENV, HOME, home, run  # noqa: E402

LIST = """import json,sys
sys.path.insert(0,'.')
from tools.tool_registry import registry
registry.discover()
out=[]
for t in registry.get_available():
    i=t.get_info()
    out.append({k:i.get(k) for k in ('name','capability','module_path','input_schema','best_for','capabilities')}|{'cls':type(t).__name__,'about':' '.join((type(t).__doc__ or sys.modules[type(t).__module__].__doc__ or '').split())[:200]})
open(sys.argv[1],'w',encoding='utf-8').write(json.dumps(out,default=str))
"""
USE = """import json,sys,importlib
sys.path.insert(0,'.')
job=json.load(open(sys.argv[1],encoding='utf-8'))
t=getattr(importlib.import_module(job['module']),job['cls'])()
r=t.execute(job['inputs'])
open(sys.argv[2],'w',encoding='utf-8').write(json.dumps({'ok':bool(r.success),'error':r.error,'data':r.data,'files':[str(a) for a in r.artifacts or []],'seconds':r.duration_seconds,'cost':r.cost_usd},default=str))
"""


def tools() -> list[dict]:
    """The tools that work on this computer. Asking every tool takes half a minute: kept a day, and until OpenMontage changes."""
    f, h = HOME / "openmontage_tools.json", home("openmontage")
    marks = [h / "pack.json", h / ".env"]
    if f.is_file() and time.time() - f.stat().st_mtime < 86400 and all(not m.is_file() or m.stat().st_mtime < f.stat().st_mtime for m in marks):
        return json.loads(f.read_text(encoding="utf-8"))
    p = subprocess.run([str(python()), "-c", LIST, str(f)], cwd=str(h), env={**ENV, "PYTHONUTF8": "1"}, stdin=subprocess.DEVNULL,
                       capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=300)
    if p.returncode:
        raise SystemExit(f"OpenMontage did not list its tools: {(p.stderr or p.stdout).strip()[-400:]}")
    return json.loads(f.read_text(encoding="utf-8"))


def use(name: str, text: str) -> int:
    t = next((x for x in tools() if x["name"] == name), None)
    if not t:
        print(f"no tool {name} that works here: `tools` lists them")
        return 2
    try:
        given = json.loads(text)
        assert isinstance(given, dict)
    except (ValueError, AssertionError):
        print("the inputs are one JSON object")
        return 2
    props = (t.get("input_schema") or {}).get("properties") or {}
    if (gone := [k for k in (t.get("input_schema") or {}).get("required") or [] if k not in given]):
        print(f"{name} needs: {', '.join(gone)}")
        return 2
    if props and (odd := [k for k in given if k not in props]):
        print(f"{name} takes no {', '.join(odd)}; it takes: {', '.join(props)}")
        return 2
    here = Path.cwd()

    def full(k, v):  # its folder is not the user's: paths are made whole
        if isinstance(v, str) and v and k.endswith(("path", "dir", "_file", "paths")) and "://" not in v:
            return str((here / v).resolve())
        return [full(k, x) for x in v] if isinstance(v, list) else {a: full(a, b) for a, b in v.items()} if isinstance(v, dict) else v
    given = {k: full(k, v) for k, v in given.items()}
    for k, v in given.items():
        if k.startswith("output") and isinstance(v, str) and k.endswith("path"):
            Path(v).parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="om-", ignore_cleanup_errors=True) as tmp:
        job, res = Path(tmp) / "in.json", Path(tmp) / "out.json"
        job.write_text(json.dumps({"module": t["module_path"], "cls": t["cls"], "inputs": given}), encoding="utf-8")
        ENV["PYTHONUTF8"] = "1"
        code = run([python(), "-c", USE, job, res], home("openmontage"))
        got = json.loads(res.read_text(encoding="utf-8")) if res.is_file() else {"ok": False, "error": f"it stopped (code {code})"}
    print("result: " + json.dumps(got, ensure_ascii=False)[:6000])
    return 0 if got["ok"] else 1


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
    if not argv or argv[0] not in ("pipelines", "stages", "py", "where", "tools", "tool", "use"):
        print(__doc__)
        return 2
    h = home("openmontage")
    if argv[0] == "where":
        print(f"folder: {h}\npython: {python()}\nguide: {h / 'AGENT_GUIDE.md'}\npipelines: {h / 'pipeline_defs'}\nkeys: {h / '.env'}")
        return 0
    if argv[0] == "py":
        return run([python(), *argv[1:]], h)
    if argv[0] == "tools":
        words = [w.lower() for w in argv[1:] if w != "--json"]
        rows = [t for t in tools() if all(w in json.dumps(t).lower() for w in words)]
        if "--json" in argv:
            print(json.dumps(rows, ensure_ascii=False))
            return 0
        for t in rows:
            print(f"{t['name']} [{t['capability']}] {(t.get('best_for') or [t['about']])[0][:140]}")
        return 0 if rows else 1
    if argv[0] == "tool" and len(argv) > 1:
        t = next((x for x in tools() if x["name"] == argv[1]), None)
        if not t:
            print(f"no tool {argv[1]} that works here: `tools` lists them")
            return 2
        s = t.get("input_schema") or {}
        print(f"{t['name']}: {t['about']}")
        for k, v in (s.get("properties") or {}).items():
            more = f" one of {v['enum']}" if v.get("enum") else ""
            print(f"  {k}{' (needed)' if k in (s.get('required') or []) else ''}: {v.get('type', 'any')}{more}"
                  f"{' = ' + json.dumps(v['default']) if 'default' in v else ''}  {str(v.get('description') or '')[:160]}")
        return 0
    if argv[0] == "use" and len(argv) > 1:
        return use(argv[1], argv[2] if len(argv) > 2 else "{}")
    defs = sorted((h / "pipeline_defs").glob("*.yaml"))
    if argv[0] == "pipelines":
        if "--json" in argv:
            print(json.dumps([{"id": f.stem, "about": one_line(manifest(f).get("description"))} for f in defs], ensure_ascii=False))
            return 0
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
