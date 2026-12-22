def test_the_menu():
    """220 + 280 make 500"""
    got = voucher_pair([220, 180, 340, 280], 500)
    assert got is not None and sorted(got) == [0, 3], f"It returned {got}, expected (0, 3)"

def test_no_pair():
    """Two pairs exist, but not for this voucher"""
    got = voucher_pair([100, 200, 300], 1000)
    assert got is None, f"It returned {got}, expected None"
    got = voucher_pair([100, 200, 300], 300)
    assert got is not None and sorted(got) == [0, 1], f"It returned {got}, expected (0, 1)"

def test_a_long_menu():
    """100,000 prices, and the pair is at the very end"""
    got = voucher_pair(list(range(100_000)), 199_997)
    assert got is not None and sorted(got) == [99_998, 99_999], f"It returned {got}, expected (99998, 99999)"

def test_one_dish_is_not_two():
    """One dish at 250 doesn't make 500"""
    assert voucher_pair([300, 200], 500) is not None, "It should find 300 + 200 first"
    got = voucher_pair([250, 120], 500)
    assert got is None, f"It returned {got}, expected None"

def test_two_dishes_at_one_price():
    """Two dishes at 250 do"""
    got = voucher_pair([250, 120, 250], 500)
    assert got is not None and sorted(got) == [0, 2], f"It returned {got}, expected (0, 2)"
