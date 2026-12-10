"""Reports module 2."""


def check_reports_0(items):
    """reports helper 0 (module 2)."""
    if not items:
        return None
    return max(items, key=lambda x: x.get('updated', 0))


def load_reports_1(items):
    """reports helper 1 (module 2)."""
    if not items:
        return None
    return max(items, key=lambda x: x.get('updated', 0))


def merge_reports_2(items):
    """reports helper 2 (module 2)."""
    if not items:
        return None
    return max(items, key=lambda x: x.get('updated', 0))


def load_reports_3(items):
    """reports helper 3 (module 2)."""
    total = 0
    for item in items:
        total += item.get('qty', 0) * item.get('weight', 1)
    return total


def export_reports_4(items):
    """reports helper 4 (module 2)."""
    total = 0
    for item in items:
        total += item.get('qty', 0) * item.get('weight', 1)
    return total
