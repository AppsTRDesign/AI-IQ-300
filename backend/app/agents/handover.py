"""Before the answer: the finished pages or screens are opened and looked at first, the final text comes last (user, 2026-12-25:
"the last text is written and shown, then the test starts and I wait"). While such a check is due the reply is kept back as it is
written, the opening of the pages runs beside it, and one step shows what is going on. A reply that turns out to hold tool calls was
no answer: the check is dropped and its text goes to the steps as always."""
from __future__ import annotations

import asyncio

from ..tools import pagewalk
from .checks import ui_text
from .runstate import _emit, _step

EARLY = 200  # characters without a tool call: from here on it reads like an answer and the pages are opened


class Handover:
    def __init__(self, run, ctx, lang: str):
        self.run, self.ctx, self.lang = run, ctx, lang
        self.task: asyncio.Task | None = None
        self.shown = ""  # the id of the live step
        self.kept = False  # the reply was written without being shown
        self.looked: list | None = None

    def wrote(self, chars: int) -> None:
        self.kept = True
        if chars >= EARLY and self.task is None:
            self.task = asyncio.create_task(self.watch(pagewalk.for_task(self.ctx)))

    def _line(self, wrong=None, rows=None) -> str:
        look = getattr(self.ctx, "page_look", None) or {}
        app, n = look.get("kind") == "app", look.get("opened", 0)
        say = lambda key, en, **kw: ui_text(self.lang, key, en, **kw)  # noqa: E731
        out = [say("ai_hand_screens", "{n} screens opened", n=n or len(look.get("shots") or [])) if app else say("ai_hand_pages", "{n} pages opened", n=n)]
        if look.get("sent"):
            out.append(say("ai_hand_forms", "{n} forms sent", n=look["sent"]))
        if wrong is not None:
            out.append(say("ai_hand_wrong", "{n} errors", n=len(wrong)) if wrong else say("ai_hand_clean", "no errors"))
        if shots := len(look.get("shots") or []):
            out.append(say("ai_hand_shots", "{n} pictures", n=shots))
        if rows is not None and shots:
            out.append(say("ai_hand_points", "{n} points to improve", n=len(rows)) if rows else say("ai_hand_good", "the design is fine"))
        elif self.looked is not None:
            out.append(say("ai_hand_looking", "looking at the design"))
        elif wrong is None and look.get("page"):
            out.append(str(look["page"])[:80])
        return " · ".join(out)

    def _show(self, status: str, line: str) -> None:
        self.shown = _step(self.run, "handover", line, status, "", {"tool": "handover"}, self.shown or None)

    async def watch(self, opening) -> list[str]:
        """The pages being opened, with the live step beside it."""
        last, job = "", asyncio.create_task(opening)
        try:
            while not job.done():
                await asyncio.wait({job}, timeout=1.0)
                if not job.done() and (getattr(self.ctx, "page_look", None) or {}).get("opened") and (line := self._line()) != last:
                    last = line
                    self._show("running", line)
            return job.result()
        finally:
            if not job.done():
                job.cancel()
                await asyncio.gather(job, return_exceptions=True)

    async def finish(self) -> tuple[list[str], list[str]]:
        """(what is wrong on the pages, what still looks unfinished). Both empty: the answer may go out."""
        self.task = self.task or asyncio.create_task(self.watch(pagewalk.for_task(self.ctx)))
        return await self.judge(await self.task)

    async def judge(self, wrong: list[str]) -> tuple[list[str], list[str]]:
        design: list[str] = []
        if wrong or pagewalk.look_open(self.ctx):
            if (getattr(self.ctx, "page_look", None) or {}).get("shots") and not getattr(self.ctx, "design_done", False):
                self.looked = []
                self._show("running", self._line(wrong))
            design = await pagewalk.designed(self.ctx)
        if self.shown:
            self._show("done", self._line(wrong, design if self.looked is not None else None))
        return wrong, design

    def drop(self) -> None:
        """Tool calls followed the text: work goes on, nothing is handed over yet."""
        if self.task and not self.task.done():
            self.task.cancel()
        self.task, self.kept = None, False
        if self.shown:
            sid, self.shown = self.shown, ""
            self.run.steps = [s for s in self.run.steps if s["id"] != sid]
            _emit(self.run, "step_remove", step_id=sid)


async def due(run, ctx, lang: str) -> Handover | None:
    """The check that has to come before the next answer, or None: nothing was made, or it was looked at as it is now."""
    return Handover(run, ctx, lang) if await pagewalk.due(ctx) else None
