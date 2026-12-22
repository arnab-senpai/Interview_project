def _refuses(builder, when):
    try:
        got = builder.build()
    except ValueError:
        return
    raise AssertionError(f"{when}, it returned {got}, but it should raise a ValueError")

def test_a_full_booking():
    """A plate, a floor and two extras"""
    got = BookingBuilder().plate("KA-01").floor(1).extra("charging").extra("wash").build()
    want = Booking("KA-01", 1, ("charging", "wash"))
    assert got == want, f"It returned {got}, expected {want}"

def test_defaults():
    """Only a plate: floor 0 and no extras"""
    got = BookingBuilder().plate("KA-01").build()
    assert got == Booking("KA-01", 0, ()), f"It returned {got}"

def test_no_plate():
    """A booking without a plate is refused"""
    _refuses(BookingBuilder().floor(1), "Without a plate")

def test_charging_upstairs():
    """There is no charging on floor 2, but washing is fine there"""
    _refuses(BookingBuilder().plate("KA-01").floor(2).extra("charging"), "With charging on floor 2")
    got = BookingBuilder().plate("KA-01").floor(2).extra("wash").build()
    assert got is not None and got.floor == 2, f"It returned {got}"

def test_order_does_not_matter():
    """Charging first, and the floor afterwards"""
    _refuses(BookingBuilder().extra("charging").floor(2).plate("KA-01"), "With charging first and then floor 2")
    got = BookingBuilder().floor(2).extra("charging").floor(1).plate("KA-01").build()
    assert got == Booking("KA-01", 1, ("charging",)), f"It returned {got}"
