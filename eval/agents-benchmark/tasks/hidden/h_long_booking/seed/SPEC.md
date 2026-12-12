# Event booking

A Python package `booking/` (standard library only) to book seats at events, with a command-line interface.

## Requirements

1. `booking/models.py`: dataclasses `Event(id: int, name: str, capacity: int)` and
   `Booking(id: int, event_id: int, name: str, seats: int, status: str)`; status is `"confirmed"` or `"waiting"`.
2. `booking/store.py`: `Store(path)` keeps events and bookings in one JSON file at `path`. A missing file is an empty
   store. Every change is saved at once, so a new `Store(path)` sees it. Ids start at 1 and grow per kind (events,
   bookings), never reused after a cancel.
3. `booking/service.py`: `BookingService(store)` with the methods below. Errors raise `BookingError` (a subclass of
   `ValueError`, defined in `booking/service.py`).
4. `create_event(name, capacity) -> Event`: name is non-empty after trimming, capacity an integer >= 1.
5. `book(event_id, name, seats) -> Booking`: seats an integer >= 1, an unknown event is an error, a name is
   non-empty. If the free seats (capacity minus confirmed seats) are enough, the booking is `"confirmed"`; otherwise
   it is `"waiting"` (a request larger than the capacity itself is an error).
6. `cancel(booking_id) -> None`: removes the booking (unknown id is an error). After a cancel, waiting bookings of
   that event are confirmed in the order they were made, each one only if it fits now; a waiting booking that does
   not fit stays waiting and later ones may still be confirmed.
7. `free_seats(event_id) -> int` and `bookings(event_id) -> list[Booking]` (in the order they were made).
8. `booking/cli.py`, run as `python -m booking.cli --db FILE <command>`:
   - `create NAME CAPACITY` prints `event N`;
   - `book EVENT_ID NAME SEATS` prints `booking N confirmed` or `booking N waiting`;
   - `cancel BOOKING_ID` prints `cancelled N`;
   - `list EVENT_ID` prints one line per booking `N NAME SEATS STATUS`, then `free: X`.
   A `BookingError` prints `error: <message>` to stderr and exits with code 1.
