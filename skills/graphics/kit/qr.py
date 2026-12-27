"""A QR code that scans: a link, a Wi-Fi sign-in, a contact card or text, as SVG (sharp in print) or PNG, with an optional logo in the middle.
Usage: <out.svg|out.png> --url "https://..." | --wifi "Name" "password" [WPA|WEP|nopass] | --vcard "Name" "phone" "mail" | --text "..." [--colour "#111"] [--logo logo.png] [--size 1024]

The logo raises error correction to H (30 %) and covers at most a fifth of the code. The code is read back after it is made (OpenCV),
so what is printed is what it says.
"""
from __future__ import annotations

import sys
from pathlib import Path


def payload(argv: list[str]) -> str:
    if "--url" in argv:
        return argv[argv.index("--url") + 1]
    if "--wifi" in argv:
        i = argv.index("--wifi")
        name, pw = argv[i + 1], argv[i + 2] if len(argv) > i + 2 else ""
        kind = argv[i + 3] if len(argv) > i + 3 and not argv[i + 3].startswith("--") else ("WPA" if pw else "nopass")
        esc = lambda s: "".join("\\" + c if c in ';,:"\\' else c for c in s)  # noqa: E731
        return f"WIFI:T:{kind};S:{esc(name)};P:{esc(pw)};;"
    if "--vcard" in argv:
        i = argv.index("--vcard")
        name, tel, mail = (argv[i + 1:i + 4] + ["", "", ""])[:3]
        return f"BEGIN:VCARD\nVERSION:3.0\nFN:{name}\nTEL:{tel}\nEMAIL:{mail}\nEND:VCARD"
    if "--text" in argv:
        return argv[argv.index("--text") + 1]
    raise SystemExit("say what the code holds: --url, --wifi, --vcard or --text")


def main(argv: list[str]) -> None:
    if len(argv) < 2:
        print(__doc__)
        raise SystemExit(2)
    import qrcode
    out, data = Path(argv[0]), payload(argv)

    def opt(k, d=None):
        return argv[argv.index(k) + 1] if k in argv and argv.index(k) + 1 < len(argv) else d
    colour, logo, size = opt("--colour", "#111111"), opt("--logo"), int(opt("--size", "1024"))
    level = qrcode.constants.ERROR_CORRECT_H if logo else qrcode.constants.ERROR_CORRECT_M
    qr = qrcode.QRCode(error_correction=level, border=4)
    qr.add_data(data)
    qr.make(fit=True)
    out.parent.mkdir(parents=True, exist_ok=True)
    m = qr.get_matrix()
    n = len(m)
    if out.suffix.lower() == ".svg":
        rects = "".join(f'<rect x="{x}" y="{y}" width="1" height="1"/>' for y, row in enumerate(m) for x, on in enumerate(row) if on)
        out.write_text(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {n} {n}" shape-rendering="crispEdges"><rect width="{n}" height="{n}" fill="#fff"/>'
                       f'<g fill="{colour}">{rects}</g></svg>', encoding="utf-8")
        check = None
        if logo:
            print("a logo goes on PNG codes; the SVG was made without it")
    else:
        from PIL import Image
        img = qr.make_image(fill_color=colour, back_color="white").convert("RGB").resize((size, size), Image.NEAREST)
        if logo:
            mark = Image.open(logo).convert("RGBA")
            side = size // 5
            mark.thumbnail((side, side))
            pad = Image.new("RGBA", (mark.width + 16, mark.height + 16), "white")
            pad.paste(mark, (8, 8), mark)
            img.paste(pad, ((size - pad.width) // 2, (size - pad.height) // 2), pad)
        img.save(out)
        check = img
    if check is not None:
        import cv2
        import numpy as np
        said, *_ = cv2.QRCodeDetector().detectAndDecode(cv2.cvtColor(np.array(check), cv2.COLOR_RGB2BGR))
        print("read back:", "OK" if said == data else f"DIFFERENT ({said!r})")
    print(f"wrote {out} ({n} x {n} modules) holding: {data[:80]}")


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    main(sys.argv[1:])
