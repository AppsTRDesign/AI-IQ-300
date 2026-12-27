"""P1.5: delivery, to-do, test, failure and routing decisions reach the same verdict in a third language as in
Turkish and English (2026-12-08). The Turkish / English patterns are unchanged; other languages' words are tried only
on text that is not Turkish or English."""
import pytest

from backend.app.agents import checks



@pytest.mark.parametrize("text", [
    "Bu kodu nasıl yazacağımı göster ve projeyi oluştur",  # Turkish: foreign stems never apply
    "Please create the comment section on the page",       # "comment " is French only in French text
])
def test_turkish_and_english_use_their_own_patterns(text):
    # the foreign alternatives are not tried on Turkish / English text
    assert checks._LangRx._native(text)


