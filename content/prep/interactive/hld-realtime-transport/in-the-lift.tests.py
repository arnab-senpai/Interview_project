def _saw(phone, want):
    assert phone.seen == want, f"The phone saw {phone.seen}, expected {want}"

def test_ids_count_up():
    """Three messages get the ids 1, 2 and 3"""
    stream = OrderStream()
    for text in ("placed", "cooking", "picked up"):
        stream.publish(text)
    want = [(1, "placed"), (2, "cooking"), (3, "picked up")]
    assert stream.log == want, f"The log is {stream.log}, expected {want}"

def test_everyone_connected_hears():
    """Two phones watch the same order"""
    stream, one, two = OrderStream(), Phone(), Phone()
    stream.phones = [one, two]
    stream.publish("placed")
    _saw(one, [(1, "placed")])
    _saw(two, [(1, "placed")])

def test_after_the_lift():
    """The phone saw 1 and 2, and comes back when 3 and 4 are out"""
    stream, phone = OrderStream(), Phone()
    for text in ("placed", "cooking", "picked up", "nearby"):
        stream.publish(text)
    stream.connect(phone, 2)
    _saw(phone, [(3, "picked up"), (4, "nearby")])
    stream.publish("delivered")
    _saw(phone, [(3, "picked up"), (4, "nearby"), (5, "delivered")])

def test_first_visit():
    """A phone that was never here gets everything"""
    stream, phone = OrderStream(), Phone()
    stream.publish("placed")
    stream.publish("cooking")
    stream.connect(phone, 0)
    _saw(phone, [(1, "placed"), (2, "cooking")])

def test_nothing_twice():
    """Connected, gone, and back without any news in between"""
    stream, phone = OrderStream(), Phone()
    stream.connect(phone, 0)
    stream.publish("placed")
    stream.disconnect(phone)
    stream.connect(phone, 1)
    stream.publish("cooking")
    _saw(phone, [(1, "placed"), (2, "cooking")])
