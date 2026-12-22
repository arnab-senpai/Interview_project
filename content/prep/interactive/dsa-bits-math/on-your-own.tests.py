def _is(riders, want):
    got = never_meet(riders)
    assert got == want, f"For {riders if len(riders) < 9 else 'the long list'} it returned {got}, expected {want}"

def test_one_pair():
    """The third rider meets both"""
    _is(["Mon Tue", "Wed", "Tue Wed"], 1)

def test_nobody_and_everybody():
    """All together, and all apart"""
    _is(["Mon", "Mon Sun", "Mon Fri"], 0)
    _is(["Mon", "Tue", "Wed"], 3)
    _is([], 0)

def test_same_week():
    """Two riders with the same days do meet"""
    _is(["Sat Sun", "Sat Sun"], 0)
    _is(["Sat Sun", "Sat Sun", "Mon"], 2)

def test_no_days():
    """Riders without any day meet nobody, not even each other"""
    _is(["", "", ""], 3)
    _is(["", "Mon"], 1)

def test_many_riders():
    """20,000 riders"""
    _is(["Mon Tue", "Tue Wed", "Thu", "Sun Mon"] * 5000, 5000 * 5000 * 4)
