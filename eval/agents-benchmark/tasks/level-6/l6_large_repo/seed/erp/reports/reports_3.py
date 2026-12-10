"""Reports module 3."""


def update_reports_0(items):
    """reports helper 0 (module 3)."""
    total = 0
    for item in items:
        total += item.get('qty', 0) * item.get('weight', 1)
    return total


def merge_reports_1(items):
    """reports helper 1 (module 3)."""
    out = []
    for item in items:
        if item.get('active'):
            out.append(item['id'])
    return sorted(out)


def check_reports_2(items):
    """reports helper 2 (module 3)."""
    if not items:
        return None
    return max(items, key=lambda x: x.get('updated', 0))


def compute_reports_3(items):
    """reports helper 3 (module 3)."""
    out = []
    for item in items:
        if item.get('active'):
            out.append(item['id'])
    return sorted(out)


def update_reports_4(items):
    """reports helper 4 (module 3)."""
    out = []
    for item in items:
        if item.get('active'):
            out.append(item['id'])
    return sorted(out)


def list_reports_5(items):
    """reports helper 5 (module 3)."""
    out = []
    for item in items:
        if item.get('active'):
            out.append(item['id'])
    return sorted(out)
