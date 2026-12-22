def _codes(names, want):
    got = short_codes(names)
    assert got == want, f"For {names} it returned {got}, expected {want}"

def test_three_names():
    """asha and arun share the first letter"""
    _codes(["asha", "arun", "ravi"], ["as", "ar", "r"])

def test_beginning_of_another():
    """ann is the beginning of anna, so nothing shorter will do"""
    _codes(["ann", "anna"], ["ann", "anna"])
    _codes(["a", "ab", "abc"], ["a", "ab", "abc"])

def test_long_shared_beginning():
    """Only the last letter is different"""
    _codes(["ravikumar", "ravikumat", "meera"], ["ravikumar", "ravikumat", "m"])

def test_one_name():
    """One letter is enough. And no names, no codes"""
    _codes(["asha"], ["a"])
    _codes([], [])

def test_many_names():
    """5,000 names with the same 20 letters at the beginning"""
    names = [f"{'customer ' * 2}x{k:05d}" for k in range(5000)]
    got = short_codes(names)
    assert got == names, "All these names differ only at the end, so every code is the whole name"
