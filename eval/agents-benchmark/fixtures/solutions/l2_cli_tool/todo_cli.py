import argparse
import json
import sys
from pathlib import Path

DB = Path("todos.json")


def load():
    if not DB.is_file():
        return []
    return json.loads(DB.read_text(encoding="utf-8"))


def save(items):
    DB.write_text(json.dumps(items, ensure_ascii=False, indent=2), encoding="utf-8")


def pick(items, n):
    if n < 1 or n > len(items):
        print(f"error: no todo #{n}", file=sys.stderr)
        sys.exit(1)
    return n - 1


def main(argv=None):
    p = argparse.ArgumentParser(prog="todo_cli.py")
    sub = p.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("add")
    a.add_argument("text")
    sub.add_parser("list")
    for name in ("done", "remove"):
        s = sub.add_parser(name)
        s.add_argument("n", type=int)
    args = p.parse_args(argv)
    items = load()
    if args.cmd == "add":
        if not args.text.strip():
            print("error: empty text", file=sys.stderr)
            return 1
        items.append({"text": args.text.strip(), "done": False})
        save(items)
        print(f"added #{len(items)}")
    elif args.cmd == "list":
        for i, it in enumerate(items, 1):
            print(f"{i}. [{'x' if it['done'] else ' '}] {it['text']}")
    elif args.cmd == "done":
        items[pick(items, args.n)]["done"] = True
        save(items)
    elif args.cmd == "remove":
        items.pop(pick(items, args.n))
        save(items)
    return 0


if __name__ == "__main__":
    sys.exit(main())
