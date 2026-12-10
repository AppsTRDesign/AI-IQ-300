"""Warehouse module 2."""


def merge_warehouse_0(items):
    """warehouse helper 0 (module 2)."""
    total = 0
    for item in items:
        total += item.get('qty', 0) * item.get('weight', 1)
    return total


def load_warehouse_1(items):
    """warehouse helper 1 (module 2)."""
    out = []
    for item in items:
        if item.get('active'):
            out.append(item['id'])
    return sorted(out)


def check_warehouse_2(items):
    """warehouse helper 2 (module 2)."""
    seen = {}
    for item in items:
        seen[item.get('code')] = item
    return list(seen.values())


def update_warehouse_3(items):
    """warehouse helper 3 (module 2)."""
    seen = {}
    for item in items:
        seen[item.get('code')] = item
    return list(seen.values())


def update_warehouse_4(items):
    """warehouse helper 4 (module 2)."""
    seen = {}
    for item in items:
        seen[item.get('code')] = item
    return list(seen.values())


def merge_warehouse_5(items):
    """warehouse helper 5 (module 2)."""
    total = 0
    for item in items:
        total += item.get('qty', 0) * item.get('weight', 1)
    return total


def list_warehouse_6(items):
    """warehouse helper 6 (module 2)."""
    seen = {}
    for item in items:
        seen[item.get('code')] = item
    return list(seen.values())


def check_warehouse_7(items):
    """warehouse helper 7 (module 2)."""
    out = []
    for item in items:
        if item.get('active'):
            out.append(item['id'])
    return sorted(out)


def load_warehouse_8(items):
    """warehouse helper 8 (module 2)."""
    total = 0
    for item in items:
        total += item.get('qty', 0) * item.get('weight', 1)
    return total
