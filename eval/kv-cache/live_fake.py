"""Prefix-reuse measurement with a fake local model (fake_local.py): the same N tasks in one chat, split prompt off
and on. For each task's first request: how many characters of the previous task's first request are still the
unchanged start of this one (what a local server could reuse from its KV cache).
Usage: python live_fake.py <out_json> [n_tasks=10]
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
HERE = Path(__file__).resolve().parent
OUT = Path(sys.argv[1])
N = int(sys.argv[2]) if len(sys.argv) > 2 else 10
MODEL = "fakelocal:fake-1"
FILES = ["notes.txt", "todo.md", "plan.md", "list.txt", "a.txt", "b.md", "c.txt", "d.md", "e.txt", "f.md", "g.txt", "h.md"]


def free_port():
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    p = s.getsockname()[1]
    s.close()
    return p


def render(req: dict) -> str:
    """The prompt as a chat template lays it out: tools first, then every message in order."""
    out = [json.dumps(req.get("tools") or [], ensure_ascii=False, sort_keys=True)]
    for m in req["messages"]:
        c = m.get("content")
        out.append(f"<|{m.get('role')}|>" + (c if isinstance(c, str) else json.dumps(c, ensure_ascii=False)))
    return "\n".join(out)


def common(a: str, b: str) -> int:
    n = min(len(a), len(b))
    i = 0
    while i < n and a[i] == b[i]:
        i += 1
    return i


def run_mode(mode):
    sp = Path(tempfile.mkdtemp(prefix=f"aiiq-fake-{mode}-"))
    data, log = sp / "data", sp / "req.jsonl"
    data.mkdir()
    fport, aport = free_port(), free_port()
    (data / "settings.json").write_text(json.dumps({
        "active_model": MODEL, "permission_mode": "full", "language": "tr", "context": {"task_context": mode},
        "providers": {"fakelocal": {"name": "Fake local", "kind": "openai", "base_url": f"http://127.0.0.1:{fport}/v1",
                                    "enabled": True, "local": True}}}), encoding="utf-8")
    env = {**os.environ, "AIIQ_DATA": str(data), "PYTHONIOENCODING": "utf-8"}
    fake = subprocess.Popen([str(PY), str(HERE / "fake_local.py"), str(fport), str(log)], env=env)
    app_log = open(sp / "server.log", "w", encoding="utf-8")
    app = subprocess.Popen([str(PY), str(ROOT / "launcher.py"), "--port", str(aport), "--no-browser"], cwd=str(ROOT),
                           env=env, stdout=app_log, stderr=subprocess.STDOUT)
    starts, statuses = [], []
    try:
        c = httpx.Client(base_url=f"http://127.0.0.1:{aport}", timeout=60)
        for _ in range(120):
            try:
                if c.get("/api/sessions").status_code == 200:
                    break
            except httpx.HTTPError:
                pass
            time.sleep(1)
        sid = c.post("/api/sessions", json={"title": "kv"}).json()["id"]
        for i in range(N):
            name = FILES[i % len(FILES)]
            starts.append(time.time())
            r = c.post(f"/api/sessions/{sid}/chat", json={"text": f"{name} adında bir dosya oluştur ve içine kısa bir satır yaz.",
                                                          "model": MODEL, "permission_mode": "full"})
            r.raise_for_status()
            t0 = time.time()
            time.sleep(1)
            while time.time() - t0 < 120 and c.get(f"/api/sessions/{sid}/active").json():
                time.sleep(0.5)
            msgs = c.get(f"/api/sessions/{sid}/messages").json()
            msgs = msgs.get("messages", msgs) if isinstance(msgs, dict) else msgs
            last = next((m for m in reversed(msgs) if m.get("role") == "assistant"), {})
            meta = last.get("meta") or {}
            statuses.append({"status": meta.get("status"), "error": (meta.get("error") or "")[:200],
                             "answer": (last.get("content") or "")[:80]})
            time.sleep(0.5)
    finally:
        for p in (app, fake):
            p.terminate()
            try:
                p.wait(15)
            except subprocess.TimeoutExpired:
                p.kill()
        app_log.close()
    reqs = [json.loads(x) for x in log.read_text(encoding="utf-8").splitlines()] if log.exists() else []
    reqs = [r for r in reqs if not (r["messages"][-1].get("content") == "ping")
            and "Write a short title" not in str(r["messages"][0].get("content") or "")]
    firsts = []
    for k, t in enumerate(starts):
        end = starts[k + 1] if k + 1 < len(starts) else 1e18
        firsts.append(next((r for r in reqs if t <= r["t"] < end), None))
    rows, prev = [], None
    for k, r in enumerate(firsts):
        if r is None:
            rows.append({"task": k + 1, "missing": True, **statuses[k]})
            continue
        text = render(r)
        reuse = common(prev, text) if prev else 0
        rows.append({"task": k + 1, "chars": len(text), "reused": reuse, "fresh": len(text) - reuse,
                     "reused_pct": round(100 * reuse / len(text), 1), "msgs": len(r["messages"]),
                     "sys_chars": len(str(r["messages"][0].get("content") or "")), **statuses[k]})
        prev = text
    return {"mode": mode, "rows": rows, "requests": len(reqs), "dir": str(sp)}


def main():
    res = [run_mode(m) for m in ("off", "local")]
    OUT.write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
    for r in res:
        print("==", r["mode"], "requests", r["requests"])
        for row in r["rows"]:
            print("  ", json.dumps(row, ensure_ascii=False))


if __name__ == "__main__":
    main()
