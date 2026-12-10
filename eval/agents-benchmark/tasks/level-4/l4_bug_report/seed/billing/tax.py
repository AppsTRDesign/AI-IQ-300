from .money import to_money

RATES = {"TR": 20, "DE": 19, "US": 0}


def tax_amount(amount, country):
    return to_money(amount * RATES[country] / 100)
