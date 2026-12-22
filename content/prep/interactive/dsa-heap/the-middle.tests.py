def _is(times, want):
    got = medians(times)
    assert got == want, f"For {times} it returned {got}, expected {want}"

def test_five_times():
    """30, then 30 and 50, and so on"""
    _is([30, 50, 20, 40, 60], [30, 40, 30, 35, 40])

def test_two_equal():
    """The same time twice"""
    _is([25, 25, 25], [25, 25, 25])
    _is([1, 2], [1, 1.5])

def test_falling():
    """Each delivery is faster than the last"""
    _is([50, 40, 30, 20, 10], [50, 45, 40, 35, 30])

def test_many_times():
    """20,000 deliveries, compared with sorting"""
    times = [(i * 7919) % 20011 for i in range(20000)]
    got = medians(times)
    for n in (1, 2, 777, 20000):
        part = sorted(times[:n])
        want = (part[(n - 1) // 2] + part[n // 2]) / 2
        assert got[n - 1] == want, f"After {n} deliveries: {got[n - 1]}, expected {want}"
