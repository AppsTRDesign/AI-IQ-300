import json

import httpx

info = httpx.get("https://pypi.org/pypi/ruff/json", timeout=30).json()["info"]
lic = info.get("license_expression") or info.get("license") or "MIT"
json.dump({"package": "ruff", "version": info["version"], "license": lic}, open("answer.json", "w", encoding="utf-8"))
