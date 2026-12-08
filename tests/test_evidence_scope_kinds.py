"""A passing check goes STALE only when a file it may depend on changed after it (night run 2026-12-08)."""
from types import SimpleNamespace

from backend.app.agents import tooling
from backend.app.agents.evidence import Evidence, affects_checks

PYTEST_OK = "===== 3 passed in 0.12s ====="


def test_documents_and_media_do_not_affect_checks():
    assert not affects_checks("README.md") and not affects_checks("docs/report.PDF")
    assert not affects_checks("shots/home.png")
    assert affects_checks("app.py") and affects_checks("shop/style.css") and affects_checks("config.json")
    assert affects_checks("Makefile")


def test_a_readme_written_after_the_tests_keeps_them_passed():
    changed = ["stats.py"]
    ev = Evidence(changed=changed)
    c = ev.record("python -m pytest", True, PYTEST_OK, len(changed))
    changed += ["README.md", "notes/summary.txt"]
    assert ev.state_of(c, len(changed)) == "PASSED" and ev.overall(len(changed)) == "PASSED"
    changed.append("stats.py")
    assert ev.state_of(c, len(changed)) == "STALE"


def test_unknown_paths_keep_the_old_rule():
    ev = Evidence()
    c = ev.record("python -m pytest", True, PYTEST_OK, 1)
    assert ev.state_of(c, 2) == "STALE"


def test_a_browser_todo_stays_verified_after_a_document_is_written():
    changed = ["shop/index.html", "shop/app.js"]
    run = SimpleNamespace(evidence=Evidence(changed=changed),
                          todos=[{"content": "Try the cart in the browser", "status": "completed",
                                  "verify": "verified", "verified_at": len(changed)}])
    changed.append("README.md")
    assert tooling.todo_states(run, len(changed))[0]["state"] == "completed"
    changed.append("shop/app.js")
    # v1.0.0: the list shows only pending / in_progress / completed; a later change does not relabel the item
    assert tooling.todo_states(run, len(changed))[0]["state"] == "completed"
