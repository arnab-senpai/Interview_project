def _refuses(call, when):
    try:
        call()
    except ValueError:
        return
    raise AssertionError(f"{when}, it should raise a ValueError")

def _order(steps):
    order = Order(300)
    for _ in range(steps):
        order.next()
    return order

def _status(order, want):
    assert order.status == want, f"The status is {order.status!r}, expected {want!r}"

def test_the_whole_way():
    """From placed to delivered"""
    for steps, want in enumerate(("placed", "cooking", "on the way", "delivered")):
        _status(_order(steps), want)
    _refuses(_order(3).next, "next after delivery")

def test_refunds():
    """Full price while placed, half while cooking"""
    for steps, want in ((0, 300), (1, 150)):
        order = _order(steps)
        got = order.cancel()
        assert got == want, f"The refund is {got}, expected {want}"
        _status(order, "cancelled")

def test_too_late_to_cancel():
    """On the way and delivered can't be cancelled, and the status stays"""
    for steps, want in ((2, "on the way"), (3, "delivered")):
        order = _order(steps)
        _refuses(order.cancel, f"cancel while it's {want}")
        _status(order, want)

def test_cancelled_is_the_end():
    """A cancelled order can't go on, and there is no second refund"""
    order = _order(1)
    order.cancel()
    _refuses(order.next, "next after a cancel")
    _refuses(order.cancel, "a second cancel")
    _status(order, "cancelled")

def test_two_orders():
    """Two orders don't share a stage"""
    a, b = Order(100), Order(200)
    a.next()
    _status(b, "placed")
