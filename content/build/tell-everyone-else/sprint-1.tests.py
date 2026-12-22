class Crash(BaseException):
    pass

class CrashingStream(Stream):
    """Crashes, or refuses, when an event is published."""
    crash, refuse = False, ()
    def publish(self, event, lane):
        if self.crash:
            raise Crash
        if event.order in self.refuse:
            raise Failed("not now")
        super().publish(event, lane)

def _new():
    shop, stream, kitchen = Shop(), CrashingStream(), Kitchen()
    return Messenger(shop, stream, kitchen), shop, stream

def _events(stream):
    return sorted((e.order, e.state) for lane in stream.lanes for e in lane)

def test_the_event_is_saved_with_the_order():
    """An order is saved. The event is in the outbox, also if the stream is down"""
    app, shop, stream = _new()
    stream.crash = True
    try:
        app.save("order 7", "placed")
    except Crash:
        assert False, "save used the stream. It should only write into the shop's database"
    assert shop.orders == {"order 7": "placed"}, f"the shop has the orders {shop.orders}"
    got = [(e.order, e.state) for e in shop.outbox]
    assert got == [("order 7", "placed")], f"the outbox has {got}"

def test_both_in_one_transaction():
    """There is no moment in which the order is saved and the event is not"""
    app, shop, stream = _new()
    commits = []
    class Watch(ShopTx):
        def commit(self):
            super().commit()
            commits.append((len(shop.orders), len(shop.outbox)))
    shop.begin = lambda: Watch(shop)
    app.save("order 7", "placed")
    assert commits == [(1, 1)], f"after each commit, there were so many orders and events: {commits}"

def test_the_relay_empties_the_outbox():
    """Two events are in the outbox. After relay, both are in the stream, and the outbox is empty"""
    app, shop, stream = _new()
    tx = shop.begin()
    tx.add_event("order 1", "placed")
    tx.add_event("order 2", "placed")
    tx.commit()
    app.relay()
    assert _events(stream) == [("order 1", "placed"), ("order 2", "placed")], f"the stream has {_events(stream)}"
    assert shop.outbox == [], f"the outbox still has {shop.outbox}"

def test_a_crash_loses_nothing():
    """The relay crashes while it publishes. The event is still in the outbox"""
    app, shop, stream = _new()
    tx = shop.begin()
    tx.add_event("order 1", "placed")
    tx.commit()
    stream.crash = True
    try:
        app.relay()
    except Crash:
        pass
    assert len(shop.outbox) == 1, "the event wasn't published, and it's not in the outbox any more"
    stream.crash = False
    app.relay()
    assert _events(stream) == [("order 1", "placed")], f"the relay ran again, and the stream has {_events(stream)}"

def test_a_refused_event_stays():
    """The stream refuses the event of order 1. It stays in the outbox, and relay doesn't fail"""
    app, shop, stream = _new()
    tx = shop.begin()
    tx.add_event("order 1", "placed")
    tx.commit()
    stream.refuse = ("order 1",)
    try:
        app.relay()
    except Failed:
        assert False, "the stream refused an event, and relay passed the error on"
    assert len(shop.outbox) == 1, "the stream refused the event, and it's not in the outbox any more"
    stream.refuse = ()
    app.relay()
    assert _events(stream) == [("order 1", "placed")], f"the relay ran again, and the stream has {_events(stream)}"
