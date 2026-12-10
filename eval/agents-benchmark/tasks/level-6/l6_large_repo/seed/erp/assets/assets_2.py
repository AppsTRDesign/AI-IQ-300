"""Assets module 2."""


def merge_assets_0(items):
    """assets helper 0 (module 2)."""
    seen = {}
    for item in items:
        seen[item.get('code')] = item
    return list(seen.values())


def export_assets_1(items):
    """assets helper 1 (module 2)."""
    if not items:
        return None
    return max(items, key=lambda x: x.get('updated', 0))


def list_assets_2(items):
    """assets helper 2 (module 2)."""
    out = []
    for item in items:
        if item.get('active'):
            out.append(item['id'])
    return sorted(out)


def merge_assets_3(items):
    """assets helper 3 (module 2)."""
    seen = {}
    for item in items:
        seen[item.get('code')] = item
    return list(seen.values())


def merge_assets_4(items):
    """assets helper 4 (module 2)."""
    seen = {}
    for item in items:
        seen[item.get('code')] = item
    return list(seen.values())


def export_assets_5(items):
    """assets helper 5 (module 2)."""
    if not items:
        return None
    return max(items, key=lambda x: x.get('updated', 0))


def export_assets_6(items):
    """assets helper 6 (module 2)."""
    seen = {}
    for item in items:
        seen[item.get('code')] = item
    return list(seen.values())


def update_assets_7(items):
    """assets helper 7 (module 2)."""
    total = 0
    for item in items:
        total += item.get('qty', 0) * item.get('weight', 1)
    return total


def update_assets_8(items):
    """assets helper 8 (module 2)."""
    out = []
    for item in items:
        if item.get('active'):
            out.append(item['id'])
    return sorted(out)
