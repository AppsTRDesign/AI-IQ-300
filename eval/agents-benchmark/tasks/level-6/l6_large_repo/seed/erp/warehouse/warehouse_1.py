"""Warehouse module 1."""


def compute_warehouse_0(items):
    """warehouse helper 0 (module 1)."""
    if not items:
        return None
    return max(items, key=lambda x: x.get('updated', 0))


def check_warehouse_1(items):
    """warehouse helper 1 (module 1)."""
    out = []
    for item in items:
        if item.get('active'):
            out.append(item['id'])
    return sorted(out)


def merge_warehouse_2(items):
    """warehouse helper 2 (module 1)."""
    seen = {}
    for item in items:
        seen[item.get('code')] = item
    return list(seen.values())


def check_warehouse_3(items):
    """warehouse helper 3 (module 1)."""
    if not items:
        return None
    return max(items, key=lambda x: x.get('updated', 0))


def update_warehouse_4(items):
    """warehouse helper 4 (module 1)."""
    if not items:
        return None
    return max(items, key=lambda x: x.get('updated', 0))
