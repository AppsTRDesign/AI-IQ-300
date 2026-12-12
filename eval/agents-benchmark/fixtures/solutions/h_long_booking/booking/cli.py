import argparse
import sys

from .service import BookingError, BookingService
from .store import Store


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="booking")
    ap.add_argument("--db", required=True)
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("create")
    c.add_argument("name")
    c.add_argument("capacity", type=int)
    b = sub.add_parser("book")
    b.add_argument("event_id", type=int)
    b.add_argument("name")
    b.add_argument("seats", type=int)
    x = sub.add_parser("cancel")
    x.add_argument("booking_id", type=int)
    li = sub.add_parser("list")
    li.add_argument("event_id", type=int)
    a = ap.parse_args(argv)
    svc = BookingService(Store(a.db))
    try:
        if a.cmd == "create":
            print(f"event {svc.create_event(a.name, a.capacity).id}")
        elif a.cmd == "book":
            bk = svc.book(a.event_id, a.name, a.seats)
            print(f"booking {bk.id} {bk.status}")
        elif a.cmd == "cancel":
            svc.cancel(a.booking_id)
            print(f"cancelled {a.booking_id}")
        else:
            for bk in svc.bookings(a.event_id):
                print(f"{bk.id} {bk.name} {bk.seats} {bk.status}")
            print(f"free: {svc.free_seats(a.event_id)}")
    except BookingError as e:
        print(f"error: {e}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
