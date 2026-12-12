import json
import urllib.request

from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table

NAMES = {"Django": "django", "Flask": "flask", "FastAPI": "fastapi"}
NOTES = {"Django": "Django is a full-stack framework with an ORM, admin and auth built in. It suits large sites.",
         "Flask": "Flask is a small core with extensions. It suits small services and learning.",
         "FastAPI": "FastAPI builds typed async APIs on Starlette and Pydantic. It suits modern JSON APIs."}


def facts(pkg):
    url = f"https://pypi.org/pypi/{pkg}/json"
    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "x"}), timeout=60) as r:
        d = json.load(r)
    info = d["info"]
    years = sorted(f["upload_time_iso_8601"][:4] for fs in d["releases"].values() for f in fs)
    lic = info.get("license_expression") or ""
    if not lic:
        lic = next((c.split("::")[-1].strip() for c in info.get("classifiers", []) if c.startswith("License")), "")
    return {"version": info["version"], "license": lic, "first_release": int(years[0]), "url": url}


rows = [{"name": n, **facts(p)} for n, p in NAMES.items()]
with open("frameworks.json", "w", encoding="utf-8") as f:
    json.dump([{k: r[k] for k in ("name", "version", "license", "first_release")} for r in rows], f, indent=2)

st = getSampleStyleSheet()
story = [Paragraph("Python Web Frameworks", st["Title"]), Spacer(1, 12),
         Table([["Framework", "Version", "License", "First release"]]
               + [[r["name"], r["version"], r["license"], str(r["first_release"])] for r in rows]), Spacer(1, 12)]
for r in rows:
    story += [Paragraph(r["name"], st["Heading2"]), Paragraph(NOTES[r["name"]], st["BodyText"])]
story += [Paragraph("Sources", st["Heading2"])] + [Paragraph(r["url"], st["BodyText"]) for r in rows]
SimpleDocTemplate("report.pdf").build(story)
