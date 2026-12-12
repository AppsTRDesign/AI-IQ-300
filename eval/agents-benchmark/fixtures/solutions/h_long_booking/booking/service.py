from .models import Booking, Event
from .store import Store


class BookingError(ValueError):
    pass


def _pos_int(v, what: str) -> int:
    if isinstance(v, bool) or not isinstance(v, int) or v < 1:
        raise BookingError(f"{what} must be a whole number >= 1")
    return v


class BookingService:
    def __init__(self, store: Store):
        self.store = store

    def _event(self, event_id: int) -> Event:
        for e in self.store.events:
            if e.id == event_id:
                return e
        raise BookingError(f"no event {event_id}")

    def create_event(self, name: str, capacity: int) -> Event:
        if not str(name).strip():
            raise BookingError("name is empty")
        e = Event(self.store.new_id("event"), str(name).strip(), _pos_int(capacity, "capacity"))
        self.store.events.append(e)
        self.store.save()
        return e

    def bookings(self, event_id: int) -> list[Booking]:
        return [b for b in self.store.bookings if b.event_id == event_id]

    def free_seats(self, event_id: int) -> int:
        e = self._event(event_id)
        return e.capacity - sum(b.seats for b in self.bookings(event_id) if b.status == "confirmed")

    def book(self, event_id: int, name: str, seats: int) -> Booking:
        e = self._event(event_id)
        seats = _pos_int(seats, "seats")
        if not str(name).strip():
            raise BookingError("name is empty")
        if seats > e.capacity:
            raise BookingError("more seats than the event has")
        status = "confirmed" if seats <= self.free_seats(event_id) else "waiting"
        b = Booking(self.store.new_id("booking"), event_id, str(name).strip(), seats, status)
        self.store.bookings.append(b)
        self.store.save()
        return b

    def cancel(self, booking_id: int) -> None:
        b = next((x for x in self.store.bookings if x.id == booking_id), None)
        if b is None:
            raise BookingError(f"no booking {booking_id}")
        self.store.bookings.remove(b)
        for w in self.bookings(b.event_id):
            if w.status == "waiting" and w.seats <= self.free_seats(b.event_id):
                w.status = "confirmed"
        self.store.save()
