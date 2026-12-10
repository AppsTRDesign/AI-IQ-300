import csv
import json
import sys
from pathlib import Path


def export(src="data/users.json", dst="out/users.csv"):
    users = json.loads(Path(src).read_text(encoding="utf-8"))
    rows = [u for u in users if u.get("active")]
    rows.sort(key=lambda u: (-u["age"], u["id"]))
    Path(dst).parent.mkdir(parents=True, exist_ok=True)
    with open(dst, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["id", "name", "email", "age"])
        for u in rows:
            w.writerow([u["id"], u["name"], u["email"], u["age"]])


if __name__ == "__main__":
    export(*sys.argv[1:3])
