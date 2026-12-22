def _small(full=20, most=99):
    class Small(OrderHistory):
        FULL = full
        MAX_RUNS = most
    return Small(Files())

ROWS = [(f"c{(n * 7) % 13:02d}", n, 100 + n) for n in range(1, 241)]

def test_every_page_has_a_sign():
    """For each run, self.signs has the first customer of every page"""
    store = _small()
    store.write_run([(f"c{n:02d}", n, 100) for n in range(35)])
    assert list(store.signs) == ["run-1"], f"self.signs has {list(store.signs)}"
    want = ["c00", "c10", "c20", "c30"]
    assert store.signs["run-1"] == want, f"the signs are {store.signs['run-1']}, expected {want}"

def test_first_page_reads_nothing():
    """first_page works out the page from the signs, without the disk"""
    store = _small()
    store.write_run([(f"c{n // 2:02d}", n, 100) for n in range(60)])
    before = store.files.clock
    got = {c: store.first_page("run-1", c) for c in ("a", "c00", "c07", "c29", "z")}
    assert store.files.clock == before, "first_page still reads pages from the disk"
    assert got["a"] == 0, f"a customer before everyone else should give page 0, not {got['a']}"
    assert got["c07"] == 1 and got["c29"] == 5, f"c07 is on page 1 and c29 on page 5, and first_page gave {got['c07']} and {got['c29']}"

def test_a_customer_over_two_pages_is_whole():
    """A customer whose orders start at the end of a page is found completely"""
    store = _small()
    rows = [("a", n, 100) for n in range(8)] + [("b", n, 100) for n in range(8, 14)] + [("c", n, 100) for n in range(14, 25)]
    store.write_run(rows)
    assert store.find("b") == rows[8:14], f"b has 6 orders, and find gave {len(store.find('b'))}"

def test_the_number_of_runs_stays_small():
    """With MAX_RUNS = 3, there are never more than 3 runs"""
    store, most = _small(most=3), 0
    for row in ROWS:
        store.add(*row)
        most = max(most, len(store.runs))
    assert most <= 3, f"there were {most} runs at one point"

def test_merging_loses_nothing():
    """After many merges, every customer still sees every order, oldest first"""
    store = _small(most=3)
    for row in ROWS:
        store.add(*row)
    for customer in ("c00", "c05", "c12"):
        want, got = [r for r in ROWS if r[0] == customer], store.find(customer)
        assert got == want, f"{customer} has {len(want)} orders, and find gave {len(got)}"

def test_old_files_are_deleted():
    """The files that were merged are gone from the disk"""
    store = _small(most=3)
    for row in ROWS:
        store.add(*row)
    left = [f"run-{n}" for n in range(1, 40) if store.files.pages(f"run-{n}")]
    assert left == store.runs, f"the disk has {left}, and self.runs is {store.runs}"
