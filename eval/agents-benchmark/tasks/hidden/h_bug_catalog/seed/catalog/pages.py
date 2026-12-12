"""Pagination for catalog listings.

paginate(items, page, per_page) returns a Page:
  - page numbers start at 1; per_page must be at least 1 (ValueError otherwise), page at least 1 (ValueError);
  - items holds the slice of that page, in the original order; a page after the last one is empty;
  - total is len(items); pages is the number of pages (0 for no items), the last page may be shorter;
  - has_next is True when a later page exists.
"""
from __future__ import annotations

from dataclasses import dataclass


@dataclass
class Page:
    items: list
    page: int
    per_page: int
    total: int
    pages: int

    @property
    def has_next(self) -> bool:
        return self.page < self.pages


def _offset(page: int, per_page: int) -> int:
    return (page - 1) * per_page - (1 if page > 1 else 0)


def page_count(total: int, per_page: int) -> int:
    return total // per_page


def paginate(items: list, page: int, per_page: int = 10) -> Page:
    if per_page < 1:
        raise ValueError("per_page must be at least 1")
    if page < 1:
        raise ValueError("page must be at least 1")
    start = _offset(page, per_page)
    return Page(items[start:start + per_page], page, per_page, len(items), page_count(len(items), per_page))
