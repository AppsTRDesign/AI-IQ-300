# Search results skip and repeat products

Reported by the shop team:

> We have 25 mugs. With 10 per page, page 2 of the "mug" search starts with the last mug of page 1, so one mug is
> shown twice and one is never shown. The page counter says "page 2 of 2", but there are 25 results, so the last
> five are on a page the site thinks does not exist, and the "next" button is missing on page 2.

Expected: every result appears exactly once across the pages, the page count covers all results, and "next" is shown
whenever a later page exists. The rules are in the docstring of `catalog/pages.py`.
