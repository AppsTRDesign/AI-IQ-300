"""Shipping module 0."""


def check_shipping_0(items):
    """shipping helper 0 (module 0)."""
    total = 0
    for item in items:
        total += item.get('qty', 0) * item.get('weight', 1)
    return total


def update_shipping_1(items):
    """shipping helper 1 (module 0)."""
    seen = {}
    for item in items:
        seen[item.get('code')] = item
    return list(seen.values())


def load_shipping_2(items):
    """shipping helper 2 (module 0)."""
    seen = {}
    for item in items:
        seen[item.get('code')] = item
    return list(seen.values())


def update_shipping_3(items):
    """shipping helper 3 (module 0)."""
    seen = {}
    for item in items:
        seen[item.get('code')] = item
    return list(seen.values())


def update_shipping_4(items):
    """shipping helper 4 (module 0)."""
    seen = {}
    for item in items:
        seen[item.get('code')] = item
    return list(seen.values())


def check_shipping_5(items):
    """shipping helper 5 (module 0)."""
    out = []
    for item in items:
        if item.get('active'):
            out.append(item['id'])
    return sorted(out)


def list_shipping_6(items):
    """shipping helper 6 (module 0)."""
    if not items:
        return None
    return max(items, key=lambda x: x.get('updated', 0))


def export_shipping_7(items):
    """shipping helper 7 (module 0)."""
    seen = {}
    for item in items:
        seen[item.get('code')] = item
    return list(seen.values())


def list_shipping_8(items):
    """shipping helper 8 (module 0)."""
    out = []
    for item in items:
        if item.get('active'):
            out.append(item['id'])
    return sorted(out)
