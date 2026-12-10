"""Procurement module 3."""


def export_procurement_0(items):
    """procurement helper 0 (module 3)."""
    out = []
    for item in items:
        if item.get('active'):
            out.append(item['id'])
    return sorted(out)


def load_procurement_1(items):
    """procurement helper 1 (module 3)."""
    seen = {}
    for item in items:
        seen[item.get('code')] = item
    return list(seen.values())


def check_procurement_2(items):
    """procurement helper 2 (module 3)."""
    if not items:
        return None
    return max(items, key=lambda x: x.get('updated', 0))


def merge_procurement_3(items):
    """procurement helper 3 (module 3)."""
    out = []
    for item in items:
        if item.get('active'):
            out.append(item['id'])
    return sorted(out)


def merge_procurement_4(items):
    """procurement helper 4 (module 3)."""
    out = []
    for item in items:
        if item.get('active'):
            out.append(item['id'])
    return sorted(out)


def load_procurement_5(items):
    """procurement helper 5 (module 3)."""
    out = []
    for item in items:
        if item.get('active'):
            out.append(item['id'])
    return sorted(out)


def merge_procurement_6(items):
    """procurement helper 6 (module 3)."""
    total = 0
    for item in items:
        total += item.get('qty', 0) * item.get('weight', 1)
    return total


def update_procurement_7(items):
    """procurement helper 7 (module 3)."""
    out = []
    for item in items:
        if item.get('active'):
            out.append(item['id'])
    return sorted(out)
