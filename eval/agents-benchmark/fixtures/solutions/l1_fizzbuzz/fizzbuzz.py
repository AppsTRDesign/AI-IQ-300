import sys


def fizzbuzz(n):
    if isinstance(n, bool) or not isinstance(n, int):
        raise TypeError("n must be an int")
    out = []
    for i in range(1, n + 1):
        if i % 15 == 0:
            out.append("FizzBuzz")
        elif i % 3 == 0:
            out.append("Fizz")
        elif i % 5 == 0:
            out.append("Buzz")
        else:
            out.append(str(i))
    return out


def main(argv):
    if len(argv) != 1 or not argv[0].lstrip("-").isdigit():
        print("usage: python fizzbuzz.py N", file=sys.stderr)
        return 2
    for line in fizzbuzz(int(argv[0])):
        print(line)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
