from .storage import Storage


class Library:
    def __init__(self, storage=None):
        self.storage = storage or Storage()

    def borrow(self, book_id):
        book = self.storage.get(book_id)
        if book is None:
            raise KeyError(book_id)
        if book["borrowed"]:
            raise ValueError("already borrowed")
        self.storage.set_borrowed(book_id, True)

    def give_back(self, book_id):
        book = self.storage.get(book_id)
        if book is None:
            raise KeyError(book_id)
        self.storage.set_borrowed(book_id, False)

    def available(self):
        return [b for b in self.storage.all() if not b["borrowed"]]
