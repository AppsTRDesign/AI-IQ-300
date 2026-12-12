import json

import httpx

d = httpx.get("https://api.github.com/repos/pallets/flask", timeout=30).json()
repo = {"full_name": d["full_name"], "default_branch": d["default_branch"],
        "license": (d.get("license") or {}).get("spdx_id"), "language": d["language"],
        "stars": d["stargazers_count"]}
with open("repo.json", "w", encoding="utf-8") as f:
    json.dump(repo, f, indent=2)
