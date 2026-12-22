def _after(events):
    order = Order()
    for e in events.split():
        getattr(order, e)()
    return order

def _status(events, want):
    got = _after(events).status()
    assert got == want, f"After '{events}' the status is {got!r}, expected {want!r}"

def test_the_normal_way():
    """Placed, cooking, delivered"""
    _status("", "placed")
    _status("cook", "cooking")
    _status("cook deliver", "delivered")

def test_refunds():
    """100% before the cooking, and 50% after it has begun"""
    for events, want in (("", 100), ("cook", 50)):
        order = _after(events)
        got = order.cancel()
        assert got == want, f"The refund is {got}, expected {want}"
        assert order.status() == "cancelled", f"The status is {order.status()!r}"

def test_not_allowed():
    """Seven things that nobody may do"""
    for events, event in (("", "deliver"), ("cook", "cook"), ("cook deliver", "cancel"), ("cook deliver", "cook"),
                          ("cancel", "cook"), ("cancel", "cancel"), ("cook cancel", "deliver")):
        order = _after(events)
        before = order.status()
        try:
            getattr(order, event)()
        except ValueError as error:
            assert before in str(error), f"The text {str(error)!r} should contain {before!r}"
        else:
            raise AssertionError(f"{event} was allowed for an order that is {before}")
        assert order.status() == before, f"{event} was refused, but the status changed to {order.status()}"
