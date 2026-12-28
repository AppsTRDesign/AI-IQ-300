"""The plan quota and account of the subscription programs (2026-12-28: Codex went on showing 28 % of an older run)."""
import asyncio

from app import external_agents as ext
from app.cli_agents.codex import _who, server_quota


def test_windows_go_by_their_length():
    got = server_quota({"rateLimits": {"primary": {"usedPercent": 12, "windowDurationMins": 10080, "resetsAt": 5}, "secondary": None}})
    assert got == {"quota_week": 12.0, "reset_week": 5}
    both = {"primary": {"usedPercent": 0, "windowDurationMins": 300, "resetsAt": 1}, "secondary": {"usedPercent": 3, "windowDurationMins": 10080, "resetsAt": 2}}
    assert server_quota({"rateLimits": {}, "rateLimitsByLimitId": {"codex": both}}) == {"quota_5h": 0.0, "reset_5h": 1, "quota_week": 3.0, "reset_week": 2}
    assert _who({"account": {"type": "chatgpt", "email": "a@b.c", "planType": "plus"}}) == {"account": "a@b.c", "tier": "plus"} and _who({}) == {}


def test_another_account_starts_anew_and_a_failure_is_said(monkeypatch):
    answers = {"codex": {"quota_5h": 0.0, "account": "new@x.y", "tier": "plus"}, "claude": RuntimeError("broken")}

    class Program:
        quota_costs_request = False

        def __init__(self, a):
            self.a = a

        async def quota(self, *_):
            if isinstance(x := answers[self.a], Exception):
                raise x
            return dict(x)
    monkeypatch.setattr(ext, "REGISTRY", {a: Program(a) for a in answers})
    monkeypatch.setattr(ext, "listed", lambda a, row=None: True)
    ext.plan_note("codex", quota_week=28.0, reset_week=9e9, account="old@x.y")
    ext.plan_note("claude", quota_week=40.0)
    at = ext.plan_load()["claude"]["at"]
    got = asyncio.run(ext.sync_quota(claude=True))
    assert got["codex"]["quota_5h"] == 0 and "quota_week" not in got["codex"] and got["codex"]["account"] == "new@x.y"
    assert got["claude"]["failed"] and got["claude"]["quota_week"] == 40 and got["claude"]["at"] == at
