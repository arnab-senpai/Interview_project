def _alarm(*parts):
    """Each part is (how many minutes, requests, errors)."""
    alarm = Alarm(0.001)
    for minutes, requests, errors in parts:
        for _ in range(minutes):
            alarm.minute(requests, errors)
    return alarm

def _burn(alarm, last, want):
    got = alarm.burn(last)
    assert abs(got - want) < 0.01, f"burn({last}) returned {got}, expected {want}"

def _rings(alarm, want, when):
    got = alarm.rings()
    assert got is want, f"{when}: rings() returned {got}, expected {want}. Over 60 minutes it burns {alarm.burn(60):.1f} times too fast, and over 5 minutes {alarm.burn(5):.1f} times"

def test_burn():
    """20 errors in 1000 are 20 times too many. Over ten minutes, half of them quiet, it's 10 times"""
    alarm = _alarm((5, 1000, 0), (5, 1000, 20))
    _burn(alarm, 5, 20)
    _burn(alarm, 10, 10)

def test_quiet_minutes():
    """A minute with 10 requests counts less than one with 1000. And no requests at all give 0"""
    _burn(_alarm((1, 10, 5), (1, 990, 0)), 2, 5)
    _burn(_alarm((3, 0, 0)), 5, 0)
    _burn(_alarm(), 5, 0)

def test_short_hiccup():
    """Two bad minutes in an hour. Nobody has to get up"""
    _rings(_alarm((58, 1000, 0), (2, 1000, 50)), False, "After two bad minutes")

def test_real_trouble():
    """For 15 minutes, 5 percent of all orders fail"""
    _rings(_alarm((45, 1000, 0), (15, 1000, 50)), True, "After 15 bad minutes")

def test_over_already():
    """It was bad for half an hour, and it's been fine for ten minutes. Let people sleep"""
    _rings(_alarm((20, 1000, 0), (30, 1000, 50), (10, 1000, 0)), False, "Ten minutes after the trouble")

def test_small_but_long():
    """2 errors in 1000, all day long. That's too many, but it can wait until morning"""
    _rings(_alarm((120, 1000, 2)), False, "With twice as many errors as allowed")
