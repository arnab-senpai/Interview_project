def _start():
    fleet = Fleet()
    app = Rollout(fleet)
    app.start("v2", 0)
    return app, fleet

def _count(fleet):
    return sum(v == "v2" for v in fleet.versions.values())

def _until(app, first, last):
    for now in range(first, last + 1):
        app.tick(now)

def test_the_first_wave_is_one_server():
    """After start, one server has the change, and 39 don't"""
    app, fleet = _start()
    assert _count(fleet) == 1, f"one server should have the change, and {_count(fleet)} have it"

def test_the_waves_come_from_the_setting():
    """WAVES is (2, 6). The first wave has 2 servers, and the second one 6"""
    fleet = Fleet(6)
    app = Rollout(fleet)
    app.WAVES = (2, 6)
    app.start("v2", 0)
    assert _count(fleet) == 2, f"the first wave should have 2 servers, and it has {_count(fleet)}"
    app.wave = 1
    assert len(app.new_servers()) == 6, f"the second wave should have 6 servers, and it has {len(app.new_servers())}"

def test_nothing_happens_before_the_wait_is_over():
    """WAIT is 10 minutes. After 9 minutes, it's still one server, and after 10, it's four"""
    app, fleet = _start()
    _until(app, 1, 9)
    assert _count(fleet) == 1, f"after 9 minutes, {_count(fleet)} servers have the change"
    app.tick(10)
    assert _count(fleet) == 4, f"after 10 minutes, 4 servers should have the change, and {_count(fleet)} have it"

def test_wave_after_wave():
    """After 20 minutes, 12 servers have it, and after 30, all of them"""
    app, fleet = _start()
    counts = []
    for now in range(1, 41):
        app.tick(now)
        if now % 10 == 0:
            counts.append(_count(fleet))
    assert counts == [4, 12, 40, 40], f"after 10, 20, 30 and 40 minutes, it should be 4, 12, 40 and 40 servers, and it's {counts}"

def test_the_next_change():
    """One change is done. The next one begins with one server again"""
    app, fleet = _start()
    _until(app, 1, 40)
    app.start("v3", 100)
    count = sum(v == "v3" for v in fleet.versions.values())
    assert count == 1, f"the next change should begin on one server, and it's on {count}"
    app.tick(105)
    app.tick(110)
    count = sum(v == "v3" for v in fleet.versions.values())
    assert count == 4, f"10 minutes later, it should be on 4 servers, and it's on {count}"
