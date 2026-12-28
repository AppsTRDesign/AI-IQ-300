"""Titles and descriptions measured as a search result shows them (in pixels, not letters), and the head of a page written whole.
Usage: check "title" ["description"]  |  tags --title "..." --desc "..." --url https://... [--image https://...] [--name "Site"] [--lang tr] [--into page.html]

check draws the result as text with where it is cut (title 580 px, description 920 px, phone 680 px). tags prints title, description, canonical,
Open Graph and X card; --into puts them into the page in place of the old ones.
"""
from __future__ import annotations

import html
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "_lib"))
import webkit as wk  # noqa: E402

NARROW, WIDE = set("iíìîıjl.,:;'|!()[]frt "), set("mwMW@%&ŒÆ—")


def px(text: str, size: int) -> float:
    """The width in Arial, close enough to say what is cut."""
    w = 0.0
    for ch in text:
        w += (0.3 if ch in NARROW else 0.89 if ch in WIDE else 1.0 if ord(ch) > 0x2E80 else 0.69 if ch.isupper() else 0.555)
    return w * size


def cut(text: str, size: int, room: int) -> str:
    if px(text, size) <= room:
        return text
    words = text.split()
    while words and px(" ".join(words) + " ...", size) > room:
        words.pop()
    return " ".join(words) + " ..."


def check(title: str, desc: str) -> None:
    print(f"title: {len(title)} characters, {px(title, 20):.0f} of 580 px" + (" - CUT" if px(title, 20) > 580 else " - fits"))
    if desc:
        print(f"description: {len(desc)} characters, {px(desc, 14):.0f} of 920 px" + (" - CUT on a computer" if px(desc, 14) > 920 else " - CUT on a phone" if px(desc, 14) > 680 else " - fits"))
    print("\n" + cut(title, 20, 580) + ("\n" + cut(desc, 14, 920) if desc else ""))


def main(argv: list[str]) -> None:
    plain, o = wk.args(argv)
    if plain[:1] == ["check"] and len(plain) > 1:
        return check(plain[1], plain[2] if len(plain) > 2 else "")
    if plain[:1] != ["tags"] or not o.get("title") or not o.get("url"):
        print(__doc__)
        raise SystemExit(2)
    e = lambda k: html.escape(o.get(k, ""), quote=True)  # noqa: E731
    rows = [f"<title>{html.escape(o['title'], quote=False)}</title>", f'<meta name="description" content="{e("desc")}">' if o.get("desc") else "", f'<link rel="canonical" href="{e("url")}">',
            '<meta property="og:type" content="website">', f'<meta property="og:title" content="{e("title")}">', f'<meta property="og:description" content="{e("desc")}">' if o.get("desc") else "",
            f'<meta property="og:url" content="{e("url")}">', f'<meta property="og:site_name" content="{e("name")}">' if o.get("name") else "",
            f'<meta property="og:locale" content="{ {"tr": "tr_TR", "en": "en_US", "de": "de_DE", "fr": "fr_FR", "pt": "pt_PT", "ja": "ja_JP", "zh": "zh_CN", "ar": "ar_AR"}.get(o["lang"], o["lang"]) }">' if o.get("lang") else "",
            f'<meta property="og:image" content="{e("image")}">\n<meta property="og:image:width" content="1200">\n<meta property="og:image:height" content="630">\n<meta name="twitter:card" content="summary_large_image">' if o.get("image") else ""]
    text = "\n".join(r for r in rows if r)
    if into := o.get("into"):
        f = Path(into)
        s = f.read_text(encoding="utf-8")
        head, end, rest = s.partition("</head>")
        if not end:
            raise SystemExit(f"{into} has no </head>")
        head = re.sub(r'(?is)\s*(<title>.*?</title>|<meta\s+[^>]*(?:name="description"|property="og:[^"]*"|name="twitter:[^"]*")[^>]*>|<link\s+[^>]*rel="canonical"[^>]*>)', "", head)
        at = re.search(r"(?i)<meta[^>]*viewport[^>]*>|<meta[^>]*charset[^>]*>|<head[^>]*>", head)
        for at in re.finditer(r"(?i)<meta[^>]*viewport[^>]*>|<meta[^>]*charset[^>]*>|<head[^>]*>", head):
            pass
        head = head[:at.end()] + "\n" + text + head[at.end():]
        f.write_text(head.rstrip() + "\n" + end + rest, encoding="utf-8")
        print(f"written into {into}")
    else:
        print(text)
    if o.get("image") and not wk.is_url(o["image"]):
        print("NOTE: og:image needs a full address (https://...)")
    check(o["title"], o.get("desc", ""))


if __name__ == "__main__":
    wk.utf8()
    main(sys.argv[1:])
