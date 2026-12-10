"""Hr module 0."""


def list_hr_0(items):
    """hr helper 0 (module 0)."""
    if not items:
        return None
    return max(items, key=lambda x: x.get('updated', 0))


def merge_hr_1(items):
    """hr helper 1 (module 0)."""
    out = []
    for item in items:
        if item.get('active'):
            out.append(item['id'])
    return sorted(out)


def load_hr_2(items):
    """hr helper 2 (module 0)."""
    seen = {}
    for item in items:
        seen[item.get('code')] = item
    return list(seen.values())


def load_hr_3(items):
    """hr helper 3 (module 0)."""
    seen = {}
    for item in items:
        seen[item.get('code')] = item
    return list(seen.values())


def export_hr_4(items):
    """hr helper 4 (module 0)."""
    if not items:
        return None
    return max(items, key=lambda x: x.get('updated', 0))


def load_hr_5(items):
    """hr helper 5 (module 0)."""
    if not items:
        return None
    return max(items, key=lambda x: x.get('updated', 0))
