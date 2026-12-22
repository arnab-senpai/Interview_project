def _paid(photos, size, want):
    got = paid_reads(list(photos), size)
    assert got == want, f"For {photos} with room for {size} it returned {got}, expected {want}"

def test_paid():
    """The same photo twice in a row, and photos that come back later"""
    _paid("AAB", 2, 2)
    _paid("ABCABC", 3, 3)
    _paid("ABCABC", 2, 6)

def test_used_again_counts():
    """A was used again, so B has to go and A stays"""
    _paid("ABACA", 2, 3)
    _paid("ABACAB", 2, 4)

def test_room_for_one():
    """Only the last photo is on the desk"""
    _paid("AABBA", 1, 3)

def test_nothing():
    """No photos, no money"""
    _paid("", 2, 0)
    _paid("AAAA", 5, 1)
