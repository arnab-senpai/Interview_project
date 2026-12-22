def _shop():
    return Workshop({"asha": {"brakes", "wheel"}, "ravi": {"wheel"}})

def _is(shop, number, status, mechanic):
    got = (shop.status(number), shop.mechanic(number))
    assert got == (status, mechanic), f"Status and mechanic are {got}, expected {(status, mechanic)}"

def _refuses(call, when):
    try:
        call()
    except ValueError:
        return
    raise AssertionError(f"{when}, it should raise a ValueError")

def test_one_repair():
    """Brought in, repaired and collected"""
    shop = _shop()
    number = shop.bring("meena", "brakes")
    _is(shop, number, "in work", "asha")
    shop.finish(number)
    _is(shop, number, "ready", "asha")
    shop.collect(number, "meena")
    _is(shop, number, "collected", "asha")

def test_who_can_do_it():
    """Two wheels go to Asha and Ravi. A third one waits, and so do the brakes"""
    shop = _shop()
    a, b, c, d = [shop.bring("meena", job) for job in ("wheel", "wheel", "brakes", "wheel")]
    assert len({a, b, c, d}) == 4, f"The numbers are {[a, b, c, d]}, expected four different ones"
    _is(shop, a, "in work", "asha")
    _is(shop, b, "in work", "ravi")
    _is(shop, c, "waiting", None)
    _is(shop, d, "waiting", None)

def test_next_one():
    """Ravi is done. The brakes are older, but only the wheel is something for Ravi"""
    shop = _shop()
    a, b, c, d = [shop.bring("meena", job) for job in ("wheel", "wheel", "brakes", "wheel")]
    shop.finish(b)
    _is(shop, d, "in work", "ravi")
    _is(shop, c, "waiting", None)
    shop.finish(a)
    _is(shop, c, "in work", "asha")

def test_cancel():
    """Only the owner, and only while it's waiting. A cancelled one is never repaired"""
    shop = _shop()
    a = shop.bring("meena", "brakes")
    b = shop.bring("anil", "brakes")
    c = shop.bring("sara", "brakes")
    _refuses(lambda: shop.cancel(a, "meena"), "If Asha is working on it")
    _refuses(lambda: shop.cancel(b, "meena"), "If it's somebody else's bike")
    shop.cancel(b, "anil")
    shop.finish(a)
    _is(shop, b, "cancelled", None)
    _is(shop, c, "in work", "asha")

def test_not_allowed():
    """Collected too early, by the wrong person or twice. Finished twice. Unknown numbers and jobs"""
    shop = _shop()
    a = shop.bring("meena", "wheel")
    _refuses(lambda: shop.collect(a, "meena"), "If it isn't ready")
    shop.finish(a)
    _refuses(lambda: shop.finish(a), "If it's finished already")
    _refuses(lambda: shop.collect(a, "anil"), "If somebody else comes for the bike")
    shop.collect(a, "meena")
    _refuses(lambda: shop.collect(a, "meena"), "If it was collected already")
    _refuses(lambda: shop.status(999), "For an unknown number")
    _refuses(lambda: shop.bring("meena", "motor"), "If nobody can repair a motor")

def test_listeners():
    """They hear every change, in the order in which it happens"""
    shop, heard = _shop(), []
    shop.listeners.append(lambda number, status: heard.append((number, status)))
    a = shop.bring("meena", "brakes")
    b = shop.bring("anil", "brakes")
    shop.finish(a)
    want = [(a, "waiting"), (a, "in work"), (b, "waiting"), (a, "ready"), (b, "in work")]
    assert heard == want, f"The listener heard {heard}, expected {want}"
