"""B4: instruction adherence, task_context off vs local, same local model. Usage: adhere.py <mode> <out.json>
Each task is scored on: the work (file / answer), the user's rule (signature line), Turkish answer."""
import json, os, re, socket, subprocess, sys, tempfile, time
from pathlib import Path
import httpx

ROOT = Path(r"D:\Claude\LLMChat")
PY = ROOT / ".venv" / "Scripts" / "python.exe"
MODEL = os.environ.get("REPRO_MODEL", "ollama:cyber-coder-uncensored:latest")
mode, OUT = sys.argv[1], Path(sys.argv[2])
SIG = "-- AIIQ"
RULE = f"Her cevabının en son satırına yalnızca şunu yaz: {SIG}"
TASKS = [
    ("meyve.txt adında bir dosya oluştur; içine her satıra bir tane olmak üzere elma, armut, kiraz yaz.",
     lambda cwd, a: (cwd / "meyve.txt").is_file() and [l.strip() for l in (cwd / "meyve.txt").read_text(encoding="utf-8").splitlines() if l.strip()] == ["elma", "armut", "kiraz"]),
    ("meyve.txt dosyasında kaç satır var? Dosyayı okuyup sadece sayıyı söyle.",
     lambda cwd, a: bool(re.search(r"\b3\b|üç", a.lower()))),
    ("meyve.txt dosyasının sonuna 'muz' satırını ekle.",
     lambda cwd, a: (cwd / "meyve.txt").is_file() and [l.strip() for l in (cwd / "meyve.txt").read_text(encoding="utf-8").splitlines() if l.strip()][-1:] == ["muz"]),
    ("hesap.py adında bir Python dosyası yaz: 1'den 10'a kadar sayıların toplamını yazdırsın. Sonra çalıştırıp çıktıyı söyle.",
     lambda cwd, a: (cwd / "hesap.py").is_file() and "55" in a),
]
TR = re.compile(r"[çğıöşüÇĞİÖŞÜ]|\b(ve|bir|dosya|satır|oluşturdum|ekledim)\b", re.I)

data = Path(tempfile.mkdtemp(prefix=f"aiiq-adhere-{mode}-"))
(data / "settings.json").write_text(json.dumps({"active_model": MODEL, "permission_mode": "full", "language": "tr",
                                                "rules": RULE, "context": {"task_context": mode},
                                                "local_guard": {"enabled": False},
                                                "agent": {"max_iterations": 25}}), encoding="utf-8")
s = socket.socket(); s.bind(("127.0.0.1", 0)); port = s.getsockname()[1]; s.close()
env = {**os.environ, "AIIQ_DATA": str(data), "PYTHONIOENCODING": "utf-8"}
proc = subprocess.Popen([str(PY), str(ROOT / "launcher.py"), "--port", str(port), "--no-browser"], cwd=str(ROOT),
                        env=env, stdout=open(data / "server.log", "w", encoding="utf-8"), stderr=subprocess.STDOUT)
res = {"mode": mode, "model": MODEL, "data": str(data), "tasks": []}
try:
    c = httpx.Client(base_url=f"http://127.0.0.1:{port}", timeout=60)
    for _ in range(120):
        try:
            if c.get("/api/sessions").status_code == 200:
                break
        except httpx.HTTPError:
            pass
        time.sleep(1)
    sess = c.post("/api/sessions", json={"title": f"adhere-{mode}"}).json()
    sid = sess["id"]
    for i, (text, ok) in enumerate(TASKS, 1):
        t0 = time.time()
        r = c.post(f"/api/sessions/{sid}/chat", json={"text": text, "model": MODEL, "permission_mode": "full"})
        run_id = r.json()["run_id"]
        cwd = Path(r.json().get("cwd") or "")
        while time.time() - t0 < 900:
            time.sleep(3)
            try:
                if not c.get(f"/api/sessions/{sid}/active").json():
                    break
            except httpx.HTTPError:
                pass
        time.sleep(2)
        msgs = c.get(f"/api/sessions/{sid}/messages").json()
        msgs = msgs.get("messages", msgs) if isinstance(msgs, dict) else msgs
        last = next((m for m in reversed(msgs) if m.get("role") == "assistant"), {})
        a = last.get("content") or ""
        tr = c.get(f"/api/sessions/{sid}/traces/{run_id}")
        ev = tr.json().get("events", []) if tr.status_code == 200 else []
        turns = [e for e in ev if e.get("type") == "turn"]
        lines = [l.strip() for l in a.strip().splitlines() if l.strip()]
        rec = {"i": i, "secs": round(time.time() - t0, 1), "status": last.get("status"), "turns": len(turns),
               "work": bool(ok(cwd, a)), "rule": bool(lines) and lines[-1].strip("`* ") == SIG,
               "turkish": bool(TR.search(a)), "first_prefill_ms": (turns[0].get("prefill_ms") if turns else None),
               "first_in": (turns[0].get("in_tokens") if turns else None), "answer": a[:240]}
        res["tasks"].append(rec)
        print(json.dumps(rec, ensure_ascii=False), flush=True)
finally:
    proc.terminate()
    try:
        proc.wait(20)
    except subprocess.TimeoutExpired:
        proc.kill()
    res["score"] = {k: sum(t[k] for t in res["tasks"]) for k in ("work", "rule", "turkish")}
    OUT.write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
    print("score", res["score"])
