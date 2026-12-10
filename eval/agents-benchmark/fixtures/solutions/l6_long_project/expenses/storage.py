import datetime
import json
from decimal import Decimal
from pathlib import Path

from .models import Expense


class Store:
    def __init__(self, path):
        self.path = Path(path)

    def _load(self):
        if not self.path.is_file():
            return []
        rows = json.loads(self.path.read_text(encoding="utf-8"))
        return [Expense(r["id"], datetime.date.fromisoformat(r["date"]), Decimal(r["amount"]), r["category"], r.get("note", ""))
                for r in rows]

    def _save(self, items):
        rows = [{"id": e.id, "date": e.date.isoformat(), "amount": str(e.amount), "category": e.category, "note": e.note}
                for e in items]
        self.path.write_text(json.dumps(rows, ensure_ascii=False, indent=2), encoding="utf-8")

    def _next_id(self, items):
        meta = self.path.with_suffix(".seq")
        last = int(meta.read_text()) if meta.is_file() else 0
        nxt = max([last] + [e.id for e in items]) + 1
        meta.write_text(str(nxt))
        return nxt

    def add(self, date, amount, category, note=""):
        items = self._load()
        e = Expense(self._next_id(items), date, Decimal(str(amount)), category, note)
        items.append(e)
        self._save(items)
        return e

    def all(self):
        return sorted(self._load(), key=lambda e: (e.date, e.id))

    def get(self, eid):
        return next((e for e in self._load() if e.id == eid), None)

    def delete(self, eid):
        items = self._load()
        kept = [e for e in items if e.id != eid]
        if len(kept) == len(items):
            return False
        self._save(kept)
        return True
