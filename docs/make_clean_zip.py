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
# screenshots/media: the README's overview videos and animated previews (~25 MB), served from GitHub only;
# shipping them would make every download much larger for nothing the app uses (2026-12-18)
SUB_SKIP = {"screenshots/media"}
# 2026-12-15: no exception for data/ any more - data/wsl_env.json holds the WSL database password (user decision)
def skip_file(rel):
    n = os.path.basename(rel)
    # unins000.exe/.dat: Inno Setup's uninstaller of an installed copy (2026-12-16: the project runs from an install)
    # docs/DEVIR_*.md: hand-over notes between work sessions (2026-12-22)
    # izle_*.json: a watch script's own notes in the root (2026-12-28)
    return n.startswith("DEVIR_") or ("/" not in rel and n.startswith("izle_")) or n.endswith((".zip", ".pyc", ".log")) or n in {".env", "settings.local.json"} or (
        "/" not in rel and n.lower().startswith("unins") and n.lower().endswith((".exe", ".dat", ".msg")))
n = 0
with zipfile.ZipFile(OUT, "w", zipfile.ZIP_DEFLATED) as z:
    for dp, dns, fns in os.walk(ROOT):
        rd = os.path.relpath(dp, ROOT).replace("\\", "/")
        if rd == "skills":  # installed skill packs (backend/app/skillpacks.py place): other people's work, each user installs them
            # video-production.md: written at the start for the video programs a user installed (backend/app/video_packs.py)
            fns = [f for f in fns if f != "video-production.md" and "\npack: " not in open(os.path.join(dp, f), encoding="utf-8", errors="replace").read(20000).partition("\n---")[0]]
            dns[:] = [d for d in dns if f"{d}.md" in fns]  # an own skill's folder (its kit/ tools) goes with it, a pack's does not
        dns[:] = [d for d in dns if d not in SKIP_DIRS and not d.startswith(".") and not (rd == "." and d in TOP_SKIP)
               and (d if rd == "." else f"{rd}/{d}") not in SUB_SKIP]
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
