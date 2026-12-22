def test_two_minutes():
    """At least 7 orders: 4 + 3 in two minutes"""
    got = fewest_minutes([2, 3, 1, 2, 4, 3], 7)
    assert got == 2, f"It returned {got}, expected 2"

def test_one_big_minute():
    """One minute is enough on its own"""
    got = fewest_minutes([1, 4, 4], 4)
    assert got == 1, f"It returned {got}, expected 1"

def test_never():
    """The whole evening falls short, so 0"""
    got = fewest_minutes([1, 1, 1, 1], 11)
    assert got == 0, f"It returned {got}, expected 0"

def test_whole_evening():
    """Only all of it is enough"""
    got = fewest_minutes([1, 2, 3, 4, 5], 15)
    assert got == 5, f"It returned {got}, expected 5"

def test_long_evening():
    """50,000 quiet minutes, then a burst"""
    got = fewest_minutes([1] * 50_000 + [50, 50], 100)
    assert got == 2, f"It returned {got}, expected 2"
