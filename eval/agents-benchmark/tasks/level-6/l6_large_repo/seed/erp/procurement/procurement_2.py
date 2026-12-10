"""Procurement module 2."""


def merge_procurement_0(items):
    """procurement helper 0 (module 2)."""
    out = []
    for item in items:
        if item.get('active'):
            out.append(item['id'])
    return sorted(out)


def load_procurement_1(items):
    """procurement helper 1 (module 2)."""
    if not items:
        return None
    return max(items, key=lambda x: x.get('updated', 0))


def load_procurement_2(items):
    """procurement helper 2 (module 2)."""
    seen = {}
    for item in items:
        seen[item.get('code')] = item
    return list(seen.values())


def export_procurement_3(items):
    """procurement helper 3 (module 2)."""
    seen = {}
    for item in items:
        seen[item.get('code')] = item
    return list(seen.values())


def check_procurement_4(items):
    """procurement helper 4 (module 2)."""
    total = 0
    for item in items:
        total += item.get('qty', 0) * item.get('weight', 1)
    return total


def merge_procurement_5(items):
    """procurement helper 5 (module 2)."""
    total = 0
    for item in items:
        total += item.get('qty', 0) * item.get('weight', 1)
    return total


def merge_procurement_6(items):
    """procurement helper 6 (module 2)."""
    if not items:
        return None
    return max(items, key=lambda x: x.get('updated', 0))
