"""Codex with its words as they are written: `codex_live.py <codex> exec ...` takes the options of `codex exec --json` and
prints the same events, plus {"type": "item.delta"} for every piece of text.

`codex exec --json` hands a message over only when it is whole: the chat said "Thinking..." until the end and then showed the
entire answer at once (2026-12-28, measured: 270 pieces from the program's own server, one from exec). The server
(`codex app-server`) sends each piece, so this small program talks to it. A Codex that has no such server, or will not open the
session there, runs with exec as before."""
from __future__ import annotations

import json
import os
import queue
import socket
import subprocess
import sys
import threading

HEAR = os.environ.pop("AIIQ_STEER", "")  # taken out: the commands Codex runs do not get it
HIDE = 0x08000000 if os.name == "nt" else 0
TAKES = {"-c", "-C", "-m", "-i", "-s", "-o", "--color"}  # options with a value


def out(**ev) -> None:
    sys.stdout.write(json.dumps(ev, ensure_ascii=False) + "\n")
    sys.stdout.flush()


def options(args: list[str]) -> dict:
    """What `codex exec [resume <id>] ... <prompt | ->` was asked."""
    o: dict = {"resume": "", "prompt": "", "-c": [], "-i": [], "flags": set()}
    rest, i = list(args), 0
    if rest[:1] == ["resume"]:
        o["resume"], rest = rest[1], rest[2:]
    while i < len(rest):
        a = rest[i]
        if a in TAKES and i + 1 < len(rest):
            if a in ("-c", "-i"):
                o[a].append(rest[i + 1])
            else:
                o[a] = rest[i + 1]
            i += 2
            continue
        if a.startswith("--") and i < len(rest) - 1:
            o["flags"].add(a)
        else:
            o["prompt"] = a
        i += 1
    return o


def _text(parts) -> str:
    return "\n\n".join(p if isinstance(p, str) else str((p or {}).get("text") or "") for p in parts or []).strip()


def item(it: dict) -> dict | None:
    """The server's item as exec prints it."""
    kind, base = it.get("type"), {"id": it.get("id")}
    if kind == "agentMessage":
        return {**base, "type": "agent_message", "text": it.get("text") or "", "phase": it.get("phase")}
    if kind == "reasoning":
        return {**base, "type": "reasoning", "text": _text(it.get("summary")) or _text(it.get("content"))}
    if kind == "commandExecution":
        return {**base, "type": "command_execution", "command": it.get("command") or "", "aggregated_output": it.get("aggregatedOutput") or "",
                "exit_code": it.get("exitCode"), "status": "failed" if it.get("status") in ("failed", "declined") else it.get("status")}
    if kind == "fileChange":
        kinds = [(c, c.get("kind")) for c in it.get("changes") or [] if isinstance(c, dict)]
        return {**base, "type": "file_change", "status": it.get("status"),
                "changes": [{"path": c.get("path"), "kind": k.get("type") if isinstance(k, dict) else k} for c, k in kinds]}
    if kind == "mcpToolCall":
        return {**base, "type": "mcp_tool_call", "server": it.get("server"), "tool": it.get("tool"), "arguments": it.get("arguments"),
                "result": it.get("result"), "error": it.get("error"), "status": it.get("status")}
    if kind == "webSearch":
        return {**base, "type": "web_search", "query": it.get("query") or ""}
    if kind in ("userMessage", "contextCompaction", "plan", "hookPrompt", None):
        return None
    return {**base, "type": kind}


def usage(total: dict) -> dict:
    return {"input_tokens": total.get("inputTokens") or 0, "cached_input_tokens": total.get("cachedInputTokens") or 0,
            "cache_write_input_tokens": total.get("cacheWriteInputTokens") or 0, "output_tokens": total.get("outputTokens") or 0,
            "reasoning_output_tokens": total.get("reasoningOutputTokens") or 0}


def plain(codex: str, args: list[str], prompt: str) -> int:
    """exec itself, with the prompt that was already read."""
    return subprocess.run([codex, "exec", *args], input=prompt.encode("utf-8") if args[-1:] == ["-"] else b"", creationflags=HIDE).returncode


def heard() -> str:
    """What the user wrote while Codex works: the app's bridge has it (agent_bridge.py). HEAR is set for a chat's main model only."""
    if not HEAR:
        return ""
    port, token = HEAR.split(" ", 1)
    try:
        with socket.create_connection(("127.0.0.1", int(port)), timeout=5) as s, s.makefile("rwb") as f:
            f.write((json.dumps({"method": "call", "name": "team_news", "arguments": {}, "token": token}) + "\n").encode())
            f.flush()
            r = json.loads(f.readline() or b"{}")
            return (r.get("text") or "").strip() if r.get("ok") else ""
    except (OSError, ValueError):
        return ""


def live(codex: str, args: list[str], o: dict, prompt: str) -> int | None:
    """One turn over the server; None: it did not get as far as the session (exec does it then)."""
    conf = [x for c in o["-c"] for x in ("-c", c)]
    try:
        p = subprocess.Popen([codex, "app-server", *conf], stdin=subprocess.PIPE, stdout=subprocess.PIPE, creationflags=HIDE)
    except OSError:
        return None
    lines: queue.Queue = queue.Queue()

    def read() -> None:
        for raw in p.stdout:
            lines.put(raw)
        lines.put(None)
    threading.Thread(target=read, daemon=True).start()

    def say(**m) -> None:
        p.stdin.write((json.dumps(m) + "\n").encode())
        p.stdin.flush()

    def end(code: int | None) -> int | None:
        try:
            p.stdin.close()
            p.wait(8)
        except (OSError, subprocess.TimeoutExpired):
            p.kill()
        return code
    where = {k: v for k, v in (("cwd", o.get("-C") or os.getcwd()), ("model", o.get("-m")), ("sandbox", o.get("-s"))) if v}
    where["approvalPolicy"] = "never"
    if o["resume"]:
        start = {"method": "thread/resume", "params": {**where, "threadId": o["resume"]}}
    else:
        start = {"method": "thread/start", "params": {**where, **({"ephemeral": True} if "--ephemeral" in o["flags"] else {})}}
    used: dict = {}
    thread, asked, answer, why = "", False, "", ""
    now, told, n = "", {}, 10  # the running turn; what was said into it and is not confirmed yet

    def hear() -> None:
        nonlocal n
        if now and (text := heard()):
            n += 1
            told[n] = text
            say(id=n, method="turn/steer", params={"threadId": thread, "expectedTurnId": now, "input": [{"type": "text", "text": text}]})
    try:
        say(id=0, method="initialize", params={"clientInfo": {"name": "aiiq300", "title": "AI IQ 300", "version": "1"}})
        while True:
            try:
                raw = lines.get(timeout=None if asked else 60)
            except queue.Empty:
                return end(None)
            if raw is None:
                if not asked:
                    return end(None)
                out(type="turn.failed", error={"message": why or "Codex ended before its answer was whole"})
                return end(1)
            try:
                m = json.loads(raw)
            except ValueError:
                continue
            kind, d = m.get("method"), m.get("params") or {}
            if not kind:  # an answer
                if m.get("id") == 0:
                    if "result" not in m:
                        return end(None)
                    say(method="initialized")
                    say(id=1, **start)
                elif m.get("id") == 1 and "error" in m and o["resume"]:
                    # The session is open in another window (the user looks at it in Codex's own app): only one may write to it. A copy with
                    # everything said so far goes on; "already has an active writer" stood in the chat as its answer (2026-12-28)
                    say(id=3, method="thread/fork", params={**where, "threadId": o["resume"]})
                elif m.get("id") in (1, 3):
                    thread = ((m.get("result") or {}).get("thread") or {}).get("id") or ""
                    if not thread:
                        return end(None)
                    out(type="thread.started", thread_id=thread)
                    say(id=2, method="turn/start", params={"threadId": thread, "input": [{"type": "text", "text": prompt}]
                                                           + [{"type": "localImage", "path": x} for x in o["-i"]]})
                    asked = True
                elif m.get("id") == 2 and "error" in m:
                    out(type="turn.failed", error={"message": str((m["error"] or {}).get("message") or m["error"])})
                    return end(1)
                elif m.get("id") in told and "result" in m:
                    del told[m["id"]]
                continue
            if "id" in m:  # a question of the server: nobody sits here to answer it
                say(id=m["id"], error={"code": -32601, "message": "not available in this app"})
                continue
            if d.get("threadId") and d["threadId"] != thread:
                continue  # a helper Codex started itself
            if kind == "turn/started":
                now = (d.get("turn") or {}).get("id") or ""
                out(type="turn.started")
            elif kind in ("item/started", "item/completed"):
                if it := item(d.get("item") or {}):
                    if it["type"] == "agent_message" and kind == "item/completed" and it["phase"] in (None, "final_answer"):
                        answer = it["text"]
                    out(type=kind.replace("/", "."), item=it)
                    if it["type"] != "agent_message":
                        hear()  # between two of its steps: Codex reads it with its next request, nothing is cut
            elif kind == "item/agentMessage/delta":
                out(type="item.delta", item={"id": d.get("itemId"), "type": "agent_message", "text": d.get("delta") or ""})
            elif kind in ("item/reasoning/summaryTextDelta", "item/reasoning/textDelta"):
                out(type="item.delta", item={"id": d.get("itemId"), "type": "reasoning", "text": d.get("delta") or ""})
            elif kind == "item/reasoning/summaryPartAdded" and d.get("summaryIndex"):
                out(type="item.delta", item={"id": d.get("itemId"), "type": "reasoning", "text": "\n\n"})
            elif kind == "turn/plan/updated":
                out(type="item.completed", item={"id": "plan", "type": "todo_list", "items": [
                    {"text": x.get("step") or "", "completed": x.get("status") == "completed"} for x in d.get("plan") or []]})
            elif kind == "thread/tokenUsage/updated":
                used = usage((d.get("tokenUsage") or {}).get("total") or {})
            elif kind == "error":
                why = str((d.get("error") or {}).get("message") or d.get("message") or "error")
                if not d.get("willRetry"):
                    out(type="error", message=why)
            elif kind == "turn/completed":
                turn = d.get("turn") or {}
                if turn.get("status") == "failed" or turn.get("error"):
                    out(type="turn.failed", error={"message": str((turn.get("error") or {}).get("message") or why or "error")})
                    return end(1)
                if told and turn.get("status") != "interrupted":  # it was through before it could read this: one more turn
                    say(id=2, method="turn/start", params={"threadId": thread, "input": [{"type": "text", "text": "\n\n".join(told.values())}]})
                    told.clear()
                    now = ""
                    continue
                if o.get("-o"):
                    with open(o["-o"], "w", encoding="utf-8") as f:
                        f.write(answer)
                out(type="turn.completed", usage=used)
                return end(0)
    except (OSError, ValueError) as e:  # the pipe broke
        if not asked:
            return end(None)
        out(type="turn.failed", error={"message": why or str(e)})
        return end(1)


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8", newline="\n")
    codex, args = sys.argv[1], sys.argv[3:]  # sys.argv[2] is "exec"
    o = options(args)
    prompt = sys.stdin.buffer.read().decode("utf-8", "replace") if o["prompt"] == "-" else o["prompt"]
    code = live(codex, args, o, prompt)
    return plain(codex, args, prompt) if code is None else code


if __name__ == "__main__":
    sys.exit(main())
