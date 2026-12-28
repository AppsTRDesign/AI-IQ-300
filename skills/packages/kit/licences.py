"""The licences of everything a project ships, and what they ask for: which must be named, which would make the project's own source open, which are unclear.
Usage: <project folder> [--out THIRD_PARTY.md] [--dev]

Reads what is installed (node_modules, .venv, vendor, Cargo / Go lists are not read). --dev counts development tools too. No legal advice: it finds the ones to ask about.
"""
from __future__ import annotations

import json
import re
import sys
from collections import defaultdict
from email.parser import HeaderParser
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "_lib"))
import webkit as wk  # noqa: E402


def kind(lic: str) -> str:
    s = lic.upper()
    if not s or s in ("UNKNOWN", "SEE LICENSE IN LICENSE", "UNLICENSED"):
        return "unclear"
    free = r"\b(MIT|BSD|ISC|APACHE|0BSD|ZLIB|UNLICENSE|CC0|PSF|PYTHON SOFTWARE|BLUEOAK|WTFPL|HPND|BOOST|BSL-1|CC-BY-[34]|PUBLIC DOMAIN|MIT-CMU)"
    if " OR " in s and re.search(free, s):
        return "free"
    if "AGPL" in s or "AFFERO" in s:
        return "agpl"
    if "LGPL" in s or "LESSER" in s or re.search(r"\b(MPL|MOZILLA|EPL|CDDL)", s):
        return "weak"
    if "GPL" in s or "GENERAL PUBLIC" in s:
        return "gpl"
    if re.search(r"SSPL|BUSL|BUSINESS SOURCE|ELASTIC|COMMONS CLAUSE|-NC\b|NONCOMMERCIAL|POLYFORM", s):
        return "limited"
    return "free" if re.search(free, s) else "unclear"


SAY = {"agpl": "AGPL: offering it over the network can oblige you to open your own source", "gpl": "GPL: handing out a program that contains it obliges you to open the whole source", "limited": "use limited (not free for every business use): read the terms", "unclear": "no clear licence: ask or replace", "weak": "changes to the library itself stay open, your code stays yours", "free": "free; name the authors and keep the licence text"}


def main(argv: list[str]) -> None:
    plain, o = wk.args(argv)
    if not plain or not Path(plain[0]).is_dir():
        print(__doc__)
        raise SystemExit(2)
    root, rows = Path(plain[0]), {}
    dev = set()
    if (lock := root / "package-lock.json").is_file():
        dev = {k.split("node_modules/")[-1] for k, v in json.loads(lock.read_text(encoding="utf-8")).get("packages", {}).items() if v.get("dev")}
    for f in [*root.glob("node_modules/*/package.json"), *root.glob("node_modules/@*/*/package.json")]:
        try:
            d = json.loads(f.read_text(encoding="utf-8"))
        except (ValueError, OSError):
            continue
        if d.get("name") and ("dev" in o or d["name"] not in dev):
            lic = d.get("license") or d.get("licenses") or ""
            lic = lic.get("type", "") if isinstance(lic, dict) else " OR ".join(x.get("type", "") if isinstance(x, dict) else str(x) for x in lic) if isinstance(lic, list) else str(lic)
            rows["npm", d["name"]] = (d.get("version", ""), lic, d.get("homepage") or "")
    for f in root.glob(".venv/**/*.dist-info/METADATA"):
        m = HeaderParser().parsestr(f.read_text(encoding="utf-8", errors="replace"))
        cl = " / ".join(c.split("::")[-1].strip() for c in m.get_all("Classifier", []) if c.startswith("License ::") and "OSI Approved" != c.split("::")[-1].strip())
        lic = m.get("License-Expression") or cl or (m.get("License") or "").split("\n")[0][:60]
        rows["pip", m["Name"]] = (m["Version"], lic, m.get("Home-page") or "")
    if (inst := root / "vendor" / "composer" / "installed.json").is_file():
        d = json.loads(inst.read_text(encoding="utf-8"))
        for p in d.get("packages", d if isinstance(d, list) else []):
            rows["composer", p["name"]] = (p.get("version", ""), " OR ".join(p.get("license") or []), p.get("homepage") or "")
    if not rows:
        raise SystemExit("nothing installed was found (node_modules, .venv, vendor): install first")
    by = defaultdict(list)
    for (eco, n), (v, lic, _) in sorted(rows.items()):
        by[kind(lic)].append(f"{n} {v} ({lic or 'none named'})")
    print(f"{len(rows)} packages")
    for k in ("agpl", "gpl", "limited", "unclear", "weak", "free"):
        if by[k]:
            print(f"\n{SAY[k]} - {len(by[k])}" + ("" if k == "free" else "\n- " + "\n- ".join(by[k][:25])))
    if o.get("out"):
        Path(o["out"]).write_text("# Third-party software\n\n| Package | Version | Licence | Home |\n|---|---|---|---|\n" + "\n".join(f"| {n} | {v} | {lic or '?'} | {h} |" for (_, n), (v, lic, h) in sorted(rows.items())) + "\n", encoding="utf-8")
        print(f"\nwritten: {o['out']}")


if __name__ == "__main__":
    wk.utf8()
    main(sys.argv[1:])
