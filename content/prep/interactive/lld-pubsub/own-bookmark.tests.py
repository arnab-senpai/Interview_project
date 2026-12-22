def _all(reader):
    for _ in range(50):
        if not reader.step():
            return
    raise AssertionError("After 50 steps, step() still returns True, expected False when there's nothing new")

def _heard(who, got, want):
    assert got == want, f"{who} heard {got}, expected {want}"

def test_numbers():
    """The first message has number 0, and the second number 1"""
    topic = Topic()
    got = [topic.publish("KA-01 in"), topic.publish("KA-02 in")]
    assert got == [0, 1], f"publish returned the numbers {got}, expected [0, 1]"

def test_reading_takes_nothing_away():
    """Message 1 is read twice, and message 0 after it. Message 2 doesn't exist yet"""
    topic = Topic()
    topic.publish("KA-01 in")
    topic.publish("KA-02 in")
    got = [topic.read(n) for n in (1, 1, 0, 2)]
    want = ["KA-02 in", "KA-02 in", "KA-01 in", None]
    assert got == want, f"Reading 1, 1, 0 and 2 returned {got}, expected {want}"

def test_both_get_everything():
    """The app and the display both hear both cars, in order"""
    topic, app, display = Topic(), [], []
    readers = [Reader(topic, app.append), Reader(topic, display.append)]
    topic.publish("KA-01 in")
    topic.publish("KA-02 in")
    for reader in readers:
        _all(reader)
    _heard("The app", app, ["KA-01 in", "KA-02 in"])
    _heard("The display", display, ["KA-01 in", "KA-02 in"])

def test_own_speed():
    """The app has read three, and the report only one. Then the report catches up"""
    topic, app, report = Topic(), [], []
    quick, slow = Reader(topic, app.append), Reader(topic, report.append)
    for text in ("one", "two", "three"):
        topic.publish(text)
    _all(quick)
    assert slow.step() is True, "There was something new, so step() should return True"
    _heard("The app", app, ["one", "two", "three"])
    _heard("The report, after one step,", report, ["one"])
    _all(slow)
    _heard("The report", report, ["one", "two", "three"])

def test_starts_now():
    """Somebody joins after the first message, and doesn't hear it"""
    topic, late = Topic(), []
    topic.publish("KA-01 in")
    reader = Reader(topic, late.append)
    assert reader.step() is False, "Nothing new since joining, so step() should return False"
    topic.publish("KA-02 in")
    _all(reader)
    _heard("The late one", late, ["KA-02 in"])
