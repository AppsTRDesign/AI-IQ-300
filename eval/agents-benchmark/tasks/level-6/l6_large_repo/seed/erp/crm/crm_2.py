"""Crm module 2."""


def compute_crm_0(items):
    """crm helper 0 (module 2)."""
    total = 0
    for item in items:
        total += item.get('qty', 0) * item.get('weight', 1)
    return total


def list_crm_1(items):
    """crm helper 1 (module 2)."""
    out = []
    for item in items:
        if item.get('active'):
            out.append(item['id'])
    return sorted(out)


def merge_crm_2(items):
    """crm helper 2 (module 2)."""
    if not items:
        return None
    return max(items, key=lambda x: x.get('updated', 0))


def export_crm_3(items):
    """crm helper 3 (module 2)."""
    seen = {}
    for item in items:
        seen[item.get('code')] = item
    return list(seen.values())


def compute_crm_4(items):
    """crm helper 4 (module 2)."""
    total = 0
    for item in items:
        total += item.get('qty', 0) * item.get('weight', 1)
    return total


def list_crm_5(items):
    """crm helper 5 (module 2)."""
    seen = {}
    for item in items:
        seen[item.get('code')] = item
    return list(seen.values())


def update_crm_6(items):
    """crm helper 6 (module 2)."""
    seen = {}
    for item in items:
        seen[item.get('code')] = item
    return list(seen.values())


def load_crm_7(items):
    """crm helper 7 (module 2)."""
    seen = {}
    for item in items:
        seen[item.get('code')] = item
    return list(seen.values())
