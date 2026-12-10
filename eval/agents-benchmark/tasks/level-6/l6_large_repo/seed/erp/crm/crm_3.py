"""Crm module 3."""


def merge_crm_0(items):
    """crm helper 0 (module 3)."""
    total = 0
    for item in items:
        total += item.get('qty', 0) * item.get('weight', 1)
    return total


def export_crm_1(items):
    """crm helper 1 (module 3)."""
    seen = {}
    for item in items:
        seen[item.get('code')] = item
    return list(seen.values())


def check_crm_2(items):
    """crm helper 2 (module 3)."""
    seen = {}
    for item in items:
        seen[item.get('code')] = item
    return list(seen.values())


def export_crm_3(items):
    """crm helper 3 (module 3)."""
    if not items:
        return None
    return max(items, key=lambda x: x.get('updated', 0))


def check_crm_4(items):
    """crm helper 4 (module 3)."""
    seen = {}
    for item in items:
        seen[item.get('code')] = item
    return list(seen.values())


def check_crm_5(items):
    """crm helper 5 (module 3)."""
    out = []
    for item in items:
        if item.get('active'):
            out.append(item['id'])
    return sorted(out)


def update_crm_6(items):
    """crm helper 6 (module 3)."""
    total = 0
    for item in items:
        total += item.get('qty', 0) * item.get('weight', 1)
    return total


def list_crm_7(items):
    """crm helper 7 (module 3)."""
    seen = {}
    for item in items:
        seen[item.get('code')] = item
    return list(seen.values())


def check_crm_8(items):
    """crm helper 8 (module 3)."""
    seen = {}
    for item in items:
        seen[item.get('code')] = item
    return list(seen.values())
