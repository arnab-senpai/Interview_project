from datetime import date, timedelta

DAY = date(2027, 1, 1)


def after(days):
    """The date this many days after 1 January 2027."""
    return DAY + timedelta(days=days)


class _Entry:
    """Your class, with a clear message for a method that is not there yet."""

    def __init__(self, target):
        self.__dict__["_target"] = target

    def __getattr__(self, name):
        if not hasattr(self._target, name):
            raise AssertionError(f"{type(self._target).__name__} has no method {name}() yet")
        return getattr(self._target, name)


def new_shop(charge=lambda user_id, amount: True, limit=1000):
    """A shop with 5 pens at 20, 2 lamps at 500, and the customer asha."""
    if "Shop" not in globals():
        raise AssertionError("Your file has no class named Shop yet")
    shop = _Entry(Shop(charge))
    shop.seed_inventory("pen", 5, 20)
    shop.seed_inventory("lamp", 2, 500)
    shop.register_user("asha", limit)
    return shop


def expect(what, got, wanted):
    assert got == wanted, f"{what}: got {got!r}, expected {wanted!r}"


def refused(why, action):
    """The action must raise ShopError."""
    if "ShopError" not in globals():
        raise AssertionError("Your file has no class named ShopError yet")
    try:
        action()
    except ShopError:
        return
    raise AssertionError(f"The shop should refuse this with ShopError: {why}")


def count(shop, name):
    rows = shop.view_inventory()
    assert rows is not None, "view_inventory() returned None, expected a list"
    return {r["name"]: r["count"] for r in rows}.get(name)


def credit(shop, user="asha", on=DAY):
    status = shop.order_status(user, on)
    assert status is not None, "order_status() returned None, expected a dict"
    return status["credit_left"]
