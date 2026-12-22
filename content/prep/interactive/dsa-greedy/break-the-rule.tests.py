def test_big_first():
    """60 is 50 + 10, and 99 is 50 + 30 + 10 + 9 ones"""
    for amount, want in ((60, 2), (99, 12), (1, 1), (0, 0)):
        got = big_first([1, 10, 30, 50], amount)
        assert got == want, f"For {amount} it returned {got}, expected {want}"

def _loss(vouchers, limit, want):
    got = first_loss(vouchers, limit)
    assert got == want, f"For {vouchers} it returned {got}, expected {want}"

def test_it_loses():
    """With 1, 3 and 4, the amount 6 is 3 + 3"""
    _loss([1, 3, 4], 50, 6)
    _loss([1, 15, 25], 100, 30)

def test_normal_money_is_fine():
    """With 1, 2, 5, 10, 20, 50 the rule is always right"""
    _loss([1, 2, 5, 10, 20, 50], 200, None)
    _loss([1, 3, 4], 5, None)
    _loss([1, 3, 4], 6, 6)
