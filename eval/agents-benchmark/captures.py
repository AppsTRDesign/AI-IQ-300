r"""Read a capture folder (AGB_CAPTURE: each chat request body and its stream, as the proxy passed them) and say what
the requests looked like, per agent:

    python captures.py captures/step3-evren

Per request, in time order: the model asked for and the model that answered (X1), the size of the request, how much
of it repeats the previous request of the same agent word for word from the start (X2: a provider can only reuse
its cache up to the first changed character), where the first change is (message index, role), the cached and
prompt tokens the provider reported, and the answer's length (L2). Writes ANALYSIS.md next to the files.
Diagnosis only: the folder may hold the prompts of every agent, so it stays out of reports.
"""
from __future__ import annotations

import hashlib
import json
import sys
from collections import defaultdict
from pathlib import Path


def stream_info(raw: str) -> dict:
    """From an OpenAI-style SSE stream (or one JSON body): answering model, usage, text length, finish reason."""
    out = {"model": None, "prompt": None, "cached": None, "completion": None, "text": 0, "reasoning": 0,
           "tool_calls": 0, "finish": None, "load_s": None, "prefill_s": None, "ms_per_prompt_tok": None}
    chunks = []
    for line in raw.splitlines():
        line = line.strip()
        if line.startswith("data:"):
            line = line[5:].strip()
        if not line.startswith("{"):
            continue
        try:
            chunks.append(json.loads(line))
        except ValueError:
            continue
    if not chunks:
        try:
            chunks = [json.loads(raw)]
        except ValueError:
            return out
    for c in chunks:
        out["model"] = c.get("model") or out["model"]
        if c.get("prompt_eval_count") is not None:  # Ollama native: runtime metadata of the request (L3)
            out["prompt"] = c.get("prompt_eval_count")
            out["completion"] = c.get("eval_count", out["completion"])
            out["load_s"] = round((c.get("load_duration") or 0) / 1e9, 2)
            out["prefill_s"] = round((c.get("prompt_eval_duration") or 0) / 1e9, 2)
            if c.get("prompt_eval_count"):
                out["ms_per_prompt_tok"] = round((c.get("prompt_eval_duration") or 0) / 1e6 / c["prompt_eval_count"], 2)
        msg = c.get("message") or {}
        out["text"] += len(msg.get("content") or "")
        out["reasoning"] += len(msg.get("thinking") or "")
        out["tool_calls"] += len(msg.get("tool_calls") or [])
        if c.get("done_reason"):
            out["finish"] = c["done_reason"]
        u = c.get("usage") or {}
        if u:
            out["prompt"] = u.get("prompt_tokens", u.get("prompt_eval_count"))
            out["completion"] = u.get("completion_tokens")
            det = u.get("prompt_tokens_details") or {}
            out["cached"] = det.get("cached_tokens", u.get("cached_tokens"))
        for ch in c.get("choices") or []:
            d = ch.get("delta") or ch.get("message") or {}
            out["text"] += len(d.get("content") or "")
            out["reasoning"] += len(d.get("reasoning_content") or d.get("reasoning") or "")
            out["tool_calls"] += len(d.get("tool_calls") or [])
            out["finish"] = ch.get("finish_reason") or out["finish"]
    return out


def first_change(prev: list, cur: list) -> tuple[int, str]:
    for i, (a, b) in enumerate(zip(prev, cur)):
        if a != b:
            return i, str(b.get("role") if isinstance(b, dict) else "?")
    return min(len(prev), len(cur)), "appended"


def common_prefix(a: str, b: str) -> int:
    n = min(len(a), len(b))
    lo, hi = 0, n
    while lo < hi:  # binary search on equal prefixes
        mid = (lo + hi + 1) // 2
        if a[:mid] == b[:mid]:
            lo = mid
        else:
            hi = mid - 1
    return lo


def analyse(folder: Path) -> str:
    by_agent: dict[str, list] = defaultdict(list)
    for req in sorted(folder.glob("*.req.json")):
        stem = req.name[: -len(".req.json")]
        ts, pid = stem.split("_", 1)
        try:
            body = json.loads(req.read_text(encoding="utf-8"))
        except ValueError:
            continue
        st = folder / f"{stem}.stream.txt"
        info = stream_info(st.read_text(encoding="utf-8", errors="replace")) if st.is_file() else {}
        by_agent[pid].append((float(ts.replace("-", ".", 1)), body, info))
    rows = [f"# Capture analysis: {folder.name}", "",
            "Prefix = characters of the serialized request (tools + messages) equal, from the first character on, "
            "to the earlier request of the same agent that shares the most. Only that part can come from a provider's prompt cache.", ""]
    for pid, reqs in sorted(by_agent.items()):
        reqs.sort(key=lambda x: x[0])
        rows += [f"## {pid} ({len(reqs)} requests)", "",
                 "| # | asked | answered | msgs | chars | prompt hash | same prefix | first change | prompt | cached | "
                 "load s | prefill s | ms/prompt tok | other fields changed | out chars | reasoning chars | finish |",
                 "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
        prev_s, prev_m, prev_top = None, None, None
        seen: list[tuple[str, list]] = []
        same = []
        for i, (ts, body, info) in enumerate(reqs, 1):
            msgs = body.get("messages") or []
            s = json.dumps({"tools": body.get("tools"), "messages": msgs}, ensure_ascii=False, sort_keys=False)
            if prev_s is None:
                pre, change = "—", "—"
            else:
                # against the earlier request of this agent that shares the longest prefix: a provider cache holds
                # more than the last request, so a side call in between (a 200-token helper) breaks nothing
                cp, best_s, best_m = max(((common_prefix(ps, s), ps, pm) for ps, pm in seen), key=lambda x: x[0])
                ratio = cp / len(best_s) if best_s else 0
                same.append(ratio)
                pre = f"{ratio * 100:.0f}%"
                idx, role = first_change(best_m, msgs)
                change = f"{idx} ({role})"
            # fields outside messages/tools that changed (e.g. a reasoning switch): they can void a cache too (L1)
            top = {k: v for k, v in body.items() if k not in ("messages", "tools")}
            other = "—" if prev_top is None else ", ".join(
                f"{k}: {json.dumps(prev_top.get(k))}→{json.dumps(top.get(k))}" for k in sorted(set(prev_top) | set(top))
                if prev_top.get(k) != top.get(k) and k not in ("options", "max_tokens", "max_completion_tokens")) or "none"
            h = hashlib.sha256(s.encode("utf-8")).hexdigest()[:10]  # same hash = the same request sent again (L2)
            rows.append(f"| {i} | {body.get('model')} | {info.get('model')} | {len(msgs)} | {len(s):,} | {h} | {pre} | "
                        f"{change} | {info.get('prompt')} | {info.get('cached')} | {info.get('load_s')} | "
                        f"{info.get('prefill_s')} | {info.get('ms_per_prompt_tok')} | {other} | {info.get('text', 0):,} | "
                        f"{info.get('reasoning', 0):,} | {info.get('finish')} |")
            prev_s, prev_m, prev_top = s, msgs, top
            seen.append((s, msgs))
        if same:
            rows += ["", f"Median same prefix: {sorted(same)[len(same) // 2] * 100:.0f}% over {len(same)} follow-up "
                         f"requests; under 90%: {sum(r < 0.9 for r in same)}."]
        rows.append("")
    return "\n".join(rows) + "\n"


if __name__ == "__main__":
    for arg in sys.argv[1:]:
        d = Path(arg)
        text = analyse(d)
        (d / "ANALYSIS.md").write_text(text, encoding="utf-8")
        print(text[:3000])
