"""Live KV-cache test: the same tasks in one chat, with the split prompt off and on, on a local Ollama model.
Usage: python live_kv.py <model_id> <out_json> [modes=off,local]
Each mode runs its own app instance (temp AIIQ_DATA, free port), so the real data/ is never touched.
"""
import json
import os
import socket
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import httpx

ROOT = Path(r"D:\Claude\LLMChat")
PY = ROOT / ".venv" / "Scripts" / "python.exe"
MODEL = sys.argv[1]
OUT = Path(sys.argv[2])
MODES = (sys.argv[3] if len(sys.argv) > 3 else "off,local").split(",")
TASKS = [
    "notes.txt adında bir dosya oluştur ve içine tek satır olarak 'merhaba' yaz.",
    "notes.txt dosyasının sonuna ikinci satır olarak 'dünya' ekle.",
    "todo.md adında bir dosya oluştur; içine üç maddelik kısa bir alışveriş listesi yaz.",
    "notes.txt dosyasında kaç satır var? Dosyayı okuyup sadece sayıyı söyle.",
]
TASK_TIMEOUT = 1500


def free_port() -> int:
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    p = s.getsockname()[1]
    s.close()
    return p


def log(*a):
    print(time.strftime("%H:%M:%S"), *a, flush=True)


def run_mode(mode: str) -> dict:
    data = Path(tempfile.mkdtemp(prefix=f"aiiq-kv-{mode}-"))
    (data / "settings.json").write_text(json.dumps({
        "active_model": MODEL, "permission_mode": "full", "language": "tr",
        "context": {"task_context": mode},
        # the user asked for this run without the RAM guard (2026-12-10); only this temp data folder has it off
        **({"local_guard": {"enabled": False}} if os.environ.get("KV_NO_GUARD") else {}),
        **({"providers": {"llamacpp": {"enabled": True}}} if MODEL.startswith("llamacpp:") else {})}),
        encoding="utf-8")
    port = free_port()
    env = {**os.environ, "AIIQ_DATA": str(data), "PYTHONIOENCODING": "utf-8"}
    logf = open(data / "server.log", "w", encoding="utf-8")
    proc = subprocess.Popen([str(PY), str(ROOT / "launcher.py"), "--port", str(port), "--no-browser"],
                            cwd=str(ROOT), env=env, stdout=logf, stderr=subprocess.STDOUT)
    base = f"http://127.0.0.1:{port}"
    out = {"mode": mode, "data": str(data), "tasks": []}
    try:
        c = httpx.Client(base_url=base, timeout=60)
        for _ in range(120):
            try:
                if c.get("/api/sessions").status_code == 200:
                    break
            except httpx.HTTPError:
                pass
            time.sleep(1)
        sid = c.post("/api/sessions", json={"title": f"kv-{mode}"}).json()["id"]
        log(mode, "chat", sid, "port", port)
        plan = [(sid, t) for t in TASKS]
        if os.environ.get("KV_SWITCH"):
            # chat switch: another chat takes the server, then the first chat comes back (llama.cpp: its KV is
            # saved to disk on the way out and read back on return)
            sid_b = c.post("/api/sessions", json={"title": f"kv-{mode}-b"}).json()["id"]
            plan += [(sid_b, "b.txt adında bir dosya oluştur ve içine 'ikinci sohbet' yaz."),
                     (sid, "notes.txt dosyasının ilk satırında ne yazıyor? Dosyayı okuyup sadece o satırı söyle.")]
        for i, (sid, text) in enumerate(plan, 1):
            t0 = time.time()
            r = c.post(f"/api/sessions/{sid}/chat", json={"text": text, "model": MODEL, "permission_mode": "full"})
            r.raise_for_status()
            run_id = r.json()["run_id"]
            while time.time() - t0 < TASK_TIMEOUT:
                time.sleep(3)
                try:
                    if not c.get(f"/api/sessions/{sid}/active").json():
                        break
                except httpx.HTTPError:
                    pass
            else:
                c.post(f"/api/runs/{run_id}/cancel")
                log(mode, "task", i, "TIMEOUT")
            secs = round(time.time() - t0, 1)
            time.sleep(2)
            tr = c.get(f"/api/sessions/{sid}/traces/{run_id}")
            lines = tr.json().get("events", []) if tr.status_code == 200 else []
            head = next((x for x in lines if x.get("type") == "run"), {})
            turns = [x for x in lines if x.get("type") == "turn"]
            first = turns[0] if turns else {}
            msgs = c.get(f"/api/sessions/{sid}/messages").json()
            msgs = msgs.get("messages", msgs) if isinstance(msgs, dict) else msgs
            answer = next((m.get("content") for m in reversed(msgs) if m.get("role") == "assistant"), "")
            rec = {"i": i, "chat": sid, "secs": secs, "status": head.get("status"), "turns": len(turns),
                   "per_turn": [[t.get("in_tokens"), t.get("cached_tokens"), t.get("prefill_ms")] for t in turns[:8]],
                   "first": {k: first.get(k) for k in ("wait_ms", "in_tokens", "cached_tokens", "fresh_tokens",
                                                       "prefill_ms", "load_ms", "cache", "sig")},
                   "all_fresh": sum(int(t.get("fresh_tokens") or 0) for t in turns),
                   "all_cached": sum(int(t.get("cached_tokens") or 0) for t in turns),
                   "answer": (answer or "")[:300]}
            out["tasks"].append(rec)
            log(mode, "task", i, json.dumps(rec, ensure_ascii=False))
        cwd = Path(r.json().get("cwd") or "")
        out["cwd"] = str(cwd)
        out["files"] = {p.name: p.read_text(encoding="utf-8", errors="replace")[:300]
                        for p in cwd.glob("*") if p.is_file()} if cwd.is_dir() else {}
        try:
            out["llamacpp"] = c.get("/api/llamacpp").json()
        except (httpx.HTTPError, ValueError):
            pass
    finally:
        proc.terminate()
        try:
            proc.wait(20)
        except subprocess.TimeoutExpired:
            proc.kill()
        logf.close()
        # a hard stop leaves the app's llama-server running: ended by the PID the app recorded
        pid_file = data / "llamacpp.pid"
        if pid_file.exists():
            try:
                import psutil
                psutil.Process(int(json.loads(pid_file.read_text(encoding="utf-8"))["pid"])).terminate()
            except Exception:  # noqa: BLE001
                pass
    return out


def main():
    results = []
    for m in MODES:
        results.append(run_mode(m))
        OUT.write_text(json.dumps(results, ensure_ascii=False, indent=1), encoding="utf-8")
    log("done", OUT)


if __name__ == "__main__":
    main()
