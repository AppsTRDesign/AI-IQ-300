"""Compare consecutive wire requests to Ollama: options, and where request N+1 stops extending request N."""
import json, sys
from pathlib import Path

rows = [json.loads(l) for l in Path(sys.argv[1]).read_bytes().splitlines() if l.strip()]
print(len(rows), "requests")


def flat(r):
    out = []
    for m in r.get("messages", []):
        out.append(f"<{m.get('role')}>" + (m.get("thinking") and f"<think>{m['thinking']}</think>" or "")
                   + str(m.get("content")) + (json.dumps(m.get("tool_calls")) if m.get("tool_calls") else "") + "</>")
    return "".join(out)


for i in range(1, len(rows)):
    a, b = rows[i - 1], rows[i]
    oa = {k: v for k, v in a.items() if k not in ("messages",)}
    ob = {k: v for k, v in b.items() if k not in ("messages",)}
    fa, fb = flat(a), flat(b)
    n = next((k for k in range(min(len(fa), len(fb))) if fa[k] != fb[k]), min(len(fa), len(fb)))
    ext = n == len(fa)
    print(f"--- {i}->{i+1}: prev {len(fa)} chars, next {len(fb)} chars, common {n}, extends={ext}, "
          f"msgs {len(a['messages'])}->{len(b['messages'])}")
    if oa != ob:
        print("   options differ:", {k: (oa.get(k), ob.get(k)) for k in set(oa) | set(ob) if oa.get(k) != ob.get(k)})
    if not ext:
        print("   prev:", repr(fa[max(0, n - 120):n + 200]))
        print("   next:", repr(fb[max(0, n - 120):n + 200]))
