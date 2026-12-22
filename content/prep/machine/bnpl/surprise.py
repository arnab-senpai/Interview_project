# == Blocked customers ==
def _late(shop, user, orders):
    return [shop.buy(user, {"pen": 1}, "BNPL", after(n)) for n in range(orders)]


def test_three_late_orders_block_bnpl():
    """Three delayed orders block BNPL, and PREPAID still works"""
    shop = new_shop()
    _late(shop, "asha", 3)
    refused("BNPL with three delayed orders", lambda: shop.buy("asha", {"pen": 1}, "BNPL", after(60)))
    expect("pens left after the refusal", count(shop, "pen"), 2)
    assert shop.buy("asha", {"pen": 1}, "PREPAID", after(60)), "PREPAID must still work for a blocked customer"


def test_two_late_orders_do_not_block():
    """Two delayed orders and one on time do not block"""
    shop = new_shop()
    _late(shop, "asha", 2)
    shop.buy("asha", {"pen": 1}, "BNPL", after(50))
    assert shop.buy("asha", {"pen": 1}, "BNPL", after(60)), "Only two orders are delayed, so BNPL must work"


def test_paying_unblocks():
    """Paying one of the three opens BNPL again"""
    shop = new_shop()
    orders = _late(shop, "asha", 3)
    shop.clear_dues("asha", orders[:1], after(60))
    assert shop.buy("asha", {"pen": 1}, "BNPL", after(60)), "Two delayed orders are left, so BNPL must work"


def test_blocked_users_lists_them_by_date():
    """blocked_users(on) depends on the date"""
    shop = new_shop()
    shop.register_user("ravi", 1000)
    _late(shop, "asha", 3)
    expect("blocked on day 32 (two are late)", shop.blocked_users(after(32)), [])
    expect("blocked on day 33 (three are late)", shop.blocked_users(after(33)), ["asha"])
