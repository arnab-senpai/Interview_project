def _is(blocks, new, want):
    got = add_booking([list(b) for b in blocks], list(new))
    got = got and [list(b) for b in got]
    assert got == want, f"{new} into {blocks} gave {got}, expected {want}"

def test_swallows_two():
    """50-85 joins two blocks"""
    _is([[0, 20], [40, 60], [80, 90]], [50, 85], [[0, 20], [40, 90]])

def test_fits_in_a_gap():
    """25-30 touches nothing"""
    _is([[0, 20], [40, 60]], [25, 30], [[0, 20], [25, 30], [40, 60]])

def test_first_and_last():
    """Before everything, and after everything"""
    _is([[40, 60]], [0, 10], [[0, 10], [40, 60]])
    _is([[40, 60]], [70, 80], [[40, 60], [70, 80]])

def test_touching():
    """Touching on both sides"""
    _is([[0, 20], [30, 40]], [20, 30], [[0, 40]])

def test_inside_and_around():
    """Inside a block, around all of them, and an empty list"""
    _is([[0, 60]], [10, 20], [[0, 60]])
    _is([[10, 20], [30, 40]], [0, 50], [[0, 50]])
    _is([], [5, 9], [[5, 9]])
