def test_one_late_day_allowed():
    """One late day allowed: four days"""
    got = longest_good_spell([False, True, False, False, True, False], 1)
    assert got == 4, f"It returned {got}, expected 4"

def test_none_allowed():
    """No late days allowed"""
    got = longest_good_spell([True, True], 0)
    assert got == 0, f"It returned {got}, expected 0"
    got = longest_good_spell([False, False, True, False], 0)
    assert got == 2, f"It returned {got}, expected 2"

def test_everything_fits():
    """More late days allowed than there are"""
    got = longest_good_spell([True, False, True], 5)
    assert got == 3, f"It returned {got}, expected 3"

def test_no_days():
    """No days at all"""
    got = longest_good_spell([], 2)
    assert got == 0, f"It returned {got}, expected 0"

def test_many_days():
    """200,000 days"""
    got = longest_good_spell([i % 10 == 0 for i in range(200_000)], 3)
    assert got == 39, f"It returned {got}, expected 39"
