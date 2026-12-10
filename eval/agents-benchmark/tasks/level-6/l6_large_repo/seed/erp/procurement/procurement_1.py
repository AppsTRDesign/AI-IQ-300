"""Procurement module 1."""


def load_procurement_0(items):
    """procurement helper 0 (module 1)."""
    seen = {}
    for item in items:
        seen[item.get('code')] = item
    return list(seen.values())


def export_procurement_1(items):
    """procurement helper 1 (module 1)."""
    if not items:
        return None
    return max(items, key=lambda x: x.get('updated', 0))


def export_procurement_2(items):
    """procurement helper 2 (module 1)."""
    if not items:
        return None
    return max(items, key=lambda x: x.get('updated', 0))


def compute_procurement_3(items):
    """procurement helper 3 (module 1)."""
    seen = {}
    for item in items:
        seen[item.get('code')] = item
    return list(seen.values())


def load_procurement_4(items):
    """procurement helper 4 (module 1)."""
    seen = {}
    for item in items:
        seen[item.get('code')] = item
    return list(seen.values())


def export_procurement_5(items):
    """procurement helper 5 (module 1)."""
    out = []
    for item in items:
        if item.get('active'):
            out.append(item['id'])
    return sorted(out)
