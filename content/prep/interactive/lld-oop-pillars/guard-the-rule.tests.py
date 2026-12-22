def _refuses(call, when):
    try:
        call()
    except ValueError:
        return
    raise AssertionError(f"{when}, it should raise a ValueError")

def test_a_car_parks():
    """A car parks in an empty spot"""
    spot = Spot("A2", 2)
    spot.park("KA-07")
    assert spot.plate == "KA-07", f"The plate is {spot.plate}, expected KA-07"

def test_the_second_car_is_refused():
    """A second car is refused, and the first one is still there"""
    spot = Spot("A2", 2)
    spot.park("KA-07")
    _refuses(lambda: spot.park("KA-09"), "When a second car parks")
    assert spot.plate == "KA-07", f"The plate is now {spot.plate}, expected KA-07"

def test_the_car_leaves():
    """leave returns the plate and empties the spot"""
    spot = Spot("A2", 2)
    spot.park("KA-07")
    got = spot.leave()
    assert got == "KA-07", f"It returned {got}, expected KA-07"
    assert spot.plate is None, f"The spot still holds {spot.plate}"

def test_nothing_to_leave():
    """An empty spot can't be emptied"""
    _refuses(Spot("A2", 2).leave, "When the spot is empty")

def test_the_next_car():
    """After one car leaves, the next one can park"""
    spot = Spot("A2", 2)
    spot.park("KA-07")
    spot.leave()
    spot.park("KA-09")
    assert spot.plate == "KA-09", f"The plate is {spot.plate}, expected KA-09"
