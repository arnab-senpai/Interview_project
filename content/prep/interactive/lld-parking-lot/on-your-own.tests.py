def _refuses(call, when):
    try:
        call()
    except ValueError:
        return
    raise AssertionError(f"{when}, it should raise a ValueError")

def _station():
    lockers = [Locker("L", 3), Locker("S", 1), Locker("M", 2)]
    return LockerStation(lockers, SmallestFirst()), lockers

def test_smallest_that_fits():
    """The smallest free locker that is big enough"""
    _, lockers = _station()
    lockers[2].parcel = "books"
    got = [getattr(SmallestFirst().pick(lockers, size), "name", None) for size in (1, 2, 4)]
    assert got == ["S", "L", None], f"It picked {got}, expected S, L and None"

def test_drop_and_pick_up():
    """A parcel goes in and comes out, and the locker is free again"""
    station, lockers = _station()
    code = station.drop("shoes", 2)
    assert lockers[2].parcel == "shoes", f"Locker M holds {lockers[2].parcel}, expected shoes"
    got = station.pick_up(code)
    assert got == "shoes", f"It returned {got}, expected shoes"
    assert lockers[2].parcel is None, "After the pick-up, the locker should be free"

def test_full():
    """Only a small locker is free, so a large parcel is refused"""
    station, _ = _station()
    station.drop("table", 3)
    _refuses(lambda: station.drop("chair", 3), "When nothing fits")

def test_a_code_works_once():
    """Yesterday's code doesn't open today's parcel"""
    station, _ = _station()
    old = station.drop("shoes", 3)
    station.pick_up(old)
    new = station.drop("books", 3)
    assert old != new, "The same code was given out twice"
    _refuses(lambda: station.pick_up(old), "For a used code")
    _refuses(lambda: station.pick_up("nonsense"), "For a wrong code")

def test_listeners():
    """Everyone hears about a parcel, even if one listener crashes"""
    class Broken:
        def parcel_ready(self, parcel, code):
            raise RuntimeError("no signal")
    class Sms:
        sent = ()
        def parcel_ready(self, parcel, code):
            self.sent += ((parcel, code),)
    station, _ = _station()
    sms = Sms()
    station.subscribe(Broken())
    station.subscribe(sms)
    code = station.drop("shoes", 1)
    assert sms.sent == (("shoes", code),), f"The listener heard {sms.sent}"

def test_another_rule():
    """A station with a rule from our test"""
    class First:
        def pick(self, lockers, size):
            return lockers[0]
    _, lockers = _station()
    LockerStation(lockers, First()).drop("ring", 1)
    assert lockers[0].parcel == "ring", "The station should use the rule it was given"
