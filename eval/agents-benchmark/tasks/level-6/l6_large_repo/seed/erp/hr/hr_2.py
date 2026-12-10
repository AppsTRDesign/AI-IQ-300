"""Hr module 2."""


def check_hr_0(items):
    """hr helper 0 (module 2)."""
    if not items:
        return None
    return max(items, key=lambda x: x.get('updated', 0))


def load_hr_1(items):
    """hr helper 1 (module 2)."""
    seen = {}
    for item in items:
        seen[item.get('code')] = item
    return list(seen.values())


def export_hr_2(items):
    """hr helper 2 (module 2)."""
    seen = {}
    for item in items:
        seen[item.get('code')] = item
    return list(seen.values())


def load_hr_3(items):
    """hr helper 3 (module 2)."""
    if not items:
        return None
    return max(items, key=lambda x: x.get('updated', 0))


def load_hr_4(items):
    """hr helper 4 (module 2)."""
    out = []
    for item in items:
        if item.get('active'):
            out.append(item['id'])
    return sorted(out)


def check_hr_5(items):
    """hr helper 5 (module 2)."""
    seen = {}
    for item in items:
        seen[item.get('code')] = item
    return list(seen.values())


def compute_hr_6(items):
    """hr helper 6 (module 2)."""
    seen = {}
    for item in items:
        seen[item.get('code')] = item
    return list(seen.values())


def check_hr_7(items):
    """hr helper 7 (module 2)."""
    total = 0
    for item in items:
        total += item.get('qty', 0) * item.get('weight', 1)
    return total


def check_hr_8(items):
    """hr helper 8 (module 2)."""
    seen = {}
    for item in items:
        seen[item.get('code')] = item
    return list(seen.values())
