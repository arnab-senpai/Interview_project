CASES = [
    ([[3, 50], [2, 40], [4, 80], [5, 70]], 10, 170),
    ([[3, 50], [2, 40], [4, 80]], 5, 90),
    ([[6, 60], [5, 45], [5, 45]], 10, 90),
]

def _is(work, orders, room, want):
    got = work(orders, room)
    assert got == want, f"For {orders} with room for {room} it returned {got}, expected {want}"

def test_bag():
    """The most valuable per kilo isn't always right"""
    for case in CASES:
        _is(best_bag, *case)

def test_each_only_once():
    """There's only one order with 2 kilos"""
    _is(best_bag, [[2, 40]], 10, 40)

def test_nothing_fits():
    """Everything is too heavy, or there are no orders"""
    _is(best_bag, [[9, 100]], 5, 0)
    _is(best_bag, [], 5, 0)

def test_one_row():
    """The same answers with one list"""
    for case in [*CASES, ([[2, 40]], 10, 40), ([[9, 100]], 5, 0), ([], 5, 0)]:
        _is(best_bag_row, *case)

def test_one_row_is_small():
    """200 orders and 2,000 kilos, with only a little memory"""
    import tracemalloc
    orders = [[k % 40 + 1, k] for k in range(200)]
    want = best_bag_row(orders, 100)
    tracemalloc.start()
    best_bag_row(orders, 2000)
    most = tracemalloc.get_traced_memory()[1]
    tracemalloc.stop()
    assert most < 400_000, f"It used {most // 1000} KB. That's a whole table, and not one row"
    assert want == best_bag(orders, 100), f"It returned {want}, but the big table says {best_bag(orders, 100)}"
