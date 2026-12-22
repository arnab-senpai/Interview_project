def _check(times, want):
    got = earliest(times)
    assert got == want, f"It returned {got}, expected {want}"

def test_turned():
    """The front part is at the back"""
    _check([40, 50, 60, 70, 10, 20, 30], 10)
    _check([30, 10, 20], 10)

def test_not_turned():
    """A list that was never turned, and then one with a late start"""
    _check([10, 20, 30], 10)
    _check([20, 30, 40, 50, 10], 10)

def test_two():
    """Two times, and then one"""
    _check([2, 1], 1)
    _check([5], 5)

def test_long_and_turned():
    """200,000 times, turned 300 times in different places"""
    n = 200_000
    base = list(range(n)) * 2

    class Looks:
        """A list that counts how often you look at it."""
        def __init__(self, start):
            self.start, self.count = start, 0
        def __len__(self):
            return n
        def __getitem__(self, i):
            self.count += 1
            return base[self.start + (i + n if i < 0 else i)]

    for start in range(1, n, n // 300):
        times = Looks(start)
        got = earliest(times)
        assert got == 0, f"It returned {got}, expected 0"
        assert times.count <= 60, "It looks at too many times. Halve the list instead."
