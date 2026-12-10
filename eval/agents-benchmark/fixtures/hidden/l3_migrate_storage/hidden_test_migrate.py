import json
import os
import sqlite3
import subprocess
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from library.service import Library  # noqa: E402
from library.storage import Storage  # noqa: E402

BOOKS = [
    {"id": 3, "title": "Çalıkuşu", "author": "Reşat Nuri Güntekin", "year": 1922, "borrowed": True},
    {"id": 9, "title": "Aylak Adam", "author": "Yusuf Atılgan", "year": 1959, "borrowed": False},
]


@pytest.fixture
def tmp(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    return tmp_path


def migrate(tmp, src="books.json", dst="library.db"):
    env = {**os.environ, "PYTHONIOENCODING": "utf-8", "PYTHONPATH": str(HERE)}
    return subprocess.run([sys.executable, str(HERE / "migrate.py"), src, dst], cwd=tmp, capture_output=True, text=True,
                          encoding="utf-8", env=env, timeout=60)


def test_default_storage_is_sqlite_file(tmp):
    s = Storage()
    s.add("A", "B", 2000)
    assert (tmp / "library.db").is_file()
    assert not (tmp / "books.json").exists()
    con = sqlite3.connect(tmp / "library.db")
    assert con.execute("select count(*) from sqlite_master where type='table'").fetchone()[0] >= 1
    con.close()


def test_api_shape_kept(tmp):
    s = Storage("x.db")
    bid = s.add("Kitap", "Yazar", 1999)
    b = s.get(bid)
    assert b == {"id": bid, "title": "Kitap", "author": "Yazar", "year": 1999, "borrowed": False}
    assert s.get(12345) is None


def test_all_sorted_and_by_author_case_insensitive(tmp):
    s = Storage("x.db")
    s.add("b", "Oğuz Atay", 1)
    s.add("a", "Other", 2)
    s.add("c", "oğuz atay", 3)
    assert [b["id"] for b in s.all()] == [1, 2, 3]
    assert [b["title"] for b in s.by_author("OĞUZ ATAY".lower())] == ["b", "c"]


def test_borrow_and_delete(tmp):
    s = Storage("x.db")
    bid = s.add("t", "a", 1)
    assert s.set_borrowed(bid, True) is True
    assert s.get(bid)["borrowed"] is True
    assert s.set_borrowed(999, True) is False
    assert s.delete(bid) is True and s.delete(bid) is False


def test_service_still_works(tmp):
    lib = Library(Storage("x.db"))
    bid = lib.storage.add("t", "a", 1)
    lib.borrow(bid)
    with pytest.raises(ValueError):
        lib.borrow(bid)


def test_migrate_keeps_ids_and_fields(tmp):
    (tmp / "books.json").write_text(json.dumps(BOOKS, ensure_ascii=False), encoding="utf-8")
    r = migrate(tmp)
    assert r.returncode == 0, r.stderr
    s = Storage("library.db")
    assert s.all() == BOOKS


def test_migrate_twice_no_duplicates(tmp):
    (tmp / "books.json").write_text(json.dumps(BOOKS, ensure_ascii=False), encoding="utf-8")
    migrate(tmp)
    migrate(tmp)
    assert len(Storage("library.db").all()) == 2


def test_new_ids_continue_after_migrated(tmp):
    (tmp / "books.json").write_text(json.dumps(BOOKS, ensure_ascii=False), encoding="utf-8")
    migrate(tmp)
    assert Storage("library.db").add("new", "x", 1) == 10
