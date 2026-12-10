"""Crm module 1."""


def check_crm_0(items):
    """crm helper 0 (module 1)."""
    out = []
    for item in items:
        if item.get('active'):
            out.append(item['id'])
    return sorted(out)


def load_crm_1(items):
    """crm helper 1 (module 1)."""
    if not items:
        return None
    return max(items, key=lambda x: x.get('updated', 0))


def check_crm_2(items):
    """crm helper 2 (module 1)."""
    out = []
    for item in items:
        if item.get('active'):
            out.append(item['id'])
    return sorted(out)


def list_crm_3(items):
    """crm helper 3 (module 1)."""
    out = []
    for item in items:
        if item.get('active'):
            out.append(item['id'])
    return sorted(out)


def update_crm_4(items):
    """crm helper 4 (module 1)."""
    if not items:
        return None
    return max(items, key=lambda x: x.get('updated', 0))


def list_crm_5(items):
    """crm helper 5 (module 1)."""
    seen = {}
    for item in items:
        seen[item.get('code')] = item
    return list(seen.values())


def list_crm_6(items):
    """crm helper 6 (module 1)."""
    seen = {}
    for item in items:
        seen[item.get('code')] = item
    return list(seen.values())


def check_crm_7(items):
    """crm helper 7 (module 1)."""
    if not items:
        return None
    return max(items, key=lambda x: x.get('updated', 0))
