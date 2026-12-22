def _same(got, want):
    assert got == want, f"It returned {got!r}, expected {want!r}"

def test_first_works():
    """Push works, so there is no SMS"""
    _same(Notifier(Fallback(PushChannel(), SmsChannel())).notify("KA-01", "hi"), "push to KA-01: hi")

def test_plan_b():
    """Push is down, so the driver gets an SMS"""
    _same(Notifier(Fallback(BrokenPush(), SmsChannel())).notify("KA-01", "hi"), "sms to KA-01: hi")

def test_three_in_a_row():
    """A fallback inside a fallback: push and the first SMS service are down"""
    channel = Fallback(BrokenPush(), Fallback(BrokenPush(), EmailChannel()))
    _same(Notifier(channel).notify("KA-01", "hi"), "email to KA-01: hi")
