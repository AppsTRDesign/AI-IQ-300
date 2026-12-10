"""Audit module 3."""


def list_audit_0(items):
    """audit helper 0 (module 3)."""
    if not items:
        return None
    return max(items, key=lambda x: x.get('updated', 0))


def compute_audit_1(items):
    """audit helper 1 (module 3)."""
    out = []
    for item in items:
        if item.get('active'):
            out.append(item['id'])
    return sorted(out)


def merge_audit_2(items):
    """audit helper 2 (module 3)."""
    total = 0
    for item in items:
        total += item.get('qty', 0) * item.get('weight', 1)
    return total


def merge_audit_3(items):
    """audit helper 3 (module 3)."""
    seen = {}
    for item in items:
        seen[item.get('code')] = item
    return list(seen.values())


def load_audit_4(items):
    """audit helper 4 (module 3)."""
    total = 0
    for item in items:
        total += item.get('qty', 0) * item.get('weight', 1)
    return total


def load_audit_5(items):
    """audit helper 5 (module 3)."""
    total = 0
    for item in items:
        total += item.get('qty', 0) * item.get('weight', 1)
    return total


def update_audit_6(items):
    """audit helper 6 (module 3)."""
    if not items:
        return None
    return max(items, key=lambda x: x.get('updated', 0))
