def _matches(pattern, want):
    got = matches(ready("dosa", "dose", "paneer", "pav bhaji", "dal"), pattern)
    assert got == want, f"For {pattern!r} it returned {got}, expected {want}"

def test_no_dots():
    """Clear slips"""
    _matches("dosa", True)
    _matches("naan", False)

def test_dots():
    """At the beginning, in the middle, at the end, and everywhere"""
    for pattern in ("d.sa", ".osa", "dos.", "pan..r", "....", "d.l"):
        _matches(pattern, True)

def test_length_counts():
    """A dot is one letter, not two and not none"""
    for pattern in ("do.", ".....", "d..sa", "dal."):
        _matches(pattern, False)

def test_dot_needs_a_letter():
    """The dot fits, but what comes after it doesn't"""
    for pattern in ("p.v", "d.x.", "d.se.", ".x"):
        _matches(pattern, False)
