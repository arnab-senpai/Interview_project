def _asked(origin, want):
    assert origin.fetches == want, f"Mumbai was asked {origin.fetches} times, expected {want}"

def test_second_customer_is_a_hit():
    """The second customer gets the copy"""
    origin = Origin(max_age=60)
    edge = EdgeCache(origin)
    got = [edge.get("/a.jpg", 0), edge.get("/a.jpg", 30)]
    assert got == ["photo /a.jpg"] * 2, f"It returned {got}"
    _asked(origin, 1)

def test_each_photo_has_its_own_copy():
    """Two photos don't get mixed up"""
    origin = Origin(max_age=60)
    edge = EdgeCache(origin)
    got = [edge.get(p, 0) for p in ("/a.jpg", "/b.jpg", "/a.jpg")]
    assert got == ["photo /a.jpg", "photo /b.jpg", "photo /a.jpg"], f"It returned {got}"
    _asked(origin, 2)

def test_old_copies_are_fetched_again():
    """Kept for 60 seconds: good at second 59, too old at 60, and then good again"""
    origin = Origin(max_age=60)
    edge = EdgeCache(origin)
    for now, want in ((0, 1), (59, 1), (60, 2), (100, 2), (120, 3)):
        assert edge.get("/a.jpg", now) == "photo /a.jpg", "It should return the photo"
        _asked(origin, want)

def test_never_keep_a_cart():
    """max_age 0: every request goes to Mumbai"""
    origin = Origin(max_age=0)
    edge = EdgeCache(origin)
    assert edge.get("/cart", 0) and edge.get("/cart", 0), "It should return the body"
    _asked(origin, 2)
