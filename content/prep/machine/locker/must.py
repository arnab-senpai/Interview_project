# == Lockers ==
def test_free_lockers_by_size():
    """The station counts its free lockers by size"""
    station, _, _, ids = new_station("S", "M", "S")
    expect("free_lockers()", station.free_lockers(), {"S": 2, "M": 1, "L": 0})
    assert len(set(ids)) == 3 and None not in ids, f"add_locker() must return a different id each time, got {ids}"


# == Delivering ==
def test_deliver_uses_a_locker_and_sends_a_code():
    """A delivery takes a locker and sends the code"""
    station, _, sent, ids = new_station("M")
    expect("the locker used", station.deliver("p1", "M"), ids[0])
    expect("free lockers", station.free_lockers(), {"S": 0, "M": 0, "L": 0})
    expect("codes sent", sent.codes, {"p1": "100001"})


def test_smallest_that_fits():
    """A parcel goes into the smallest free locker that fits"""
    station, _, _, (large, medium, small) = new_station("L", "M", "S")
    expect("locker for the first small parcel", station.deliver("p1", "S"), small)
    expect("locker for the second small parcel", station.deliver("p2", "S"), medium)
    expect("locker for the third small parcel", station.deliver("p3", "S"), large)


def test_a_large_parcel_needs_a_large_locker():
    """A large parcel is refused when only small lockers are free"""
    station, _, _, _ = new_station("S", "M")
    refused("an L parcel, with S and M free", lambda: station.deliver("p1", "L"))
    expect("free lockers", station.free_lockers(), {"S": 1, "M": 1, "L": 0})


# == Picking up ==
def test_the_code_opens_the_locker():
    """The code opens the right locker and frees it"""
    station, _, sent, ids = new_station("S", "S")
    station.deliver("p1", "S")
    station.deliver("p2", "S")
    expect("pick_up() with p2's code", station.pick_up(sent.codes["p2"]), {"parcel_id": "p2", "locker_id": ids[1]})
    expect("free lockers", station.free_lockers()["S"], 1)


def test_a_code_works_once():
    """A used code and a wrong code are refused"""
    station, _, sent, _ = new_station("S")
    station.deliver("p1", "S")
    station.pick_up(sent.codes["p1"])
    refused("a code that was used", lambda: station.pick_up(sent.codes["p1"]))
    refused("a code nobody was sent", lambda: station.pick_up("000000"))


# == Old parcels ==
def test_expired_codes_do_not_open():
    """After four days the code is refused and the locker is still taken"""
    station, clock, sent, _ = new_station("S")
    station.deliver("p1", "S")
    clock.at = 4 * DAY
    refused("a code from four days ago", lambda: station.pick_up(sent.codes["p1"]))
    expect("free lockers", station.free_lockers()["S"], 0)


def test_collect_expired():
    """Collecting takes out the old parcels only, and frees their lockers"""
    station, clock, sent, _ = new_station("S", "S")
    station.deliver("old", "S")
    clock.at = 2 * DAY
    station.deliver("new", "S")
    clock.at = 4 * DAY
    expect("collect_expired()", station.collect_expired(), ["old"])
    expect("free lockers", station.free_lockers()["S"], 1)
    expect("the new parcel", station.pick_up(sent.codes["new"])["parcel_id"], "new")
