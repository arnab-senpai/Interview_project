def _zones(city, want):
    got = zones(city)
    assert got == want, f"For {city} it returned {got}, expected {want}"

def test_three_zones():
    """The first one has 4 blocks"""
    _zones(["11000", "11011", "00010", "10000"], [4, 3, 1])

def test_corners_do_not_count():
    """Two blocks that touch only at a corner are two zones"""
    _zones(["10", "01"], [1, 1])

def test_nothing():
    """No block at all, and every block"""
    _zones(["000", "000"], [])
    _zones(["11", "11"], [4])

def test_one_big_zone():
    """100 × 100 blocks, and each one is counted once"""
    _zones(["1" * 100] * 100, [10000])
