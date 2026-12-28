"""What is certainly wrong or out of date in a site's HTML and CSS, with file and line: access, forms, speed, phone, search and sharing marks.
Usage: <folder or file.html> [--only access,forms,speed,css,page] [--max 80]

Reads the files (HTML, PHP, Blade, Vue, JSX, Svelte, CSS), opens nothing. Only rules that hold everywhere: each line names what to write
instead. What must be seen (space, order, beauty) is not here: site-test/shots shows it.
"""
from __future__ import annotations

import re
import sys
from collections import Counter
from html.parser import HTMLParser
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))
from colours import ratio, rgb  # noqa: E402

SKIP = {"node_modules", ".git", "vendor", "dist", "build", ".next", ".venv", "__pycache__"}
AUTO = {"email": "email", "mail": "email", "tel": "tel", "phone": "tel", "name": "name", "address": "street-address", "zip": "postal-code", "city": "address-level2"}


class Doc(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.found: list[tuple[int, str, str]] = []
        self.ids, self.labels, self.fields = Counter(), set(), []
        self.heads, self.open, self.tags, self.metas = [], [], Counter(), {}
        self.text_of: dict[int, list] = {}
        self.imgs, self.title = 0, False

    def say(self, kind: str, text: str):
        self.found.append((self.getpos()[0], kind, text))

    def handle_starttag(self, tag, attrs):
        a = {k: (v or "") for k, v in attrs}
        self.tags[tag] += 1
        if a.get("id"):
            self.ids[a["id"]] += 1
        style = a.get("style", "")
        if tag == "html" and not a.get("lang"):
            self.say("access", "<html> has no lang: screen readers and hyphenation guess the language")
        elif tag == "meta":
            self.metas[(a.get("name") or a.get("property") or ("charset" if "charset" in a else "")).lower()] = a.get("content", "")
            if a.get("name", "").lower() == "viewport" and re.search(r"user-scalable\s*=\s*(no|0)|maximum-scale\s*=\s*1(\.0)?\b", a.get("content", "")):
                self.say("access", "the viewport forbids zooming: remove user-scalable / maximum-scale")
        elif tag == "img":
            self.imgs += 1
            if "alt" not in a:
                self.say("access", f"<img src=\"{a.get('src', '')[:60]}\"> has no alt (alt=\"\" for decoration)")
            if not (a.get("width") and a.get("height")) and "aspect-ratio" not in style and not re.search(r"\b(w-|h-|size-|aspect-)", a.get("class", "")):
                self.say("speed", f"<img src=\"{a.get('src', '')[:60]}\"> has no width and height: the page jumps while it loads")
            if self.imgs == 1 and a.get("loading") == "lazy" and self.tags["h1"] <= 1 and self.tags["section"] <= 1:
                self.say("speed", "the first picture is loading=\"lazy\": the largest thing on the screen comes late")
        elif tag in ("input", "select", "textarea"):
            if a.get("type") not in ("hidden", "submit", "button", "image", "reset"):
                self.fields.append((self.getpos()[0], a, any(t == "label" for t, _ in self.open)))
                n = (a.get("name") or a.get("id") or "").lower()
                if n in AUTO and not a.get("autocomplete") and tag == "input":
                    self.say("forms", f"<input name=\"{n}\"> has no autocomplete=\"{AUTO[n]}\"")
                if n in ("email", "mail") and a.get("type", "text") == "text":
                    self.say("forms", f"<input name=\"{n}\"> is type=text: type=\"email\" brings the right keyboard and check")
                if n in ("tel", "phone") and a.get("type", "text") == "text":
                    self.say("forms", f"<input name=\"{n}\"> is type=text: type=\"tel\" brings the number keyboard")
                if a.get("type") == "password" and not a.get("autocomplete"):
                    self.say("forms", "password field without autocomplete=\"current-password\" / \"new-password\"")
                if re.search(r"return\s+false|preventDefault", a.get("onpaste", "")):
                    self.say("forms", "pasting is blocked: password managers stop working")
        elif tag == "button":
            if "type" not in a and any(t == "form" for t, _ in self.open) and re.search(r"onclick|@click|data-", " ".join(a)):
                self.say("forms", "<button> in a form without type: it sends the form; type=\"button\"")
        elif tag == "a":
            if a.get("target") == "_blank" and "noopener" not in a.get("rel", "") and a.get("href", "").startswith("http"):
                self.say("page", f"target=\"_blank\" to {a['href'][:50]} without rel=\"noopener\"")
            if a.get("href", "").startswith("javascript:"):
                self.say("access", "href=\"javascript:\": use a <button>")
        elif tag == "label" and a.get("for"):
            self.labels.add(a["for"])
        elif tag in ("iframe",):
            if not a.get("title"):
                self.say("access", "<iframe> has no title")
            if a.get("loading") != "lazy":
                self.say("speed", f"<iframe src=\"{a.get('src', '')[:50]}\"> without loading=\"lazy\"")
        elif tag in ("video", "audio") and "autoplay" in a and "muted" not in a:
            self.say("access", f"<{tag}> starts by itself with sound")
        elif tag == "script" and a.get("src") and not ({"defer", "async", "nomodule"} & set(a)) and a.get("type") != "module" and any(t == "head" for t, _ in self.open):
            self.say("speed", f"<script src=\"{a['src'][:60]}\"> in the head stops the page: add defer")
        elif tag == "link" and "fonts.googleapis.com" in a.get("href", ""):
            self.say("speed", "fonts come from Google on every visit: keep them in the project (web-design/fonts)")
        elif tag == "title":
            self.title = True
        if tag in ("div", "span") and ("onclick" in a or "@click" in a) and a.get("role") not in ("button", "link", "tab", "option", "menuitem", "presentation"):
            self.say("access", f"<{tag}> is clicked but cannot be reached with the keyboard: use <button>")
        if re.fullmatch(r"[1-9]\d*", a.get("tabindex", "")):
            self.say("access", f"tabindex=\"{a['tabindex']}\" breaks the order: 0 or -1")
        if a.get("role") == "dialog" and tag != "dialog":
            self.say("access", "role=\"dialog\" on a <" + tag + ">: <dialog> with showModal() brings focus, Esc and the layer by itself (web-design/component dialog)")
        if a.get("aria-hidden") == "true" and tag in ("a", "button", "input"):
            self.say("access", f"<{tag}> can be reached but is aria-hidden")
        if m := re.fullmatch(r"h([1-6])", tag):
            n = int(m[1])
            if self.heads and n > self.heads[-1] + 1:
                self.say("access", f"<{tag}> comes after <h{self.heads[-1]}>: a level is missing")
            self.heads.append(n)
        if tag not in ("img", "input", "br", "hr", "meta", "link", "source", "track", "area", "base", "col", "embed", "wbr", "param", "path", "use", "circle", "rect", "line"):
            box = {"line": self.getpos()[0], "text": "", "a": a}
            self.open.append((tag, box))
        elif tag == "img" and a.get("alt"):
            for _, b in self.open:
                b["text"] += a["alt"]

    def handle_endtag(self, tag):
        for i in range(len(self.open) - 1, -1, -1):
            if self.open[i][0] == tag:
                _, b = self.open.pop(i)
                del self.open[i:]
                if tag in ("a", "button") and not b["text"].strip() and not any(b["a"].get(k) for k in ("aria-label", "aria-labelledby", "title")) and not re.search(r"\{\{|\{|:aria", str(b["a"])):
                    self.found.append((b["line"], "access", f"<{tag}> has no words and no aria-label"))
                break

    def handle_data(self, data):
        for t, b in self.open:
            if t not in ("script", "style"):
                b["text"] += data


def html_file(f: Path, whole: bool) -> list[tuple[int, str, str]]:
    d = Doc()
    text = f.read_text(encoding="utf-8", errors="replace")
    if f.suffix != ".html":  # templates: their code is no markup
        text = re.sub(r"<\?php.*?\?>|<\?=.*?\?>|\{\{.*?\}\}|<%.*?%>", lambda m: "x" + "\n" * m[0].count("\n"), text, flags=re.S)
    d.feed(text)
    for i, n in d.ids.items():
        if n > 1:
            d.found.append((0, "access", f"id=\"{i}\" stands {n} times"))
    for line, a, inside in d.fields:
        if not inside and a.get("id") not in d.labels and not any(a.get(k) for k in ("aria-label", "aria-labelledby", "title")):
            d.found.append((line, "access", f"<input name=\"{a.get('name', '?')}\"> has no label" + (" (a placeholder is none)" if a.get("placeholder") else "")))
    if whole and d.tags["html"]:
        for bad, text in ((not d.title, "no <title>"), ("description" not in d.metas and "noindex" not in d.metas.get("robots", ""), "no meta description"), ("viewport" not in d.metas, "no viewport meta: phones show the page tiny"),
                          ("og:title" not in d.metas and "noindex" not in d.metas.get("robots", ""), "no og:title / og:image: a shared link has no picture"), (not d.tags["main"], "no <main>"), (d.tags["h1"] != 1, f"{d.tags['h1']} <h1> (one is right)")):
            if bad:
                d.found.append((0, "page", text))
    return d.found


def css_file(f: Path) -> list[tuple[int, str, str]]:
    raw = f.read_text(encoding="utf-8", errors="replace")
    text = re.sub(r"/\*.*?\*/", lambda m: re.sub(r"[^\n]", " ", m[0]), raw, flags=re.S)
    out = []

    def at(rx: str, kind: str, say: str, skip: str = ""):
        for m in re.finditer(rx, text):
            line = text.count("\n", 0, m.start()) + 1
            if not (skip and re.search(skip, text[max(0, m.start() - 200):m.end() + 200])):
                out.append((line, kind, say))
                break
    at(r"outline\s*:\s*(?:0|none)", "access", "outline removed: draw :focus-visible yourself, or keyboard users are lost", r"focus-visible|:focus\b[^{]*\{[^}]*(?:background|box-shadow|border)")
    at(r"(?<![\w-])height\s*:\s*100vh", "css", "100vh is taller than a phone's screen under its bars: 100dvh or 100svh")
    at(r"transition\s*:\s*all\b", "speed", "transition: all moves everything: name the properties (transform, opacity)")
    at(r"@import\s+(?:url\()?['\"]?https?://fonts", "speed", "fonts imported from another server: they wait for the sheet; keep them in the project")
    at(r"html\s*\{[^}]*font-size\s*:\s*\d+px", "access", "font-size in px on html ignores the reader's own text size: 100% or rem")
    at(r"(?<![\w-])font-size\s*:\s*(?:[1-9]|10)px", "access", "text of 10px or less")
    at(r"overflow-x\s*:\s*hidden", "css", "overflow-x: hidden on the page hides what is too wide (and stops position: sticky): find the wide part, or overflow: clip", r"overflow-x\s*:\s*hidden[^}]*\}\s*\.")
    if re.search(r"@keyframes|transition\s*:", text) and "prefers-reduced-motion" not in text:
        out.append((0, "access", "movement without @media (prefers-reduced-motion: reduce)"))
    for block in re.findall(r":root(?:\[[^\]]*\])?\s*\{([^}]*)\}", text):
        v = dict(re.findall(r"(--[\w-]+)\s*:\s*(#[0-9a-fA-F]{3,6})\b", block))
        for fg, bg in (("--ink", "--bg"), ("--muted", "--bg"), ("--text", "--bg"), ("--on-brand", "--brand"), ("--foreground", "--background"), ("--muted-foreground", "--background")):
            if fg in v and bg in v and len(v[fg]) in (4, 7) and len(v[bg]) in (4, 7) and (r := ratio(rgb(v[fg]), rgb(v[bg]))) < 4.5:
                out.append((0, "access", f"{fg} {v[fg]} on {bg} {v[bg]} is {r:.1f}:1 (4.5 needed): web-design/colours contrast \"{v[fg]}\" \"{v[bg]}\""))
    return out


def main(argv: list[str]) -> int:
    if not argv or argv[0].startswith("-") or not Path(argv[0]).exists():
        print(__doc__)
        return 2

    def opt(n, d):
        return argv[argv.index(n) + 1] if n in argv and argv.index(n) + 1 < len(argv) else d
    root, only, most = Path(argv[0]), set(filter(None, opt("--only", "").split(","))), int(opt("--max", "80"))
    files = [root] if root.is_file() else [f for f in sorted(root.rglob("*")) if f.is_file() and not SKIP & set(f.relative_to(root).parts[:-1]) and ".min." not in f.name]
    rows, seen, reduced, folder = Counter(), 0, [], root if root.is_dir() else root.parent
    for f in files:
        ext = ".blade.php" if f.name.endswith(".blade.php") else f.suffix.lower()
        try:
            if ext in (".html", ".htm", ".php", ".blade.php", ".vue", ".jsx", ".tsx", ".svelte", ".twig", ".erb"):
                got = html_file(f, ext in (".html", ".htm"))
            elif ext in (".css", ".scss"):
                got = css_file(f)
            else:
                continue
        except (OSError, AssertionError):
            continue
        seen += 1
        if ext in (".css", ".scss") and "prefers-reduced-motion" in f.read_text(encoding="utf-8", errors="replace"):
            reduced.append(f)
        for line, kind, say in got:
            if not only or kind in only:
                rows[(kind, say, f.relative_to(folder).as_posix() + (f":{line}" if line else ""))] += 1
    if reduced:  # one sheet turns movement off for all
        rows = Counter({k: v for k, v in rows.items() if not k[1].startswith("movement without")})
    groups: dict[tuple[str, str], list[str]] = {}
    for kind, say, where in rows:
        groups.setdefault((kind, say), []).append(where)
    for (kind, say), where in sorted(groups.items(), key=lambda x: (x[0][0], -len(x[1])))[:most]:
        print(f"[{kind}] {say}\n    {', '.join(where[:4])}{f' and {len(where) - 4} more' if len(where) > 4 else ''}")
    print(f"{len(groups)} finding(s) in {seen} file(s)" if groups else f"{seen} file(s): nothing certain is wrong")
    return 1 if groups else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")
    sys.exit(main(sys.argv[1:]))
