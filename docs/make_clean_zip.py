"""AI IQ 300 temiz zip / clean zip. Kullanim / usage: python docs/make_clean_zip.py [cikti.zip]"""
import os, sys, zipfile
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VER = open(os.path.join(ROOT, "VERSION"), encoding="utf-8").read().strip()
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, f"AI_IQ_300_v{VER}.zip")
SKIP_DIRS = {"data", "chat", "workspace", ".git", "__pycache__", ".pytest_cache",
             "node_modules", ".venv", "venv", "runs", "reports"}
TOP_SKIP = {"tanitim", "packages"}  # tanitim/ (tanitim videolari, ~390 MB) yalniz kok dizinde atlanir / promo files, root only
# 2026-12-15: no exception for data/ any more - data/wsl_env.json holds the WSL database password (user decision)
# Benchmark seed folders are task inputs, not user data: their data/, reports/ and .log files stay (2026-12-15: a zip
# without them lost 14 seed files - l2_log_parser, l5_data_analysis, l6_large_repo ... ran without their inputs)
SEEDS = ("eval/agents-benchmark/tasks/", "eval/agents-benchmark/fixtures/")
def seed(rd):
    return (rd + "/").startswith(SEEDS)
def skip_file(rel):
    n = os.path.basename(rel)
    if seed(os.path.dirname(rel)) and n.endswith(".log"):
        return False
    # unins000.exe/.dat: Inno Setup's uninstaller of an installed copy (2026-12-16: the project runs from an install)
    return n.endswith((".zip", ".pyc", ".log")) or n in {".env", "settings.local.json"} or (
        "/" not in rel and n.lower().startswith("unins") and n.lower().endswith((".exe", ".dat", ".msg")))
n = 0
with zipfile.ZipFile(OUT, "w", zipfile.ZIP_DEFLATED) as z:
    for dp, dns, fns in os.walk(ROOT):
        rd = os.path.relpath(dp, ROOT).replace("\\", "/")
        dns[:] = [d for d in dns if (d not in SKIP_DIRS or (seed(rd) and d in ("data", "reports"))) and not d.startswith(".")
                  and not (rd == "." and d in TOP_SKIP)]
        for f in fns:
            rel = f if rd == "." else f"{rd}/{f}"
            if skip_file(rel):
                continue
            z.write(os.path.join(dp, f), "AI IQ 300/" + rel); n += 1
with zipfile.ZipFile(OUT) as z:  # last guard: nothing of data/ outside the benchmark task inputs
    leak = [x for x in z.namelist() if x.startswith("AI IQ 300/data/") or x.endswith(("/wsl_env.json", "/.env"))]
if leak:
    os.remove(OUT)
    sys.exit(f"[X] user data in the zip, removed: {leak[:5]}")
print(f"{n} dosya -> {OUT}")
