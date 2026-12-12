"""Search over product dicts {"sku", "name", "price"}: case-insensitive substring match on the name, results sorted by
price ascending (ties by sku), then paginated."""
from __future__ import annotations

from .pages import Page, paginate


def search(products: list[dict], query: str, page: int = 1, per_page: int = 10) -> Page:
    q = query.strip().lower()
    hits = [p for p in products if q in p["name"].lower()]
    hits.sort(key=lambda p: (p["price"], p["sku"]))
    return paginate(hits, page, per_page)
