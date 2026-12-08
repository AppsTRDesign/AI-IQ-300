"""Files written outside the folder the request names are pointed out with their real place (night run 2026-12-08)."""
from backend.app.agents.checks import misplaced_note


def test_root_copies_are_named_with_the_requested_folder(tmp_path):
    for n in ("index.html", "app.js"):
        (tmp_path / n).write_text("x", encoding="utf-8")
    note = misplaced_note(tmp_path, ["todo/index.html", "todo/app.js", "todo/style.css"])
    assert "todo/index.html (it exists as index.html" in note and "todo/app.js (it exists as app.js" in note
    assert "style.css" not in note and "delete_file" in note


def test_nothing_to_say_without_copies(tmp_path):
    assert misplaced_note(tmp_path, ["todo/index.html", "*.pdf"]) == ""
    assert misplaced_note(None, ["todo/index.html"]) == ""
