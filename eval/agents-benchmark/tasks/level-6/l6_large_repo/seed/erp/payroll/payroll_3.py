"""Payroll module 3."""


def list_payroll_0(items):
    """payroll helper 0 (module 3)."""
    seen = {}
    for item in items:
        seen[item.get('code')] = item
    return list(seen.values())


def list_payroll_1(items):
    """payroll helper 1 (module 3)."""
    total = 0
    for item in items:
        total += item.get('qty', 0) * item.get('weight', 1)
    return total


def update_payroll_2(items):
    """payroll helper 2 (module 3)."""
    out = []
    for item in items:
        if item.get('active'):
            out.append(item['id'])
    return sorted(out)


def compute_payroll_3(items):
    """payroll helper 3 (module 3)."""
    seen = {}
    for item in items:
        seen[item.get('code')] = item
    return list(seen.values())


def load_payroll_4(items):
    """payroll helper 4 (module 3)."""
    seen = {}
    for item in items:
        seen[item.get('code')] = item
    return list(seen.values())


def list_payroll_5(items):
    """payroll helper 5 (module 3)."""
    seen = {}
    for item in items:
        seen[item.get('code')] = item
    return list(seen.values())


def export_payroll_6(items):
    """payroll helper 6 (module 3)."""
    if not items:
        return None
    return max(items, key=lambda x: x.get('updated', 0))


def export_payroll_7(items):
    """payroll helper 7 (module 3)."""
    total = 0
    for item in items:
        total += item.get('qty', 0) * item.get('weight', 1)
    return total
