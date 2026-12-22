def _is(a, b, want):
    got = edits(a, b)
    assert got == want, f"From {a[:20]!r} to {b[:20]!r} it returned {got}, expected {want}"

def test_one_letter():
    """One letter replaced, and nothing at all"""
    _is("idly", "idli", 1)
    _is("dosa", "dosa", 0)
    _is("abc", "xyz", 3)

def test_insert_and_delete():
    """A letter too many, a letter missing, and both"""
    _is("biriyani", "biryani", 1)
    _is("panir", "paneer", 2)
    _is("horse", "ros", 3)

def test_empty():
    """Nothing typed"""
    _is("", "dosa", 4)
    _is("dosa", "", 4)
    _is("", "", 0)

def test_long_texts():
    """300 letters each"""
    _is("ab" * 150, "ba" * 150, 2)

def test_closest():
    """The fewest changes win, and the first one if it's a tie"""
    for typed, menu, want in (("panir", ["paneer tikka", "paneer", "pani puri"], "paneer"), ("idly", ["dosa", "idli"], "idli"), ("xa", ["xb", "xc"], "xb")):
        got = closest(typed, menu)
        assert got == want, f"For {typed!r} it returned {got!r}, expected {want!r}"
