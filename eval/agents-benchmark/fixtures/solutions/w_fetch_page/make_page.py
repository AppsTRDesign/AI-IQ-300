import html
import json
import re

import httpx

t = httpx.get("https://peps.python.org/pep-0020/", timeout=30, follow_redirects=True).text


def field(name: str) -> str:
    m = re.search(rf"<dt[^>]*>{name}<span[^>]*>:</span></dt>\s*<dd[^>]*>(.*?)</dd>", t, re.S)
    return html.unescape(re.sub(r"<[^>]+>", "", m.group(1))).strip()


page = {"title": html.unescape(re.search(r"<title>(.*?)</title>", t, re.S).group(1).strip()),
        "heading": html.unescape(re.findall(r"<h1[^>]*>(.*?)</h1>", t, re.S)[-1].strip()),
        "author": re.sub(r"\s*<.*$", "", field("Author")),
        "status": field("Status")}
with open("page.json", "w", encoding="utf-8") as f:
    json.dump(page, f, ensure_ascii=False)
