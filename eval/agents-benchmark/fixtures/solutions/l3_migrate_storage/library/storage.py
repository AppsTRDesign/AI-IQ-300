"""Book storage (SQLite). The rest of the app only uses the Storage class below."""
import sqlite3
from pathlib import Path


class Storage:
    def __init__(self, path="library.db"):
        self.path = Path(path)
        with self._con() as c:
            c.execute("create table if not exists books (id integer primary key, title text, author text, "
                      "year integer, borrowed integer not null default 0)")

    def _con(self):
        c = sqlite3.connect(self.path)
        c.row_factory = sqlite3.Row
        return c

    @staticmethod
    def _row(r):
        return {"id": r["id"], "title": r["title"], "author": r["author"], "year": r["year"], "borrowed": bool(r["borrowed"])}

    def add(self, title, author, year, book_id=None):
        with self._con() as c:
            cur = c.execute("insert into books (id, title, author, year, borrowed) values (?, ?, ?, ?, 0)",
                            (book_id, title, author, year))
            return cur.lastrowid

    def get(self, book_id):
        with self._con() as c:
            r = c.execute("select * from books where id = ?", (book_id,)).fetchone()
        return self._row(r) if r else None

    def all(self):
        with self._con() as c:
            return [self._row(r) for r in c.execute("select * from books order by id")]

    def by_author(self, author):
        return [b for b in self.all() if b["author"].lower() == author.lower()]

    def set_borrowed(self, book_id, borrowed):
        with self._con() as c:
            return c.execute("update books set borrowed = ? where id = ?", (int(bool(borrowed)), book_id)).rowcount > 0

    def delete(self, book_id):
        with self._con() as c:
            return c.execute("delete from books where id = ?", (book_id,)).rowcount > 0

    def upsert(self, book):
        with self._con() as c:
            c.execute("insert or replace into books (id, title, author, year, borrowed) values (?, ?, ?, ?, ?)",
                      (book["id"], book["title"], book["author"], book["year"], int(bool(book["borrowed"]))))
