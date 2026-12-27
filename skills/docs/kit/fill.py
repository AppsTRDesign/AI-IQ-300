"""Fills one of the ready one-page designs (invitation, certificate, poster, menu, letter) and writes the source for make_doc.
Usage: <design name or .html> <out.html> key="value" ... [--list]

Each design has {{key}} places, some with a default ({{colour|#F2B705}}); --list prints a design's keys and defaults. A key left empty
removes its line (no logo: the picture goes; no subtitle: that line goes). Prints the make_doc call that builds it: plain=true,
type docx or pdf. The menu's {{items1}}..{{items3}} take "Name | Price | Description" separated by ";"; the letter's {{body}} takes
paragraphs separated by a blank line.
"""
from __future__ import annotations

import html
import re
import sys
from pathlib import Path

HERE = Path(__file__).parent / "designs"
KEY = re.compile(r"\{\{(\w+)(?:\|([^}]*))?\}\}")


def design(name: str) -> Path:
    p = Path(name)
    if p.suffix == ".html" and p.is_file():
        return p
    p = HERE / f"{Path(name).stem}.html"
    if not p.is_file():
        raise SystemExit(f"no design '{name}'. Designs: {', '.join(sorted(x.stem for x in HERE.glob('*.html')))}")
    return p


def keys(text: str) -> dict[str, str]:
    out: dict[str, str] = {}
    for k, d in KEY.findall(text):
        out.setdefault(k, d or "")
    return out


def menu_rows(value: str) -> str:
    rows = []
    for item in [x for x in value.split(";") if x.strip()]:
        name, price, desc = (item.split("|") + ["", "", ""])[:3]
        rows.append(f'<tr><td class="dish"><p class="dish">{html.escape(name.strip())}</p>'
                    + (f'<p class="desc">{html.escape(desc.strip())}</p>' if desc.strip() else "")
                    + f'</td><td class="price"><p class="price">{html.escape(price.strip())}</p></td></tr>')
    return "\n".join(rows)


def fill(text: str, given: dict[str, str]) -> tuple[str, list[str]]:
    empty = []
    lines = []
    for n, line in enumerate(text.splitlines()):
        if n == 0 and line.startswith("<!--"):
            continue  # the design's own note; before <!doctype> it would put the browser into quirks mode
        found = KEY.findall(line)
        if found and line.lstrip().startswith("<") and not line.lstrip().startswith(("<html", "<style", "<!--")):
            if any(not given.get(k, d) and not d for k, d in found if k not in ("lang",)):
                empty += [k for k, d in found if not given.get(k) and not d]
                continue  # a line whose content was not given goes away (no logo, no subtitle)

        def put(m: re.Match) -> str:
            k, d = m[1], m[2] or ""
            v = given.get(k, d)
            if k.startswith("items"):
                return menu_rows(v)
            if k == "body":  # paragraphs: a blank line (or a written \n\n) between them
                return "\n".join(f'<p class="body">{html.escape(x.strip())}</p>' for x in re.split(r"\n\s*\n|\\n\\n", v) if x.strip())
            return v if k in ("logo", "lang") or k.endswith(("colour", "ground", "ink", "accent")) else html.escape(v).replace("\n", "<br>")
        lines.append(KEY.sub(put, line))
    return "\n".join(lines) + "\n", list(dict.fromkeys(empty))


def main(argv: list[str]) -> None:
    if not argv:
        print(__doc__)
        print("Designs:", ", ".join(sorted(x.stem for x in HERE.glob("*.html"))))
        raise SystemExit(2)
    src = design(argv[0])
    text = src.read_text(encoding="utf-8")
    if "--list" in argv or len(argv) < 2:
        print(f"{src.stem}: " + "; ".join(f"{k}={d!r}" if d else k for k, d in keys(text).items()))
        return
    out = Path(argv[1])
    given = dict(a.split("=", 1) for a in argv[2:] if "=" in a and not a.startswith("--"))
    unknown = [k for k in given if k not in keys(text)]
    body, empty = fill(text, given)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(body, encoding="utf-8")
    print(f"wrote {out} from the {src.stem} design")
    if empty:
        print("left out (not given): " + ", ".join(empty))
    if unknown:
        print("not in this design, ignored: " + ", ".join(unknown) + f" (keys: {', '.join(keys(text))})")
    print(f'next: make_doc source="{out.as_posix()}" path="<name>.docx" plain=true  (or .pdf with type=pdf)')


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    main(sys.argv[1:])
