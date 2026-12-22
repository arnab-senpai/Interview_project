def _proxy():
    """A proxy, and the list of all real readers it has built."""
    built = []
    def make():
        built.append(CloudReader())
        return built[-1]
    return ReaderProxy(make), built

def test_built_late():
    """Nobody has asked yet, so nothing is built"""
    proxy, built = _proxy()
    assert len(built) == 0, "The real reader was built before the first photo came"
    got = proxy.read("p1")
    assert got == "KA-1", f"It returned {got!r}, expected 'KA-1'"

def test_built_once():
    """Three photos, and still one login"""
    proxy, built = _proxy()
    before = len(built)
    for photo in ("p1", "p2", "p3"):
        proxy.read(photo)
    assert (before, len(built)) == (0, 1), f"{before} readers before the first photo and {len(built)} after three, expected 0 and 1"

def test_paid_once():
    """The same photo three times costs one read"""
    proxy, built = _proxy()
    got = [proxy.read("p7") for _ in range(3)]
    assert got == ["KA-7"] * 3, f"It returned {got}"
    assert built[0].paid == 1, f"You paid for {built[0].paid} reads, expected 1"

def test_other_photos():
    """Different photos get different answers"""
    proxy, built = _proxy()
    got = [proxy.read(p) for p in ("p1", "p2", "p1")]
    assert got == ["KA-1", "KA-2", "KA-1"], f"It returned {got}"
    assert built[0].paid == 2, f"You paid for {built[0].paid} reads, expected 2"
