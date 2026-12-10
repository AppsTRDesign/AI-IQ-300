r"""Checks the benchmark environment without running a task. Run it before benchmark_runner.py.

    $env:AGB_KEY_1 = "..."; $env:AGB_KEY_2 = "..."
    ..\..\.venv\Scripts\python.exe preflight.py

- the measuring proxy starts and puts each key on requests (the agent only has a placeholder key);
- both keys are accepted and every model of the run exists and answers one short streamed chat;
- the proxy reads token usage, and no key appears in its records;
- the isolated AI IQ 300 instance starts with the proxied provider, one model only, full permission, and its temporary
  data folder is removed when it stops;
- Cline CLI is installed and its config points at the proxy.
"""
from __future__ import annotations

import json
import os
import shutil
import sys
import tempfile
import time
from pathlib import Path

import httpx

import benchmark_runner as br


def main() -> int:
    keys = [(f"key{i}", os.environ.get(f"AGB_KEY_{i}", "")) for i in (1, 2)]
    keys = [(n, k) for n, k in keys if k]
    if not keys:
        sys.exit("set AGB_KEY_1 (and AGB_KEY_2) in the environment")
    models = [m.strip() for m in (sys.argv[1] if len(sys.argv) > 1 else br.DEFAULT_MODELS).split(",") if m.strip()]
    bad = 0
    proxy = br.Proxy(8256)
    proxy.start()
    try:
        settings = json.loads((br.ROOT / "data" / "settings.json").read_text(encoding="utf-8"))
        for pid in sorted({m.partition(":")[0] for m in models}):
            base = proxy.route(f"pre-{pid}", settings["providers"][pid]["base_url"])
            for label, key in keys:
                proxy.set_key(f"pre-{pid}", key, label)
                hdr = {"Authorization": f"Bearer {br.PLACEHOLDER_KEY}"}
                r = httpx.get(f"{base}/models", headers=hdr, timeout=60)
                ids = {m["id"] for m in r.json().get("data", [])} if r.status_code == 200 else set()
                for m in models:
                    mid = m.partition(":")[2]
                    t0 = time.time()
                    c = httpx.post(f"{base}/chat/completions", headers=hdr, timeout=180, json={
                        "model": mid, "messages": [{"role": "user", "content": "Reply with the word OK."}],
                        "max_tokens": 400, "stream": True})
                    ok = c.status_code == 200 and (mid in ids or not ids)
                    bad += not ok
                    print(f"{'OK ' if ok else 'BAD'} {label} {mid}: listed={mid in ids} chat HTTP {c.status_code} "
                          f"{time.time() - t0:.1f}s")
            recs = proxy.records(0, f"pre-{pid}")
            leak = any(k in json.dumps(r) for r in recs for _, k in keys)
            usage = sum(1 for r in recs if r.get("prompt_tokens"))
            bad += leak or usage < len(recs)
            print(f"{'OK ' if not leak and usage == len(recs) else 'BAD'} proxy: {len(recs)} requests, usage read on "
                  f"{usage}, key labels {sorted({r.get('key') for r in recs})}, keys in records: {leak}")
        a = br.AIIQ(proxy, 8255, {m.partition(":")[0] for m in models}, {})
        s = json.loads((a.data / "settings.json").read_text(encoding="utf-8"))
        sec = json.loads((a.data / "secrets.json").read_text(encoding="utf-8"))
        ok = (not s["multi_model"]["enabled"] and not s["cloud_fallback"] and s["permission_mode"] == "full"
              and set(sec.values()) == {br.PLACEHOLDER_KEY})
        a.stop()
        ok = ok and not a.sp.exists()
        bad += not ok
        print(f"{'OK ' if ok else 'BAD'} AI IQ 300 {a.version}: proxied, one model, full permission, placeholder key, "
              f"temp data removed")
        c = br.Cline(proxy, {m.partition(":")[0] for m in models}, {})
        home = Path(tempfile.mkdtemp(prefix="agb-pre-")) / "cline-home"
        c._config(home, models[0])
        st = json.loads((home / "data" / "settings" / "providers.json").read_text(encoding="utf-8"))
        st = st["providers"]["openai-compatible"]["settings"]
        shutil.rmtree(home.parent, ignore_errors=True)
        ok = c.version != "?" and st["baseUrl"].startswith(proxy.url) and st["apiKey"] == br.PLACEHOLDER_KEY
        bad += not ok
        print(f"{'OK ' if ok else 'BAD'} Cline {c.version}: proxied, placeholder key")
    finally:
        proxy.stop()
    print("READY" if not bad else f"{bad} problem(s)")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
