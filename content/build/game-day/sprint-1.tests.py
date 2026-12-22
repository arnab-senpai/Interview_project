class _Street(Parts):
    """Parts that do what a test says."""

    def __init__(self, **does):
        super().__init__()
        self.does, self.asked = does, []

    def behaves(self, part):
        self.asked.append(part)
        return self.does.get(part, (0.1, True, True))

def _order(number=1):
    return Order(number, "Meera", 300)

def _fails(app, part):
    try:
        app.ask(part, _order())
    except Failed:
        return True
    return False

def test_a_part_that_hangs_costs_one_second():
    """The tips would take 30 seconds. After 1 second, ask gives up"""
    parts = _Street(tips=(30, True, True))
    app = Dinner(parts)
    failed = _fails(app, "tips")
    assert parts.now == 1, f"ask should wait for 1 second, and it waited for {parts.now:g}"
    assert failed, "ask should pass the error on"

def test_the_limit_comes_from_the_setting():
    """WAIT is 3, so a part that takes 2 seconds is fine"""
    parts = _Street(payment=(2, True, True), tips=(30, True, True))
    app = Dinner(parts)
    app.WAIT = 3
    assert not _fails(app, "payment"), "the payment took 2 seconds, and that's within the limit"
    _fails(app, "tips")
    assert parts.now == 5, f"2 seconds for the payment and 3 for the tips make 5, and it took {parts.now:g}"

def test_a_note_for_each_call():
    """The menu works, and the kitchen fails. That makes two notes"""
    app = Dinner(_Street(kitchen=(0.1, False, False)))
    app.ask("menu", _order())
    _fails(app, "kitchen")
    notes = [(note[1], note[2]) for note in app.notes]
    assert notes == [("menu", True), ("kitchen", False)], f"the notes should say that the menu worked and the kitchen didn't, and they are {app.notes}"

def test_a_note_has_the_time():
    """The time in a note is the time after the call"""
    app = Dinner(_Street(menu=(0.5, True, True)))
    app.ask("menu", _order())
    assert app.notes and app.notes[0][0] == 0.5, f"the note should have the time 0.5, and the notes are {app.notes}"

def test_the_error_still_goes_on():
    """A failed payment is an error for the customer, and nothing is cooked"""
    parts = _Street(payment=(0.1, False, False))
    app = Dinner(parts)
    try:
        app.place(_order())
        assert False, "place should raise Failed if the payment fails"
    except Failed:
        pass
    assert "kitchen" not in parts.asked, "without a payment, the kitchen shouldn't hear about the order"

def _alarm(good, bad, at=100):
    app = Dinner(_Street())
    app.parts.now = 100.0
    app.notes = [(at, "payment", True)] * good + [(at, "payment", False)] * bad + [(at, "menu", True)] * 20
    return app.alarm()

def test_the_alarm_names_the_part():
    """15 payments worked, and 5 failed. The menu is fine"""
    assert _alarm(15, 5) == ["payment"], f"the alarm should be ['payment'], and it's {_alarm(15, 5)}"

def test_a_few_failures_are_no_alarm():
    """4 of 4 payments failed. That's too few to be sure"""
    assert _alarm(0, 4) == [], f"4 failures are too few for an alarm, and it says {_alarm(0, 4)}"
    assert _alarm(0, 5) == ["payment"], f"5 are enough, and it says {_alarm(0, 5)}"

def test_a_small_share_is_no_alarm():
    """5 of 200 payments failed. That happens on every good day"""
    assert _alarm(195, 5) == [], f"5 of 200 are less than 5%, and the alarm says {_alarm(195, 5)}"

def test_old_failures_dont_count():
    """All payments failed, but that was 20 seconds ago"""
    assert _alarm(0, 30, at=80) == [], "only the last 10 seconds count"
    assert _alarm(0, 30, at=95) == ["payment"], "failures from 5 seconds ago do count"
