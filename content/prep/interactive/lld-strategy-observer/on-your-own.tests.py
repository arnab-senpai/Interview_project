class _Log:
    def __init__(self):
        self.trips = []

    def on_trip(self, km, rupees):
        self.trips.append((km, rupees))

class _Broken:
    def on_trip(self, km, rupees):
        raise RuntimeError("bug in a listener")

def test_two_fares():
    """10 km costs 150 on a normal day and 300 in the rain"""
    assert NormalFare().price(10) == 150 and RainFare().price(10) == 300

def test_finish_uses_the_fare_in_use():
    """The desk charges with the fare it holds, and the fare can change"""
    desk = TripDesk(NormalFare())
    first = desk.finish(10)
    desk.fare = RainFare()
    assert (first, desk.finish(10)) == (150, 300)

def test_a_fare_you_never_saw():
    """A new kind of fare needs no change to the desk"""
    class Festival:
        def price(self, km):
            return 1
    assert TripDesk(Festival()).finish(10) == 1

def test_listeners_hear():
    """Everyone who subscribed hears about the trip"""
    desk, a, b = TripDesk(NormalFare()), _Log(), _Log()
    desk.subscribe(a)
    desk.subscribe(b)
    desk.finish(10)
    assert a.trips == [(10, 150)] and b.trips == [(10, 150)]

def test_one_listener_fails():
    """One listener fails: the next is told, and finish still returns the cost"""
    desk, log = TripDesk(NormalFare()), _Log()
    desk.subscribe(_Broken())
    desk.subscribe(log)
    assert desk.finish(10) == 150 and log.trips == [(10, 150)]
