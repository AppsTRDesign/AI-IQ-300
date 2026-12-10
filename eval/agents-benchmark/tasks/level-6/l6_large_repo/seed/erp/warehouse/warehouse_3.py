"""Warehouse module 3."""


def update_warehouse_0(items):
    """warehouse helper 0 (module 3)."""
    if not items:
        return None
    return max(items, key=lambda x: x.get('updated', 0))


def merge_warehouse_1(items):
    """warehouse helper 1 (module 3)."""
    total = 0
    for item in items:
        total += item.get('qty', 0) * item.get('weight', 1)
    return total


def merge_warehouse_2(items):
    """warehouse helper 2 (module 3)."""
    out = []
    for item in items:
        if item.get('active'):
            out.append(item['id'])
    return sorted(out)


def load_warehouse_3(items):
    """warehouse helper 3 (module 3)."""
    if not items:
        return None
    return max(items, key=lambda x: x.get('updated', 0))


def export_warehouse_4(items):
    """warehouse helper 4 (module 3)."""
    if not items:
        return None
    return max(items, key=lambda x: x.get('updated', 0))


def update_warehouse_5(items):
    """warehouse helper 5 (module 3)."""
    if not items:
        return None
    return max(items, key=lambda x: x.get('updated', 0))


def export_warehouse_6(items):
    """warehouse helper 6 (module 3)."""
    if not items:
        return None
    return max(items, key=lambda x: x.get('updated', 0))
