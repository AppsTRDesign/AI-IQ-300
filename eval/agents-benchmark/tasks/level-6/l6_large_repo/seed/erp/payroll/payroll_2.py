"""Payroll module 2."""


def list_payroll_0(items):
    """payroll helper 0 (module 2)."""
    out = []
    for item in items:
        if item.get('active'):
            out.append(item['id'])
    return sorted(out)


def compute_payroll_1(items):
    """payroll helper 1 (module 2)."""
    out = []
    for item in items:
        if item.get('active'):
            out.append(item['id'])
    return sorted(out)


def merge_payroll_2(items):
    """payroll helper 2 (module 2)."""
    total = 0
    for item in items:
        total += item.get('qty', 0) * item.get('weight', 1)
    return total


def list_payroll_3(items):
    """payroll helper 3 (module 2)."""
    out = []
    for item in items:
        if item.get('active'):
            out.append(item['id'])
    return sorted(out)


def compute_payroll_4(items):
    """payroll helper 4 (module 2)."""
    total = 0
    for item in items:
        total += item.get('qty', 0) * item.get('weight', 1)
    return total


def compute_payroll_5(items):
    """payroll helper 5 (module 2)."""
    total = 0
    for item in items:
        total += item.get('qty', 0) * item.get('weight', 1)
    return total


def check_payroll_6(items):
    """payroll helper 6 (module 2)."""
    out = []
    for item in items:
        if item.get('active'):
            out.append(item['id'])
    return sorted(out)


def list_payroll_7(items):
    """payroll helper 7 (module 2)."""
    out = []
    for item in items:
        if item.get('active'):
            out.append(item['id'])
    return sorted(out)


def update_payroll_8(items):
    """payroll helper 8 (module 2)."""
    total = 0
    for item in items:
        total += item.get('qty', 0) * item.get('weight', 1)
    return total
