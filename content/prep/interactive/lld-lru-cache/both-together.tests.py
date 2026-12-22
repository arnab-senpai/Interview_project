def _filled(size, *names):
    """A cache that was filled by hand, so that get can be tested without put."""
    cache = LRUCache(size)
    for name in names:
        node = Node(name, name.lower())
        put_first(cache.front, node)
        cache.map[name] = node
    return cache

def _get(cache, key, want):
    got = cache.get(key)
    assert got == want, f"get({key!r}) returned {got!r}, expected {want!r}"

def _order(cache, want):
    got = keys(cache)
    assert got == want, f"The chain is {got}, expected {want}, the newest first"
    assert set(cache.map) == set(want), f"The dict has {sorted(cache.map)}, but the chain should have {sorted(want)}"

def test_get_missing():
    """What isn't there is -1"""
    _get(LRUCache(2), "A", -1)
    _get(_filled(2, "A"), "B", -1)

def test_get_moves_to_the_front():
    """A was the oldest, and now it's the newest"""
    cache = _filled(3, "A", "B", "C")
    _get(cache, "A", "a")
    _order(cache, ["A", "C", "B"])
    _get(cache, "A", "a")
    _order(cache, ["A", "C", "B"])

def test_evicts_the_oldest():
    """Room for 2: A was used again, so B goes when C comes"""
    cache = LRUCache(2)
    cache.put("A", 1)
    cache.put("B", 2)
    _order(cache, ["B", "A"])
    _get(cache, "A", 1)
    cache.put("C", 3)
    _order(cache, ["C", "A"])
    _get(cache, "B", -1)

def test_update_evicts_nobody():
    """A new value for A, and B may stay"""
    cache = LRUCache(2)
    cache.put("A", 1)
    cache.put("B", 2)
    cache.put("A", 10)
    _order(cache, ["A", "B"])
    _get(cache, "A", 10)
    _get(cache, "B", 2)

def test_room_for_one():
    """Each new one pushes the old one out"""
    cache = LRUCache(1)
    cache.put("A", 1)
    cache.put("B", 2)
    _order(cache, ["B"])

def test_against_the_slow_one():
    """1,000 random calls, compared with a simple and slow version"""
    import random
    rng = random.Random(7)
    cache, slow = LRUCache(4), []          # slow: (key, value), the oldest first
    for step in range(1000):
        key = rng.choice("ABCDEFGH")
        old = [p for p in slow if p[0] == key]
        if rng.random() < 0.5:
            _get(cache, key, old[0][1] if old else -1)
            slow = [p for p in slow if p[0] != key] + old
        else:
            cache.put(key, step)
            slow = ([p for p in slow if p[0] != key] + [(key, step)])[-4:]
        _order(cache, [k for k, _ in reversed(slow)])
