import json
import urllib.request


def get(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "x"}), timeout=30) as r:
        return json.load(r)


py = next(c for c in get("https://endoflife.date/api/python.json") if c["cycle"] == "3.9")
node = next(c for c in get("https://endoflife.date/api/nodejs.json") if c["cycle"] == "18")
with open("eol.json", "w", encoding="utf-8") as f:
    json.dump({"python_3.9": py["eol"], "node_18": node["eol"], "source": "https://endoflife.date/"}, f)
