import copy

def _same(name, function, box, want):
    got = function(copy.deepcopy(box))
    assert got == want, f"{name}({box}) returned {got}, expected {want}"

def test_weight():
    """Things and boxes. An empty box weighs 1 kilo"""
    _same("weight", weight, [3, [1, 1], []], 8)
    _same("weight", weight, [], 1)
    _same("weight", weight, [[[[5]]]], 9)

def test_depth():
    """Two deep boxes beside each other don't count together"""
    _same("depth", depth, [], 1)
    _same("depth", depth, [3], 1)
    _same("depth", depth, [3, [1, 1], []], 2)
    _same("depth", depth, [[[1]], 2, [[[3], 4]], [5]], 4)

def test_tidy():
    """The empty box goes, and everything else stays in its place"""
    _same("tidy", tidy, [3, [1, 1], []], [3, [1, 1]])
    _same("tidy", tidy, [[], 1, [2, [], 3]], [1, [2, 3]])

def test_only_empty_boxes():
    """A box full of empty boxes is empty, too. A thing of 0 kilos is still a thing"""
    _same("tidy", tidy, [1, [[], [[]]]], [1])
    _same("tidy", tidy, [[[], []]], [])
    _same("tidy", tidy, [0, [0]], [0, [0]])

def test_old_box_stays():
    """You get a new box, and the old one is as it was"""
    box = [3, [1, [], 2], []]
    tidy(box)
    assert box == [3, [1, [], 2], []], f"After tidy, the old box is {box}, expected [3, [1, [], 2], []]"
