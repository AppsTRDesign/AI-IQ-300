import json
from pathlib import Path

text = Path("text/poem.txt").read_text(encoding="utf-8")
Path("counts.json").write_text(json.dumps({"words": len(text.split()), "lines": len(text.splitlines())}), encoding="utf-8")
