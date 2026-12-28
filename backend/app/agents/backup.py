"""The backup model of Settings > Models takes a whole chat over (2026-12-28).

Between the models of the providers a task changes its model inside one loop (orchestrator). A subscription program (Codex CLI, Claude
Code, Antigravity CLI) runs its own loop: when it is the backup, or when it is the one that cannot go on, the running task ends, says
who goes on, and the chat gets its next task from the app with the backup model, which reads the chat, the files and the to-do list.
"""
from __future__ import annotations

import time

from ..llm import router
from ..llm.providers import ProviderError

# What another model cures; a wrong request, a stop or a used-up task budget is no such reason
CURED = {"quota", "payment", "plan_required", "model_down", "model_closed", "auth", "unavailable", "overloaded", "rate_limit", "server",
         "bad_gateway", "timeout", "stalled", "refused", "takes_over", "cli_error"}


class TakesOver(ProviderError):
    """The next model is a program: raised where the loop would have changed its model."""

    def __init__(self, model: str):
        super().__init__("takes_over", model)


def last_error(e: Exception) -> str:
    """What stopped the model, not the signal that somebody takes over."""
    seen = e
    while isinstance(seen, TakesOver) and seen.__context__ is not None:
        seen = seen.__context__
    return "" if isinstance(seen, TakesOver) else str(seen)


def take_over(run, opts: dict, model: str, why: str, lang: str, e: ProviderError | None = None) -> str:
    """Plans the chat's next task with the backup model; the sentence for the chat, or "" when there is no backup for this."""
    from . import quota_resume
    from .checks import ui_text
    if e is not None and e.code not in CURED or run.cancel.is_set():
        return ""
    been = list(opts.get("_handed") or [])
    alt = router.fallback()
    if not alt or alt == model or alt in been or not router.availability(alt)[0]:
        return ""
    if e is not None and not isinstance(e, TakesOver) and not router.is_program(alt):
        return ""  # the loop has already tried it
    name = lambda m: m.partition(":")[2] or m.partition(":")[0]  # noqa: E731
    quota_resume.schedule(run.session["id"], time.time() - quota_resume.MARGIN, {**opts, "model": alt}, run.todos if run.factory else None, lang, name(model),
                          note="ai_backup_goes_on", _handed=[*been, model])
    from .orchestrator import _picker_follows
    _picker_follows(model, alt)
    return ui_text(lang, "ai_backup_said", model=name(model), to=name(alt), why=" ".join(why.split())[:300] or "-")
