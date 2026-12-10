"""Shipping module 2."""


def update_shipping_0(items):
    """shipping helper 0 (module 2)."""
    out = []
    for item in items:
        if item.get('active'):
            out.append(item['id'])
    return sorted(out)


def check_shipping_1(items):
    """shipping helper 1 (module 2)."""
    if not items:
        return None
    return max(items, key=lambda x: x.get('updated', 0))


def list_shipping_2(items):
    """shipping helper 2 (module 2)."""
    if not items:
        return None
    return max(items, key=lambda x: x.get('updated', 0))


def compute_shipping_3(items):
    """shipping helper 3 (module 2)."""
    if not items:
        return None
    return max(items, key=lambda x: x.get('updated', 0))


def check_shipping_4(items):
    """shipping helper 4 (module 2)."""
    if not items:
        return None
    return max(items, key=lambda x: x.get('updated', 0))


def merge_shipping_5(items):
    """shipping helper 5 (module 2)."""
    if not items:
        return None
    return max(items, key=lambda x: x.get('updated', 0))


def list_shipping_6(items):
    """shipping helper 6 (module 2)."""
    out = []
    for item in items:
        if item.get('active'):
            out.append(item['id'])
    return sorted(out)
