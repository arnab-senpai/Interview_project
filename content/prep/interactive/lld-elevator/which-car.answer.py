def way(car, floor, up):
    """How many floors does this car drive until it's there?"""
    if car.last is None:
        return abs(car.floor - floor)
    ahead = floor >= car.floor if up else floor <= car.floor
    if car.up == up and ahead:
        return abs(car.floor - floor)
    return abs(car.floor - car.last) + abs(car.last - floor)


class Building:
    def __init__(self, cars, cost):
        self.cars = cars
        self.cost = cost
        self.lights = {}        # (floor, up) -> the lift that comes

    def press(self, floor, up):
        """Returns the lift that comes."""
        if (floor, up) not in self.lights:
            how_far = lambda car: self.cost(car, floor, up)
            best = min(self.cars, key=how_far)
            self.lights[floor, up] = best
        return self.lights[floor, up]

    def arrived(self, floor, up):
        """The lift is there, and the light goes out."""
        self.lights.pop((floor, up), None)
