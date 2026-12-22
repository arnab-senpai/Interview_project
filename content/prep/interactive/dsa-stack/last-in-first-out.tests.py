def _check(note, want):
    got = note_ok(note)
    assert got == want, f"For {note!r} it returned {got}, expected {want}"

def test_a_good_note():
    """A note with brackets inside brackets"""
    _check("Biryani {extra raita (no onion) [pack separately]}", True)

def test_crossed():
    """([)] has the right number of each, but they cross"""
    _check("()", True)
    _check("([)]", False)

def test_wrong_kind():
    """A round bracket closed by a curly one"""
    _check("[]", True)
    _check("{no onion (spicy}", False)

def test_closed_before_opened():
    """A closing bracket with nothing open"""
    _check("no onion)", False)
    _check("())(", False)

def test_never_closed():
    """Something is still open at the end"""
    _check("((spicy)", False)
    _check("no brackets", True)

def test_a_long_note():
    """50,000 brackets inside each other"""
    _check("(" * 50_000 + ")" * 50_000, True)
