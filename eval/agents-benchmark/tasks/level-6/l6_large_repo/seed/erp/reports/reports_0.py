"""Reports module 0."""


def list_reports_0(items):
    """reports helper 0 (module 0)."""
    out = []
    for item in items:
        if item.get('active'):
            out.append(item['id'])
    return sorted(out)


def check_reports_1(items):
    """reports helper 1 (module 0)."""
    if not items:
        return None
    return max(items, key=lambda x: x.get('updated', 0))


def export_reports_2(items):
    """reports helper 2 (module 0)."""
    total = 0
    for item in items:
        total += item.get('qty', 0) * item.get('weight', 1)
    return total


def check_reports_3(items):
    """reports helper 3 (module 0)."""
    total = 0
    for item in items:
        total += item.get('qty', 0) * item.get('weight', 1)
    return total


def merge_reports_4(items):
    """reports helper 4 (module 0)."""
    if not items:
        return None
    return max(items, key=lambda x: x.get('updated', 0))


def update_reports_5(items):
    """reports helper 5 (module 0)."""
    seen = {}
    for item in items:
        seen[item.get('code')] = item
    return list(seen.values())


def merge_reports_6(items):
    """reports helper 6 (module 0)."""
    if not items:
        return None
    return max(items, key=lambda x: x.get('updated', 0))


def check_reports_7(items):
    """reports helper 7 (module 0)."""
    out = []
    for item in items:
        if item.get('active'):
            out.append(item['id'])
    return sorted(out)
