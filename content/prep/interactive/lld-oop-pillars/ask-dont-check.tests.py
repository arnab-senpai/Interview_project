def _lot():
    return Lot([Spot("A1", 1), Spot("A2", 2), Spot("B1", 4)])

def test_bike_and_car():
    """A bike needs 1, a car needs 2, and both are vehicles"""
    bike, car = Bike("KA-01"), Car("KA-02")
    assert (bike.size(), car.size()) == (1, 2), f"The sizes are {bike.size()} and {car.size()}, expected 1 and 2"
    assert isinstance(bike, Vehicle) and isinstance(car, Vehicle), "Bike and Car should inherit from Vehicle"
    assert car.plate == "KA-02", f"The plate is {car.plate}, expected KA-02"

def test_first_spot_that_fits():
    """A car skips the small spot, a bike takes it"""
    lot = _lot()
    got = lot.park(Car("KA-01")), lot.park(Bike("KA-02"))
    assert got == ("A2", "A1"), f"It returned {got[0]} and {got[1]}, expected A2 and A1"

def test_full_for_a_car():
    """Only a small spot is left, so a car is refused"""
    lot = Lot([Spot("A1", 1)])
    try:
        got = lot.park(Car("KA-01"))
    except ValueError:
        return
    raise AssertionError(f"It returned {got}, but no spot is big enough. Raise a ValueError")

def test_a_vehicle_nobody_knows():
    """A vehicle from our test, with size 3, parks too"""
    class Van(Vehicle):
        def size(self):
            return 3
    got = _lot().park(Van("KA-03"))
    assert got == "B1", f"It returned {got}, expected B1"
