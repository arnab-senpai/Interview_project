def _check(rule, want):
    got = run_rule(rule.split())
    assert got == want, f"For {rule} it returned {got}, expected {want}"

def test_two_biryanis():
    """Two biryanis at 250, minus a coupon of 50"""
    _check("250 2 * 50 -", 450)

def test_order_matters():
    """10 4 - is 6, not -6"""
    _check("10 4 -", 6)

def test_nested():
    """(2 + 3) * (10 - 4)"""
    _check("2 3 + 10 4 - *", 30)
    _check("-5 3 +", -2)

def test_one_number():
    """A rule that is only a number"""
    _check("99", 99)
