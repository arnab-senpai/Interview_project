def _small(full=20):
    class Small(OrderHistory):
        FULL = full
    return Small(Files())

ROWS = [(f"c{(n * 7) % 13:02d}", n, 100 + n) for n in range(1, 91)]

def test_new_orders_wait_in_memory():
    """A new order is in the log and in self.fresh"""
    store = _small()
    for row in ROWS[:3]:
        store.add(*row)
    assert store.files.read_all("log") == ROWS[:3], "the log should hold all three orders"
    assert store.fresh == ROWS[:3], f"self.fresh is {store.fresh}"

def test_write_run_makes_a_numbered_file():
    """write_run writes "run-1", then "run-2", and remembers both names"""
    store = _small()
    store.write_run([("a", 1, 100)])
    store.write_run([("b", 2, 100)])
    assert store.runs == ["run-1", "run-2"], f"self.runs is {store.runs}"
    assert store.files.read_all("run-2") == [("b", 2, 100)], '"run-2" should hold the rows of the second call'

def test_a_full_list_becomes_a_sorted_run():
    """The 20th order turns self.fresh into one sorted run"""
    store = _small()
    for row in ROWS[:20]:
        store.add(*row)
    assert len(store.runs) == 1, f"after 20 orders there are {len(store.runs)} runs"
    assert store.files.read_all(store.runs[0]) == sorted(ROWS[:20]), "the run should hold the 20 orders in sorted order"
    assert store.fresh == [], "self.fresh should be empty again"

def test_the_log_starts_again():
    """Orders that are in a run are no longer in the log"""
    store = _small()
    for row in ROWS[:21]:
        store.add(*row)
    assert store.files.read_all("log") == ROWS[20:21], "the log should only hold the order that is still in self.fresh"

def test_find_looks_everywhere():
    """A customer sees every order, from all the runs and from memory, oldest first"""
    store = _small()
    for row in ROWS:
        store.add(*row)
    for customer in ("c00", "c05", "c12"):
        want, got = [r for r in ROWS if r[0] == customer], store.find(customer)
        assert got == want, f"{customer} has {len(want)} orders, and find gave {got}"
    assert store.find("nobody") == [], "a customer without orders should get an empty list"
