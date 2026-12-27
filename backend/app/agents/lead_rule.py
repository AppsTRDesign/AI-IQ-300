"""The lead's rule of a team task (the user, 2026-12-27, finding 1397): the lead hands the work out, the members hand their parts over,
and the lead goes over the whole project at the end and puts right itself what is wrong: nothing goes back to a member.

A new wish of the user in the same chat goes to whoever made the files it changes: the lead's own change to such a file before it has
handed the wish out is answered with who made it."""
from __future__ import annotations

import json
from pathlib import Path

from ..tools.registry import ToolResult

CHANGES = ("write_file", "edit_file")
SAID_MAX = 2  # a lead that insists is let through: the rule must never stop a task


def before(ctx) -> list[dict]:
    """The members of this chat's earlier tasks, the newest first, with the files each one made."""
    from .. import db
    out: list[dict] = []
    try:
        sid = (getattr(ctx, "owner", "") or "").split(":")[0]
        for r in db.query("SELECT meta FROM messages WHERE session_id=? AND role='assistant' AND meta LIKE '%\"members\"%' ORDER BY id DESC LIMIT 6", (sid,)):
            for s in reversed(json.loads(r["meta"] or "{}").get("steps") or []):
                out += [m for m in (s.get("data") or {}).get("members") or [] if isinstance(m, dict)]
    except Exception:  # noqa: BLE001 - the task goes on without it
        return []
    return out


def start(ctx) -> list[dict]:
    people = before(ctx)
    ctx.__dict__["lead_rule"] = {"cards": people, "calls": 0, "said": 0}
    return people


def _files(card: dict) -> list[str]:
    return [str(f if isinstance(f, str) else (f or {}).get("path") or "").replace("\\", "/") for f in card.get("files") or []]


def known(ctx, name: str, title: str) -> dict | None:
    """The member a part goes back to: named by the person's name, or by the title of the part they had."""
    rule = getattr(ctx, "__dict__", {}).get("lead_rule") or {}
    name, title = name.strip().casefold(), title.strip().casefold()
    for by in (lambda c: name and str(c.get("name") or c.get("who") or "").casefold() == name, lambda c: title and str(c.get("title") or "").casefold() == title):
        if hit := next((c for c in rule.get("cards") or [] if by(c)), None):
            return hit
    return None


def maker(ctx, m: dict) -> dict | None:
    """Who made most of the files a part is about: the files of its plan, else those its task names. The lead gave a part back under a
    new title with a model in "agent", and the admin pages Derya had written went to Kaan (2026-12-25)."""
    from . import fileplan
    from ..office_talk import _NAMED
    rule = getattr(ctx, "__dict__", {}).get("lead_rule") or {}
    about = {f["path"].casefold() for f in fileplan.rows(ctx.root, m.get("files"))} or {fileplan.norm(ctx.root, f).casefold() for f in _NAMED.findall(str(m.get("task") or ""))}
    if not about:
        return None
    best, most, taken = None, 0, set()
    for c in rule.get("cards") or []:  # the newest first: who had a file last has it now
        mine = {f.casefold() for f in _files(c)} - taken
        taken |= mine
        n = sum(1 for a in about if any(f == a or f.endswith("/" + a) for f in mine))
        if n > most:
            best, most = c, n
    return best if best and most * 2 >= sum(1 for a in about if any(f == a or f.endswith("/" + a) for f in taken)) else None


def give_back(ctx, members: list[dict]) -> None:
    """A part for "Selin" runs on Selin's model."""
    if getattr(ctx, "team_people", None):  # the office's own people: team._give_people knows them
        return
    gone = set()
    for m in members:
        if not isinstance(m, dict):
            continue
        # the title alone says it only within one request: "Tests" of a later one is another work (2026-12-26)
        same = known(ctx, "", str(m.get("title") or "")) if (getattr(ctx, "__dict__", {}).get("lead_rule") or {}).get("calls") else None
        c = known(ctx, str(m.get("agent") or ""), "") or same or maker(ctx, m)
        if not c or not c.get("model") or c.get("state") == "error" or id(c) in gone:
            continue
        gone.add(id(c))
        m["_back"], m["agent"] = c, _agent_of(c)


def _agent_of(card: dict) -> str:
    """What the agent field takes for the one who did a part: its model's id. A coding agent's card shows its name, not its id."""
    from .team import EXTERNAL
    model = str(card.get("model") or "")
    name, _, own = model.partition(" · ")
    program = {"Codex CLI": "codex", "Claude Code": "claude", "Antigravity CLI": "agy"}.get(name)
    if not program or program not in EXTERNAL.values():
        return model
    from ..cli_agents import REGISTRY
    return f"{REGISTRY[program].pid}:{own}" if own else program


def after_team(ctx, res: ToolResult) -> None:
    rule = getattr(ctx, "__dict__", {}).get("lead_rule")
    cards = (res.data or {}).get("members") if rule is not None else None
    if cards:
        rule["calls"] += 1
        rule["said"] = 0
        rule["cards"] = [*(c for c in cards if isinstance(c, dict)), *rule["cards"]]


def gate(ctx, name: str, args: dict, turn: int = 0, writes: int = 0) -> ToolResult | None:
    """The answer to the lead's own change of a member's file, None when it may change it."""
    rule = getattr(ctx, "__dict__", {}).get("lead_rule")
    if rule is None or name not in CHANGES or rule["calls"] > 1 or rule["said"] >= SAID_MAX or not isinstance(args, dict):
        return None
    from .tooling import path_alias
    args = path_alias(name, args)
    try:
        path = Path(ctx.root, str(args.get("path") or "")).resolve()
        rel = path.relative_to(Path(ctx.root).resolve()).as_posix()
    except (ValueError, OSError):
        return None
    if not path.is_file():
        if (plan := rule.get("planning")) and plan() and rel.startswith("docs/"):  # a factory's first stage, the plan, is the lead's own; the code is the team's (it wrote config, layout and styles for minutes while four sat idle, 2026-12-28)
            return None
        if name == "write_file" and not rule["calls"] and writes == 1 and not rule.get("alone"):
            rule["alone"] = True  # one file in the whole reply: a small job is not held up for a team; the next one is asked about
            return None
        if name == "write_file" and not rule["calls"] and rule.setdefault("told", turn) == turn:  # the user switched the team on, and the lead wrote the whole site itself (2026-12-25)
            return ToolResult(False, f"Not written yet: Multi-agent mode is on, so the members write the files and you lead. Hand the work out now with ONE team call: the file plan in each part's \"files\" ({rel} among them), "
                                     "what all share in \"shared\". Only when this work really is one single file, write it yourself with your next step.", {"held": True})
        return None
    maker = next((c for c in rule["cards"] if rel in _files(c)), None)
    if rule["calls"] or not maker or maker.get("state") != "done":  # after the team the lead puts right itself (finding 1397); a part that failed or was stopped is the lead's
        return None
    rule["said"] += 1
    who = str(maker.get("name") or maker.get("who") or maker.get("title"))
    return ToolResult(False, f"Not changed yet: {rel} was made by {who} (\"{maker.get('title')}\"), and a new wish goes to whoever made the files it changes. Hand it out with ONE team "
                             "call: one part for each member concerned, with the person's name in \"agent\" and what the user wants in the task. Then check the result.", {"held": True})
