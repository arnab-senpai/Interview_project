def _is(sizes, want):
    got = merge_cost(sizes)
    assert got == want, f"For {sizes[:8]} it returned {got}, expected {want}"

def test_four_files():
    """2 + 3 = 5, then 4 + 5 = 9, then 6 + 9 = 15. Together: 29"""
    _is([4, 3, 2, 6], 29)

def test_new_file_may_wait():
    """The new file isn't always one of the next two"""
    _is([5, 5, 5, 5], 40)
    _is([5, 1, 8, 2, 9, 3], 65)

def test_one_or_none():
    """One file or none costs nothing, and two cost their sum"""
    _is([7], 0)
    _is([], 0)
    _is([7, 1], 8)

def test_many_files():
    """20,000 files. Sorting after each merge would take too long"""
    _is([1] * 16384, 14 * 16384)
    got = merge_cost(list(range(20000, 0, -1)))
    assert got > 0
