"""PDFs put together, taken apart and prepared: join, choose pages, turn, stamp, number, shrink, lock, pictures to PDF and pages to pictures.
Usage: join <out.pdf> <a.pdf|picture> <b.pdf[1-3,7]> ...  |  pages <in.pdf> <out.pdf> 1-3,8,-1  |  turn <in> <out> 90 [pages]  |  split <in> <folder> [--every 1]
       stamp <in> <out> "DRAFT"  |  number <in> <out> [--from 2]  |  shrink <in> <out>  |  lock <in> <out> (password from PDF_PASSWORD)  |  images <in> <folder> [--dpi 150]  |  info <in>  |  fill <in> <out> field=value ...

The source stays as it is. fill lists the form's fields when no value is given.
"""
from __future__ import annotations

import os
import re
import sys
import warnings
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "_lib"))
import webkit as wk  # noqa: E402

warnings.filterwarnings("ignore")


def pick(spec: str, n: int) -> list[int]:
    out = []
    for p in filter(None, spec.replace(" ", "").split(",")):
        m = re.fullmatch(r"(-?\d+)(?:-(-?\d+)?)?", p)
        if not m:
            raise SystemExit(f'pages like 1-3,8,-1; not "{p}"')
        a = int(m[1])
        b = int(m[2]) if m[2] else n if p.endswith("-") else a
        a, b = (x if x > 0 else n + 1 + x for x in (a, b))
        if not (1 <= a <= n and 1 <= b <= n):
            raise SystemExit(f"page {p}: the file has {n}")
        out += range(a - 1, b) if a <= b else range(a - 1, b - 2, -1)
    return out


def letters(mu, text: str):
    """A font that has every letter of the text (the PDF's own fourteen have no ş, ğ or İ)."""
    try:
        import matplotlib
        f = mu.Font(fontfile=str(Path(matplotlib.get_data_path()) / "fonts/ttf/DejaVuSans.ttf"))
        if all(f.has_glyph(ord(c)) for c in text):
            return f
    except (ImportError, OSError, RuntimeError):
        pass
    return mu.Font("cjk")


def main(argv: list[str]) -> None:
    plain, o = wk.args([a if not re.fullmatch(r"-\d+(,.*)?", a) else "\0" + a for a in argv])
    plain = [p.replace("\0", "") for p in plain]
    import pymupdf as mu
    act = plain[0] if plain else ""
    if len(plain) < 2 or act not in ("join", "pages", "turn", "split", "stamp", "number", "shrink", "lock", "images", "info", "fill"):
        print(__doc__)
        raise SystemExit(2)

    def load(f):
        if not Path(f).is_file():
            raise SystemExit(f"{f} is not there")
        d = mu.open(f)
        if d.needs_pass and not d.authenticate(os.environ.get("PDF_PASSWORD", "")):
            raise SystemExit(f"{f} is locked: PDF_PASSWORD")
        return d if d.is_pdf else mu.open("pdf", d.convert_to_pdf())

    def save(d, f, **k):
        if any(Path(f).resolve() == Path(x.split("[")[0]).resolve() for x in ([plain[1]] if act != "join" else plain[2:])):
            raise SystemExit("write a new file, not over the source")
        Path(f).parent.mkdir(parents=True, exist_ok=True)
        d.save(f, garbage=4, deflate=True, **k)
        print(f"written: {f}: {len(d)} pages, {Path(f).stat().st_size / 1024:.0f} KB")
    if act == "join":
        d = mu.open()
        marks = []
        for x in plain[2:]:
            m = re.fullmatch(r"(.+?)\[([\d,-]+)\]", x)
            s = load(m[1] if m else x)
            marks.append([1, Path(m[1] if m else x).stem, len(d) + 1])
            if m:
                s.select(pick(m[2], len(s)))
            d.insert_pdf(s)
        d.set_toc(marks)
        save(d, plain[1])
        return
    d = load(plain[1])
    n = len(d)
    if act == "info":
        words = sum(len(p.get_text("words")) for p in d)
        r = d[0].rect
        print(f"{n} pages, first {r.width / 72 * 2.54:.1f} x {r.height / 72 * 2.54:.1f} cm, {words} words" + (" (a scan: no text, read_document reads it by OCR)" if words < n * 5 else "") + f", {sum(len(p.get_images()) for p in d)} pictures, form fields: {sum(1 for p in d for _ in p.widgets())}")
        print("; ".join(f"{k}: {v}" for k, v in d.metadata.items() if v and k in ("title", "author", "creator", "creationDate")))
        print("fonts not embedded: " + (", ".join(sorted({f[3] for p in d for f in p.get_fonts() if f[1] == "n/a"})) or "none"))
        for _, t, p in d.get_toc(simple=True)[:25]:
            print(f"  {p:>4}  {t}")
    elif act == "pages":
        d.select(pick(plain[3], n))
        save(d, plain[2])
    elif act == "turn":
        for i in pick(plain[4], n) if len(plain) > 4 else range(n):
            d[i].set_rotation((d[i].rotation + int(plain[3])) % 360)
        save(d, plain[2])
    elif act == "split":
        step, out = int(o.get("every", 1)), Path(plain[2])
        out.mkdir(parents=True, exist_ok=True)
        for i in range(0, n, step):
            p = mu.open()
            p.insert_pdf(d, from_page=i, to_page=min(i + step, n) - 1)
            p.save(out / f"{Path(plain[1]).stem}-{i // step + 1:0{len(str(n))}d}.pdf", garbage=4, deflate=True)
        print(f"written: {-(-n // step)} files in {out}")
    elif act in ("stamp", "number"):
        font = letters(mu, plain[3] if act == "stamp" else "")
        for i, p in enumerate(d):
            p.wrap_contents()
            w = mu.TextWriter(p.rect, color=(.55, .55, .55) if act == "stamp" else (.35, .35, .35), opacity=.28 if act == "stamp" else 1)
            if act == "stamp":
                size = min(p.rect.width * 1.05 / max(.1, font.text_length(plain[3], 1)), p.rect.height / 4)
                c = mu.Point(p.rect.width / 2, p.rect.height / 2)
                w.append((c.x - font.text_length(plain[3], size) / 2, c.y + size / 3), plain[3], font=font, fontsize=size)
                w.write_text(p, morph=(c, mu.Matrix(40)))
            elif i + 1 >= int(o.get("from", 1)):
                t = f"{i + 1} / {n}"
                w.append((p.rect.width / 2 - font.text_length(t, 9) / 2, p.rect.height - 22), t, font=font, fontsize=9)
                w.write_text(p)
        d.subset_fonts()
        save(d, plain[2])
    elif act == "shrink":
        d.rewrite_images(dpi_threshold=170, dpi_target=140, quality=72)
        d.subset_fonts()
        save(d, plain[2], clean=True)
        print(f"before: {Path(plain[1]).stat().st_size / 1024:.0f} KB")
    elif act == "lock":
        if len(os.environ.get("PDF_PASSWORD", "")) < 6:
            raise SystemExit("PDF_PASSWORD in the environment, at least 6 characters")
        save(d, plain[2], encryption=mu.PDF_ENCRYPT_AES_256, user_pw=os.environ["PDF_PASSWORD"], owner_pw=os.environ["PDF_PASSWORD"])
    elif act == "images":
        out = Path(plain[2])
        out.mkdir(parents=True, exist_ok=True)
        for i, p in enumerate(d):
            p.get_pixmap(dpi=int(o.get("dpi", 150))).save(out / f"page-{i + 1:0{len(str(n))}d}.png")
        print(f"written: {n} pictures in {out}")
    else:
        fields = {w.field_name: w for p in d for w in p.widgets()}
        give = dict(x.split("=", 1) for x in plain[3:] if "=" in x)
        if not fields:
            raise SystemExit("this PDF has no form fields: write on it with a text layer (docs/pdf stamp) or build it anew")
        if not give:
            print("\n".join(f"{k} ({w.field_type_string}){' = ' + str(w.field_value) if w.field_value else ''}" + (f" of {w.choice_values}" if w.choice_values else "") for k, w in fields.items()))
            return
        if bad := [k for k in give if k not in fields]:
            raise SystemExit(f"no such field: {', '.join(bad)}")
        for p in d:
            for w in p.widgets():
                if w.field_name in give:
                    v = give[w.field_name]
                    w.field_value = v.lower() in ("1", "true", "yes", "x", "evet") if w.field_type_string == "CheckBox" else v
                    w.update()
        save(d, plain[2])


if __name__ == "__main__":
    wk.utf8()
    main(sys.argv[1:])
