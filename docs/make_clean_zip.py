"""AI IQ 300 temiz zip / clean zip. Kullanim / usage: python docs/make_clean_zip.py [cikti.zip]"""
import os, sys, zipfile
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VER = open(os.path.join(ROOT, "VERSION"), encoding="utf-8").read().strip()
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, f"AI_IQ_300_v{VER}.zip")
SKIP_DIRS = {"data", "chat", "workspace", ".git", "__pycache__", ".pytest_cache",
             "node_modules", ".venv", "venv", "runs", "reports"}
# Root only: tanitim/ (promo videos, ~390 MB), packages/ (installer output), eval/ (benchmark and test harness: stays
# on the developer's computer, never shipped or committed; 2026-12-16 user decision)
TOP_SKIP = {"tanitim", "packages", "eval"}
# 2026-12-15: no exception for data/ any more - data/wsl_env.json holds the WSL database password (user decision)
def skip_file(rel):
    n = os.path.basename(rel)
    # unins000.exe/.dat: Inno Setup's uninstaller of an installed copy (2026-12-16: the project runs from an install)
    return n.endswith((".zip", ".pyc", ".log")) or n in {".env", "settings.local.json"} or (
        "/" not in rel and n.lower().startswith("unins") and n.lower().endswith((".exe", ".dat", ".msg")))
n = 0
with zipfile.ZipFile(OUT, "w", zipfile.ZIP_DEFLATED) as z:
    for dp, dns, fns in os.walk(ROOT):
        rd = os.path.relpath(dp, ROOT).replace("\\", "/")
        dns[:] = [d for d in dns if d not in SKIP_DIRS and not d.startswith(".") and not (rd == "." and d in TOP_SKIP)]
        for f in fns:
            rel = f if rd == "." else f"{rd}/{f}"
            if skip_file(rel):
                continue
            z.write(os.path.join(dp, f), "AI IQ 300/" + rel); n += 1
with zipfile.ZipFile(OUT) as z:  # last guard: no user data, no eval/
    leak = [x for x in z.namelist() if x.startswith(("AI IQ 300/data/", "AI IQ 300/eval/"))
            or x.endswith(("/wsl_env.json", "/.env"))]
if leak:
    os.remove(OUT)
    sys.exit(f"[X] user data or eval/ in the zip, removed: {leak[:5]}")
print(f"{n} dosya -> {OUT}")
