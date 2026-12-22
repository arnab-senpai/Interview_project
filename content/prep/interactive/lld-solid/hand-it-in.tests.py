class _Log:
    """A mailer and a store in one, that writes down what happens."""
    def __init__(self):
        self.done = []
    def send(self, to, text):
        self.done.append(("send", to, text))
    def save(self, plate, fee):
        self.done.append(("save", plate, fee))

def test_uses_what_it_gets():
    """The desk uses the parts it was given"""
    mail, store = _Log(), _Log()
    ExitDesk(mail, store).check_out("KA-01", 150)
    assert mail.done == [("send", "KA-01", "Rs 150")], f"The mailer got {mail.done}"
    assert store.done == [("save", "KA-01", 150)], f"The store got {store.done}"

def test_saves_first():
    """The ticket is saved before the email goes out"""
    log = _Log()
    ExitDesk(log, log).check_out("KA-01", 150)
    got = [d[0] for d in log.done]
    assert got == ["save", "send"], f"The order was {got}, expected save and then send"

def test_fake_mailer():
    """The fake remembers every message, and two fakes don't share a list"""
    one, two = FakeMailer(), FakeMailer()
    one.send("KA-01", "Rs 150")
    one.send("KA-02", "Rs 50")
    assert one.sent == [("KA-01", "Rs 150"), ("KA-02", "Rs 50")], f"It remembers {one.sent}"
    assert two.sent == [], "Two fake mailers share one list"
