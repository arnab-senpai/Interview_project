def _far(city, want):
    """want: the same map with a digit for each distance, and - for what can't be reached."""
    got = distances(city)
    for r, row in enumerate(want):
        for c, sign in enumerate(row):
            is_ = got.get((r, c))
            should = None if sign in "-#" else int(sign)
            assert is_ == should, f"Block ({r}, {c}) has {is_}, expected {should}"

def test_open_map():
    """Nothing in the way"""
    _far(["R..", "..."], ["012", "123"])
    _far([".R"], ["10"])

def test_around_a_wall():
    """The long way round"""
    _far(["R..", "##.", "..."], ["012", "##3", "654"])

def test_cut_off():
    """What can't be reached isn't in the dict"""
    _far(["R#.", ".#."], ["0#-", "1#-"])

def test_big_map():
    """100 × 100 blocks"""
    got = distances(["R" + "." * 99] + ["." * 100] * 99)
    assert len(got) == 10000 and got[(99, 99)] == 198, f"The far corner has {got.get((99, 99))}, expected 198"

def test_two_restaurants():
    """Each block counts from the one that's nearer"""
    _far(["R....R"], ["012210"])
    _far(["R...", ".#..", "...R"], ["0122", "1#21", "2210"])

def test_no_restaurant():
    """Then nothing can be reached"""
    _far(["..", ".#"], ["--", "-#"])
