def _start():
    fleet = Fleet()
    app = Rollout(fleet)
    app.start("v2", 0)
    return app, fleet

def _count(fleet):
    return sum(v == "v2" for v in fleet.versions.values())

def _minute(fleet, now, new_rate, old_rate, requests=300):
    for name in fleet.names:
        share = new_rate if fleet.version(name) == "v2" else old_rate
        fleet.measured[name].append((now, requests, round(requests * share)))

def test_a_bad_time_for_everybody():
    """The payment partner has a problem. 8% of the requests fail, with and without the change"""
    app, fleet = _start()
    _minute(fleet, 0, 0.08, 0.08)
    assert app.judge() == "good", f"both groups are the same, and the verdict is {app.judge()}"

def test_much_worse_than_the_others():
    """8% with the change, and 1% without it"""
    app, fleet = _start()
    _minute(fleet, 0, 0.08, 0.01)
    assert app.judge() == "bad", f"the new servers have eight times as many errors, and the verdict is {app.judge()}"

def test_worse_even_in_a_bad_time():
    """The partner has a problem, and the change is bad as well: 8% without it, and 60% with it"""
    app, fleet = _start()
    _minute(fleet, 0, 0.6, 0.08)
    assert app.judge() == "bad", f"60% against 8%, and the verdict is {app.judge()}"

def test_too_few_to_judge():
    """20 requests, and one has failed. Nobody can say anything yet"""
    app, fleet = _start()
    _minute(fleet, 0, 0.05, 0.0, requests=20)
    assert app.judge() == "unknown", f"with 20 requests, the verdict should be unknown, and it's {app.judge()}"

def test_enough_after_a_while():
    """20 requests a minute. After 10 minutes, there are 200, and that's enough"""
    app, fleet = _start()
    verdicts = []
    for now in range(10):
        _minute(fleet, now, 0.0, 0.0, requests=20)
        verdicts.append(app.judge())
    assert verdicts == ["unknown"] * 9 + ["good"], f"nine times unknown and then good, and it was {verdicts}"

def test_wait_when_you_dont_know():
    """It's a quiet night, and 10 minutes are over. There are too few requests, so nothing happens"""
    app, fleet = _start()
    for now in range(12):
        _minute(fleet, now, 0.0, 0.0, requests=10)
        app.tick(now + 1)
    assert _count(fleet) == 1, f"the change should stay on 1 server for now, and it's on {_count(fleet)}"

def test_go_on_when_you_know():
    """A little later, there are enough requests. Now the next wave comes"""
    app, fleet = _start()
    counts = []
    for now in range(21):
        _minute(fleet, now, 0.0, 0.0, requests=10)
        app.tick(now + 1)
        counts.append(_count(fleet))
    assert counts[18] == 1 and counts[20] == 4, f"after 19 minutes, it should be 1 server, and after 21, it should be 4. It was {counts[18]} and {counts[20]}"
