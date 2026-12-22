def _check(box, amount, want):
    got = make_change(box, amount)
    assert got == want, f"It returned {got}, expected {want}"

def test_simple_change():
    """13 rupees: 10 + 2 + 1"""
    _check({1: 5, 2: 5, 10: 5}, 13, [10, 2, 1])

def test_not_enough_of_one():
    """Only one ten is left, so fives take over"""
    _check({10: 1, 5: 4, 1: 5}, 28, [10, 5, 5, 5, 1, 1, 1])

def test_no_change_needed():
    """No change needed, and then 5"""
    _check({10: 1, 5: 1}, 0, [])
    _check({10: 1, 5: 1}, 5, [5])

def test_impossible():
    """12 rupees from a ten and a five doesn't work, and the box stays full"""
    box = {10: 1, 5: 1}
    _check(box, 12, None)
    assert box == {10: 1, 5: 1}, f"The box is now {box}, but nothing was paid out"

def test_box_gets_smaller():
    """The same change twice, until the box has no tens"""
    box = {10: 1, 5: 2}
    _check(box, 10, [10])
    assert box == {10: 0, 5: 2}, f"The box is now {box}, expected {{10: 0, 5: 2}}"
    _check(box, 10, [5, 5])
    _check(box, 10, None)
