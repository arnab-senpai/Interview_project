def _same(got, want):
    assert got == want, f"It returned {got!r}, expected {want!r}"

def test_email():
    """An email with the driver and the text"""
    _same(EmailChannel().send("KA-01", "Rs 150"), "email to KA-01: Rs 150")

def test_sms():
    """An SMS, and a long one that is cut at 160 characters"""
    _same(SmsChannel().send("KA-01", "Rs 150"), "sms to KA-01: Rs 150")
    got = SmsChannel().send("KA-01", "x" * 200)
    assert got.count("x") == 160, f"The SMS has {got.count('x')} characters, expected 160"

def test_it_uses_its_channel():
    """The notifier sends through the channel it was given"""
    _same(Notifier(SmsChannel()).notify("KA-01", "Rs 150"), "sms to KA-01: Rs 150")

def test_swap_the_channel():
    """A driver changes from SMS to email"""
    notifier = Notifier(SmsChannel())
    notifier.channel = EmailChannel()
    _same(notifier.notify("KA-01", "Rs 150"), "email to KA-01: Rs 150")

def test_any_channel():
    """A channel from our test, which your code has never seen"""
    class Pigeon:
        def send(self, to, text):
            return f"pigeon to {to}"
    _same(Notifier(Pigeon()).notify("KA-01", "Rs 150"), "pigeon to KA-01")
