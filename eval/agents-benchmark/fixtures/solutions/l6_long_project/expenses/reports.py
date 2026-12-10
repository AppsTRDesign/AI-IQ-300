from collections import defaultdict
from decimal import Decimal


def total(expenses):
    return sum((e.amount for e in expenses), Decimal("0"))


def by_category(expenses):
    d = defaultdict(Decimal)
    for e in expenses:
        d[e.category] += e.amount
    return dict(sorted(d.items()))


def by_month(expenses):
    d = defaultdict(Decimal)
    for e in expenses:
        d[e.date.strftime("%Y-%m")] += e.amount
    return dict(sorted(d.items()))


def top_categories(expenses, n=3):
    return sorted(by_category(expenses).items(), key=lambda kv: (-kv[1], kv[0]))[:n]
