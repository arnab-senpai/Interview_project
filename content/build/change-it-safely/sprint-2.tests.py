def _old_table(count=25, batch=10):
    table = Table()
    for n in range(1, count + 1):
        OldOrders(table).save(n, f"c{n}", 100 + n)
    class Small(Orders):
        BATCH = batch
    return table, Small

def _done(table):
    return [n for n in table.next(0, 1000) if "paise" in table.get(n)]

def _finish(table, store, limit=60):
    for _ in range(limit):
        if not store.rewrite():
            return
    raise AssertionError(f"after {limit} batches, rewrite still says there is more. Does it store its place?")

def test_one_batch_at_a_time():
    """With BATCH = 10, the first call rewrites orders 1 to 10 and no others"""
    table, Small = _old_table()
    more = Small(table).rewrite()
    assert _done(table) == list(range(1, 11)), f"it rewrote {len(_done(table))} orders"
    assert more, f"there are 15 orders left, so rewrite should return True, not {more!r}"

def test_it_goes_on():
    """The second call goes on with orders 11 to 20"""
    table, Small = _old_table()
    store = Small(table)
    store.rewrite()
    store.rewrite()
    assert len(_done(table)) == 20, f"after two batches of 10, {len(_done(table))} orders are done"

def test_it_survives_a_restart():
    """After a restart, it goes on where it stopped"""
    table, Small = _old_table()
    Small(table).rewrite()
    assert table.place == 10, f"after one batch, self.table.place is {table.place}, expected 10"
    Small(table).rewrite()
    assert len(_done(table)) == 20, f"a restarted server went on from the wrong place: {len(_done(table))} orders are done"

def test_it_ends():
    """At the end it returns False, every order is done, and the place is 0 again"""
    table, Small = _old_table()
    _finish(table, Small(table))
    assert len(_done(table)) == 25, f"{len(_done(table))} of 25 orders are done"
    assert table.place == 0, f"self.table.place is {table.place}. With 0, the next pass starts from the beginning"

def test_a_change_in_between_is_kept():
    """A customer changes order 3 right after the batch has read it, and the change is still there afterwards"""
    table, Small = _old_table()
    real, met = table.get, []
    def get(number):
        row = real(number)
        if number == 3 and not met:
            met.append(number)
            table.put(3, {"customer": "c3", "amount": 777})
        return row
    table.get = get
    store = Small(table)
    _finish(table, store)
    got = store.read(3)
    assert got == 77700, f"the customer changed it to ₹777, and now it reads {got} paise"
    assert table.get(3).get("paise") == 77700, f"order 3 was skipped: {table.get(3)}"
