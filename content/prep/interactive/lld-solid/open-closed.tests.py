def _same(got, want):
    assert got == want, f"It returned {got!r}, expected {want!r}"

def test_hourly():
    """50 an hour, for 3 hours"""
    _same(Hourly(50).fee(3), 150)

def test_known_vehicles():
    """Each vehicle gets its own rate"""
    fees = Fees({"bike": Hourly(20), "car": Hourly(50), "truck": Hourly(100)})
    _same([fees.fee(v, 2) for v in ("bike", "car", "truck")], [40, 100, 200])

def test_unknown_vehicle():
    """A vehicle without a rate is an error, not a free ride"""
    try:
        got = Fees({"car": Hourly(50)}).fee("boat", 1)
    except ValueError:
        return
    raise AssertionError(f"It returned {got}, but it should raise a ValueError")

def test_first_hour_free():
    """1 hour is free, 3 hours cost 2"""
    _same([FirstHourFree(40).fee(h) for h in (1, 3)], [0, 80])

def test_electric_cars():
    """Electric cars and normal cars in one table"""
    fees = Fees({"car": Hourly(50), "ev": FirstHourFree(40)})
    _same([fees.fee("ev", 3), fees.fee("car", 3)], [80, 150])
