"""Measuring proxy between an agent and a model provider. The same proxy serves every agent, so tokens, requests,
provider wait and the model that really answered are measured the same way for all of them.

    python bench_proxy.py <port>

  /p/<id>/<path>     forwarded to the target registered for <id>; streams stay streams
  POST /_ctl/map     {"id": "https://api.example.com/v1"}
  POST /_ctl/keys    {"id": "<api key>"}  the key this id's requests carry upstream (Authorization: Bearer), kept
                     only in this process's memory: the agents get a placeholder key, no key is written to disk
  POST /_ctl/cut     {"seconds": 8}  every open stream breaks now and new requests wait until the time is over
                     (no other signal: an agent only sees the broken connection, as on a real network)
  GET  /_ctl/state   open streams, bytes of the current stream, cuts
  GET  /_ctl/records?since=<epoch>   one record per request (no headers, no bodies, no keys)

A streaming OpenAI-style request without stream_options gets {"include_usage": true} so the provider reports usage;
nothing else in a request is changed. Usage is read from OpenAI streams / JSON, Ollama's native stream / JSON
(prompt_eval_count, eval_count) and EVREN's routing block (the model "auto" really used).
"""
from __future__ import annotations

import asyncio
import json
import os
import re
import sys
import time

import httpx
import uvicorn
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse, Response, StreamingResponse

PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 8256
app = FastAPI()
TARGETS: dict[str, str] = {}
KEYS: dict[str, str] = {}
CAPTURE = os.environ.get("AGB_CAPTURE", "")  # a folder: keep each chat request and its stream (diagnosis runs only)
STATE = {"open": 0, "bytes": 0, "cuts": []}
RECORDS: list[dict] = []
online = asyncio.Event()
online.set()
cut_gen = {"n": 0}
client = httpx.AsyncClient(timeout=httpx.Timeout(3600, connect=30), follow_redirects=True)
HOP = {"host", "content-length", "transfer-encoding", "connection", "accept-encoding", "keep-alive"}


@app.post("/_ctl/map")
async def ctl_map(req: Request):
    TARGETS.update(await req.json())
    return {"ok": True, "targets": list(TARGETS)}


@app.post("/_ctl/keys")
async def ctl_keys(req: Request):
    KEYS.update(await req.json())
    return {"ok": True, "ids": sorted(KEYS)}


@app.post("/_ctl/cut")
async def ctl_cut(req: Request):
    secs = float((await req.json()).get("seconds", 8))
    cut_gen["n"] += 1
    online.clear()
    STATE["cuts"].append({"at": time.time(), "seconds": secs})

    async def back():
        await asyncio.sleep(secs)
        online.set()
    asyncio.create_task(back())
    return {"ok": True}


@app.get("/_ctl/state")
async def ctl_state():
    return {**STATE, "online": online.is_set(), "requests": len(RECORDS)}


@app.get("/_ctl/records")
async def ctl_records(since: float = 0):
    return [r for r in RECORDS if r["start"] >= since]


def _usage_from(obj: dict, rec: dict) -> None:
    u = obj.get("usage")
    if isinstance(u, dict):
        rec["prompt_tokens"] = u.get("prompt_tokens", u.get("input_tokens", rec.get("prompt_tokens")))
        rec["completion_tokens"] = u.get("completion_tokens", u.get("output_tokens", rec.get("completion_tokens")))
        cached = (u.get("prompt_tokens_details") or {}).get("cached_tokens")
        if cached is not None:
            rec["cached_tokens"] = cached
        ev = u.get("evren")
        if isinstance(ev, dict) and ev.get("routed_model"):
            rec["routed_model"] = ev.get("routed_model")
    if "prompt_eval_count" in obj or "eval_count" in obj:  # Ollama native
        rec["prompt_tokens"] = obj.get("prompt_eval_count", rec.get("prompt_tokens"))
        rec["completion_tokens"] = obj.get("eval_count", rec.get("completion_tokens"))
    if obj.get("model") and not rec.get("answered_model"):
        rec["answered_model"] = obj.get("model")
    if isinstance(obj.get("error"), (dict, str)):
        rec["error"] = str(obj.get("error"))[:200]


def _scan(buf: str, rec: dict) -> str:
    """Reads complete lines (SSE `data: {...}` or Ollama JSON lines) for usage; returns the unfinished rest."""
    *lines, rest = buf.split("\n")
    for ln in lines:
        ln = ln.strip()
        if ln.startswith("data:"):
            ln = ln[5:].strip()
        if not ln.startswith("{"):
            continue
        try:
            obj = json.loads(ln)
        except ValueError:
            continue
        if obj.get("choices") or "message" in obj:  # one streamed piece, about one token (an estimate when no usage)
            rec["chunks"] = rec.get("chunks", 0) + 1
        _usage_from(obj, rec)
    return rest


ROO_RESULT =re.compile(r"^Command (?:executed in|is still running in)")
ROO_EXIT = re.compile(r"Exit code: (-?\d+)")


def _exit_codes(data: dict) -> list[list]:
    """X3 (FINDINGS3): Roo Code's CLI stream gives a command's output but never its exit code; the result it sends to
    the model does ("Command executed in ... Exit code: 1"). The codes of the newest tool results (after the request's
    last assistant message), in order, as [tool_call_id, code]; code None = still running or not reported. Only
    Roo's own wording is read, so no other agent's request gives a value here."""
    msgs = data.get("messages") if isinstance(data.get("messages"), list) else []
    last = max((i for i, m in enumerate(msgs) if isinstance(m, dict) and m.get("role") == "assistant"), default=-1)
    out = []
    for at, m in enumerate(msgs[last + 1:], last + 1):
        if not isinstance(m, dict):
            continue
        content = m.get("content")
        texts = [content] if isinstance(content, str) else [p.get("text") for p in content
                                                              if isinstance(p, dict) and isinstance(p.get("text"), str)] \
            if isinstance(content, list) else []
        for t in texts:
            if ROO_RESULT.match(t.lstrip()):
                code = ROO_EXIT.search(t)
                # the message's place in the conversation names it when there is no id: a retried request repeats it
                out.append([m.get("tool_call_id") or f"#{at}", int(code.group(1)) if code else None])
    return out


@app.api_route("/p/{pid}/{path:path}", methods=["GET", "POST", "PUT", "DELETE", "PATCH"])
async def forward(pid: str, path: str, req: Request):
    if pid not in TARGETS:
        return JSONResponse({"error": f"unknown target {pid}"}, status_code=502)
    await online.wait()
    # "_h/<host>/" keeps the provider's host name in the agent's base URL (an agent may adapt to a known host, e.g.
    # AI IQ 300's NVIDIA handling); it is dropped here, the target is the registered one
    path = re.sub(r"^_h/[^/]+/?", "", path)
    url = f"{TARGETS[pid].rstrip('/')}/{path}"
    if req.url.query:
        url += "?" + req.url.query
    body = await req.body()
    rec = {"start": time.time(), "pid": pid, "path": path, "method": req.method, "status": None, "first_byte": None,
           "end": None, "bytes": 0, "stream": False, "requested_model": None, "cut": False}
    if req.method == "POST" and body:
        try:
            data = json.loads(body)
            rec["requested_model"] = data.get("model")
            rec["stream"] = bool(data.get("stream"))
            if codes := _exit_codes(data):
                rec["exit_codes"] = codes
            if rec["stream"] and "chat/completions" in path and "stream_options" not in data:
                data["stream_options"] = {"include_usage": True}
                body = json.dumps(data).encode()
        except ValueError:
            pass
    is_chat = req.method == "POST" and ("chat" in path or "completions" in path or "generate" in path)
    if is_chat:
        RECORDS.append(rec)
    headers = {k: v for k, v in req.headers.items() if k.lower() not in HOP}
    if KEYS.get(pid):
        headers = {k: v for k, v in headers.items() if k.lower() not in ("authorization", "x-api-key", "api-key")}
        headers["Authorization"] = f"Bearer {KEYS[pid]}"
        rec["key"] = KEYS.get(f"{pid}#label", "")  # which of the keys served it (a label, never the key)
    gen = cut_gen["n"]
    try:
        upstream = await client.send(client.build_request(req.method, url, headers=headers, content=body), stream=True)
    except httpx.HTTPError as e:
        rec.update(status=599, end=time.time(), error=f"{type(e).__name__}")
        return JSONResponse({"error": f"proxy: {type(e).__name__}"}, status_code=502)
    if upstream.status_code == 429 and KEYS.get(f"{pid}#alt"):
        # A single-agent run leaves the other key idle (2026-12-11: every 429 of 120B/550B was on key1 right after a
        # 96-request 550B task, key2 unused): the same request goes once to the idle key. Recorded, never hidden.
        await upstream.aclose()
        headers["Authorization"] = f"Bearer {KEYS[f'{pid}#alt']}"
        rec["key"], rec["first_429"] = KEYS.get(f"{pid}#alt#label", "alt"), True
        try:
            upstream = await client.send(client.build_request(req.method, url, headers=headers, content=body), stream=True)
        except httpx.HTTPError as e:
            rec.update(status=599, end=time.time(), error=f"{type(e).__name__}")
            return JSONResponse({"error": f"proxy: {type(e).__name__}"}, status_code=502)
    rec["status"] = upstream.status_code
    # bodies are passed on decoded (aiter_bytes), so content-encoding must not be passed on
    resp_headers = {k: v for k, v in upstream.headers.items() if k.lower() not in HOP | {"content-encoding"}}
    ctype = upstream.headers.get("content-type", "")
    streaming = "event-stream" in ctype or "ndjson" in ctype or (rec["stream"] and "json" not in ctype)

    if not streaming:
        content = await upstream.aread()
        await upstream.aclose()
        rec.update(first_byte=time.time(), end=time.time(), bytes=len(content))
        if is_chat:
            try:
                _usage_from(json.loads(content), rec)
            except ValueError:
                pass
        return Response(content, status_code=upstream.status_code, headers=resp_headers)

    async def pump():
        STATE["open"] += 1
        STATE["bytes"] = 0
        buf = ""
        cap = [] if CAPTURE and is_chat else None
        try:
            async for chunk in upstream.aiter_bytes():
                if cut_gen["n"] != gen:
                    rec["cut"] = True
                    raise ConnectionResetError("cut by the benchmark proxy")  # the agent sees a broken stream
                if rec["first_byte"] is None:
                    rec["first_byte"] = time.time()
                rec["bytes"] += len(chunk)
                STATE["bytes"] += len(chunk)
                if is_chat:
                    buf = _scan(buf + chunk.decode("utf-8", "replace"), rec)
                if cap is not None:
                    cap.append(chunk)
                    if sum(map(len, cap)) > 4_000_000:
                        del cap[: len(cap) // 2]
                yield chunk
            if is_chat and buf:
                _scan(buf + "\n", rec)
        finally:
            STATE["open"] -= 1
            rec["end"] = time.time()
            await upstream.aclose()
            if cap is not None:  # diagnosis only (AGB_CAPTURE): the request and the stream as they went
                from pathlib import Path
                d = Path(CAPTURE)
                d.mkdir(parents=True, exist_ok=True)
                stem = f"{rec['start']:.3f}_{pid}".replace(".", "-", 1)
                (d / f"{stem}.req.json").write_bytes(body)
                (d / f"{stem}.stream.txt").write_bytes(b"".join(cap))

    return StreamingResponse(pump(), status_code=upstream.status_code, headers=resp_headers,
                             media_type=ctype or "text/event-stream")


if __name__ == "__main__":
    # "critical": a stream cut on purpose ends in ConnectionResetError, which is the point, not an error to print
    uvicorn.run(app, host="127.0.0.1", port=PORT, log_level="critical")
