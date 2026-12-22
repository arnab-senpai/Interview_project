def _board(size, jumps):
    return [jumps.get(n, n) for n in range(size + 1)]

def _ends(size, jumps, rolls, want):
    got = walk(_board(size, jumps), rolls)
    assert got == want, f"{size} squares, jumps {jumps}, rolls {rolls}: it returned {got}, expected {want}"

def test_ladder():
    """A 4 leads to the ladder, and up to 14"""
    _ends(100, {4: 14}, [4], 14)
    _ends(100, {4: 14}, [4, 1], 15)

def test_snake():
    """On 17 there's a snake. It leads back to 7"""
    _ends(100, {17: 7}, [6, 6, 5], 7)
    _ends(100, {17: 7}, [6, 6, 5, 2], 9)

def test_plain_square():
    """Passing over a ladder does nothing. Only landing counts"""
    _ends(100, {4: 14, 20: 2}, [3, 3, 6, 5, 2, 2], 21)
    _ends(100, {4: 14, 9: 2}, [4, 1], 15)

def test_too_high():
    """From 8 of 10, a 5 is too much. Then a 2 fits"""
    _ends(10, {}, [6, 2, 5], 8)
    _ends(10, {}, [6, 2, 5, 2], 10)

def test_done():
    """After reaching the end, nothing more happens. A ladder may lead there, too"""
    _ends(10, {}, [6, 4, 3, 1], 10)
    _ends(10, {3: 10}, [3, 6], 10)
