def test_hourly_rate():
    """HourlyRate: a car for 3 hours costs 150, a bike 60"""
    assert HourlyRate().fee("car", 3) == 150 and HourlyRate().fee("bike", 3) == 60

def test_weekend_rate():
    """WeekendRate: a car for 3 hours costs 225"""
    assert WeekendRate().fee("car", 3) == 225 and WeekendRate().fee("bike", 1) == 30

def test_checkout_uses_its_rule():
    """The same checkout with two different rules"""
    assert Checkout(HourlyRate()).charge("car", 3) == 150
    assert Checkout(WeekendRate()).charge("car", 3) == 225

def test_any_rule_fits():
    """A rule you have never seen works too"""
    class Festival:
        def fee(self, vehicle, hours):
            return 7
    checkout = Checkout(HourlyRate())
    checkout.rule = Festival()
    assert checkout.charge("car", 3) == 7

def test_zero_hours_is_refused():
    """Zero hours is still refused, whatever the rule"""
    try:
        Checkout(HourlyRate()).charge("car", 0)
    except ValueError:
        return
    assert False, "charge('car', 0) should raise a ValueError"
