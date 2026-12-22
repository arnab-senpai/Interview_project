def test_night_is_flat():
    """FlatNightRate(100): 1 hour or 9 hours, always 100"""
    rule = FlatNightRate(100)
    assert rule.fee("car", 1) == 100 and rule.fee("bike", 9) == 100

def test_another_price():
    """The amount is a setting, not a constant"""
    assert FlatNightRate(80).fee("car", 2) == 80

def test_switch_at_ten():
    """The gate switches rule while it is running"""
    checkout = Checkout(HourlyRate())
    before = checkout.charge("car", 9)
    checkout.rule = FlatNightRate(100)
    assert (before, checkout.charge("car", 9)) == (450, 100)
