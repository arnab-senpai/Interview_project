from abc import ABC, abstractmethod


class Vehicle(ABC):
    def __init__(self, plate):
        self.plate = plate

    @abstractmethod
    def size(self):
        """How much room does it need?"""


class Bike(Vehicle):
    def size(self):
        return 1


class Car(Vehicle):
    def size(self):
        return 2


class Truck(Vehicle):
    def size(self):
        return 4


class CarWithTrailer(Car):
    def __init__(self, plate, trailer):
        super().__init__(plate)
        self.trailer = trailer

    def size(self):
        return super().size() + self.trailer


class Lot:
    def __init__(self, spots):
        self._spots = spots

    def park(self, vehicle):
        for spot in self._spots:
            if spot.plate is None and spot.size >= vehicle.size():
                spot.park(vehicle.plate)
                return spot.name
        raise ValueError("no spot is big enough")
