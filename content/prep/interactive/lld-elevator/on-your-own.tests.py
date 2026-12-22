def _train(seats, *people):
    train = Train(seats)
    for person, start, end in people:
        train.wait(person, start, end)
    return train

def _all(train, count, want):
    for _ in range(200):
        if len(train.arrived) == count:
            break
        train.tick()
    got = list(train.arrived)
    assert got == want, f"After at most 200 ticks, these people arrived: {got}, expected {want}"

def test_one_person():
    """Asha goes from 0 to 2: open, drive, drive, open. After three ticks she's still in the train"""
    train = _train(4, ("asha", 0, 2))
    places = []
    for _ in range(3):
        train.tick()
        places.append(train.at)
    assert places == [0, 1, 2], f"After each tick, the train is at {places}, expected [0, 1, 2]"
    assert list(train.arrived) == [], f"The doors are still closed, but these arrived: {train.arrived}"
    train.tick()
    assert list(train.arrived) == ["asha"], f"After four ticks, these arrived: {train.arrived}, expected ['asha']"

def test_wrong_direction_waits():
    """Ravi wants to go down from 2. On the way up to 4 the train passes him"""
    train = _train(4, ("asha", 0, 4), ("ravi", 2, 1))
    _all(train, 2, ["asha", "ravi"])
    assert train.at == 1, f"The train is at {train.at}, expected 1"

def test_doors_open_once():
    """At station 2, one gets out and one gets in. That's one tick, and not two"""
    train = _train(1, ("asha", 0, 2), ("ravi", 2, 3))
    for _ in range(6):
        train.tick()
    got = (train.at, list(train.arrived))
    assert got == (3, ["asha", "ravi"]), f"After six ticks, station and arrivals are {got}, expected (3, ['asha', 'ravi'])"

def test_full():
    """Two seats and three people. The third waits until the train comes by again"""
    train = _train(2, ("asha", 1, 3), ("ravi", 1, 4), ("meena", 1, 2))
    _all(train, 3, ["asha", "ravi", "meena"])

def test_first_come_first_served():
    """Two get in at the same station, and get out at the same one, in their order"""
    train = _train(3, ("ravi", 1, 3), ("asha", 1, 3), ("meena", 2, 3))
    _all(train, 3, ["ravi", "asha", "meena"])

def test_called_while_driving():
    """The train is at 3 on the way to 5, when somebody at 1 and somebody at 4 call"""
    train = _train(3, ("asha", 0, 5))
    for _ in range(4):
        train.tick()
    assert train.at == 3, f"After four ticks, the train is at {train.at}, expected 3"
    train.wait("ravi", 1, 0)
    train.wait("meena", 4, 5)
    _all(train, 3, ["asha", "meena", "ravi"])

def test_nothing_to_do():
    """With nobody there, it stays where it is. And from 3 to 3 is refused"""
    train = _train(2)
    for _ in range(5):
        train.tick()
    assert train.at == 0, f"With nobody there, the train went to {train.at}, expected 0"
    try:
        train.wait("asha", 3, 3)
    except ValueError:
        return
    raise AssertionError("From station 3 to station 3, it should raise a ValueError")
