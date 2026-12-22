_BEFORE = [0, 4, 5, 12, 15, 20]  # for the hours 4, 1, 7, 3, 5

def _between(first, last, want):
    got = orders_between(_BEFORE, first, last)
    assert got == want, f"From hour {first} to {last} it returned {got}, expected {want}"

def test_five_hours():
    """The hours 4, 1, 7, 3, 5"""
    got = totals_before([4, 1, 7, 3, 5])
    assert got == _BEFORE, f"It returned {got}, expected {_BEFORE}"

def test_no_hours():
    """No hours: only the 0. One hour: two totals"""
    got = totals_before([]), totals_before([9])
    assert got == ([0], [0, 9]), f"It returned {got[0]} and {got[1]}, expected [0] and [0, 9]"

def test_a_stretch():
    """Hours 1 to 3 have 1 + 7 + 3 orders"""
    _between(1, 3, 11)

def test_one_hour():
    """A stretch of one hour"""
    _between(2, 2, 7)

def test_the_whole_day():
    """From the first hour to the last"""
    _between(0, 4, 20)

def test_many_questions():
    """100,000 questions about 100,000 hours"""
    before = list(range(100_001))
    got = sum(orders_between(before, 0, k) for k in range(100_000))
    assert got == 5_000_050_000, f"The answers add up to {got}, expected 5,000,050,000"
