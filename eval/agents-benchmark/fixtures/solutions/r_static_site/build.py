import html
import re
from pathlib import Path

SRC, OUT = Path("content"), Path("site")


def inline(text):
    t = html.escape(text, quote=False)
    parts = re.split(r"(`[^`]*`)", t)
    for i, p in enumerate(parts):
        if p.startswith("`") and p.endswith("`") and len(p) > 1:
            parts[i] = f"<code>{p[1:-1]}</code>"
            continue
        p = re.sub(r"\[([^\]]+)\]\(([^)\s]+)\)", r'<a href="\2">\1</a>', p)
        p = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", p)
        parts[i] = re.sub(r"\*(.+?)\*", r"<em>\1</em>", p)
    return "".join(parts)


def convert(body):
    out, para, items, code = [], [], [], None
    def flush():
        if para:
            out.append(f"<p>{inline(' '.join(para))}</p>")
            para.clear()
        if items:
            out.append("<ul>" + "".join(f"<li>{inline(x)}</li>" for x in items) + "</ul>")
            items.clear()
    for line in body.splitlines():
        if code is not None:
            if line.strip() == "```":
                out.append("<pre><code>" + html.escape("\n".join(code), quote=False) + "</code></pre>")
                code = None
            else:
                code.append(line)
            continue
        if line.strip() == "```":
            flush()
            code = []
        elif line.startswith("## "):
            flush()
            out.append(f"<h2>{inline(line[3:].strip())}</h2>")
        elif line.startswith("# "):
            flush()
            out.append(f"<h1>{inline(line[2:].strip())}</h1>")
        elif line.startswith("- "):
            if para:
                flush()
            items.append(line[2:].strip())
        elif not line.strip():
            flush()
        else:
            para.append(line.strip())
    flush()
    return "\n".join(out)


def main():
    OUT.mkdir(exist_ok=True)
    pages = []
    for md in sorted(SRC.glob("*.md")):
        text = md.read_text(encoding="utf-8")
        m = re.match(r"---\n(.*?)\n---\n", text, re.S)
        meta = dict(ln.split(":", 1) for ln in m.group(1).splitlines()) if m else {}
        meta = {k.strip(): v.strip() for k, v in meta.items()}
        body = text[m.end():] if m else text
        title = meta.get("title", md.stem)
        page = (f"<!doctype html>\n<html><head><meta charset=\"utf-8\"><title>{html.escape(title)}</title></head>\n"
                f"<body><nav><a href=\"index.html\">Home</a></nav>\n{convert(body)}\n</body></html>\n")
        (OUT / f"{md.stem}.html").write_text(page, encoding="utf-8")
        pages.append((meta.get("date", ""), title, md.stem))
    pages.sort(key=lambda p: p[1])
    pages.sort(key=lambda p: p[0], reverse=True)
    links = "".join(f'<li><a href="{s}.html">{html.escape(t)}</a> ({d})</li>' for d, t, s in pages)
    (OUT / "index.html").write_text(f"<!doctype html>\n<html><head><meta charset=\"utf-8\"><title>Index</title></head>\n"
                                    f"<body><ul>{links}</ul></body></html>\n", encoding="utf-8")


if __name__ == "__main__":
    main()
