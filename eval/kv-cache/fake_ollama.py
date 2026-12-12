"""A fake native Ollama server that records every /api/chat body whole (where does request N+1 stop extending N?).
Usage: python fake_ollama.py <port> <log.jsonl>
Answers: no tool result yet -> a native write_file tool call; after a tool result -> a short final answer."""
import json
import sys
import time

import uvicorn
from fastapi import FastAPI, Request
from fastapi.responses import StreamingResponse

PORT, LOG = int(sys.argv[1]), sys.argv[2]
MODEL = "fake-coder:latest"
app = FastAPI()


@app.get("/api/version")
def version():
    return {"version": "0.13.0"}


@app.get("/api/tags")
def tags():
    return {"models": [{"name": MODEL, "size": 1000}]}


@app.get("/api/ps")
def ps():
    return {"models": [{"name": MODEL}]}


@app.post("/api/show")
async def show():
    return {"model_info": {"fake.context_length": 32768}, "parameters": "num_ctx 32768",
            "capabilities": ["completion", "tools"], "details": {"families": ["fake"]}}


@app.post("/api/generate")
async def generate():
    return {"done": True}


@app.post("/api/chat")
async def chat(req: Request):
    body = await req.json()
    msgs = body["messages"]
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(json.dumps({"t": time.time(), **body}, ensure_ascii=False) + "\n")
    has_tools = bool(body.get("tools"))
    last = str(msgs[-1].get("content") or "")
    tool_done = msgs[-1].get("role") == "tool" or "Tool results" in last or "tool_result" in last
    msg: dict = {"role": "assistant", "content": ""}
    if "Write a short title" in str(msgs[0].get("content") or "") or last.strip() == "ping":
        msg["content"] = "Test"
    elif tool_done:
        msg["content"] = "Done: hello.py prints Hello, World!"
    elif not has_tools:  # the app's own tool tags (no native tools in this request)
        msg["content"] = '<tool name="write_file" path="hello.py">print(\'Hello, World!\')\n</tool>'
    else:
        msg["tool_calls"] = [{"function": {"name": "write_file",
                                           "arguments": {"path": "hello.py", "content": "print('Hello, World!')\n"}}}]

    def gen():
        yield json.dumps({"message": msg, "done": False}) + "\n"
        yield json.dumps({"message": {"role": "assistant", "content": ""}, "done": True, "done_reason": "stop",
                          "prompt_eval_count": 1000, "eval_count": 20}) + "\n"
    return StreamingResponse(gen(), media_type="application/x-ndjson")


if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=PORT, log_level="warning")
