def _is(jobs, want):
    got = most_jobs(jobs)
    assert got == want, f"For {jobs} it returned {got}, expected {want}"

def test_five_jobs():
    """10-30, 35-55 and 55-80"""
    _is([[0, 60], [10, 30], [25, 50], [35, 55], [55, 80]], 3)

def test_a_long_one_is_a_trap():
    """The first to start takes the whole evening"""
    _is([[0, 100], [10, 20], [20, 30], [30, 40]], 3)

def test_a_short_one_is_a_trap():
    """The shortest one sits between two others"""
    _is([[0, 50], [45, 65], [60, 110]], 2)

def test_no_jobs():
    """None, one, and the same one twice. And then three that start together"""
    _is([], 0)
    _is([[5, 9]], 1)
    _is([[5, 9], [5, 9]], 1)
    _is([[0, 90], [0, 10], [0, 50], [10, 20]], 2)
