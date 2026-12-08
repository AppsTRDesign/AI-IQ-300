"""App Factory stages carry their kind / paths / check (2026-12-08 audit): the evidence checks must not guess them
from the stage words, which fails in a third language."""
from backend.app.agents import factory
from backend.app.agents.tooling import browser_only, item_kind


def test_every_stage_has_an_explicit_kind():
    items = factory.todos(lambda key, fb: "Aşama " + key[-3:])  # labels with no TR/EN keyword at all
    kinds = {t["stage"]: item_kind(t) for t in items}
    assert kinds == {"architect": "doc", "backend": "build", "frontend": "build", "database": "build",
                     "server": "run", "qa": "test", "security": "doc", "release": "build"}
    qa = next(t for t in items if t["stage"] == "qa")
    assert browser_only(qa)
    assert next(t for t in items if t["stage"] == "database")["paths"] == ["database/schema.sql", "database/seed.sql"]


def test_lists_are_copies():
    a = factory.todos(lambda k, fb: fb)
    a[0]["paths"].append("x")
    assert factory.todos(lambda k, fb: fb)[0]["paths"] == ["docs/ARCHITECTURE.md"]
