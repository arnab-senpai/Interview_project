def _start():
    fleet = Fleet()
    app = Rollout(fleet)
    app.start("v2", 0)
    return app, fleet

def _count(fleet):
    return sum(v == "v2" for v in fleet.versions.values())

def _minute(fleet, now, bad_rate, rate=0.0):
    """100 requests on each server. Those with the change have another share of errors."""
    for name in fleet.names:
        share = bad_rate if fleet.version(name) == "v2" else rate
        fleet.measured[name].append((now, 100, round(100 * share)))

def test_one_sick_server_is_enough():
    """The one server with the change fails for half of its requests. All others are fine"""
    app, fleet = _start()
    _minute(fleet, 0, 0.5)
    assert app.judge() == "bad", "the server with the change fails half of the time, and the verdict is good"

def test_a_healthy_change_is_good():
    """The server with the change has 1% errors. That's below the limit"""
    app, fleet = _start()
    _minute(fleet, 0, 0.01)
    assert app.judge() == "good", "1% is below the limit, and the verdict is bad"
    _minute(fleet, 1, 0.09)
    assert app.judge() == "bad", "10 of 200 requests have failed, and the verdict is good"

def test_only_this_wave_counts():
    """An hour ago, there were errors on this server. They have nothing to do with the change"""
    fleet = Fleet()
    fleet.measured["server 1"].append((10, 100, 80))
    app = Rollout(fleet)
    app.start("v2", 70)
    _minute(fleet, 70, 0.0)
    assert app.judge() == "good", "old errors, from before the change, were counted"
    fleet.measured["server 1"].append((71, 100, 80))
    assert app.judge() == "bad", "errors since the start of the wave should count"

def test_the_old_version_comes_back():
    """Four servers have the change. After undo, all 40 have the old version again"""
    app, fleet = _start()
    app.wave = 1
    app.install_wave(10)
    assert _count(fleet) == 4
    app.undo()
    assert set(fleet.versions.values()) == {"v1"}, f"{_count(fleet)} servers still have the change"

def test_undo_ends_the_rollout():
    """After undo, no further wave comes"""
    app, fleet = _start()
    app.undo()
    assert app.change is None, "a change is still on its way"
    for now in range(1, 40):
        app.tick(now)
    assert _count(fleet) == 0, f"later, {_count(fleet)} servers got the change again"

def test_a_bad_change_is_undone_at_once():
    """The first minute is bad. In the next tick, the old version is back, without waiting for 10 minutes"""
    app, fleet = _start()
    _minute(fleet, 0, 0.9)
    app.tick(1)
    assert _count(fleet) == 0, f"after the first tick, {_count(fleet)} servers still have the bad change"

def test_bad_in_the_last_minute():
    """All is well for 9 minutes, and then it goes wrong. There's no second wave"""
    app, fleet = _start()
    for now in range(10):
        _minute(fleet, now, 0.0 if now < 9 else 0.8)
        app.tick(now + 1)
    assert _count(fleet) == 0, f"the change should be gone, and {_count(fleet)} servers have it. Judge before you begin the next wave"

def test_a_good_change_still_gets_everywhere():
    """Nothing is wrong. After 30 minutes, all servers have the change"""
    app, fleet = _start()
    for now in range(30):
        _minute(fleet, now, 0.0)
        app.tick(now + 1)
    assert _count(fleet) == 40, f"after 30 minutes, all 40 should have it, and {_count(fleet)} do"
