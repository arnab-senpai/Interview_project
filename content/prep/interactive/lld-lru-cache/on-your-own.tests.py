def _has(cache, **want):
    for key, value in want.items():
        got = cache.peek(key)
        assert got == value, f"peek({key!r}) returned {got!r}, expected {value!r}"

def _ab(size=2, **more):
    cache = RecentCache(size, **more)
    cache.put("a", 1)
    cache.put("b", 2)
    return cache

def test_evicts_the_least_recent():
    """a was read, so b goes when c comes"""
    cache = _ab()
    got = cache.get("a")
    assert got == 1, f"get('a') returned {got!r}, expected 1"
    cache.put("c", 3)
    _has(cache, a=1, b=-1, c=3)
    got = cache.get("b")
    assert got == -1, f"get('b') returned {got!r}, expected -1"

def test_put_counts_as_a_use():
    """A new value for a makes it the newest, and nobody goes"""
    cache = _ab()
    cache.put("a", 10)
    _has(cache, a=10, b=2)
    cache.put("c", 3)
    _has(cache, a=10, b=-1, c=3)

def test_peek_does_not():
    """Looking at a doesn't save it"""
    cache = _ab()
    _has(cache, a=1)
    cache.put("c", 3)
    _has(cache, a=-1, b=2, c=3)

def test_forget():
    """Room for a new one, and nothing happens if it isn't there"""
    cache = _ab()
    cache.forget("a")
    cache.forget("zzz")
    cache.put("c", 3)
    _has(cache, a=-1, b=2, c=3)
    cache.put("d", 4)
    _has(cache, b=-1, c=3, d=4)

def test_on_evict():
    """It's called for evictions, and not for forget or for a new value"""
    gone = []
    cache = _ab(on_evict=lambda key, value: gone.append((key, value)))
    cache.put("a", 10)
    cache.forget("b")
    assert gone == [], f"on_evict got {gone}, but nothing was evicted yet"
    cache.put("c", 3)
    cache.put("d", 4)
    assert gone == [("a", 10)], f"on_evict got {gone}, expected [('a', 10)]"

def test_room_for_one():
    """The smallest cache"""
    cache = _ab(1)
    _has(cache, a=-1, b=2)

def test_it_does_not_search():
    """With 300 entries, a get or put compares only a few keys"""
    class Key:
        compared = 0
        def __init__(self, n):
            self.n = n
        def __hash__(self):
            return hash(self.n)
        def __eq__(self, other):
            Key.compared += 1
            return isinstance(other, Key) and self.n == other.n
    cache = RecentCache(300)
    for n in range(600):
        cache.put(Key(n), n)
    Key.compared = 0
    for n in range(300, 600):
        got = cache.get(Key(n))
        assert got == n, f"get returned {got!r}, expected {n}"
    for n in range(300, 600):
        cache.put(Key(n), n)
    each = Key.compared / 600
    assert each < 20, f"Each call compared about {each:.0f} keys. So you search through a list somewhere"
