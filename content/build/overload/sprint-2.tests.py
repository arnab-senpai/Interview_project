def _r(number, deadline, kind="menu"):
    return Request(number, kind, "restaurant 1", deadline)

def test_an_old_request_is_skipped():
    """It's second 10. Two requests in the line have expired, and the third one hasn't"""
    line = deque([_r(1, 8.0), _r(2, 9.5), _r(3, 11.0), _r(4, 12.0)])
    got = Traffic().next_request(line, 10.0)
    assert got is not None and got.number == 3, f"the worker should do request 3, and it got {got}"
    assert [r.number for r in line] == [4], f"only request 4 should be left in the line, and there are {[r.number for r in line]}"

def test_all_expired():
    """Nobody in the line waits any more. The worker gets nothing, and the line is empty"""
    line = deque([_r(1, 8.0), _r(2, 9.0)])
    got = Traffic().next_request(line, 10.0)
    assert got is None, f"there's nothing useful to do, and the worker got {got}"
    assert not line, "the expired requests are still in the line"

def test_in_order():
    """Requests that are still in time are done in the order in which they came"""
    line = deque([_r(1, 11.0), _r(2, 12.0)])
    app = Traffic()
    got = [app.next_request(line, 10.0) for _ in range(3)]
    assert [r and r.number for r in got] == [1, 2, None], f"the worker should get 1, 2 and then nothing, and it got {got}"

def test_a_full_line_says_no():
    """With LIMIT requests in the line, the next one is refused at once"""
    app = Traffic()
    line = deque(_r(n, 99.0) for n in range(app.LIMIT))
    assert not app.let_in(_r(99, 99.0), line), f"{app.LIMIT} requests are waiting, and one more was let in"

def test_a_free_place_is_used():
    """One place is free in the line. The next one may wait"""
    app = Traffic()
    line = deque(_r(n, 99.0) for n in range(app.LIMIT - 1))
    assert app.let_in(_r(99, 99.0), line), "there was still a place, and the request was refused"
    app.LIMIT = 3
    assert not app.let_in(_r(99, 99.0), line), "the code should use self.LIMIT, not a fixed number"
