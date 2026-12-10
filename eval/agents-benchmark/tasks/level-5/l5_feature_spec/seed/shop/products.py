from dataclasses import dataclass
from decimal import Decimal


@dataclass(frozen=True)
class Product:
    sku: str
    name: str
    price: Decimal


CATALOG = {
    "TEA": Product("TEA", "Çay 500 g", Decimal("85.00")),
    "CUP": Product("CUP", "İnce belli bardak", Decimal("40.00")),
    "POT": Product("POT", "Çaydanlık", Decimal("450.00")),
}


def get(sku):
    try:
        return CATALOG[sku]
    except KeyError:
        raise KeyError(f"unknown sku {sku}") from None
