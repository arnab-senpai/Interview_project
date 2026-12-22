from abc import ABC, abstractmethod


class Vehicle(ABC):
    def __init__(self, plate):
        self.plate = plate

    @abstractmethod
    def size(self):
        """How much room does it need?"""


class Lot:
    def __init__(self, spots):
        self._spots = spots

    def park(self, plate, kind):
        if kind == "bike":
            need = 1
        elif kind == "car":
            need = 2
        for spot in self._spots:
            if spot.plate is None and spot.size >= need:
                spot.park(plate)
                return spot.name
        raise ValueError("no spot is big enough")
