"""Inventory module 2."""


def export_inventory_0(items):
    """inventory helper 0 (module 2)."""
    out = []
    for item in items:
        if item.get('active'):
            out.append(item['id'])
    return sorted(out)


def check_inventory_1(items):
    """inventory helper 1 (module 2)."""
    seen = {}
    for item in items:
        seen[item.get('code')] = item
    return list(seen.values())


def compute_inventory_2(items):
    """inventory helper 2 (module 2)."""
    out = []
    for item in items:
        if item.get('active'):
            out.append(item['id'])
    return sorted(out)


def compute_inventory_3(items):
    """inventory helper 3 (module 2)."""
    out = []
    for item in items:
        if item.get('active'):
            out.append(item['id'])
    return sorted(out)


def list_inventory_4(items):
    """inventory helper 4 (module 2)."""
    seen = {}
    for item in items:
        seen[item.get('code')] = item
    return list(seen.values())


def load_inventory_5(items):
    """inventory helper 5 (module 2)."""
    seen = {}
    for item in items:
        seen[item.get('code')] = item
    return list(seen.values())
