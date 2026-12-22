def _is(start, goal, words, want):
    got = fewest_changes(start, goal, words)
    assert got == want, f"From {start} to {goal} it returned {got}, expected {want}"

def test_cold_to_warm():
    """cold, cord, card, ward, warm"""
    _is("cold", "warm", ["cord", "card", "ward", "warm"], 4)

def test_the_shorter_way():
    """There are two ways, and one is a detour"""
    _is("aaaa", "bbaa", ["caaa", "cbaa", "baaa", "bbaa"], 2)
    _is("lead", "gold", ["load", "goad", "gold", "leaf", "loaf", "goaf"], 3)

def test_no_way():
    """The goal isn't on the list, or can't be reached"""
    _is("cold", "warm", ["cord", "card", "ward"], -1)
    _is("cold", "warm", ["warm", "cord"], -1)

def test_already_there():
    """No change at all"""
    _is("cold", "cold", ["cold"], 0)

def test_many_words():
    """5,000 words"""
    import itertools
    words = ["".join(p) for p in itertools.product("abcdefghi", repeat=4)][:5000]
    _is("aaaa", "ehhh", words, 4)
    _is("aaaa", "zzzz", words, -1)
