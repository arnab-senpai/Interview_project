# == Refusals change nothing ==
def test_the_message_fails():
    """The message cannot be sent: the delivery is refused and the locker is free again"""
    station, _, sent, _ = new_station("S")
    sent.broken = True
    refused("send_code() raised an error", lambda: station.deliver("p1", "S"))
    expect("free lockers", station.free_lockers()["S"], 1)
    refused("the code that never arrived", lambda: station.pick_up("100001"))
    sent.broken = False
    assert station.deliver("p1", "S"), "the same parcel can be delivered once messages work again"


def test_the_same_parcel_twice():
    """A parcel that is already inside is refused"""
    station, _, sent, _ = new_station("S", "S")
    station.deliver("p1", "S")
    refused("p1 is already inside", lambda: station.deliver("p1", "S"))
    expect("free lockers", station.free_lockers()["S"], 1)
    station.pick_up(sent.codes["p1"])
    assert station.deliver("p1", "S"), "after the pick up, p1 may come again"


def test_unknown_sizes():
    """A size the station does not know is refused"""
    station, _, _, _ = new_station("S")
    refused("a locker of size XXL", lambda: station.add_locker("XXL"))
    refused("a parcel of size XXL", lambda: station.deliver("p1", "XXL"))


# == Codes ==
def test_new_code_may_repeat():
    """new_code() returns a code that is in use: another one is asked for"""
    station, _, sent, ids = new_station("S", "S", codes=["111111", "111111", "222222"])
    station.deliver("p1", "S")
    station.deliver("p2", "S")
    expect("codes sent", sent.codes, {"p1": "111111", "p2": "222222"})
    expect("who 111111 opens for", station.pick_up("111111")["parcel_id"], "p1")


def test_an_expired_code_is_still_in_use():
    """The code of an expired parcel is not given to anyone else while the parcel is inside"""
    station, clock, sent, _ = new_station("S", "S", codes=["111111", "111111", "222222"])
    station.deliver("p1", "S")
    clock.at = 5 * DAY
    station.deliver("p2", "S")
    expect("p2's code", sent.codes["p2"], "222222")


# == Time ==
def test_exactly_three_days():
    """The code works after exactly three days, and not one second later"""
    station, clock, sent, _ = new_station("S", "S")
    station.deliver("p1", "S")
    station.deliver("p2", "S")
    clock.at = 3 * DAY
    expect("nothing to collect yet", station.collect_expired(), [])
    expect("a pick up after three days", station.pick_up(sent.codes["p1"])["parcel_id"], "p1")
    clock.at = 3 * DAY + 1
    refused("one second too late", lambda: station.pick_up(sent.codes["p2"]))
    expect("collect_expired()", station.collect_expired(), ["p2"])


def test_longest_waiting_first():
    """Old parcels come out in the order they arrived, whatever their size"""
    station, clock, _, _ = new_station("S", "M", "L")
    for n, size in enumerate(["L", "S", "M"]):
        clock.at = n * 60
        station.deliver(f"p{n}", size)
    clock.at = 9 * DAY
    expect("collect_expired()", station.collect_expired(), ["p0", "p1", "p2"])
    expect("a second time", station.collect_expired(), [])
    expect("free lockers", station.free_lockers(), {"S": 1, "M": 1, "L": 1})


# == Other couriers ==
def test_a_free_small_locker_comes_back():
    """A locker that was freed is used before a larger one"""
    station, _, sent, (small, _) = new_station("S", "L")
    station.deliver("p1", "S")
    station.pick_up(sent.codes["p1"])
    expect("the locker for the next small parcel", station.deliver("p2", "S"), small)


def test_two_couriers_last_locker():
    """Two couriers want the last locker, and the second arrives while the first one's message is being sent"""
    station, _, sent, _ = new_station("S")
    got = []

    def second():
        try:
            station.deliver("p2", "S")
            got.append("p2")
        except LockerError:
            pass

    sent.meanwhile = second
    try:
        station.deliver("p1", "S")
        got.append("p1")
    except LockerError:
        raise AssertionError("the first parcel lost its place while its message was being sent. "
                             "Take the locker before you send the code") from None
    assert got == ["p1"], "One locker was free and two parcels went into it. Take the locker before you send the code"
    expect("the parcel in the locker", station.pick_up(sent.codes["p1"])["parcel_id"], "p1")
