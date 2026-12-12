"""Greets someone a number of times."""
import argparse


def main() -> None:
    ap = argparse.ArgumentParser(description="Greets someone a number of times.")
    ap.add_argument("--name", default="World", help="who to greet")
    ap.add_argument("--times", type=int, default=1, help="how many greetings")
    a = ap.parse_args()
    for i in range(1, a.times + 1):
        print(f"{i}. Hello, {a.name}!")


if __name__ == "__main__":
    main()
