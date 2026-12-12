"""A fake LOCAL OpenAI-compatible model server that records every request whole (for prefix-reuse measurements).
Usage: python fake_local.py <port> <log.jsonl>
Answers: a request whose last message is a tool result -> a short final answer; otherwise a write_file tag call for
the file the request names (so the working folder, the ledger and the file tree change between tasks)."""
import json
import re
import sys
import time

import uvicorn
from fastapi import FastAPI, Request
from fastapi.responses import StreamingResponse

PORT, LOG = int(sys.argv[1]), sys.argv[2]
app = FastAPI()


@app.get("/v1/models")
def models():
    return {"data": [{"id": "fake-1", "context_length": 32768}]}


def chunk(text):
    return "data: " + json.dumps({"choices": [{"delta": {"content": text}}]}) + "\n\n"


@app.post("/v1/chat/completions")
async def chat(req: Request):
    body = await req.json()
    msgs = body["messages"]
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(json.dumps({"t": time.time(), "messages": msgs, "tools": body.get("tools"),
                            "max_tokens": body.get("max_tokens")}, ensure_ascii=False) + "\n")
    last = msgs[-1]
    content = str(last.get("content") or "")
    if last.get("role") == "user" and content.strip() == "ping":
        text = "p"
    elif "Write a short title" in str(msgs[0].get("content") or ""):
        text = "Test"
    elif last.get("role") == "tool" or "Tool results:" in content:
        text = "Tamam, yapıldı."
    else:
        users = [m for m in msgs if m.get("role") == "user"]
        req_text = str(users[-1].get("content") or "") if users else ""
        m = re.findall(r"([\w-]+\.(?:txt|md))", req_text)
        name = m[-1] if m else "x.txt"
        text = f'<tool name="write_file" path="{name}">satır {int(time.time()) % 1000}\n</tool>'

    async def gen():
        for i in range(0, len(text), 20):
            yield chunk(text[i:i + 20])
        yield "data: " + json.dumps({"choices": [{"delta": {}, "finish_reason": "stop"}],
                                     "usage": {"prompt_tokens": 1000, "completion_tokens": 20}}) + "\n\n"
        yield "data: [DONE]\n\n"
    return StreamingResponse(gen(), media_type="text/event-stream")


if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=PORT, log_level="warning")
