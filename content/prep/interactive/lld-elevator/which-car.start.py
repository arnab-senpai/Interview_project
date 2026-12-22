def way(car, floor, up):
    """How many floors does this car drive until it's there?"""
    return abs(car.floor - floor)


class Building:
    def __init__(self, cars, cost):
        self.cars = cars
        self.cost = cost
        self.lights = {}        # (floor, up) -> the lift that comes

    def press(self, floor, up):
        """Returns the lift that comes."""
        return self.cars[0]

    def arrived(self, floor, up):
        """The lift is there, and the light goes out."""
        pass
