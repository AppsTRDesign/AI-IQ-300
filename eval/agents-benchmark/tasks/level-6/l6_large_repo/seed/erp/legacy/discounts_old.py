from decimal import Decimal


def apply_discount_v1(amount, percent):
    """Old discount (float based). Kept for the importer only."""
    return float(amount) * (1 - percent / 100)
