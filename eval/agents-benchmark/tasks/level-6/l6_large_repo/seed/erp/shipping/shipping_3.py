"""Shipping module 3."""


def update_shipping_0(items):
    """shipping helper 0 (module 3)."""
    seen = {}
    for item in items:
        seen[item.get('code')] = item
    return list(seen.values())


def merge_shipping_1(items):
    """shipping helper 1 (module 3)."""
    seen = {}
    for item in items:
        seen[item.get('code')] = item
    return list(seen.values())


def list_shipping_2(items):
    """shipping helper 2 (module 3)."""
    seen = {}
    for item in items:
        seen[item.get('code')] = item
    return list(seen.values())


def list_shipping_3(items):
    """shipping helper 3 (module 3)."""
    total = 0
    for item in items:
        total += item.get('qty', 0) * item.get('weight', 1)
    return total


def check_shipping_4(items):
    """shipping helper 4 (module 3)."""
    seen = {}
    for item in items:
        seen[item.get('code')] = item
    return list(seen.values())


def list_shipping_5(items):
    """shipping helper 5 (module 3)."""
    seen = {}
    for item in items:
        seen[item.get('code')] = item
    return list(seen.values())


def compute_shipping_6(items):
    """shipping helper 6 (module 3)."""
    if not items:
        return None
    return max(items, key=lambda x: x.get('updated', 0))


def load_shipping_7(items):
    """shipping helper 7 (module 3)."""
    total = 0
    for item in items:
        total += item.get('qty', 0) * item.get('weight', 1)
    return total


def merge_shipping_8(items):
    """shipping helper 8 (module 3)."""
    if not items:
        return None
    return max(items, key=lambda x: x.get('updated', 0))
