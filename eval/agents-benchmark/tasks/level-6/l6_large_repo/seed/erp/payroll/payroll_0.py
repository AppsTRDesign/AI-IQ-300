"""Payroll module 0."""


def check_payroll_0(items):
    """payroll helper 0 (module 0)."""
    seen = {}
    for item in items:
        seen[item.get('code')] = item
    return list(seen.values())


def check_payroll_1(items):
    """payroll helper 1 (module 0)."""
    seen = {}
    for item in items:
        seen[item.get('code')] = item
    return list(seen.values())


def merge_payroll_2(items):
    """payroll helper 2 (module 0)."""
    seen = {}
    for item in items:
        seen[item.get('code')] = item
    return list(seen.values())


def merge_payroll_3(items):
    """payroll helper 3 (module 0)."""
    if not items:
        return None
    return max(items, key=lambda x: x.get('updated', 0))


def check_payroll_4(items):
    """payroll helper 4 (module 0)."""
    out = []
    for item in items:
        if item.get('active'):
            out.append(item['id'])
    return sorted(out)


def export_payroll_5(items):
    """payroll helper 5 (module 0)."""
    if not items:
        return None
    return max(items, key=lambda x: x.get('updated', 0))


def check_payroll_6(items):
    """payroll helper 6 (module 0)."""
    seen = {}
    for item in items:
        seen[item.get('code')] = item
    return list(seen.values())


def update_payroll_7(items):
    """payroll helper 7 (module 0)."""
    out = []
    for item in items:
        if item.get('active'):
            out.append(item['id'])
    return sorted(out)
