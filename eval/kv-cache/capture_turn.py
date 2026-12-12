"""Run one AI IQ task against fake_ollama.py (native Ollama, local) with the benchmark's settings and record every
request body: python capture_turn.py [out.jsonl]. Then: python wirediff.py out.jsonl"""
import json
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import httpx

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
PY = ROOT / ".venv" / "Scripts" / "python.exe"
MODEL = "ollama:fake-coder:latest"
TASK = "Create hello.py that prints exactly `Hello, World!` when run with python hello.py."


def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def main():
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / "capture_turn.jsonl"
    out.unlink(missing_ok=True)
    sp = Path(tempfile.mkdtemp(prefix="aiiq-capture-"))
    data = sp / "data"
    data.mkdir()
    fport, aport = free_port(), free_port()
    (data / "settings.json").write_text(json.dumps({
        "active_model": MODEL, "permission_mode": "full", "language": "en", "vision_model": "",
        "local_guard": {"enabled": False}, "context": {"num_ctx": {MODEL: 32768}},
        "providers": {"ollama": {"name": "Ollama", "kind": "ollama", "base_url": f"http://127.0.0.1:{fport}",
                                 "enabled": True, "local": True}}}), encoding="utf-8")
    env = {**os.environ, "AIIQ_DATA": str(data), "PYTHONIOENCODING": "utf-8"}
    fake = subprocess.Popen([str(PY), str(HERE / "fake_ollama.py"), str(fport), str(out)], env=env)
    app_log = open(sp / "server.log", "w", encoding="utf-8")
    app = subprocess.Popen([str(PY), str(ROOT / "launcher.py"), "--port", str(aport), "--no-browser"], cwd=str(ROOT),
                           env=env, stdout=app_log, stderr=subprocess.STDOUT)
    try:
        c = httpx.Client(base_url=f"http://127.0.0.1:{aport}", timeout=60)
        for _ in range(120):
            try:
                if c.get("/api/sessions").status_code == 200:
                    break
            except httpx.HTTPError:
                pass
            time.sleep(1)
        sid = c.post("/api/sessions", json={"title": "capture"}).json()["id"]
        c.post(f"/api/sessions/{sid}/chat", json={"text": TASK, "model": MODEL, "permission_mode": "full"}).raise_for_status()
        t0 = time.time()
        time.sleep(1)
        while time.time() - t0 < 120 and c.get(f"/api/sessions/{sid}/active").json():
            time.sleep(0.5)
    finally:
        for p in (app, fake):
            p.terminate()
            try:
                p.wait(15)
            except subprocess.TimeoutExpired:
                p.kill()
        app_log.close()
        shutil.rmtree(sp, ignore_errors=True)
    rows = [json.loads(x) for x in out.read_text(encoding="utf-8").splitlines()] if out.exists() else []
    print(len(rows), "requests ->", out)


if __name__ == "__main__":
    main()
