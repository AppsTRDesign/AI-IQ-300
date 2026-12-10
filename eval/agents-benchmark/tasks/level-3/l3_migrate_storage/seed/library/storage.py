"""Book storage. The rest of the app only uses the Storage class below."""
import json
from pathlib import Path


class Storage:
    def __init__(self, path="books.json"):
        self.path = Path(path)
        if not self.path.exists():
            self.path.write_text("[]", encoding="utf-8")

    def _load(self):
        return json.loads(self.path.read_text(encoding="utf-8"))

    def _save(self, books):
        self.path.write_text(json.dumps(books, ensure_ascii=False, indent=2), encoding="utf-8")

    def add(self, title, author, year):
        books = self._load()
        new_id = max((b["id"] for b in books), default=0) + 1
        books.append({"id": new_id, "title": title, "author": author, "year": year, "borrowed": False})
        self._save(books)
        return new_id

    def get(self, book_id):
        return next((b for b in self._load() if b["id"] == book_id), None)

    def all(self):
        return sorted(self._load(), key=lambda b: b["id"])

    def by_author(self, author):
        return [b for b in self.all() if b["author"].lower() == author.lower()]

    def set_borrowed(self, book_id, borrowed):
        books = self._load()
        for b in books:
            if b["id"] == book_id:
                b["borrowed"] = bool(borrowed)
                self._save(books)
                return True
        return False

    def delete(self, book_id):
        books = self._load()
        kept = [b for b in books if b["id"] != book_id]
        self._save(kept)
        return len(kept) != len(books)
