def _is(shifts, want):
    got = most_at_once(shifts)
    assert got == want, f"For {shifts[:5]} it returned {got}, expected {want}"

def test_three_at_once():
    """Between 40 and 60 there are three"""
    _is([[0, 60], [20, 80], [40, 100], [90, 120]], 3)

def test_all_apart():
    """Shifts with breaks between them, one shift, and none"""
    _is([[0, 10], [20, 30], [40, 50]], 1)
    _is([[5, 9]], 1)
    _is([], 0)

def test_hand_over():
    """One goes at 60, and another comes at 60"""
    _is([[0, 60], [60, 120]], 1)
    _is([[60, 120], [0, 60], [30, 60], [60, 90]], 2)

def test_many_shifts():
    """20,000 shifts of 500 minutes, one more each minute"""
    _is([[i, i + 500] for i in range(20000)], 500)
