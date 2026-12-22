DAY = [(30, "Dosa"), (75, "Biryani"), (12, "Momo"), (90, "Idli"), (41, "Thali")]

def _is(orders, k, want):
    got = top(orders, k)
    assert got == want, f"It returned {got}, expected {want}"

def test_top_two():
    """The best two, and the best one first"""
    _is(DAY, 2, [(90, "Idli"), (75, "Biryani")])
    _is(DAY, 1, [(90, "Idli")])

def test_fewer_than_k():
    """You ask for ten, and there are two"""
    _is(DAY[:2], 10, [(75, "Biryani"), (30, "Dosa")])

def test_same_count():
    """The same count: the name decides"""
    _is([(5, "A"), (5, "C"), (5, "B")], 2, [(5, "C"), (5, "B")])

def test_a_million_is_fine():
    """100,000 restaurants, and the heap never holds more than k + 1"""
    largest = 0
    real = heappush
    def watched(heap, item):
        nonlocal largest
        real(heap, item)
        largest = max(largest, len(heap))
    globals()["heappush"] = watched
    try:
        many = [((i * 7919) % 100003, f"r{i}") for i in range(100000)]
        got = [count for count, _ in top(many, 10)]
    finally:
        globals()["heappush"] = real
    want = sorted((c for c, _ in many), reverse=True)[:10]
    assert got == want, f"The counts are {got}, expected {want}"
    assert largest <= 11, f"Your heap had {largest} entries. Throw one out as soon as there are more than k"
