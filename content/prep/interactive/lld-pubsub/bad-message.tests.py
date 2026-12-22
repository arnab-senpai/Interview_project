class _Screen:
    """Fails as often as you tell it, for each text."""
    def __init__(self, **fails):
        self.fails = fails
        self.shown = []
        self.calls = 0

    def __call__(self, text):
        self.calls += 1
        if self.fails.get(text, 0) > 0:
            self.fails[text] -= 1
            raise RuntimeError("screen off")
        self.shown.append(text)

def _run(screen, *texts):
    topic = Topic()
    reader = Reader(topic, screen)
    for text in texts:
        topic.publish(text)
    return reader

def _steps(reader, many):
    for _ in range(many):
        try:
            reader.step()
        except RuntimeError:
            raise AssertionError("The handler's error came out of step(), expected that step() catches it")

def _shown(screen, want):
    assert screen.shown == want, f"The screen has shown {screen.shown}, expected {want}"

def test_try_again():
    """The screen fails once for "one". With the next step, it's shown, and nothing is lost"""
    screen = _Screen(one=1)
    reader = _run(screen, "one", "two")
    _steps(reader, 1)
    _shown(screen, [])
    _steps(reader, 1)
    _shown(screen, ["one"])
    _steps(reader, 2)
    _shown(screen, ["one", "two"])

def test_put_aside():
    """"one" always fails. After three tries it's put aside, and "two" comes"""
    screen = _Screen(one=99)
    reader = _run(screen, "one", "two")
    _steps(reader, 4)
    _shown(screen, ["two"])
    assert reader.dead == ["one"], f"Put aside were {reader.dead}, expected ['one']"
    assert screen.calls == 4, f"The handler was called {screen.calls} times, expected 4: three for one, and one for two"

def test_count_starts_again():
    """"one" fails twice, and "two" fails twice. That isn't three times"""
    screen = _Screen(one=2, two=2)
    reader = _run(screen, "one", "two")
    _steps(reader, 6)
    _shown(screen, ["one", "two"])
    assert reader.dead == [], f"Put aside were {reader.dead}, expected nothing"

def test_rewind():
    """Back to number 1. Then it's shown a second time"""
    screen = _Screen()
    reader = _run(screen, "one", "two", "three")
    _steps(reader, 3)
    reader.rewind(1)
    _steps(reader, 5)
    _shown(screen, ["one", "two", "three", "two", "three"])

def test_rewind_during_work():
    """While "two" is being shown, somebody presses "from the start". Then "one" comes next"""
    shown = []
    def handler(text):
        shown.append(text)
        if text == "two" and len(shown) == 2:
            reader.rewind(0)
    reader = _run(handler, "one", "two", "three")
    _steps(reader, 5)
    want = ["one", "two", "one", "two", "three"]
    assert shown == want, f"The order was {shown}, expected {want}"
