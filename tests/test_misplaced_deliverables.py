"""Files written outside the folder the request names are pointed out with their real place (night run 2026-12-08).
A path the model wrote in its own answer is no requested place, and a real file is never called missing (2026-12-09)."""
import os
import time

from backend.app import workspace
from backend.app.agents.checks import fix_claimed_names

TODO_REQ = "todo/ klasöründe index.html, style.css ve app.js dosyalarını yaz"


REQ = "bu pc'de tüm donanım ve yetenekleri pdf olarak raporla"


def test_dot_folder_is_only_a_second_look(tmp_path):
    started = time.time()
    (tmp_path / ".cache").mkdir()
    (tmp_path / ".cache" / "old.pdf").write_bytes(b"%PDF")
    (tmp_path / "rapor.pdf").write_bytes(b"%PDF")
    assert workspace.files_since(tmp_path, (".pdf",), started - 2) == ["rapor.pdf"]


def test_wrong_folder_in_answer_is_a_link_fix_not_a_missing_file(tmp_path):
    (tmp_path / "PC_Raporu.pdf").write_bytes(b"%PDF-1.4")
    answer = "Hazır: .doc-sources/PC_Raporu.pdf"
    assert fix_claimed_names(answer, tmp_path) == "Hazır: PC_Raporu.pdf"


def test_old_file_outside_the_task_is_not_proof(tmp_path):
    p = tmp_path / ".doc-sources"
    p.mkdir()
    f = p / "eski.pdf"
    f.write_bytes(b"%PDF")
    os.utime(f, (1, 1))
    assert workspace.files_since(tmp_path, (".pdf",), time.time() - 2) == []
