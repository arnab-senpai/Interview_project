class RefusingStream(Stream):
    refuse = ()
    def publish(self, event, lane):
        if event.order in self.refuse:
            raise Failed("not now")
        super().publish(event, lane)

def _new(events=()):
    shop, stream, kitchen = Shop(), RefusingStream(), Kitchen()
    stream.lanes[0] = list(events)
    return Messenger(shop, stream, kitchen), shop, stream, kitchen

def _consume(app, times):
    for _ in range(times):
        try:
            app.consume(0)
        except BadEvent:
            pass

def test_events_of_one_order_share_a_lane():
    """All events of an order go into one lane, whatever their number is. All four lanes are used"""
    app, *_ = _new()
    used = set()
    for order in (f"order {n}" for n in range(50)):
        lanes = {app.lane_of(Event(number, order, "placed")) for number in range(1, 9)}
        assert len(lanes) == 1, f"the events of {order} go into the lanes {sorted(lanes)}"
        used |= lanes
    assert used == {0, 1, 2, 3}, f"50 orders use only the lanes {sorted(used)}"

def test_nobody_overtakes_a_refused_event():
    """The stream refuses order 1. The events behind it wait, and go out in line the next time"""
    app, shop, stream, kitchen = _new()
    tx = shop.begin()
    for order in ("order 1", "order 2", "order 3"):
        tx.add_event(order, "placed")
    tx.commit()
    stream.refuse = ("order 1",)
    try:
        app.relay()
    except Failed:
        pass
    sent = sum(len(lane) for lane in stream.lanes)
    assert sent == 0, f"the first event was refused, and {sent} others went out before it"
    stream.refuse = ()
    app.relay()
    sent = sum(len(lane) for lane in stream.lanes)
    assert sent == 3, f"the stream works again, and {sent} of 3 events went out"

BAD, GOOD = Event(1, "order 1 broken", "placed"), Event(2, "order 2", "placed")

def test_a_broken_event_is_parked():
    """An event can't be done. After 3 tries, it is parked, and the next one gets its turn"""
    app, shop, stream, kitchen = _new([BAD, GOOD])
    _consume(app, 2)
    assert kitchen.parked == [], "the event was parked before the third try"
    _consume(app, 2)
    assert kitchen.parked == [BAD], f"after 3 tries, the parked events are {kitchen.parked}"
    assert kitchen.cooked == {"order 2": 1}, f"the event behind the broken one should be done, and the kitchen has {kitchen.cooked}"

def test_good_events_are_not_parked():
    """Events that work are done at the first try"""
    app, shop, stream, kitchen = _new([GOOD, GOOD])
    _consume(app, 2)
    assert kitchen.cooked == {"order 2": 1} and kitchen.parked == [], f"cooked: {kitchen.cooked}, parked: {kitchen.parked}"
