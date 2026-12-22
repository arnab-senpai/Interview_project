def _publish(topic, start, end):
    return [topic.publish(f"m{n}") for n in range(start, end)]

def _all(reader):
    for _ in range(50):
        if not reader.step():
            return

def test_numbers_stay():
    """Room for three, and five are published. Number 4 is still m4"""
    topic = Topic(3)
    got = _publish(topic, 0, 5)
    assert got == [0, 1, 2, 3, 4], f"publish returned the numbers {got}, expected [0, 1, 2, 3, 4]"
    got = [topic.read(n) for n in (2, 3, 4, 5)]
    assert got == ["m2", "m3", "m4", None], f"Reading 2, 3, 4 and 5 returned {got}, expected ['m2', 'm3', 'm4', None]"

def test_only_the_last():
    """After 100 messages, only three are in the list. Number 1 is gone"""
    topic = Topic(3)
    _publish(topic, 0, 100)
    assert list(topic.log) == ["m97", "m98", "m99"], f"The list holds {list(topic.log)[:5]}, expected ['m97', 'm98', 'm99']"
    assert topic.read(1) is None, f"Message 1 is gone, but read(1) returned {topic.read(1)}, expected None"

def test_jumps_ahead():
    """The report sleeps while five messages come. It hears the last three, and has missed two"""
    topic, heard = Topic(3), []
    report = Reader(topic, heard.append)
    _publish(topic, 0, 5)
    _all(report)
    assert heard == ["m2", "m3", "m4"], f"The report heard {heard}, expected ['m2', 'm3', 'm4']"
    assert report.missed == 2, f"missed is {report.missed}, expected 2"
    _publish(topic, 5, 9)
    _all(report)
    assert report.missed == 3, f"After missing one more, missed is {report.missed}, expected 3"

def test_nothing_missed():
    """Whoever keeps up misses nothing. And whoever joins late hasn't missed anything, either"""
    topic, heard = Topic(3), []
    app = Reader(topic, heard.append)
    for n in range(8):
        _publish(topic, n, n + 1)
        _all(app)
    late = Reader(topic, heard.append)
    _publish(topic, 8, 9)
    _all(app)
    _all(late)
    want = [f"m{n}" for n in range(9)] + ["m8"]
    assert heard == want, f"Together they heard {heard}, expected {want}"
    assert (app.missed, late.missed) == (0, 0), f"missed is {app.missed} and {late.missed}, expected 0 and 0"
