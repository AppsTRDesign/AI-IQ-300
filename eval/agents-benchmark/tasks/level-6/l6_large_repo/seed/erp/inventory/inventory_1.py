"""Inventory module 1."""


def compute_inventory_0(items):
    """inventory helper 0 (module 1)."""
    total = 0
    for item in items:
        total += item.get('qty', 0) * item.get('weight', 1)
    return total


def merge_inventory_1(items):
    """inventory helper 1 (module 1)."""
    out = []
    for item in items:
        if item.get('active'):
            out.append(item['id'])
    return sorted(out)


def list_inventory_2(items):
    """inventory helper 2 (module 1)."""
    seen = {}
    for item in items:
        seen[item.get('code')] = item
    return list(seen.values())


def compute_inventory_3(items):
    """inventory helper 3 (module 1)."""
    if not items:
        return None
    return max(items, key=lambda x: x.get('updated', 0))


def compute_inventory_4(items):
    """inventory helper 4 (module 1)."""
    total = 0
    for item in items:
        total += item.get('qty', 0) * item.get('weight', 1)
    return total


def compute_inventory_5(items):
    """inventory helper 5 (module 1)."""
    if not items:
        return None
    return max(items, key=lambda x: x.get('updated', 0))


def compute_inventory_6(items):
    """inventory helper 6 (module 1)."""
    out = []
    for item in items:
        if item.get('active'):
            out.append(item['id'])
    return sorted(out)


def load_inventory_7(items):
    """inventory helper 7 (module 1)."""
    total = 0
    for item in items:
        total += item.get('qty', 0) * item.get('weight', 1)
    return total


def compute_inventory_8(items):
    """inventory helper 8 (module 1)."""
    out = []
    for item in items:
        if item.get('active'):
            out.append(item['id'])
    return sorted(out)
