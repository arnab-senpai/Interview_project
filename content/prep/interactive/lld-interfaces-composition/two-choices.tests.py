def _same(got, want):
    assert got == want, f"It returned {got!r}, expected {want!r}"

def test_immediate():
    """Immediate sends at once"""
    _same(Immediate().deliver(EmailChannel(), "KA-01", "hi"), "email to KA-01: hi")

def test_batched():
    """Batched keeps the messages and sends them in order"""
    later = Batched()
    _same(later.deliver(SmsChannel(), "KA-01", "one"), "queued")
    later.deliver(SmsChannel(), "KA-02", "two")
    _same(later.flush(SmsChannel()), ["sms to KA-01: one", "sms to KA-02: two"])

def test_flush_empties():
    """A second flush sends nothing"""
    later = Batched()
    later.deliver(SmsChannel(), "KA-01", "one")
    later.flush(SmsChannel())
    _same(later.flush(SmsChannel()), [])

def test_every_pair_works():
    """Every channel works with every way to deliver"""
    for channel, name in ((EmailChannel(), "email"), (SmsChannel(), "sms")):
        _same(Notifier(channel, Immediate()).notify("KA-01", "hi"), f"{name} to KA-01: hi")
        later = Notifier(channel, Batched())
        _same(later.notify("KA-01", "hi"), "queued")
        _same(later.delivery.flush(channel), [f"{name} to KA-01: hi"])
