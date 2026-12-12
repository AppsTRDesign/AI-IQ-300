"""Where two tasks' first requests stop being the same. Usage: python diffreq.py <req.jsonl> <task_a> <task_b>
Task k's first request = the k-th request that is not a tool-result turn (fake model: 2 requests per task)."""
import json
import sys

reqs = [json.loads(x) for x in open(sys.argv[1], encoding="utf-8")]
firsts = [r for r in reqs if r["messages"][-1].get("role") != "tool"
          and "Tool results:" not in str(r["messages"][-1].get("content") or "")]
a, b = firsts[int(sys.argv[2]) - 1], firsts[int(sys.argv[3]) - 1]
for i, (x, y) in enumerate(zip(a["messages"], b["messages"])):
    cx, cy = str(x.get("content")), str(y.get("content"))
    if x.get("role") != y.get("role") or cx != cy:
        n = next((k for k in range(min(len(cx), len(cy))) if cx[k] != cy[k]), min(len(cx), len(cy)))
        print(f"message {i} ({x.get('role')}/{y.get('role')}) differs at char {n}")
        print("  A:", repr(cx[max(0, n - 120):n + 200]))
        print("  B:", repr(cy[max(0, n - 120):n + 200]))
        break
else:
    print("all shared messages equal")
print("A roles:", [m["role"] for m in a["messages"]])
print("B roles:", [m["role"] for m in b["messages"]])
