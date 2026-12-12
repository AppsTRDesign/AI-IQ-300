"""B8: does Ollama reuse the prompt when the previous turn's thinking is sent back (assistant.thinking)?
Turn 1 (think on) -> turn 2 twice: A without thinking, B with thinking; each after re-warming turn 1's exact state."""
import json, sys, time
import httpx

M = sys.argv[1] if len(sys.argv) > 1 else "cyber-coder-uncensored:latest"
U = "http://127.0.0.1:11434/api/chat"
SYS = ("You are a coding agent. " + "Rules: read before you edit; answer briefly; use tools in <tool> tags. " * 60)
OPTS = {"num_ctx": 8192, "temperature": 0, "seed": 1, "num_predict": 200}
c = httpx.Client(timeout=900)


def chat(msgs, think=True):
    t0 = time.time()
    r = c.post(U, json={"model": M, "messages": msgs, "stream": False, "think": think, "options": OPTS,
                        "keep_alive": "30m"}).json()
    return {"prompt_n": r.get("prompt_eval_count"), "prefill_s": round((r.get("prompt_eval_duration") or 0) / 1e9, 2),
            "wall_s": round(time.time() - t0, 1), "thinking": (r.get("message") or {}).get("thinking") or "",
            "content": (r.get("message") or {}).get("content") or ""}


base = [{"role": "system", "content": SYS}, {"role": "user", "content": "notes.txt kaç satır? Önce dosyayı oku."}]
out = {}
for label, with_thinking in (("A_no_thinking", False), ("B_with_thinking", True)):
    t1 = chat(base)  # same seed + temperature 0: the same reply, the cache ends with it
    nxt = {"role": "assistant", "content": t1["content"] or "(tool call)"}
    if with_thinking and t1["thinking"]:
        nxt["thinking"] = t1["thinking"]
    t2 = chat(base + [nxt, {"role": "user", "content": "[tool result] merhaba\ndünya"}])
    out[label] = {"turn1": {k: t1[k] for k in ("prompt_n", "prefill_s", "wall_s")}, "thinking_chars": len(t1["thinking"]),
                  "turn2": {k: t2[k] for k in ("prompt_n", "prefill_s", "wall_s")}}
    print(label, json.dumps(out[label]), flush=True)
print(json.dumps(out))
