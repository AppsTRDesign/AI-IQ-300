"""What of the request's context the model does not have yet.

Every request of a chat carried the whole context block again (folder, memory, file list, ledger, language, date), and
the earlier requests stay in the conversation with theirs: by the fifth short message half of a local model's prompt was
the same text five times (glm4.7-flash, 2026-12-22: 2,800 of 5,900 tokens; the longer the prompt, the slower a CPU
writes: 13 tokens/s at 500 tokens, 7.6 at 4,000). A section that still stands word for word in an earlier request of the
conversation being sent is named, not repeated; memory sends its new lines; the ledger leaves out the tasks whose
messages are above. The comparison is with the messages really sent: when the history is shortened or summarized, what
went with it comes back by itself."""
from __future__ import annotations

import re

HEAD = "[Context for this request - from the app, not from the user]"
END = "[End of context]"
STILL = "Unchanged, as given earlier in this conversation: "
CHANGES = " - new lines (what was given earlier still holds; for the same note the newer line wins)"
GONE = "No longer there: "
_BLOCK = re.compile(re.escape(HEAD) + r"\n(.*?)\n" + re.escape(END), re.S)
_SECTION = re.compile(r"(?m)^(?=# )")
_NOTE = re.compile(r"^- (.+?) \(file ([^,)]+)")
_TASK = re.compile(r"^- Task \d+ .*?⟦(.*?)(?:…)?⟧")
_DONE = re.compile(r"^- \d{4}-\d\d-\d\d \d\d:\d\d (.+?)(?: → .*)?$")
# Lines that say something only when a task of the ledger is not in the conversation any more
_LEDGER_FILLER = re.compile(r"^(?:Text inside|Full record|- Files of this chat|- Tools used|  \(Already known)")


def _text(m: dict) -> str:
    c = m.get("content")
    if isinstance(c, list):
        return "\n".join(str(p.get("text") or "") for p in c if isinstance(p, dict))
    return c if isinstance(c, str) else ""


def whole(m: dict) -> bool:
    """This request carries the context in full (not only what had changed)."""
    t = _text(m)
    return HEAD in t and STILL not in t and CHANGES not in t


def _flat(s: str) -> str:
    return re.sub(r"[\s*`#_>…]+", " ", s).strip()


def _split(task: str) -> list[tuple[str, str]]:
    """(name, text) of every part: each paragraph before the first heading, then each "# " section."""
    pieces = _SECTION.split(task.strip("\n"))
    out: list[tuple[str, str]] = []
    if pieces and not pieces[0].startswith("# "):
        for para in pieces.pop(0).split("\n\n"):
            if para.strip():
                out.append((re.split(r"[:(\n]", para.strip(), maxsplit=1)[0][:40], para.strip("\n")))
    for p in pieces:
        first = p.partition("\n")[0][2:]
        name = first.split(CHANGES)[0]
        out.append((re.split(r" \(|: ", name, maxsplit=1)[0].strip(), p.strip("\n")))
    return out


def _known(before: list[dict]) -> dict[str, dict]:
    """name -> {"text": the last full version, "lines": every line of it that still holds}."""
    state: dict[str, dict] = {}
    for m in before:
        if m.get("role") != "user":
            continue
        for block in _BLOCK.findall(_text(m)):
            for name, text in _split(block):
                lines = text.splitlines()
                if CHANGES in lines[0] and name in state:
                    state[name]["lines"] |= set(lines[1:])
                    state[name]["text"] = ""
                else:
                    state[name] = {"text": text, "lines": set(lines)}
    return state


def memory_news(old: set[str], text: str, said: str = "") -> str:
    """The memory section's lines that were not given yet, "" when there is none. said = the (flat) answers above."""
    lines = text.splitlines()
    new = [ln for ln in lines[1:] if ln not in old and ln.strip()
           and not (said and (d := _DONE.match(ln)) and _flat(d[1])[:50] in said)]
    files = {m[2] for ln in lines if (m := _NOTE.match(ln))}
    if gone := sorted({m[1] for ln in old if (m := _NOTE.match(ln)) and m[2] not in files}):
        new.append(GONE + "; ".join(gone))
    return "\n".join([f"# Memory{CHANGES}", *new]) if any(not ln.startswith("#") for ln in new) else ""


def block(task: str, before: list[dict]) -> str:
    """The context block for this request, "" when the model already has all of it. before = the messages sent ahead
    of the request."""
    if not task.strip():
        return ""
    known = _known(before)
    parts = _split(task)
    if not known:
        return f"{HEAD}\n{task}\n{END}\n\n"
    names = [n for n, _ in parts]
    asked = _flat("\n".join(_text(m).rpartition(END)[2] for m in before if m.get("role") == "user"))
    said = _flat("\n".join(_text(m) for m in before if m.get("role") == "assistant"))
    out: list[str] = []
    same: list[str] = []
    for name, text in parts:
        old = known.get(name) if names.count(name) == 1 else None
        if name == "Chat ledger":
            lines = text.splitlines()
            left = [ln for ln in lines[1:] if not ((m := _TASK.match(ln)) and (q := _flat(m[1])[:60]) and q in asked)]
            if not any(_TASK.match(ln) for ln in left):  # every task it lists is above: only what the messages lack
                left = [ln for ln in left if not _LEDGER_FILLER.match(ln)]
            if not left:
                continue
            text = "\n".join([lines[0], *left])
        if old and text == old["text"]:
            same.append(name)
            continue
        if name == "Memory" and old:
            text = memory_news(old["lines"], text, said)
            if not text:
                same.append(name)
                continue
        out.append(text)
    if same:
        out.insert(0, STILL + ", ".join(same) + ".")
    return f"{HEAD}\n" + "\n\n".join(out) + f"\n{END}\n\n" if out else ""
