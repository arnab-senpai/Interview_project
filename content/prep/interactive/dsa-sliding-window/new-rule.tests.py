def test_a_repeat_after_three():
    """A B C A D: the longest stretch is B C A D"""
    got = longest_no_repeat(["Anand", "Bawarchi", "Chutneys", "Anand", "Dakshin"])
    assert got == 4, f"It returned {got}, expected 4"

def test_repeat_from_before_the_window():
    """A B B A: the first A has already left when the second one comes"""
    got = longest_no_repeat(list("abba"))
    assert got == 2, f"It returned {got}, expected 2"

def test_all_different():
    """Every banner is different"""
    got = longest_no_repeat(list("abcdef"))
    assert got == 6, f"It returned {got}, expected 6"

def test_no_banners():
    """No banners at all"""
    got = longest_no_repeat([])
    assert got == 0, f"It returned {got}, expected 0"

def test_long_list_is_fast():
    """50,000 banners"""
    got = longest_no_repeat([i % 1000 for i in range(50_000)])
    assert got == 1000, f"It returned {got}, expected 1000"
