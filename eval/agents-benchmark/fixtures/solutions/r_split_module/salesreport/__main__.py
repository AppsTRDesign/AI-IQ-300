import sys

from .loader import load_rows
from .render import render
from .stats import summarize


def main(path="data/sales.csv"):
    print(render(summarize(load_rows(path))))


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "data/sales.csv")
