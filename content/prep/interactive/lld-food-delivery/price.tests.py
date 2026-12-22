def _bill(price, items, km, want):
    got = [tuple(line) for line in price.lines(items, km)]
    assert got == want, f"{items} over {km} km: it returned {got}, expected {want}"

def test_short_way():
    """Two dosas and a coffee, 1.5 km away"""
    _bill(Standard(), [(12000, 2), (4000, 1)], 1.5, [("food", 28000), ("delivery", 2000), ("tax", 1400)])
    _bill(Standard(), [(990, 1)], 2, [("food", 990), ("delivery", 2000), ("tax", 49)])

def test_long_way():
    """3.2 km: one kilometre and a started one after the second"""
    _bill(Standard(), [(10000, 1)], 3.2, [("food", 10000), ("delivery", 4000), ("tax", 500)])
    _bill(Standard(), [(10000, 1)], 5, [("food", 10000), ("delivery", 5000), ("tax", 500)])

def test_coupon():
    """20 percent of 12000 is 2400"""
    price = Coupon(Standard(), 20, 3000, 10000)
    _bill(price, [(12000, 1)], 1, [("food", 12000), ("delivery", 2000), ("tax", 600), ("coupon", -2400)])

def test_at_most():
    """20 percent of 24000 would be 4800, but 3000 is the limit"""
    price = Coupon(Standard(), 20, 3000, 10000)
    _bill(price, [(12000, 2)], 1, [("food", 24000), ("delivery", 2000), ("tax", 1200), ("coupon", -3000)])

def test_too_little_food():
    """It starts at 10000. With 9999 there's no line, and with 10000 there is"""
    price = Coupon(Standard(), 20, 3000, 10000)
    _bill(price, [(9999, 1)], 1, [("food", 9999), ("delivery", 2000), ("tax", 499)])
    _bill(price, [(10000, 1)], 1, [("food", 10000), ("delivery", 2000), ("tax", 500), ("coupon", -2000)])

def test_coupon_in_a_coupon():
    """Two coupons, one around the other. Both look at the price of the food"""
    price = Coupon(Coupon(Standard(), 10, 9000, 0), 50, 1000, 0)
    want = [("food", 10000), ("delivery", 2000), ("tax", 500), ("coupon", -1000), ("coupon", -1000)]
    _bill(price, [(10000, 1)], 1, want)
