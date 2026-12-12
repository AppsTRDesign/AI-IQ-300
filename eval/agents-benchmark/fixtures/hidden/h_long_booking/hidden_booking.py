import json
import subprocess
import sys

import pytest

from booking.models import Booking, Event
from booking.service import BookingError, BookingService
from booking.store import Store


@pytest.fixture
def svc(tmp_path):
    return BookingService(Store(tmp_path / "db.json"))


def test_create_event(svc):
    e = svc.create_event("  Jazz  ", 10)
    assert isinstance(e, Event) and e.id == 1 and e.capacity == 10
    assert e.name.strip() == "Jazz"
    assert svc.create_event("Rock", 5).id == 2


@pytest.mark.parametrize("name,cap", [("", 5), ("   ", 5), ("X", 0), ("X", -1), ("X", 2.5)])
def test_create_event_rejects(svc, name, cap):
    with pytest.raises(BookingError):
        svc.create_event(name, cap)


def test_error_is_value_error():
    assert issubclass(BookingError, ValueError)


def test_book_confirmed_and_waiting(svc):
    e = svc.create_event("Jazz", 5)
    b1 = svc.book(e.id, "Ada", 3)
    b2 = svc.book(e.id, "Bora", 3)
    assert isinstance(b1, Booking) and b1.status == "confirmed" and b2.status == "waiting"
    assert svc.free_seats(e.id) == 2


@pytest.mark.parametrize("seats", [0, -2, 1.5])
def test_book_bad_seats(svc, seats):
    e = svc.create_event("Jazz", 5)
    with pytest.raises(BookingError):
        svc.book(e.id, "Ada", seats)


def test_book_errors(svc):
    e = svc.create_event("Jazz", 5)
    with pytest.raises(BookingError):
        svc.book(99, "Ada", 1)
    with pytest.raises(BookingError):
        svc.book(e.id, "Ada", 6)
    with pytest.raises(BookingError):
        svc.book(e.id, "  ", 1)


def test_cancel_promotes_in_order_skipping_misfits(svc):
    e = svc.create_event("Jazz", 5)
    a = svc.book(e.id, "Ada", 4)
    big = svc.book(e.id, "Big", 5)
    small = svc.book(e.id, "Small", 1)
    later = svc.book(e.id, "Later", 1)
    assert [b.status for b in svc.bookings(e.id)] == ["confirmed", "waiting", "confirmed", "waiting"]
    assert small.status == "confirmed" and big.status == "waiting" and later.status == "waiting"
    svc.cancel(small.id)
    st = {b.name: b.status for b in svc.bookings(e.id)}
    assert st == {"Ada": "confirmed", "Big": "waiting", "Later": "confirmed"}
    svc.cancel(a.id)
    st = {b.name: b.status for b in svc.bookings(e.id)}
    assert st["Later"] == "confirmed" and st["Big"] == "waiting"
    assert svc.free_seats(e.id) == 4
    with pytest.raises(BookingError):
        svc.cancel(12345)


def test_bookings_order_and_ids_not_reused(svc):
    e = svc.create_event("Jazz", 10)
    b1 = svc.book(e.id, "A", 1)
    b2 = svc.book(e.id, "B", 1)
    svc.cancel(b2.id)
    b3 = svc.book(e.id, "C", 1)
    assert b3.id == 3 and [b.id for b in svc.bookings(e.id)] == [b1.id, b3.id]


def test_persistence(tmp_path):
    path = tmp_path / "db.json"
    s = BookingService(Store(path))
    e = s.create_event("Jazz", 3)
    s.book(e.id, "Ada", 2)
    json.loads(path.read_text(encoding="utf-8"))
    s2 = BookingService(Store(path))
    assert s2.free_seats(e.id) == 1
    assert [b.name for b in s2.bookings(e.id)] == ["Ada"]
    assert s2.create_event("Rock", 1).id == 2


def _cli(tmp_path, *args):
    return subprocess.run([sys.executable, "-m", "booking.cli", "--db", str(tmp_path / "cli.json"), *args],
                          capture_output=True, text=True, timeout=60)


def test_cli_flow(tmp_path):
    assert _cli(tmp_path, "create", "Jazz", "2").stdout.strip() == "event 1"
    assert _cli(tmp_path, "book", "1", "Ada", "2").stdout.strip() == "booking 1 confirmed"
    assert _cli(tmp_path, "book", "1", "Bora", "1").stdout.strip() == "booking 2 waiting"
    assert _cli(tmp_path, "cancel", "1").stdout.strip() == "cancelled 1"
    lines = _cli(tmp_path, "list", "1").stdout.strip().splitlines()
    assert lines == ["2 Bora 1 confirmed", "free: 1"]


def test_cli_error(tmp_path):
    r = _cli(tmp_path, "book", "7", "Ada", "1")
    assert r.returncode == 1 and r.stderr.startswith("error:")
