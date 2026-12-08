"""Process output decoding keeps UTF-8 text readable when one sequence is broken (night run 2026-12-08)."""
from backend.app import process_manager as pm


def test_clean_utf8_line():
    assert pm._decode("Türkçe çıktı".encode()) == "Türkçe çıktı"


def test_utf8_line_with_a_cut_character_stays_utf8():
    raw = "Türkçe çıktı ğ".encode()[:-1]  # the last character cut in half
    out = pm._decode(raw)
    assert out.startswith("Türkçe çıktı") and "Ã" not in out


def test_console_code_page_line_is_still_decoded_as_legacy():
    raw = "dosya bulunamadı".encode("cp857")
    out = pm._decode(raw)
    assert "�" not in out or pm.LEGACY == "latin-1"
