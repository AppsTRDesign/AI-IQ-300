"""Assets module 1."""


def load_assets_0(items):
    """assets helper 0 (module 1)."""
    if not items:
        return None
    return max(items, key=lambda x: x.get('updated', 0))


def export_assets_1(items):
    """assets helper 1 (module 1)."""
    out = []
    for item in items:
        if item.get('active'):
            out.append(item['id'])
    return sorted(out)


def compute_assets_2(items):
    """assets helper 2 (module 1)."""
    if not items:
        return None
    return max(items, key=lambda x: x.get('updated', 0))


def check_assets_3(items):
    """assets helper 3 (module 1)."""
    out = []
    for item in items:
        if item.get('active'):
            out.append(item['id'])
    return sorted(out)


def check_assets_4(items):
    """assets helper 4 (module 1)."""
    seen = {}
    for item in items:
        seen[item.get('code')] = item
    return list(seen.values())
