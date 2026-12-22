def _order(*moves):
    order = Order("asha")
    for to, who in moves:
        before = order.status
        try:
            order.move(to, who)
        except NotAllowed:
            raise AssertionError(f"The {who} may move it from {before} to {to}, but it was refused")
    return order

_COOKING = [("accepted", "restaurant"), ("cooking", "restaurant")]
_READY = [*_COOKING, ("ready", "restaurant")]

def _refused(order, to, who):
    before = order.status
    try:
        order.move(to, who)
    except NotAllowed:
        assert order.status == before, f"The move was refused, but the status is {order.status}, expected {before}"
        return
    raise AssertionError(f"The {who} moved it from {before} to {to}, expected a NotAllowed")

def test_the_normal_way():
    """From placed to delivered"""
    order = _order(*_READY, ("delivered", "rider"))
    assert order.status == "delivered", f"The status is {order.status}, expected delivered"

def test_no_shortcut():
    """Not from placed to delivered, and nothing after the end"""
    _refused(_order(), "delivered", "rider")
    _refused(_order(), "cooking", "restaurant")
    _refused(_order(*_READY, ("delivered", "rider")), "cancelled", "customer")
    _refused(_order(("cancelled", "customer")), "accepted", "restaurant")

def test_wrong_person():
    """The customer can't accept, and the restaurant can't deliver"""
    _refused(_order(), "accepted", "customer")
    _refused(_order(*_READY), "delivered", "restaurant")

def test_cancel():
    """The customer until the cooking starts, and the restaurant until it's ready"""
    _order(("cancelled", "customer"))
    _order(("accepted", "restaurant"), ("cancelled", "customer"))
    _refused(_order(*_COOKING), "cancelled", "customer")
    _order(*_COOKING, ("cancelled", "restaurant"))
    _refused(_order(*_READY), "cancelled", "restaurant")

def test_history():
    """Each move with the person who made it. A refused one isn't in it"""
    order = _order(("accepted", "restaurant"))
    _refused(order, "delivered", "customer")
    order.move("cancelled", "customer")
    want = [("placed", "customer"), ("accepted", "restaurant"), ("cancelled", "customer")]
    assert order.history == want, f"The history is {order.history}, expected {want}"
