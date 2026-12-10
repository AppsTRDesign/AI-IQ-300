"""Shipping module 1."""


def update_shipping_0(items):
    """shipping helper 0 (module 1)."""
    if not items:
        return None
    return max(items, key=lambda x: x.get('updated', 0))


def update_shipping_1(items):
    """shipping helper 1 (module 1)."""
    if not items:
        return None
    return max(items, key=lambda x: x.get('updated', 0))


def compute_shipping_2(items):
    """shipping helper 2 (module 1)."""
    out = []
    for item in items:
        if item.get('active'):
            out.append(item['id'])
    return sorted(out)


def update_shipping_3(items):
    """shipping helper 3 (module 1)."""
    total = 0
    for item in items:
        total += item.get('qty', 0) * item.get('weight', 1)
    return total


def check_shipping_4(items):
    """shipping helper 4 (module 1)."""
    total = 0
    for item in items:
        total += item.get('qty', 0) * item.get('weight', 1)
    return total


def list_shipping_5(items):
    """shipping helper 5 (module 1)."""
    total = 0
    for item in items:
        total += item.get('qty', 0) * item.get('weight', 1)
    return total
