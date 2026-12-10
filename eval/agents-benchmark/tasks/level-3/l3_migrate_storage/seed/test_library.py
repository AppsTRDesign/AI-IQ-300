import pytest

from library.service import Library
from library.storage import Storage


@pytest.fixture
def lib(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    return Library(Storage())


def test_add_and_get(lib):
    bid = lib.storage.add("Saatleri Ayarlama Enstitüsü", "Ahmet Hamdi Tanpınar", 1961)
    assert lib.storage.get(bid)["title"] == "Saatleri Ayarlama Enstitüsü"


def test_borrow_flow(lib):
    bid = lib.storage.add("A", "B", 2000)
    lib.borrow(bid)
    assert lib.available() == []
    with pytest.raises(ValueError):
        lib.borrow(bid)
    lib.give_back(bid)
    assert len(lib.available()) == 1
