def _all(got, want):
    assert isinstance(got, list), f"It returned {got}, expected a list of ways"
    assert sorted(map(sorted, got)) == sorted(map(sorted, want)), f"It returned {got}, expected {want}"

def test_spend():
    """A voucher for 100, and the same dish may come again"""
    _all(spend([20, 40, 60, 80], 100), [[20] * 5, [20, 20, 20, 40], [20, 20, 60], [20, 40, 40], [20, 80], [40, 60]])

def test_no_way():
    """30 can't be reached with 20 and 40"""
    _all(spend([20, 40], 30), [])
    _all(spend([90], 90), [[90]])

def test_once():
    """Now each dish only once"""
    _all(spend_once([40], 80), [])
    _all(spend_once([60, 20, 80, 40], 100), [[20, 80], [40, 60]])

def test_same_prices():
    """Two dishes for 20: both may be taken, but no answer comes twice"""
    _all(spend_once([20, 20, 40, 60, 80], 100), [[20, 20, 60], [20, 80], [40, 60]])
    prices = [30, 10, 20]
    spend_once(prices, 30)
    assert prices == [30, 10, 20], "You changed the caller's list. Sort a copy"

def test_twenty_the_same():
    """Twenty dishes for 10, a voucher for 50, and one answer"""
    _all(spend_once([10] * 20, 50), [[10] * 5])
