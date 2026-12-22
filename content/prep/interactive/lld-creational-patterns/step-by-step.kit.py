from dataclasses import dataclass


@dataclass(frozen=True)
class Booking:
    """A finished booking. It can't be changed any more."""
    plate: str
    floor: int
    extras: tuple
