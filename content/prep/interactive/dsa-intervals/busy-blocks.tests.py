def _is(slots, want):
    got = [list(b) for b in busy([list(s) for s in slots])]
    assert got == want, f"For {slots} it returned {got}, expected {want}"

def test_two_blocks():
    """0-20 and 10-30 overlap, and 50-70 stands alone"""
    _is([[0, 20], [10, 30], [50, 70]], [[0, 30], [50, 70]])

def test_not_sorted():
    """The slots come in any order"""
    _is([[50, 70], [0, 20], [10, 30], [60, 90], [40, 45]], [[0, 30], [40, 45], [50, 90]])

def test_inside():
    """10-20 lies inside 0-60, so the block still ends at 60"""
    _is([[0, 60], [10, 20], [70, 80]], [[0, 60], [70, 80]])
    _is([[0, 60], [10, 20], [55, 80]], [[0, 80]])

def test_touching():
    """One ends at 40, and the next starts at 40"""
    _is([[40, 50], [10, 40]], [[10, 50]])

def test_none():
    """No slots, and the same slot twice"""
    _is([], [])
    _is([[5, 9], [5, 9]], [[5, 9]])
