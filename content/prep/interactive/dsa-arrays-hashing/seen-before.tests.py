def test_a_double_tap():
    """102 is paid twice"""
    got = first_repeat([101, 102, 103, 102])
    assert got == 102, f"It returned {got}, expected 102"

def test_no_repeat():
    """No repeats: None"""
    got = first_repeat([101, 102, 103])
    assert got is None, f"It returned {got}, expected None"

def test_the_first_one():
    """Two IDs repeat: return the one whose second tap comes first"""
    got = first_repeat([1, 2, 2, 1])
    assert got == 2, f"It returned {got}, expected 2"

def test_a_night_of_payments():
    """200,000 payments, and the last one is a repeat"""
    got = first_repeat([*range(200_000), 5])
    assert got == 5, f"It returned {got}, expected 5"
