"""gpt-oss's own chat format (OpenAI's "harmony"), written and read here.

Ollama's server writes it for the model, too, but three things went wrong there (measured 2026-12-24, gpt-oss 20B): a call
whose JSON has one odd escape ("\\$") was thrown away with HTTP 500, a whole file with it; a file written earlier came back
in the prompt with every < and > as an escape code, 662 instead of 302 tokens; and the arguments of a call were shown
only when the last character was there. So the prompt is written here and sent as it is (raw), and the reply is read here:
the file streams while it is written, and what the model wrote stands in the next prompt exactly as it wrote it, so the
server has it in its cache."""
from __future__ import annotations

import json
import re
import time
import uuid

_MARKS = re.compile(r"<\|(start|end|message|channel|constrain|call|return)\|>")
_END = re.compile(r"<\|(?:end|call|return|start|channel)\|>")


def _plain(text) -> str:
    """Words from outside never carry the format's own marks."""
    return _MARKS.sub(r"<| \1 |>", str(text or ""))


def _type(p: dict) -> str:
    if p.get("enum"):
        return " | ".join(json.dumps(x, ensure_ascii=False) for x in p["enum"])
    t = p.get("type") or "any"
    if isinstance(t, list):
        return " | ".join(_type({"type": x}) for x in t)
    if t == "array":
        inner = _type(p.get("items") or {})
        return f"({inner})[]" if "|" in inner else f"{inner}[]"
    return {"integer": "number"}.get(t, t)


def _tools(tools: list[dict]) -> str:
    out = ["# Tools", "", "## functions", "", "namespace functions {"]
    for t in tools:
        t = t.get("function") or t
        params = t.get("parameters") or {}
        props, need = params.get("properties") or {}, set(params.get("required") or ())
        out += ["", *(f"// {ln}" for ln in _plain(t.get("description")).splitlines())]
        if not props:
            out.append(f"type {t['name']} = () => any;")
            continue
        out.append(f"type {t['name']} = (_: {{")
        for name, p in props.items():
            out += [f"// {ln}" for ln in _plain(p.get("description")).splitlines()]
            out.append(f"{name}{'' if name in need else '?'}: {_type(p)},")
        out.append("}) => any;")
    return "\n".join([*out, "", "} // namespace functions"])


def prompt(messages: list[dict], tools: list[dict] | None = None, level: str = "medium") -> str:
    """The whole conversation, ending where the model goes on."""
    own = "\n\n".join(_plain(m.get("content")) for m in messages if m.get("role") == "system" and m.get("content"))
    out = ["<|start|>system<|message|>You are ChatGPT, a large language model trained by OpenAI.\nKnowledge cutoff: 2024-06\n"
           f"Current date: {time.strftime('%Y-%m-%d')}\n\nReasoning: {level}\n\n"
           "# Valid channels: analysis, commentary, final. Channel must be included for every message."
           + ("\nCalls to these tools must go to the commentary channel: 'functions'." if tools else "") + "<|end|>"]
    if own or tools:
        parts = [*([f"# Instructions\n\n{own}"] if own else []), *([_tools(tools)] if tools else [])]
        out.append("<|start|>developer<|message|>" + "\n\n".join(parts) + "<|end|>")
    for m in messages:
        role, text = m.get("role"), m.get("content") or ""
        if role == "user":
            out.append(f"<|start|>user<|message|>{_plain(text)}<|end|>")
        elif role == "tool":
            out.append(f"<|start|>functions.{m.get('name') or 'tool'} to=assistant<|channel|>commentary<|message|>{_plain(text)}<|end|>")
        elif role == "assistant":
            calls = m.get("tool_calls") or []
            if m.get("reasoning"):
                out.append(f"<|start|>assistant<|channel|>analysis<|message|>{_plain(m['reasoning'])}<|end|>")
            if text:
                out.append(f"<|start|>assistant<|channel|>{'commentary' if calls else 'final'}<|message|>{_plain(text)}<|end|>")
            for c in calls:
                args = c.get("arguments")
                args = args if isinstance(args, str) else json.dumps(args or {}, ensure_ascii=False, separators=(",", ":"))
                out.append(f"<|start|>assistant<|channel|>commentary to=functions.{c.get('name')} <|constrain|>json<|message|>{_plain(args)}<|call|>")
    return "".join(out) + "<|start|>assistant"


class Reader:
    """Turns the model's raw words into the events every provider gives (thinking, text, tool_call_start / _progress,
    tool_call, truncated)."""

    def __init__(self) -> None:
        self.buf, self.kind, self.name, self.args, self.id, self.n = "", "", "", "", "", 0  # kind "" = inside a header

    def feed(self, piece: str) -> list[dict]:
        self.buf += piece
        out: list[dict] = []
        while self.buf:
            if not self.kind:
                at = self.buf.find("<|message|>")
                if at < 0:
                    head = self.buf.lstrip()
                    if head and not head.startswith(("<", "to=", "assistant", "commentary", "analysis", "final")) or len(head) > 400:
                        self.kind = "text"  # no header at all: an answer
                        continue
                    break
                self._head(self.buf[:at])
                self.buf = self.buf[at + len("<|message|>"):]
                if self.kind == "call":
                    out.append({"type": "tool_call_start", "name": self.name, "chars": 0, "index": self.n, "delta": "", "id": self.id, "extra": None})
                continue
            m = _END.search(self.buf)
            if m:
                body, rest = self.buf[:m.start()], self.buf[m.start():]
                out += self._body(body)
                out += self._close()
                # <|start|> and <|channel|> open the next header themselves; the others end here
                self.buf = rest if m.group(0) in ("<|start|>", "<|channel|>") else rest[m.end() - m.start():]
                continue
            cut = self.buf.rfind("<", max(0, len(self.buf) - 14))  # a mark that is only half there waits for its rest
            keep = cut if cut >= 0 and "<|".startswith(self.buf[cut:cut + 2]) and "|>" not in self.buf[cut + 2:] else len(self.buf)
            body, self.buf = self.buf[:keep], self.buf[keep:]
            out += self._body(body)
            break
        return out

    def _head(self, head: str) -> None:
        to = re.search(r"to=([\w.\-]+)", head)
        channel = re.search(r"<\|channel\|>\s*(\w+)", head)
        if to and to.group(1) != "assistant":
            self.kind, self.name, self.args, self.id = "call", to.group(1).removeprefix("functions."), "", uuid.uuid4().hex[:12]
        else:
            self.kind = "thinking" if channel and channel.group(1) == "analysis" else "text"

    def _body(self, text: str) -> list[dict]:
        if not text:
            return []
        if self.kind == "call":
            self.args += text
            return [{"type": "tool_call_progress", "name": self.name, "chars": len(self.args), "index": self.n, "delta": text, "id": self.id, "extra": None}]
        return [{"type": self.kind, "text": text}]

    def _close(self, cut: str = "") -> list[dict]:
        kind, self.kind = self.kind, ""
        if kind != "call":
            return [{"type": "truncated", "name": None, "chars": 0, "reason": cut}] if cut == "length" else []
        from .providers import _args
        args = _args(self.args)
        self.n += 1
        if "_raw" in args and self.args.strip():
            return [{"type": "truncated", "name": self.name, "chars": len(self.args), "reason": cut or "cut",
                     **({"broken": args["_why"]} if args.get("_why") and cut != "length" else {})}]
        return [{"type": "tool_call", "id": self.id, "name": self.name, "arguments": args}]

    def end(self, reason: str = "") -> list[dict]:
        """The stream is over: what still waits is given out."""
        out: list[dict] = []
        if self.kind:
            out += self._body(self.buf)
            self.buf = ""
            out += self._close("length" if reason == "length" else "")
        elif reason == "length":
            out.append({"type": "truncated", "name": None, "chars": 0, "reason": "length"})
        elif rest := _MARKS.sub("", self.buf).strip():
            if not re.fullmatch(r"(?:assistant|analysis|commentary|final|json|to=\S+|\s)*", rest):
                out.append({"type": "text", "text": rest})
        return out
