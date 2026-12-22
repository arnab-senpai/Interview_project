def _table(*rows):
    table = Table()
    for n, row in enumerate(rows, 1):
        table.put(n, {"customer": f"c{n}", **row})
    table.versions = [2, 2, 2, 2]
    return table, Orders(table)

def _all(store):
    for _ in range(50):
        if not store.rewrite():
            return

def test_a_row_without_the_old_field():
    """A row that only has paise can be read"""
    table, store = _table({"paise": 45250})
    assert store.read(1) == 45250, f"read gave {store.read(1)}"

def test_the_other_rows_still_read():
    """Rows with only the old field, and rows where version 1 was last, still read right"""
    table, store = _table({"amount": 340}, {"amount": 500, "paise": 45250}, {"amount": 452, "paise": 45250})
    got = [store.read(n) for n in (1, 2, 3)]
    assert got == [34000, 50000, 45250], f"read gave {got}"

def test_switch_off_writes_both():
    """With the switch off, a new order has both fields"""
    table, store = _table()
    store.save(1, "Sana", 45250)
    assert table.get(1) == {"customer": "Sana", "paise": 45250, "amount": 452}, f"the row is {table.get(1)}"

def test_switch_on_writes_only_paise():
    """With the switch on, saved and changed orders have only the new field"""
    table, store = _table({"amount": 340, "paise": 34000})
    table.paise_only = True
    store.save(2, "Sana", 45250)
    store.change(1, 50000)
    assert table.get(2) == {"customer": "Sana", "paise": 45250}, f"the saved row is {table.get(2)}"
    assert table.get(1) == {"customer": "c1", "paise": 50000}, f"the changed row is {table.get(1)}"

def test_rewrite_removes_the_old_field():
    """With the switch on, rewrite takes the old field out of every row"""
    table, store = _table({"amount": 340}, {"amount": 500, "paise": 45250}, {"paise": 9950})
    table.paise_only = True
    _all(store)
    got = [table.get(n) for n in (1, 2, 3)]
    assert got == [{"customer": "c1", "paise": 34000}, {"customer": "c2", "paise": 50000}, {"customer": "c3", "paise": 9950}], f"the rows are {got}"

def test_not_ready_with_an_old_server():
    """ready says no while one server still runs version 1"""
    table, store = _table({"amount": 340, "paise": 34000})
    table.versions = [2, 2, 2, 1]
    assert not store.ready(), "server 4 still runs version 1, and ready said yes"

def test_not_ready_with_an_unfinished_row():
    """ready says no while a row has no paise, or the wrong ones"""
    for bad in ({"amount": 340}, {"amount": 500, "paise": 45250}):
        table, store = _table({"amount": 340, "paise": 34000}, bad)
        assert not store.ready(), f"one row is {bad}, and ready said yes"

def test_ready_when_all_is_done():
    """ready says yes when every server is new and every row is finished"""
    table, store = _table({"amount": 340}, {"amount": 452, "paise": 45250})
    _all(store)
    assert store.ready() is True, f"everything is finished, and ready gave {store.ready()!r}"
