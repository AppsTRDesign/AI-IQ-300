"""Within a task: is request 1 still the unchanged start of request 2? Usage: python withintask.py <req.jsonl>"""
import json
import sys

sys.path.insert(0, __file__.rsplit("\\", 1)[0])
from live_fake import common, render  # noqa: E402

reqs = [json.loads(x) for x in open(sys.argv[1], encoding="utf-8")]
reqs = [r for r in reqs if str(r["messages"][-1].get("content")) != "ping"
        and "Write a short title" not in str(r["messages"][0].get("content") or "")]
for k in range(0, len(reqs) - 1, 2):
    a, b = render(reqs[k]), render(reqs[k + 1])
    print(f"task {k // 2 + 1}: turn1 {len(a)} chars, shared with turn2 {common(a, b)} ({100 * common(a, b) / len(a):.1f}%)")
