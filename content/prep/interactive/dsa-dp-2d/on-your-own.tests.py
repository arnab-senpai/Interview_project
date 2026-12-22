def _is(city, want):
    got = largest_square(city)
    assert got == want, f"For {city if len(city) < 9 else 'the big map'} it returned {got}, expected {want}"

def test_two_by_two():
    """A square with a side of 2"""
    _is(["10100", "10111", "11111", "10010"], 4)

def test_a_hole():
    """The hole in the middle spoils the big square"""
    _is(["111", "101", "111"], 1)
    _is(["1111", "1111", "1101", "1111"], 4)

def test_all_and_nothing():
    """Everything is served, or nothing"""
    _is(["111", "111", "111"], 9)
    _is(["000", "000"], 0)

def test_long_and_thin():
    """A long strip is no square"""
    _is(["1111111"], 1)
    _is(["1111", "1111"], 4)

def test_big_map():
    """300 × 300 blocks"""
    _is(["1" * 300] * 299 + ["0" + "1" * 299], 299 * 299)
