import sys

LENGTH = {"m": 1.0, "km": 1000.0, "cm": 0.01, "mm": 0.001, "mi": 1609.344, "ft": 0.3048, "in": 0.0254}
MASS = {"kg": 1.0, "g": 0.001, "lb": 0.45359237, "oz": 0.028349523125}
TO_K = {"C": lambda v: v + 273.15, "F": lambda v: (v - 32) * 5 / 9 + 273.15, "K": lambda v: v}
FROM_K = {"C": lambda k: k - 273.15, "F": lambda k: (k - 273.15) * 9 / 5 + 32, "K": lambda k: k}


def convert(value, from_unit, to_unit):
    value = float(value)
    for table in (LENGTH, MASS):
        if from_unit in table and to_unit in table:
            return value * table[from_unit] / table[to_unit]
    if from_unit in TO_K and to_unit in TO_K:
        k = TO_K[from_unit](value)
        if k < 0:
            raise ValueError("below absolute zero")
        return float(FROM_K[to_unit](k))
    raise ValueError(f"cannot convert {from_unit} to {to_unit}")


if __name__ == "__main__":
    try:
        v, f, t = sys.argv[1:4] if len(sys.argv) == 4 else (None, None, None)
        if v is None:
            raise ValueError("usage: python units.py VALUE FROM TO")
        print(f"{convert(float(v), f, t):.4f}")
    except ValueError as e:
        print(e, file=sys.stderr)
        sys.exit(2)
