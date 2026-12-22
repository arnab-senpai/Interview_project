from dataclasses import dataclass


class Spot:
    def __init__(self, name, floor, size):
        self.name = name
        self.floor = floor
        self.size = size
        self.plate = None


@dataclass
class Ticket:
    number: int
    plate: str
    spot: Spot
