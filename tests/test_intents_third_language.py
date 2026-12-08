"""P1.5: delivery, to-do, test, failure and routing decisions reach the same verdict in a third language as in
Turkish and English (2026-12-08). The Turkish / English patterns are unchanged; other languages' words are tried only
on text that is not Turkish or English."""
import pytest

from backend.app.agents import checks
from backend.app.agents.checks import (ADMITS_FAILURE, ASKS_CALC, ASKS_TESTS, DELIVER_VERB, DELIVERABLES, FILE_EDIT_ASK,
                                       FILE_REF, HOWTO, TODO_ASK, admits_failure)


def kinds(text):
    return [kind for rx, _e, kind in DELIVERABLES if rx.search(text)]


@pytest.mark.parametrize("text", [
    "Bilgisayarımın donanımını PDF rapor olarak oluştur",
    "Create a PDF report of my computer's hardware",
    "Erstelle einen PDF-Bericht über die Hardware meines Computers",
    "Crea un informe PDF del hardware de mi ordenador",
    "Crée un rapport PDF sur le matériel de mon ordinateur",
])
def test_delivery_request_in_every_language(text):
    assert DELIVER_VERB.search(text)
    assert "pdf" in kinds(text)
    assert not HOWTO.search(text)


@pytest.mark.parametrize("text,kind", [
    ("Erstelle eine Tabellenkalkulation mit den Ausgaben", "xlsx"),
    ("Prepara una hoja de cálculo con los gastos", "xlsx"),
    ("Erstelle eine Präsentation über Solarenergie", "pptx"),
    ("Prépare une présentation sur l'énergie solaire", "pptx"),
])
def test_document_kinds_in_a_third_language(text, kind):
    assert DELIVER_VERB.search(text) and kind in kinds(text)


@pytest.mark.parametrize("text", [
    "Yapılacaklar listesi kullanarak bir web sitesi yap",
    "Use a to-do list and build a website",
    "Baue eine Website, Schritt für Schritt",
    "Construye un sitio web paso a paso",
])
def test_todo_request(text):
    assert TODO_ASK.search(text)


@pytest.mark.parametrize("text", [
    "Sonra testleri çalıştır",
    "Then run the tests and show they pass",
    "Führe die Tests aus und zeige das Ergebnis",
    "Luego ejecuta las pruebas",
    "Ensuite lance les tests",
])
def test_tests_request(text):
    assert ASKS_TESTS.search(text)


@pytest.mark.parametrize("text", [
    "İki tarih arasında kaç gün var hesapla",
    "Calculate how many days are between the two dates",
    "Berechne die Tage zwischen den beiden Daten",
    "Calcula cuántos días hay entre las dos fechas",
])
def test_calc_request(text):
    assert ASKS_CALC.search(text)


@pytest.mark.parametrize("text", [
    "PDF nasıl oluşturulur?",
    "How do I create a PDF?",
    "Wie kann ich eine PDF erstellen?",
    "¿Cómo creo un PDF?",
    "Comment créer un PDF ?",
])
def test_howto_is_not_a_delivery(text):
    assert HOWTO.search(text)


@pytest.mark.parametrize("text", [
    "rapor.md dosyasına bir bölüm ekle",
    "Add a section to the file notes.md",
    "Füge der Datei einen Abschnitt hinzu",
    "Añade una sección al archivo",
])
def test_file_edit_request(text):
    assert FILE_EDIT_ASK.search(text) and FILE_REF.search(text)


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


def test_every_new_intent_has_the_same_languages():
    langs = set(checks.INTENTS["work"])
    for intent in ("deliver", "todo", "tests", "failure", "howto", "calc", "file_word", "sheet_file", "slides_file",
                   "change_claim"):
        assert set(checks.INTENTS[intent]) >= langs - {"tr", "en"}, intent


def test_english_comment_is_not_howto():
    assert not HOWTO.search("Add a comment section to the blog page")
    assert not ADMITS_FAILURE.search("All 12 tests passed and the page works.")

@pytest.mark.parametrize("text", [
    "Güncelledim, dosya hazır.",
    "I have updated the file.",
    "Ich habe die Datei aktualisiert und gespeichert.",
    "He actualizado el archivo con los cambios.",
    "J'ai modifié le fichier comme demandé.",
    "Я обновил файл и сохранил изменения.",
    "我已更新了文件。",
])
def test_change_claim_in_every_language(text):
    # an answer saying "I changed it" while no tool ran is caught in any language (the rest of P1.5)
    assert checks.CHANGE_CLAIM.search(text)


@pytest.mark.parametrize("text", [
    "Dosyayı okuyunca şunu gördüm: fiyat 25.",
    "The file says the price is 25.",
    "Die Datei enthält den Preis 25.",
])
def test_plain_answer_is_not_a_change_claim(text):
    assert not checks.CHANGE_CLAIM.search(text)
