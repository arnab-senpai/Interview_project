def _ways(n, want):
    got = ways(n, [None] * (n + 1))
    assert got == want, f"For {n} steps it returned {got}, expected {want}"

def test_few_steps():
    """1 step: 1 way. 2 steps: 2 ways. 3 steps: 3 ways. 5 steps: 8 ways"""
    for n, want in [(1, 1), (2, 2), (3, 3), (4, 5), (5, 8)]:
        _ways(n, want)
    _ways(0, 1)

def _limited(n):
    """Stops soon if the same thing is worked out again and again, instead of running for years."""
    looks = [0]
    class Known(list):
        def __getitem__(self, i):
            looks[0] += 1
            return super().__getitem__(i)
    known = Known([None] * (n + 1))
    # A small case shows it first: without notes, nothing would be written down.
    small = [None] * 11
    ways(10, small)
    assert any(x is not None for x in small), "After ways(10, known), nothing stands in known. For many steps, this would take years"
    return ways(n, known), looks[0]

def test_many_steps():
    """80 steps, in a moment"""
    got, looks = _limited(25)
    assert looks < 500, f"For 25 steps, you looked into known {looks} times, expected fewer than 500. Is something worked out again although it's written down?"
    _ways(80, 37889062373143906)

def test_written_down():
    """After 10 steps, the answers for 2 to 10 stand in the list"""
    known = [None] * 11
    ways(10, known)
    want = [2, 3, 5, 8, 13, 21, 34, 55, 89]
    assert known[2:] == want, f"From place 2 on, known is {known[2:]}, expected {want}"
