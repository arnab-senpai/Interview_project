def _all(text, menu, want):
    got = read_slip(text, menu)
    assert isinstance(got, list), f"It returned {got}, expected a list of ways"
    assert sorted(got) == sorted(want), f"For {text!r} it returned {got}, expected {want}"

def test_one_way():
    """A dish may come twice"""
    _all("chaidosa", ["chai", "dosa"], [["chai", "dosa"]])
    _all("chaidosachai", ["chai", "dosa"], [["chai", "dosa", "chai"]])

def test_several_ways():
    """paneertikka can be one dish or two"""
    _all("paneertikkachai", ["paneer", "tikka", "paneertikka", "chai"], [["paneer", "tikka", "chai"], ["paneertikka", "chai"]])

def test_no_way():
    """Something is left at the end"""
    _all("chaidos", ["chai", "dosa"], [])
    _all("idli", ["chai"], [])

def test_dead_end():
    """The first piece fits, and then it doesn't go on"""
    _all("dalmakhani", ["dal", "dalma", "khani"], [["dalma", "khani"]])

def test_same_letter():
    """Five letters, cut into ones and twos: 8 ways"""
    got = read_slip("aaaaa", ["a", "aa"])
    assert len(got) == 8, f"It returned {len(got)} ways, expected 8"

def test_long_slip():
    """2,000 letters, but no dish begins with x"""
    _all("x" * 2000, ["chai", "dosa"], [])
