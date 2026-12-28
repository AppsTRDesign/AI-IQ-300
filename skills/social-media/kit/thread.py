"""A long text cut into a thread at sentence ends, counted as the platform counts; numbered, links kept whole.
Usage: <text file or "text"> [--for x|threads|bluesky|mastodon] [--mark "{i}/{n}"|none] [--out thread.md]

A line --- in the text forces a cut there. Prints each post with its length, and what is wrong with the first one (it decides whether the rest is read).
"""
from __future__ import annotations

import re
import sys
import unicodedata
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "_lib"))
import webkit as wk  # noqa: E402

LIMIT = {"x": 280, "threads": 500, "bluesky": 300, "mastodon": 500}


def size(t: str, to: str) -> int:
    if to not in ("x", "mastodon"):
        return len(t)
    links = re.findall(r"https?://\S+", t)
    t = re.sub(r"https?://\S+", "", t)
    if to == "mastodon":
        return len(t) + 23 * len(links)
    t = re.sub(r"[\U0001F1E6-\U0001F1FF]{2}|[\U0001F000-\U0001FAFF\u2600-\u27BF](?:[\ufe0f\U0001F3FB-\U0001F3FF]|\u200d[\U0001F000-\U0001FAFF\u2600-\u27BF]\ufe0f?)*", "xx", unicodedata.normalize("NFC", t))
    return 23 * len(links) + sum(1 if ord(c) < 0x1100 or 0x2000 <= ord(c) <= 0x200D or 0x2010 <= ord(c) <= 0x201F or 0x2032 <= ord(c) <= 0x2037 else 2 for c in t)


def main(argv: list[str]) -> None:
    plain, o = wk.args(argv)
    if not plain:
        print(__doc__)
        raise SystemExit(2)
    text = Path(plain[0]).read_text(encoding="utf-8") if len(plain[0]) < 260 and Path(plain[0]).is_file() else plain[0]
    to = o.get("for", "x")
    if to not in LIMIT:
        raise SystemExit("--for " + ", ".join(LIMIT))
    mark = "" if o.get("mark") == "none" else o.get("mark", "{i}/{n}")
    room = LIMIT[to] - (len(mark.replace("{i}", "00").replace("{n}", "00")) + 1 if mark else 0)
    posts = []
    for block in re.split(r"(?m)^\s*---+\s*$", text):
        now = ""
        for par in re.split(r"\n\s*\n", block.strip()):
            glue = "\n\n"
            for s in re.split(r"(?<=[.!?…。！？])\s+", par.strip()):
                while size(s, to) > room:  # one sentence longer than a post: at a comma, else between words
                    cut = len(s)
                    while size(s[:cut], to) > room - 1:
                        cut -= 1
                    k = max((m.end() for m in re.finditer(r"[,;:]\s", s[:cut])), default=0)
                    k = k if k > cut * .5 else s.rfind(" ", 0, cut) if " " in s[:cut] else cut
                    if now:
                        posts.append(now)
                        now = ""
                    posts.append(s[:k].rstrip() + ("" if s[:k].rstrip()[-1:] in ",;:" else "…"))
                    s = s[k:].lstrip()
                if now and size(now + glue + s, to) > room:
                    posts.append(now)
                    now = s
                else:
                    now = now + glue + s if now else s
                glue = " "
        if now.strip():
            posts.append(now)
    n = len(posts)
    out = [p + (f"\n{mark.format(i=i, n=n)}" if mark and n > 1 else "") for i, p in enumerate(posts, 1)]
    for i, p in enumerate(out, 1):
        print(f"[{i}] {size(p, to)}/{LIMIT[to]}\n{p}\n")
    first = posts[0]
    say = [w for c, w in ((size(first, to) > 220 and to == "x", "the first post is full: a short claim or question stops more people"), ("http" in first, "a link in the first post is shown to fewer people: put it into the last one"), (n > 12, f"{n} posts: few read that far; an article with a short thread?"), (len(re.findall(r"#\w+", text)) > 3, "more than 3 hashtags")) if c]
    print("- " + "\n- ".join(say) if say else f"{n} posts")
    if o.get("out"):
        Path(o["out"]).write_text("\n\n---\n\n".join(out) + "\n", encoding="utf-8")
        print(f"written: {o['out']}")


if __name__ == "__main__":
    wk.utf8()
    main(sys.argv[1:])
