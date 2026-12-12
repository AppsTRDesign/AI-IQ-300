"""Prints the total of DATA."""

DATA = [10, 12, 20]


def total(values):
    result = 0
    for v in values:
        result += v
    return result


if __name__ == "__main__":
    print(f"Total: {total(DATA)}")
