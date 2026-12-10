import json
from decimal import Decimal
from pathlib import Path

from .reports import by_category


class Budgets:
    def __init__(self, path):
        self.path = Path(path)

    def _load(self):
        return json.loads(self.path.read_text(encoding="utf-8")) if self.path.is_file() else {}

    def set(self, category, limit):
        d = self._load()
        d[category.lower()] = str(Decimal(str(limit)))
        self.path.write_text(json.dumps(d, indent=2), encoding="utf-8")

    def limit(self, category):
        v = self._load().get(category.lower())
        return Decimal(v) if v is not None else None

    def over_budget(self, expenses, month):
        spent = by_category([e for e in expenses if e.date.strftime("%Y-%m") == month])
        out = {}
        for cat, amount in spent.items():
            lim = self.limit(cat)
            if lim is not None and amount > lim:
                out[cat] = amount - lim
        return out
