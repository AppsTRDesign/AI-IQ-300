"""The subscription CLI agents the app can run (see base.CliAgent for the contract). Order = order on screen."""
from __future__ import annotations

from .agy import Agy
from .base import EFFORT_LEVELS, CliAgent
from .claude import Claude
from .codex import Codex

REGISTRY: dict[str, CliAgent] = {a.id: a for a in (Codex(), Claude(), Agy())}


def get(agent: str) -> CliAgent:
    return REGISTRY[agent]


__all__ = ["EFFORT_LEVELS", "REGISTRY", "CliAgent", "get"]
