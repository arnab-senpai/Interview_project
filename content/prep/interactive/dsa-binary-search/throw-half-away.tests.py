_LOG = [10, 20, 20, 35, 50, 80]

def _check(times, t, want):
    got = first_at_or_after(times, t)
    assert got == want, f"For {t} it returned {got}, expected {want}"

def test_between():
    """At or after 36: the 50, at position 4"""
    _check(_LOG, 36, 4)

def test_equal_times():
    """Two orders at 20: the first of them"""
    _check(_LOG, 20, 1)

def test_the_first():
    """Every order passes, and then only the last one"""
    _check(_LOG, 5, 0)
    _check(_LOG, 80, 5)

def test_nobody_after():
    """After everything: one past the end"""
    _check(_LOG, 99, 6)

def test_empty():
    """An empty list, and a list with one order"""
    _check([], 5, 0)
    _check([7], 8, 1)

def test_two_million():
    """2 million orders, 1,000 questions"""
    times = range(0, 4_000_000, 2)
    for t in range(3_990_001, 3_991_001):
        _check(times, t, (t + 1) // 2)
