# == Blocked keypad ==
def _wrong(station, times):
    for _ in range(times):
        refused("a wrong code", lambda: station.pick_up("000000"))


def test_five_wrong_codes_block():
    """After five wrong codes the right one is refused too, and it works again after 10 minutes"""
    station, clock, sent, _ = new_station("S")
    station.deliver("p1", "S")
    _wrong(station, 5)
    refused("the right code while the keypad is blocked", lambda: station.pick_up(sent.codes["p1"]))
    clock.at += 600
    expect("the right code after 10 minutes", station.pick_up(sent.codes["p1"])["parcel_id"], "p1")


def test_a_right_code_resets_the_count():
    """Four wrong codes, a right one, and four wrong ones do not block"""
    station, _, sent, _ = new_station("S", "S")
    station.deliver("p1", "S")
    station.deliver("p2", "S")
    _wrong(station, 4)
    station.pick_up(sent.codes["p1"])
    _wrong(station, 4)
    expect("a right code after 4 more", station.pick_up(sent.codes["p2"])["parcel_id"], "p2")


def test_tries_do_not_make_it_longer():
    """Tries during the block do not make it longer, and afterwards the count starts at zero"""
    station, clock, sent, _ = new_station("S")
    station.deliver("p1", "S")
    _wrong(station, 5)
    clock.at += 599
    _wrong(station, 5)
    clock.at += 1
    _wrong(station, 4)
    expect("the right code after the block and 4 wrong ones", station.pick_up(sent.codes["p1"])["parcel_id"], "p1")


def test_couriers_are_not_blocked():
    """A courier can deliver while the keypad is blocked"""
    station, _, _, ids = new_station("S")
    _wrong(station, 5)
    expect("the locker used", station.deliver("p1", "S"), ids[0])
