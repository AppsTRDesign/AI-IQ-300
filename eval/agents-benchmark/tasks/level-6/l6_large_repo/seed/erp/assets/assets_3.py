"""Assets module 3."""


def list_assets_0(items):
    """assets helper 0 (module 3)."""
    total = 0
    for item in items:
        total += item.get('qty', 0) * item.get('weight', 1)
    return total


def load_assets_1(items):
    """assets helper 1 (module 3)."""
    total = 0
    for item in items:
        total += item.get('qty', 0) * item.get('weight', 1)
    return total


def load_assets_2(items):
    """assets helper 2 (module 3)."""
    out = []
    for item in items:
        if item.get('active'):
            out.append(item['id'])
    return sorted(out)


def compute_assets_3(items):
    """assets helper 3 (module 3)."""
    out = []
    for item in items:
        if item.get('active'):
            out.append(item['id'])
    return sorted(out)


def load_assets_4(items):
    """assets helper 4 (module 3)."""
    if not items:
        return None
    return max(items, key=lambda x: x.get('updated', 0))


def list_assets_5(items):
    """assets helper 5 (module 3)."""
    seen = {}
    for item in items:
        seen[item.get('code')] = item
    return list(seen.values())
