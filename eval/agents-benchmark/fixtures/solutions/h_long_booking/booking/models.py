from dataclasses import dataclass


@dataclass
class Event:
    id: int
    name: str
    capacity: int


@dataclass
class Booking:
    id: int
    event_id: int
    name: str
    seats: int
    status: str
