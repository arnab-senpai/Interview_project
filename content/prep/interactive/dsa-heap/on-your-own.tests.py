def _is(logs, want):
    got = merge_logs(logs)
    assert got == want, f"For {logs} it returned {got}, expected {want}"

def test_three_logs():
    """Three servers"""
    _is([[1, 4, 9], [2, 3], [5]], [1, 2, 3, 4, 5, 9])

def test_empty_logs():
    """Empty logs, and no logs"""
    _is([[], [2], []], [2])
    _is([[]], [])
    _is([], [])

def test_same_time():
    """The same time on several servers"""
    _is([[1, 1], [1, 2], [2]], [1, 1, 1, 2, 2])

def test_many():
    """500 servers with 100 lines each"""
    logs = [[s + 500 * i for i in range(100)] for s in range(500)]
    got = merge_logs(logs)
    assert got == list(range(50000)), "50,000 lines, and they aren't in order"
