"""KV plan 2.1: model load time from Ollama itself (load_duration), right after an unload (file likely still in the
Windows standby cache = warm) vs after the standby cache was pushed out by reading other big files (cold).
Usage: python load_bench.py <ollama model> <num_ctx> <evict_dir>
"""
import json
import sys
import time
from pathlib import Path

import httpx

BASE = "http://127.0.0.1:11434"
MODEL, CTX, EVICT = sys.argv[1], int(sys.argv[2]), Path(sys.argv[3])


def unload():
    httpx.post(f"{BASE}/api/generate", json={"model": MODEL, "keep_alive": 0}, timeout=120)
    for _ in range(60):
        if not any(m.get("name") == MODEL for m in httpx.get(f"{BASE}/api/ps").json().get("models", [])):
            return
        time.sleep(1)


def load() -> dict:
    t = time.perf_counter()
    r = httpx.post(f"{BASE}/api/generate", json={"model": MODEL, "prompt": "hi", "stream": False, "keep_alive": "5m",
                                                 "options": {"num_ctx": CTX, "num_predict": 1}}, timeout=900).json()
    return {"wall_s": round(time.perf_counter() - t, 1), "load_s": round((r.get("load_duration") or 0) / 1e9, 1)}


def evict(limit_gb: float):
    """Reads other big files (model blobs not used here) so the standby cache holds them instead."""
    read = 0
    for p in sorted(EVICT.glob("sha256-*"), key=lambda p: -p.stat().st_size):
        if read > limit_gb * 2 ** 30:
            break
        if p.stat().st_size < 2 ** 30:
            continue
        with open(p, "rb", buffering=0) as f:
            while chunk := f.read(8 * 2 ** 20):
                read += len(chunk)
    return round(read / 2 ** 30, 1)


def main():
    out = {}
    unload()
    out["warm_1"] = load()
    unload()
    out["warm_2"] = load()  # just unloaded: the file is in the standby cache if RAM allowed
    unload()
    out["evicted_gb"] = evict(40)
    out["cold"] = load()
    print(json.dumps(out))


if __name__ == "__main__":
    main()
