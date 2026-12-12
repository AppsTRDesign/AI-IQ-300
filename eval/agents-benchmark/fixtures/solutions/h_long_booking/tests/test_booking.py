from booking.service import BookingService
from booking.store import Store


def test_basic(tmp_path):
    s = BookingService(Store(tmp_path / "db.json"))
    e = s.create_event("Jazz", 2)
    assert s.book(e.id, "Ada", 2).status == "confirmed"
    assert s.free_seats(e.id) == 0
