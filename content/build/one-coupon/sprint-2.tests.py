def _waits(do, *args):
    try:
        do(*args)
        return False
    except Wait:
        return True

def test_the_first_one_gets_the_lock():
    """Meera locks the coupon, twice. Dev has to wait for it, and can lock another row"""
    store = Store({"coupon": "free", "other": "free"})
    meera, dev = store.begin(), store.begin()
    assert not _waits(store.lock, meera, "coupon"), "nobody had the coupon, and Meera had to wait"
    assert not _waits(store.lock, meera, "coupon"), "Meera has the lock already, and had to wait for herself"
    assert _waits(store.lock, dev, "coupon"), "Meera has locked the coupon, and Dev got it too"
    assert not _waits(store.lock, dev, "other"), "nobody had the other row, and Dev had to wait"

def test_reading_takes_the_lock():
    """Meera has read the coupon. Dev can't read it now"""
    store = Store({"coupon": "free"})
    meera, dev = store.begin(), store.begin()
    assert store.read(meera, "coupon") == "free", "Meera should see that the coupon is free"
    assert _waits(store.read, dev, "coupon"), "Meera is still busy with the coupon, and Dev could read it"

def test_writing_takes_the_lock():
    """Meera has written a row without reading it. Dev can't write it now"""
    store = Store({"coupon": "free"})
    meera, dev = store.begin(), store.begin()
    store.write(meera, "coupon", "used by 1")
    assert _waits(store.write, dev, "coupon", "used by 2"), "Meera has written this row, and Dev could write it too"
    assert "coupon" not in dev.writes, "Dev has to wait, and there's already a note in his notepad"

def test_commit_gives_the_locks_back():
    """After Meera's commit, Dev can read the coupon and sees the new value"""
    store = Store({"coupon": "free", "other": "free"})
    meera, dev = store.begin(), store.begin()
    store.read(meera, "other")
    store.write(meera, "coupon", "used by 1")
    assert "coupon" in store.locks, "write should lock the row"
    store.commit(meera)
    assert not _waits(store.read, dev, "coupon"), "Meera is done, and the coupon is still locked"
    assert store.read(dev, "coupon") == "used by 1", f"Dev sees {store.read(dev, 'coupon')!r}"
    assert not _waits(store.read, dev, "other"), "Meera had two locks, and only one was given back"

def test_cancel_gives_the_locks_back():
    """After Meera cancels, Dev can use the coupon. Dev's own locks stay"""
    store = Store({"coupon": "free", "other": "free"})
    meera, dev, sana = store.begin(), store.begin(), store.begin()
    store.read(meera, "coupon")
    store.read(dev, "other")
    assert "coupon" in store.locks, "read should lock the row"
    store.cancel(meera)
    assert not _waits(store.read, dev, "coupon"), "Meera has cancelled, and the coupon is still locked"
    assert _waits(store.read, sana, "other"), "Meera has cancelled, and Dev's lock is gone too"
