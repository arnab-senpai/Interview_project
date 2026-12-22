def _check(days, want):
    got = longest_balanced(days)
    assert got == want, f"For {days[:20]!r} it returned {got}, expected {want}"

def test_seven_days():
    """The first six of seven days"""
    _check("TTLTLLT", 6)

def test_never():
    """Always on time, and no days at all"""
    _check("TTT", 0)
    _check("", 0)

def test_in_the_middle():
    """The stretch starts and ends inside the list"""
    _check("TTTTLLTTT", 4)

def test_everything():
    """All days"""
    _check("LT", 2)
    _check("LLTT", 4)

def test_many_days():
    """200,000 days"""
    _check("T" * 100_000 + "L" * 100_000, 200_000)
