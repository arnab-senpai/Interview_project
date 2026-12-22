class _Loans:
    def __init__(self, rows):
        self.rows = rows
        self.asked = None
    def late(self, today):
        self.asked = today
        return self.rows

class _Messenger:
    def __init__(self, broken=()):
        self.sent, self.broken = [], broken
    def send(self, name, text):
        if name in self.broken:
            raise ConnectionError("no signal")
        self.sent.append((name, text))

_ROWS = [("Asha", "Malgudi Days", 8), ("Ravi", "Guide", 2), ("Meena", "Swami", 14)]

def test_weekly_fine():
    """Each started week counts"""
    got = [WeeklyFine(10).fine(d) for d in (1, 7, 8, 14)]
    assert got == [10, 10, 20, 20], f"It returned {got}, expected [10, 10, 20, 20]"

def test_everybody_gets_one():
    """Three late books, three messages"""
    out, loans = _Messenger(), _Loans(_ROWS)
    got = Reminders(loans, WeeklyFine(10), out).run("Monday")
    assert got == 3, f"It returned {got}, expected 3"
    assert out.sent[0] == ("Asha", "Malgudi Days is 8 days late. Fine: Rs 20"), f"The first message was {out.sent[0]}"
    assert loans.asked == "Monday", "Pass today on to loans.late"

def test_one_failure():
    """Ravi has no signal, and Meena still gets a message"""
    out = _Messenger(broken=("Ravi",))
    got = Reminders(_Loans(_ROWS), WeeklyFine(10), out).run("Monday")
    assert got == 2, f"It returned {got}, expected 2"
    assert [n for n, _ in out.sent] == ["Asha", "Meena"], f"Messages went to {[n for n, _ in out.sent]}"

def test_nothing_is_late():
    """No late books, no messages"""
    got = Reminders(_Loans([]), WeeklyFine(10), _Messenger()).run("Monday")
    assert got == 0, f"It returned {got}, expected 0"

def test_another_rule():
    """A library without fines"""
    class NoFine:
        def fine(self, days):
            return 0
    out = _Messenger()
    Reminders(_Loans(_ROWS[:1]), NoFine(), out).run("Monday")
    assert out.sent[0][1].endswith("Fine: Rs 0"), f"The message was {out.sent[0][1]}"
