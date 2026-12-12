"""Per-turn prompt numbers of trace files: python turns.py <trace.jsonl> [...]"""
import json
import sys

for path in sys.argv[1:]:
    print(path.rsplit("\\", 1)[-1])
    for ln in open(path, encoding="utf-8"):
        e = json.loads(ln)
        if e.get("type") == "turn":
            print("  turn", e.get("turn"), "in", e.get("in_tokens") or e.get("input"), "cached", e.get("cached_tokens"),
                  "fresh", e.get("fresh_tokens"), "prefill_ms", e.get("prefill_ms"), "wait_ms", e.get("wait_ms"),
                  "out", e.get("out_tokens") or e.get("output"), "tool", (e.get("tools") or e.get("tool_calls") or "")[:1])
