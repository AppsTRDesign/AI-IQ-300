import argparse
import datetime
import sys
from decimal import Decimal

from . import csvio, reports
from .budgets import Budgets
from .storage import Store


def main(argv=None):
    p = argparse.ArgumentParser(prog="expenses.cli")
    p.add_argument("--db", default="expenses.json")
    p.add_argument("--budgets", default="budgets.json")
    sub = p.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("add")
    a.add_argument("date")
    a.add_argument("amount")
    a.add_argument("category")
    a.add_argument("--note", default="")
    ls = sub.add_parser("list")
    ls.add_argument("--month")
    d = sub.add_parser("delete")
    d.add_argument("id", type=int)
    sub.add_parser("report")
    b = sub.add_parser("budget")
    b.add_argument("category")
    b.add_argument("limit")
    c = sub.add_parser("check")
    c.add_argument("month")
    i = sub.add_parser("import")
    i.add_argument("file")
    x = sub.add_parser("export")
    x.add_argument("file")
    args = p.parse_args(argv)
    store, budgets = Store(args.db), Budgets(args.budgets)
    if args.cmd == "add":
        e = store.add(datetime.date.fromisoformat(args.date), Decimal(args.amount), args.category, args.note)
        print(f"added #{e.id}")
    elif args.cmd == "list":
        for e in store.all():
            if args.month and e.date.strftime("%Y-%m") != args.month:
                continue
            print(f"#{e.id} {e.date.isoformat()} {e.category} {e.amount:.2f} {e.note}".rstrip())
    elif args.cmd == "delete":
        if not store.delete(args.id):
            print(f"no expense #{args.id}", file=sys.stderr)
            return 1
    elif args.cmd == "report":
        ex = store.all()
        print(f"Total: {reports.total(ex):.2f}")
        for cat, v in reports.by_category(ex).items():
            print(f"{cat}: {v:.2f}")
    elif args.cmd == "budget":
        budgets.set(args.category, Decimal(args.limit))
    elif args.cmd == "check":
        over = budgets.over_budget(store.all(), args.month)
        for cat, v in over.items():
            print(f"OVER {cat} by {v:.2f}")
        if not over:
            print("All within budget")
    elif args.cmd == "import":
        print(f"imported {csvio.import_csv(store, args.file)}")
    elif args.cmd == "export":
        csvio.export_csv(store.all(), args.file)
    return 0


if __name__ == "__main__":
    sys.exit(main())
