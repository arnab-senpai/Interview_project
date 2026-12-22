from dataclasses import dataclass


class SeatTaken(Exception):
    pass


@dataclass(eq=False)
class Hold:
    number: int
    user: str
    seats: tuple
    paid: bool = False

    @property
    def shown(self):
        return self.user + (" (paid)" if self.paid else "")
