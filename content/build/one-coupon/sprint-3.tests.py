def _with(versions, number):
    """A store with these versions. `number` is the newest commit."""
    store = Store({})
    store.versions = {key: list(values) for key, values in versions.items()}
    store.number = number
    return store

def test_commit_adds_a_version():
    """After commit 1, the row has both values, each with its number"""
    store = Store({"coupon": "free"})
    meera = store.begin()
    store.write(meera, "coupon", "used")
    told = store.commit(meera)
    assert store.versions["coupon"] == [(0, "free"), (1, "used")], f"the row has the versions {store.versions['coupon']}"
    assert store.number == 1, f"this was commit 1, and store.number is {store.number}"
    assert told is True, f"commit should return True, and it returned {told!r}"

def test_all_rows_of_a_commit_have_one_number():
    """Two rows are written in one commit, and one of them is new. Both have number 6"""
    store = _with({"coupon": [(0, "free")]}, 5)
    meera = store.begin()
    store.write(meera, "coupon", "used")
    store.write(meera, "order 1", "with coupon")
    store.commit(meera)
    got = [store.versions.get(k, [(None, None)])[-1][0] for k in ("coupon", "order 1")]
    assert got == [6, 6], f"the newest versions of the two rows have the numbers {got}"

def test_you_see_the_moment_when_you_began():
    """The coupon was changed in commits 4 and 9. Whoever began at 7 sees the value from 4"""
    store = _with({"coupon": [(0, "free"), (4, "used by 1"), (9, "used by 2")], "order": [(8, "new")]}, 9)
    for start, want in ((3, "free"), (7, "used by 1"), (9, "used by 2")):
        got = store.read(Tx(start), "coupon")
        assert got == want, f"whoever began at {start} should see {want!r}, and sees {got!r}"
    got = store.read(Tx(7), "order")
    assert got is None, f"the row was made in commit 8. Whoever began at 7 sees {got!r}"

def test_changed_compares_with_your_photo():
    """A row that you read has a newer version than your start. changed says True"""
    store = _with({"coupon": [(0, "free"), (4, "used")], "other": [(0, "free"), (6, "used")]}, 6)
    def changed(start, *keys):
        tx = Tx(start)
        tx.reads.update(keys)
        return bool(store.changed(tx))
    assert changed(3, "coupon"), "you began at 3, the coupon was changed in commit 4, and changed said no"
    assert not changed(4, "coupon"), "you began at 4, nothing was changed since, and changed said yes"
    assert not changed(5, "coupon"), "only a row that you never read has changed, and changed said yes"
    assert changed(5, "coupon", "other"), "one of the two rows you read was changed in commit 6, and changed said no"
    assert not changed(5, "nothing"), "you looked for a row that doesn't exist, and changed said yes"

def test_the_second_one_is_refused():
    """Meera and Dev both saw a free coupon. Meera commits first, and Dev's commit returns False"""
    store = Store({"coupon": "free"})
    meera, dev = store.begin(), store.begin()
    for tx, n in ((meera, 1), (dev, 2)):
        store.read(tx, "coupon")
        store.write(tx, "coupon", f"used by {n}")
    first, second = store.commit(meera), store.commit(dev)
    assert (first, second) == (True, False), f"the two commits returned {first!r} and {second!r}"
    got = store.read(store.begin(), "coupon")
    assert got == "used by 1", f"Dev was refused, and the coupon says {got!r}"

def test_a_reader_is_never_refused():
    """A report reads the coupon, and then somebody changes it. The report's commit returns True"""
    store = Store({"coupon": "free"})
    report, meera = store.begin(), store.begin()
    store.read(report, "coupon")
    store.write(meera, "coupon", "used")
    store.commit(meera)
    assert store.read(report, "coupon") == "free", "the report should still see the coupon as it was"
    assert store.commit(report) is True, "the report only read, and its commit was refused"
