"""What watches over one member of a team while it works (2026-12-24, findings 567-571).

The main task's loop (orchestrator.execute) has had these guards for a long time; the members' own loop in team.py had
none of them, so the same model that finished long work as the main model stopped half-way as a member: it announced a step
and its part ended, a file cut off by the output limit was run as if it were whole, the same call went out again and again.
Only what is certain is said, each thing once."""
from __future__ import annotations

import asyncio
import json
import time
from pathlib import Path
from types import SimpleNamespace

from ..tools.registry import ToolResult
from .continuity import WRITERS

SAME = 3  # the same call with the same result this often, and nothing changed in between
CHANGES = {"write_file", "edit_file", "delete_file", "run", "start", "mcp", "make_doc", "stop", "process"}
ONCE = {"fetch_url", "web_search", "research", "use_skill"}  # what they found stays in the conversation


class Guard:
    def __init__(self, sub, card: dict, checks: bool):
        self.sub, self.card, self.checks = sub, card, checks  # checks: the part checks others' work, it makes nothing
        self.asked: set[str] = set()
        self.failed: dict[str, str] = {}  # file -> why its last edit failed
        self.seen: dict[str, list] = {}  # call -> [epoch, result, how often]
        self.epoch, self.used, self.cuts = 0, 0, 0
        self.head = ""  # an answer the output limit cut: its first pieces
        self.since = time.time()
        self.web = False  # it has read pages: the addresses it names can be checked

    # --- calls ----------------------------------------------------------------------------------------------------
    @staticmethod
    def _key(name: str, args) -> str:
        return name + json.dumps(args, sort_keys=True, ensure_ascii=False, default=str)

    def before(self, name: str, args) -> ToolResult | None:
        """The answer to a call that would only bring what the member has already."""
        got = self.seen.get(self._key(name, args))
        if not got:
            return None
        if name in ONCE:
            return ToolResult(True, "You already made this exact call; its result is above. Go on with it: open what it names, ask something "
                                    "else, or write what you have.")
        if got[0] == self.epoch and got[2] >= SAME:
            return ToolResult(False, f"Not run again: this call gave the same result {got[2]} times and nothing was changed in between. Take "
                                     "another way, or say in your report what is still open.")
        return None

    def after(self, name: str, args, res: ToolResult) -> None:
        self.used += 1
        self.web = self.web or name in ("web_search", "fetch_url", "research")
        key, was = self._key(name, args), None
        if res.ok or name not in ONCE:  # a search that failed may be tried again
            was = self.seen.get(key)
            same = was and was[0] == self.epoch and was[1] == res.output[:4000]
            self.seen[key] = [self.epoch, res.output[:4000], was[2] + 1 if same else 1]
        if (name in CHANGES or name.startswith("browser_") or "__" in name) and res.ok and name != "run" or name == "run" and not (was and was[1] == res.output[:4000]):
            self.epoch += 1
            if key in self.seen:
                self.seen[key][0] = self.epoch
        from .tooling import track_failed_edit
        track_failed_edit(SimpleNamespace(failed_edits=self.failed), name, args if isinstance(args, dict) else {}, res)

    def forgot(self) -> None:
        """Older results left the conversation: the same lookups are allowed again."""
        self.seen.clear()

    # --- a reply the output limit cut --------------------------------------------------------------------------------
    def cut(self, stream: list, text: str, native: bool, known, model: str, messages: list) -> bool:
        """True: what was written is kept and the member goes on from there."""
        end = next((e for e in reversed(stream) if e["type"] == "truncated"), None)
        if not end or self.cuts >= 4:
            return False
        parts: dict = {}
        for e in stream:
            if e["type"] in ("tool_call_start", "tool_call_progress") and e.get("delta"):
                slot = parts.setdefault(e.get("index", 0), {"name": e.get("name"), "args": []})
                slot["name"] = e.get("name") or slot["name"]
                slot["args"].append(e["delta"])
        tag = "" if native else open_tag(text, known)
        if not end.get("name") and not tag:
            if not text.strip():
                return False
            self.cuts, self.head = self.cuts + 1, self.head + text
            messages += [{"role": "assistant", "content": text},
                         {"role": "user", "content": "[App note] Your answer was cut off by the output limit. Continue exactly where it stopped; do not "
                                                     "repeat what you already wrote."}]
            return True
        self.cuts += 1
        from .continuity import _salvage, split_hint
        said = text.split(tag, 1)[0].strip() if tag else text.strip()
        messages.append({"role": "assistant", "content": said or "(tool call cut off)"})
        run = SimpleNamespace(partial_args=parts, partial_tag=tag, prefix_broken=False, session={"id": f"member-{self.card['id']}"}, todo_claims=None,
                              todos=[], model=model, tps=None, steps=[])
        if saved := _salvage(run, self.sub, messages, reason="output_limit"):
            self.card["files"] = sorted(set(self.card.get("files") or []) | ({saved[0]} if ".doc-sources" not in saved[0] else set()))
            self.epoch += 1
        else:
            messages.append({"role": "user", "content": split_hint(model, None)})
        return True

    # --- the end of the part -----------------------------------------------------------------------------------------
    async def open_point(self, text: str, native: bool, shown) -> str:
        """What is certainly not right with a reply that would end the part; "" when it may end."""
        from .stream_parser import LEAK, leak_hint
        root, files = Path(self.sub.root), [f for f in self.card.get("files") or []]

        def once(what: str) -> bool:
            if what in self.asked or len(self.asked) >= 4:
                return False
            self.asked.add(what)
            return True
        if LEAK.search(text) and once("leak"):
            return leak_hint(text, native)
        if not self.used and once("said"):  # a part done without one tool call: measured, not read from the words
            return ("[App note] No tool was called in that reply, and a reply without a call ends your part. If something is left to do, make the next "
                    "tool call now. If your part is done, write its full report.")
        from ..tools.file_tools import broken_files
        if files and "broken" not in self.asked and (bad := await asyncio.to_thread(broken_files, root, files)) and once("broken"):
            rows = "\n".join(f"- {p}, line {n}: {m}" for p, n, m in bad[:6])
            return f"[App note] These files of yours do not compile (the app compiled them):\n{rows}\nFix them, then write your report."
        return ""



def open_tag(text: str, known) -> str:
    """The file-writing call at the end of a text that was never closed."""
    from .stream_parser import StreamSplitter
    sp = StreamSplitter(frozenset(known))
    last = [part for kind, part in sp.feed(text) + sp.flush() if kind == "tool_incomplete"][-1:]
    return last[0] if last and any(w in last[0][:200] for w in WRITERS) else ""


def extras(ctx, task: str, window: int, tools: set[str], given: bool = False) -> str:
    """The skills and the connected MCP servers, as the main model is told of them."""
    out = ""
    if "social" in tools:
        from .. import social
        out += "\n\n" + social.note()
    if window < 60_000:  # a small window still knows every skill by name (1383): the main local prompt does the same
        from . import catalog
        if "use_skill" in tools and (names := catalog.skill_list(short=True)):
            out += "\n\n# Skills (use_skill NAME loads one when your part is its purpose): " + "; ".join(names)
        if "mcp" in tools:
            try:
                from .. import mcp_client
                if ready := mcp_client.ready_servers():
                    out += "\n# Connected MCP servers (the mcp tool lists and calls their tools): " + ", ".join(ready)
            except Exception:  # noqa: BLE001 - a listing never stops a member
                pass
        return out
    if "use_skill" in tools:
        from . import catalog
        if have := catalog.skill_list(width=90):
            out += (("\n\n# Other skills - the one given to you stands above; another of these only when a different piece of your part needs it.\n" if given else  # finding 1324
                     "\n\n# Skills - you choose: when the goal of your part is a listed skill's purpose, call use_skill NAME first and follow it. If none fits, use none.\n")
                    + "\n".join(f"- {x}" for x in have))
    if "mcp" in tools:
        try:
            from .. import mcp_client
            if part := mcp_client.prompt_section(task, brief=False):
                out += "\n\n" + part
        except Exception:  # noqa: BLE001 - a listing never stops a member
            pass
    return out
