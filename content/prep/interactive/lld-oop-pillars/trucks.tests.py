def test_truck():
    """A truck has size 4"""
    got = Truck("KA-04").size()
    assert got == 4, f"The size is {got}, expected 4"

def test_trailer():
    """A car with a trailer has the size of both, and it keeps its plate"""
    one, two = CarWithTrailer("KA-05", 1), CarWithTrailer("KA-06", 2)
    assert (one.size(), two.size()) == (3, 4), f"The sizes are {one.size()} and {two.size()}, expected 3 and 4"
    assert one.plate == "KA-05", f"The plate is {one.plate}, expected KA-05"

def test_they_park():
    """Both park like any other vehicle, and bikes still do"""
    lot = Lot([Spot("A1", 1), Spot("A2", 2), Spot("B1", 4), Spot("B2", 4)])
    got = [lot.park(v) for v in (CarWithTrailer("KA-05", 1), Truck("KA-04"), Bike("KA-01"))]
    assert got == ["B1", "B2", "A1"], f"It returned {got}, expected B1, B2 and A1"
