from dataclasses import dataclass


class SeatTaken(Exception):
    pass


@dataclass(eq=False)
class Hold:
    number: int
    user: str
    seats: tuple
    until: int          # the hold ends at this second
    paid: bool = False

    @property
    def shown(self):
        return self.user + (" (paid)" if self.paid else f" until {self.until}")
