def _is(x, n, want):
    got = power(x, n)
    assert abs(got - want) <= 1e-9 * max(1, abs(want)), f"power({x}, {n}) returned {got}, expected {want}"

def test_power():
    """Even and odd numbers of weeks"""
    _is(3, 5, 243)
    _is(2, 12, 4096)
    _is(1.018, 52, 1.018 ** 52)

def test_zero():
    """Anything to the power of 0 is 1"""
    _is(5, 0, 1)
    _is(5, 1, 5)

def test_few_steps():
    """A million weeks, in at most 60 multiplications"""
    class Counted(float):
        times = 0
        def __mul__(self, other):
            Counted.times += 1
            assert Counted.times <= 60, "More than 60 multiplications. Square x, and halve n"
            return Counted(float(self) * float(other))
        __rmul__ = __mul__
    got = power(Counted(1.000001), 1_000_000)
    assert abs(got - 1.000001 ** 1_000_000) < 1e-6, f"It returned {got}, expected about 2.718"

def test_negative():
    """Back in time"""
    _is(2, -2, 0.25)
    _is(10, -1, 0.1)
