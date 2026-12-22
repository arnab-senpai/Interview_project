# == Refusals change nothing ==
def test_half_a_basket_is_not_taken():
    """One item of the basket is out of stock: nothing is taken"""
    shop = new_shop(limit=5000)
    refused("3 lamps when 2 are left", lambda: shop.buy("asha", {"pen": 2, "lamp": 3}, "BNPL", DAY))
    expect("pens left (the basket failed on lamps)", count(shop, "pen"), 5)
    expect("credit left", credit(shop), 5000)
    expect("orders in the history", shop.order_status("asha", DAY)["orders"], [])


def test_over_the_limit_keeps_stock():
    """A BNPL order over the limit leaves the stock as it was"""
    shop = new_shop(limit=100)
    refused("a 500 lamp with a limit of 100", lambda: shop.buy("asha", {"lamp": 1}, "BNPL", DAY))
    expect("lamps left", count(shop, "lamp"), 2)


def test_failed_payment_gives_stock_back():
    """The payment fails: the stock is back and there is no order"""
    shop = new_shop(charge=lambda user, amount: False)
    refused("charge() returned False", lambda: shop.buy("asha", {"pen": 2}, "PREPAID", DAY))
    expect("pens left", count(shop, "pen"), 5)
    expect("orders in the history", shop.order_status("asha", DAY)["orders"], [])


def test_empty_and_negative_baskets():
    """Baskets that are empty, or ask for 0 or -1, are refused"""
    shop = new_shop()
    refused("an empty basket", lambda: shop.buy("asha", {}, "BNPL", DAY))
    refused("0 pens", lambda: shop.buy("asha", {"pen": 0}, "BNPL", DAY))
    refused("-1 pens", lambda: shop.buy("asha", {"pen": -1}, "BNPL", DAY))
    expect("pens left", count(shop, "pen"), 5)


# == Money ==
def test_exactly_the_limit_is_allowed():
    """An order for exactly the credit left is allowed"""
    shop = new_shop(limit=500)
    shop.buy("asha", {"lamp": 1}, "BNPL", DAY)
    expect("credit left", credit(shop), 0)


def test_price_changes_do_not_touch_old_orders():
    """A new price does not change what an old order owes"""
    shop = new_shop()
    order = shop.buy("asha", {"pen": 2}, "BNPL", DAY)
    shop.seed_inventory("pen", 0, 90)
    expect("the old order's amount", [d["amount"] for d in shop.view_dues("asha", DAY)], [40])
    shop.clear_dues("asha", [order], DAY)
    expect("credit left after paying it", credit(shop), 1000)


def test_paying_twice_is_refused():
    """The same order cannot be paid twice"""
    shop = new_shop()
    order = shop.buy("asha", {"lamp": 1}, "BNPL", DAY)
    refused("the same order twice in one payment", lambda: shop.clear_dues("asha", [order, order], DAY))
    shop.clear_dues("asha", [order], DAY)
    refused("an order that is already paid", lambda: shop.clear_dues("asha", [order], DAY))
    expect("credit left (it must not pass the limit)", credit(shop), 1000)


def test_a_wrong_id_cancels_the_whole_payment():
    """One order id is wrong: no order is paid"""
    shop = new_shop()
    shop.register_user("ravi", 1000)
    mine = shop.buy("asha", {"pen": 1}, "BNPL", DAY)
    theirs = shop.buy("ravi", {"pen": 1}, "BNPL", DAY)
    refused("paying another customer's order", lambda: shop.clear_dues("asha", [mine, theirs], DAY))
    expect("orders asha still owes", [d["order_id"] for d in shop.view_dues("asha", DAY)], [mine])
    expect("orders ravi still owes", [d["order_id"] for d in shop.view_dues("ravi", DAY)], [theirs])


# == Dates ==
def test_day_30_is_on_time():
    """Day 30 is on time, day 31 is late"""
    shop = new_shop()
    shop.buy("asha", {"pen": 1}, "BNPL", DAY)
    expect("status on day 30", shop.view_dues("asha", after(30))[0]["status"], "PENDING")
    expect("status on day 31", shop.view_dues("asha", after(31))[0]["status"], "DELAYED")
    expect("status in the history on day 31", shop.order_status("asha", after(31))["orders"][0]["status"], "DELAYED")


def test_a_late_order_that_is_paid_is_paid():
    """A late order becomes PAID once it is cleared"""
    shop = new_shop()
    order = shop.buy("asha", {"pen": 1}, "BNPL", DAY)
    shop.clear_dues("asha", [order], after(40))
    expect("status on day 50", shop.order_status("asha", after(50))["orders"][0]["status"], "PAID")


# == Other people ==
def test_the_list_is_a_copy():
    """Changing the returned inventory does not change the shop"""
    shop = new_shop()
    rows = shop.view_inventory()
    rows[0]["count"] = 99
    rows.clear()
    expect("lamps in the shop", count(shop, "lamp"), 2)


def test_two_buyers_last_unit():
    """Two buyers want the last unit, and the second arrives while the first is paying"""
    got = []

    def charge(user, amount):
        if user == "asha":  # while asha's payment is running, ravi tries to buy the same watch
            try:
                shop.buy("ravi", {"watch": 1}, "PREPAID", DAY)
                got.append("ravi")
            except ShopError:
                pass
        return True

    shop = new_shop(charge=charge)
    shop.register_user("ravi", 1000)
    shop.seed_inventory("watch", 1, 300)
    try:
        shop.buy("asha", {"watch": 1}, "PREPAID", DAY)
        got.append("asha")
    except ShopError:
        raise AssertionError("asha paid and got no watch. Take the stock before you wait for the payment") from None
    assert got == ["asha"], "One watch was left and both asha and ravi bought it. Take the stock before you wait for the payment"
    expect("watches left", count(shop, "watch"), 0)
