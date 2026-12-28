"""The documentation of a library as it is today, for the version in use: the passages and examples that answer one question, instead of memory.
Usage: <library> "what you want to do" [--version 5.2] [--project folder] [--id /org/project] [--most 6000]
       versions <library> [--kind npm|pip|composer|cargo|gem]

Finds the library (Context7's index of official docs), takes the version from the project's own files with --project, prints passages with their source.
The question goes to an outside service: names of functions and libraries, never the user's code, keys or names.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "_lib"))
import webkit as wk  # noqa: E402

API = "https://context7.com/api/v2"
REG = {"npm": "https://registry.npmjs.org/{}", "pip": "https://pypi.org/pypi/{}/json", "composer": "https://repo.packagist.org/p2/{}.json", "cargo": "https://crates.io/api/v1/crates/{}", "gem": "https://rubygems.org/api/v1/versions/{}.json"}


def used(root: Path, lib: str) -> str:
    """The version the project has: what is installed, else what is asked for."""
    if (f := root / "node_modules" / lib / "package.json").is_file():
        return json.loads(f.read_text(encoding="utf-8"))["version"]
    for d in root.glob(f".venv/**/site-packages/{re.sub(r'[-_.]+', '[-_.]', lib)}-*.dist-info"):
        return d.name.split("-")[1]
    for name, pat in (("package.json", rf'"{re.escape(lib)}"\s*:\s*"[^\d"]*([\d.]+)'), ("composer.json", rf'"[^"]*{re.escape(lib)}[^"]*"\s*:\s*"[^\d"]*([\d.]+)'), ("requirements.txt", rf"(?im)^{re.escape(lib)}\b[^\d\n]*([\d.]+)"), ("pyproject.toml", rf'(?i)["\s]{re.escape(lib)}\b[^\d\n]*([\d.]+)'), ("pubspec.yaml", rf"(?m)^\s+{re.escape(lib)}:\s*\^?([\d.]+)"), ("Cargo.toml", rf'(?m)^{re.escape(lib)}\s*=.*?"([\d.]+)')):
        if (root / name).is_file() and (m := re.search(pat, (root / name).read_text(encoding="utf-8", errors="replace"))):
            return m[1]
    return ""


def key(v: str) -> tuple:
    return tuple(int(x) for x in re.findall(r"\d+", v)[:3])


def versions(c, lib: str, o: dict) -> None:
    for k in [o["kind"]] if o.get("kind") else ["npm", "pip", "composer"] if "/" in lib and not lib.startswith("@") else ["npm", "pip"]:
        if k not in REG:
            raise SystemExit(f"--kind {', '.join(REG)}")
        r = c.get(REG[k].format(lib), headers={"User-Agent": "docs-lookup"})
        if r.status_code != 200:
            continue
        d = r.json()
        if k == "npm":
            print(f"npm {lib}: " + ", ".join(f"{a} {b}" for a, b in list(d["dist-tags"].items())[:5]) + f"; needs node {d['versions'][d['dist-tags']['latest']].get('engines', {}).get('node', 'any')}; changed {d['time']['modified'][:10]}" + (f"; OUT OF USE: {x}" if (x := d["versions"][d["dist-tags"]["latest"]].get("deprecated")) else ""))
        elif k == "pip":
            when = (d["urls"] or [{}])[0].get("upload_time", "")[:10]
            print(f"pip {lib}: {d['info']['version']} ({when}); needs Python {d['info'].get('requires_python') or 'any'}")
        elif k == "composer":
            p = next(iter(d["packages"].values()))[0]
            print(f"composer {lib}: {p['version']} ({p.get('time', '')[:10]}); needs PHP {p.get('require', {}).get('php', 'any')}")
        elif k == "cargo":
            print(f"cargo {lib}: {d['crate']['max_stable_version']} ({d['crate']['updated_at'][:10]})")
        else:
            print(f"gem {lib}: {d[0]['number']} ({d[0]['created_at'][:10]})")


def main(argv: list[str]) -> None:
    plain, o = wk.args(argv)
    if len(plain) < 2:
        print(__doc__)
        raise SystemExit(2)
    import httpx
    with httpx.Client(timeout=30, follow_redirects=True, headers={"User-Agent": "docs-lookup"}) as c:
        try:
            if plain[0] == "versions":
                versions(c, plain[1], o)
                return
            lib, ask = plain[0], plain[1][:300]
            want = o.get("version") or (used(Path(o["project"]), lib) if o.get("project") else "")
            lid = o.get("id")
            if not lid:
                r = c.get(f"{API}/libs/search", params={"libraryName": lib, "query": ask})
                r.raise_for_status()
                found = r.json().get("results") or []
                if not found:
                    raise SystemExit(f"{lib} is not in the index: read its own site (fetch_url) or its README")
                flat = lambda s: re.sub(r"[^a-z0-9]", "", s.lower())  # noqa: E731
                found.sort(key=lambda x: (flat(x["title"]) != flat(lib) and flat(x["id"].split("/")[-1]) != flat(lib), -(x.get("trustScore") or 0) * 10 - (x.get("benchmarkScore") or 0)))
                best = found[0]
                lid = best["id"]
                vs = best.get("versions") or []
                if want and vs:
                    near = [v for v in vs if key(v)[:1] == key(want)[:1]]
                    if near:
                        lid += "/" + min(near, key=lambda v: tuple(abs(a - b) for a, b in zip((*key(v), 0, 0, 0)[:3], (*key(want), 0, 0, 0)[:3])))
                    else:
                        print(f"no own docs for {want}; there are {', '.join(vs[:6])}: what follows is the newest")
                print(f"{best['title']} {lid}, read on {str(best.get('lastUpdateDate'))[:10]}" + (f"; the project has {want}" if want else "") + (f"\nothers: {', '.join(x['id'] for x in found[1:4])}" if len(found) > 1 else ""))
            r = c.get(f"{API}/context", params={"libraryId": lid, "query": ask, "type": "txt"})
            r.raise_for_status()
            print("\n" + r.text[:int(o.get("most", 6000))])
        except httpx.HTTPError as e:
            code = getattr(getattr(e, "response", None), "status_code", "")
            raise SystemExit("too many questions for now (429): read the library's own site" if code == 429 else f"not reachable: {code or type(e).__name__}; read the library's own site") from None


if __name__ == "__main__":
    wk.utf8()
    main(sys.argv[1:])
