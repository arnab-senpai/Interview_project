def _fee(rule, vehicle, hours, want):
    got = rule.fee(vehicle, hours)
    assert got == want, f"It returned {got}, expected {want}"

def test_discount_on_both_rules():
    """3 hours: 150 becomes 120, and 225 at the weekend becomes 180"""
    _fee(MemberDiscount(HourlyRate()), "car", 3, 120)
    _fee(MemberDiscount(WeekendRate()), "car", 3, 180)

def test_it_asks_the_inner_rule():
    """It also works with a rule that you've never seen"""
    class Flat:
        def fee(self, vehicle, hours):
            return 1000
    _fee(MemberDiscount(Flat()), "bike", 1, 800)

def test_cap():
    """10 hours would be 500. 2 hours are 100, and stay 100"""
    _fee(DailyCap(HourlyRate(), 300), "car", 10, 300)
    _fee(DailyCap(HourlyRate(), 300), "car", 2, 100)
    _fee(DailyCap(MemberDiscount(HourlyRate()), 300), "car", 10, 300)

def test_member_rule():
    """First the cap of 300, then 20% off"""
    _fee(member_rule(), "car", 10, 240)
    _fee(member_rule(), "car", 3, 120)
