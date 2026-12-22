def test_a_write_is_not_visible_yet():
    """Meera marks the coupon as used, and hasn't committed. Dev still sees "free\""""
    store = Store({"coupon": "free"})
    meera, dev = store.begin(), store.begin()
    store.write(meera, "coupon", "used")
    got = store.read(dev, "coupon")
    assert got == "free", f"Meera isn't done yet, and Dev already sees {got!r}"

def test_cancel_leaves_nothing():
    """Meera marks the coupon as used, and then cancels. The coupon is still free"""
    store = Store({"coupon": "free"})
    meera = store.begin()
    store.write(meera, "coupon", "used")
    store.cancel(meera)
    got = store.read(store.begin(), "coupon")
    assert got == "free", f"Meera's checkout was cancelled, and the coupon is {got!r}"

def test_you_see_your_own_note():
    """Meera notes that the coupon is used. When she reads it again, she sees her note"""
    store = Store({"coupon": "free", "order": "none"})
    meera = store.begin()
    meera.writes["coupon"] = "used"
    got = store.read(meera, "coupon")
    assert got == "used", f"her notepad says 'used', and read returned {got!r}"
    assert store.read(meera, "order") == "none", "for a key without a note, read should return the row"
    assert store.read(meera, "nothing") is None, "for a key that doesn't exist, read should return None"

def test_commit_shows_everything():
    """Meera has two notes, and commits. Dev sees both"""
    store = Store({"coupon": "free"})
    meera = store.begin()
    meera.writes.update({"coupon": "used", "order 1": "with coupon"})
    told = store.commit(meera)
    dev = store.begin()
    got = (store.read(dev, "coupon"), store.read(dev, "order 1"))
    assert got == ("used", "with coupon"), f"Meera has committed, and Dev sees {got}"
    assert told is True, f"commit should return True, and it returned {told!r}"
