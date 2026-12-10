"""Files written outside the folder the request names are pointed out with their real place (night run 2026-12-08).
A path the model wrote in its own answer is no requested place, and a real file is never called missing (2026-12-09)."""
import os
import time

from backend.app import workspace
from backend.app.agents.checks import fix_claimed_names, misplaced_note, missing_deliverables

TODO_REQ = "todo/ klasöründe index.html, style.css ve app.js dosyalarını yaz"


def test_root_copies_are_named_with_the_requested_folder(tmp_path):
    for n in ("index.html", "app.js"):
        (tmp_path / n).write_text("x", encoding="utf-8")
    note = misplaced_note(tmp_path, ["todo/index.html", "todo/app.js", "todo/style.css"], TODO_REQ)
    assert "todo/index.html (it exists as index.html" in note and "todo/app.js (it exists as app.js" in note
    assert "style.css" not in note and "delete_file" in note


def test_nothing_to_say_without_copies(tmp_path):
    assert misplaced_note(tmp_path, ["todo/index.html", "*.pdf"], TODO_REQ) == ""
    assert misplaced_note(None, ["todo/index.html"], TODO_REQ) == ""


def test_answer_paths_are_no_requested_place(tmp_path):
    (tmp_path / "PC_Raporu.pdf").write_bytes(b"%PDF-1.4")
    assert misplaced_note(tmp_path, [".doc-sources/PC_Raporu.pdf"], "bu pc'nin donanımını pdf olarak raporla") == ""


REQ = "bu pc'de tüm donanım ve yetenekleri pdf olarak raporla"


def test_source_name_is_not_a_pdf_claim(tmp_path):
    """make_doc's source `.doc-sources/X.pdf.partial.md` named in the answer is no claim of `.doc-sources/X.pdf`."""
    started = time.time()
    (tmp_path / ".doc-sources").mkdir()
    (tmp_path / ".doc-sources" / "PC_Raporu.pdf.partial.md").write_text("x", encoding="utf-8")
    (tmp_path / "PC_Raporu.pdf").write_bytes(b"%PDF-1.4")
    answer = "Rapor hazır: PC_Raporu.pdf (kaynak: `.doc-sources/PC_Raporu.pdf.partial.md`)."
    assert missing_deliverables(REQ, answer, tmp_path, started) == []


def test_pdf_in_a_dot_folder_counts_as_made(tmp_path):
    started = time.time()
    (tmp_path / ".doc-sources").mkdir()
    (tmp_path / ".doc-sources" / "PC_Raporu.pdf").write_bytes(b"%PDF-1.4")
    assert workspace.files_since(tmp_path, (".pdf",), started - 2) == [".doc-sources/PC_Raporu.pdf"]
    assert missing_deliverables(REQ, "Dosya: .doc-sources/PC_Raporu.pdf", tmp_path, started) == []


def test_dot_folder_is_only_a_second_look(tmp_path):
    started = time.time()
    (tmp_path / ".cache").mkdir()
    (tmp_path / ".cache" / "old.pdf").write_bytes(b"%PDF")
    (tmp_path / "rapor.pdf").write_bytes(b"%PDF")
    assert workspace.files_since(tmp_path, (".pdf",), started - 2) == ["rapor.pdf"]


def test_wrong_folder_in_answer_is_a_link_fix_not_a_missing_file(tmp_path):
    started = time.time()
    (tmp_path / "PC_Raporu.pdf").write_bytes(b"%PDF-1.4")
    answer = "Hazır: .doc-sources/PC_Raporu.pdf"
    assert missing_deliverables(REQ, answer, tmp_path, started) == []
    assert fix_claimed_names(answer, tmp_path) == "Hazır: PC_Raporu.pdf"


def test_a_truly_missing_file_is_still_reported(tmp_path):
    started = time.time()
    assert missing_deliverables(REQ, "Hazır: rapor.pdf", tmp_path, started) == ["*.pdf", "rapor.pdf"]


def test_old_file_outside_the_task_is_not_proof(tmp_path):
    p = tmp_path / ".doc-sources"
    p.mkdir()
    f = p / "eski.pdf"
    f.write_bytes(b"%PDF")
    os.utime(f, (1, 1))
    assert workspace.files_since(tmp_path, (".pdf",), time.time() - 2) == []
