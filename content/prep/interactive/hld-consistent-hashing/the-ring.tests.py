_FOUR = [[40, "A"], [130, "B"], [200, "C"], [310, "D"]]

def _check(points, place, want):
    got = server_for(points, place)
    assert got == want, f"From {place} it returned {got}, expected {want}"

def _ring(servers, copies):
    points = []
    for s in servers:
        points = add_server(points, s, copies)
    return points

def test_the_next_one_clockwise():
    """From 100 the next server is B at 130, and exactly at 200 it's C"""
    for place, want in ((0, "A"), (100, "B"), (131, "C"), (200, "C"), (201, "D")):
        _check(_FOUR, place, want)

def test_past_the_last_one():
    """From 330 nobody comes before the end, so it goes on to the first one"""
    _check(_FOUR, 330, "A")
    _check([[40, "A"]], 41, "A")

def test_a_big_ring_is_quick():
    """200,000 points and 5,000 questions. Reading them one by one would take minutes"""
    points = [[k * 10, f"s{k % 7}"] for k in range(200_000)]
    for k in range(5000):
        place = (k * 7919) % 2_000_000
        want = f"s{(-(-place // 10) % 200_000) % 7}"
        _check(points, place, want)

def test_many_places_each():
    """Two servers with 50 places each: 100 points, sorted, and all at different positions"""
    points = _ring("AB", 50)
    assert len(points) == 100, f"There are {len(points)} points, expected 100"
    assert points == sorted(points), "The points aren't sorted by position"
    assert len({p for p, _ in points}) == 100, "Two points are at the same position. Put the number of the copy into the text"

def test_the_old_ring_stays():
    """add_server returns a new list, and the old one is as it was"""
    old = _ring("A", 5)
    keep = [list(p) for p in old]
    new = add_server(old, "B", 5)
    assert old == keep, "The old list was changed. Work on a copy"
    assert len(new) == 10, f"There are {len(new)} points, expected 10"

def test_the_fifth_takes_only_its_share():
    """A fifth server comes. About one menu in five moves, and only to the new one"""
    before, after = _ring("ABCD", 100), _ring("ABCDE", 100)
    menus = [place_of(f"menu {k}") for k in range(5000)]
    moved = [(server_for(before, m), server_for(after, m)) for m in menus]
    moved = [(a, b) for a, b in moved if a != b]
    assert {b for _, b in moved} == {"E"}, "Some menus moved from one old server to another"
    assert 700 < len(moved) < 1400, f"{len(moved)} of 5,000 menus moved, expected about 1,000"
