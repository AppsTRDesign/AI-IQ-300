"""P1.5: delivery, to-do, test, failure and routing decisions reach the same verdict in a third language as in
Turkish and English (2026-12-08). The Turkish / English patterns are unchanged; other languages' words are tried only
on text that is not Turkish or English."""
import pytest

from backend.app.agents import checks
from backend.app.agents.checks import admits_failure



@pytest.mark.parametrize("text,failed", [
    ("PDF oluşturulamadı, kütüphane eksik.", True),
    ("The PDF could not be created.", True),
    ("Die PDF konnte nicht erstellt werden.", True),
    ("No se pudo crear el PDF.", True),
    ("La création du PDF a échoué.", True),
    ("PDF hazır: rapor.pdf", False),
    ("Das PDF ist fertig: bericht.pdf", False),
    ("El PDF está listo: informe.pdf", False),
])
def test_failure_admission(text, failed):
    assert admits_failure(text) is failed


@pytest.mark.parametrize("text", [
    "Bu kodu nasıl yazacağımı göster ve projeyi oluştur",  # Turkish: foreign stems never apply
    "Please create the comment section on the page",       # "comment " is French only in French text
])
def test_turkish_and_english_use_their_own_patterns(text):
    # the foreign alternatives are not tried on Turkish / English text
    assert checks._LangRx._native(text)


