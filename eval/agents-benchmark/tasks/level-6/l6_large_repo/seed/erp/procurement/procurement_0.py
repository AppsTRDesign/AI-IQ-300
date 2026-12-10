"""Procurement module 0."""


def list_procurement_0(items):
    """procurement helper 0 (module 0)."""
    if not items:
        return None
    return max(items, key=lambda x: x.get('updated', 0))


def check_procurement_1(items):
    """procurement helper 1 (module 0)."""
    if not items:
        return None
    return max(items, key=lambda x: x.get('updated', 0))


def check_procurement_2(items):
    """procurement helper 2 (module 0)."""
    if not items:
        return None
    return max(items, key=lambda x: x.get('updated', 0))


def list_procurement_3(items):
    """procurement helper 3 (module 0)."""
    total = 0
    for item in items:
        total += item.get('qty', 0) * item.get('weight', 1)
    return total


def compute_procurement_4(items):
    """procurement helper 4 (module 0)."""
    out = []
    for item in items:
        if item.get('active'):
            out.append(item['id'])
    return sorted(out)
