"""Payroll module 1."""


def compute_payroll_0(items):
    """payroll helper 0 (module 1)."""
    out = []
    for item in items:
        if item.get('active'):
            out.append(item['id'])
    return sorted(out)


def export_payroll_1(items):
    """payroll helper 1 (module 1)."""
    seen = {}
    for item in items:
        seen[item.get('code')] = item
    return list(seen.values())


def export_payroll_2(items):
    """payroll helper 2 (module 1)."""
    if not items:
        return None
    return max(items, key=lambda x: x.get('updated', 0))


def check_payroll_3(items):
    """payroll helper 3 (module 1)."""
    total = 0
    for item in items:
        total += item.get('qty', 0) * item.get('weight', 1)
    return total


def merge_payroll_4(items):
    """payroll helper 4 (module 1)."""
    if not items:
        return None
    return max(items, key=lambda x: x.get('updated', 0))


def compute_payroll_5(items):
    """payroll helper 5 (module 1)."""
    if not items:
        return None
    return max(items, key=lambda x: x.get('updated', 0))


def check_payroll_6(items):
    """payroll helper 6 (module 1)."""
    seen = {}
    for item in items:
        seen[item.get('code')] = item
    return list(seen.values())


def merge_payroll_7(items):
    """payroll helper 7 (module 1)."""
    total = 0
    for item in items:
        total += item.get('qty', 0) * item.get('weight', 1)
    return total


def compute_payroll_8(items):
    """payroll helper 8 (module 1)."""
    out = []
    for item in items:
        if item.get('active'):
            out.append(item['id'])
    return sorted(out)
