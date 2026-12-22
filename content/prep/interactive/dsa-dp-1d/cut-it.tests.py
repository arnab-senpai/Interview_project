MENU = ["paneer", "tikka", "naan", "dal", "dalma", "khani"]

def _can(text, want, menu=MENU):
    got = can_cut(text, menu)
    assert got == want, f"For {text!r} it returned {got}, expected {want}"

def test_can():
    """Three dishes, one dish twice, and a rest that fits nothing"""
    _can("paneertikkanaan", True)
    _can("naannaan", True)
    _can("naan", True)
    _can("naanpizza", False)
    _can("pizza", False)

def test_dead_end():
    """dal fits first, but only dalma leads on"""
    _can("dalmakhani", True)
    _can("dalkhanix", False)

def test_quick():
    """200 times a, and then a b. Trying every way would never end"""
    _can("a" * 200 + "b", False, ["a", "aa", "aaa"])

def test_count():
    """All the ways are counted, but not listed"""
    for text, menu, want in (("naan", MENU, 1), ("aaaaa", ["a", "aa"], 8), ("pizza", MENU, 0), ("a" * 40, ["a", "aa"], 165580141)):
        got = count_cuts(text, menu)
        assert got == want, f"For {text!r} it returned {got}, expected {want}"
