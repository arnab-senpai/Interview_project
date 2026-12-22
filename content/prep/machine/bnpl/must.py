# == Stock ==
def test_inventory_lists_items_by_name():
    """The inventory lists every item by name"""
    expect("view_inventory()", new_shop().view_inventory(),
           [{"name": "lamp", "count": 2, "price": 500}, {"name": "pen", "count": 5, "price": 20}])


def test_seeding_again_adds_stock():
    """Seeding an item again adds to its count and sets its new price"""
    shop = new_shop()
    shop.seed_inventory("pen", 3, 25)
    expect("pens after 5 + 3", count(shop, "pen"), 8)
    expect("the new price", [r["price"] for r in shop.view_inventory() if r["name"] == "pen"], [25])


# == Paying now ==
def test_prepaid_takes_stock_and_money():
    """A PREPAID order takes the stock and charges the right amount"""
    charged = []
    shop = new_shop(charge=lambda user, amount: charged.append((user, amount)) or True)
    order = shop.buy("asha", {"pen": 2, "lamp": 1}, "PREPAID", DAY)
    assert order, "buy() must return the new order's id"
    expect("pens left", count(shop, "pen"), 3)
    expect("what charge() was called with", charged, [("asha", 540)])


def test_prepaid_leaves_credit_alone():
    """A PREPAID order does not touch the credit limit"""
    shop = new_shop()
    shop.buy("asha", {"pen": 1}, "PREPAID", DAY)
    expect("credit left", credit(shop), 1000)


# == Paying later ==
def test_bnpl_lowers_credit():
    """A BNPL order lowers the credit left and charges nothing"""
    charged = []
    shop = new_shop(charge=lambda user, amount: charged.append(amount) or True)
    shop.buy("asha", {"lamp": 1, "pen": 2}, "BNPL", DAY)
    expect("credit left after a 540 order", credit(shop), 460)
    expect("calls to charge()", charged, [])


def test_bnpl_stops_at_the_limit():
    """A BNPL order above the credit left is refused"""
    shop = new_shop(limit=600)
    shop.buy("asha", {"lamp": 1}, "BNPL", DAY)
    refused("500 more with 100 of credit left", lambda: shop.buy("asha", {"lamp": 1}, "BNPL", DAY))
    expect("credit left after the refusal", credit(shop), 100)


# == Dues ==
def test_dues_oldest_first():
    """Dues list unpaid BNPL orders, oldest first"""
    shop = new_shop()
    late = shop.buy("asha", {"pen": 1}, "BNPL", after(10))
    early = shop.buy("asha", {"pen": 2}, "BNPL", after(3))
    shop.buy("asha", {"pen": 1}, "PREPAID", after(1))
    expect("view_dues()", shop.view_dues("asha", after(12)), [
        {"order_id": early, "amount": 40, "bought_on": after(3), "status": "PENDING"},
        {"order_id": late, "amount": 20, "bought_on": after(10), "status": "PENDING"}])


def test_old_dues_are_delayed():
    """An unpaid order is DELAYED after its 30 days"""
    shop = new_shop()
    shop.buy("asha", {"pen": 1}, "BNPL", DAY)
    expect("status on day 45", [d["status"] for d in shop.view_dues("asha", after(45))], ["DELAYED"])


def test_clearing_gives_credit_back():
    """Paying an order removes it from the dues and gives its credit back"""
    shop = new_shop()
    first = shop.buy("asha", {"lamp": 1}, "BNPL", DAY)
    second = shop.buy("asha", {"pen": 1}, "BNPL", after(1))
    shop.clear_dues("asha", [first], after(5))
    expect("orders still due", [d["order_id"] for d in shop.view_dues("asha", after(5))], [second])
    expect("credit left", credit(shop, on=after(5)), 980)


# == Order history ==
def test_history_shows_every_order():
    """The status shows every order, paid or not"""
    shop = new_shop()
    a = shop.buy("asha", {"pen": 1}, "PREPAID", DAY)
    b = shop.buy("asha", {"pen": 2}, "BNPL", DAY)
    expect("order_status()", shop.order_status("asha", after(2)), {"credit_left": 960, "orders": [
        {"order_id": a, "method": "PREPAID", "amount": 20, "status": "PAID"},
        {"order_id": b, "method": "BNPL", "amount": 40, "status": "PENDING"}]})


def test_unknown_people_and_items_are_refused():
    """Unknown customers, items and methods are refused"""
    shop = new_shop()
    refused("a customer who never registered", lambda: shop.buy("ravi", {"pen": 1}, "PREPAID", DAY))
    refused("an item the shop does not have", lambda: shop.buy("asha", {"drum": 1}, "PREPAID", DAY))
    refused("a payment method called CASH", lambda: shop.buy("asha", {"pen": 1}, "CASH", DAY))
