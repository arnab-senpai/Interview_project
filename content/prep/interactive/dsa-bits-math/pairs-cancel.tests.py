def _is(got, want):
    assert got == want, f"It returned {got}, expected {want}"

def test_stuck():
    """In the middle, at the beginning and at the end"""
    _is(stuck_payment([4101, 4102, 4101, 4103, 4102]), 4103)
    _is(stuck_payment([5, 8, 8]), 5)
    _is(stuck_payment([8, 7, 8, 3, 7]), 3)

def test_only_one():
    """A log with a single entry"""
    _is(stuck_payment([7]), 7)
    _is(stuck_payment([0, 9, 9]), 0)

def test_no_memory():
    """200,001 entries, and hardly any memory"""
    import tracemalloc
    log = list(range(1, 100001)) * 2 + [777777]
    tracemalloc.start()
    got = stuck_payment(log)
    most = tracemalloc.get_traced_memory()[1]
    tracemalloc.stop()
    _is(got, 777777)
    assert most < 50_000, f"It used {most // 1000} KB. Can you do it with a single number?"

def test_missing():
    """In the middle, the first one, and the last one"""
    for tickets, want in (([3, 0, 1], 2), ([0, 1, 2, 4, 5, 3, 7], 6), ([1], 0), ([0], 1), ([0, 1, 2], 3)):
        got = missing_ticket(tickets)
        assert got == want, f"For {tickets} it returned {got}, expected {want}"
