def _same(got, want, call):
    assert got == want, f"{call}: it returned {got}, expected {want}"

def test_three_people():
    """10000 paise for three people. The first bears one paisa more"""
    got = split_equal(10000, ["asha", "ben", "chen"])
    _same(got, {"asha": 3334, "ben": 3333, "chen": 3333}, "10000 for three people")

def test_nothing_left_over():
    """900 paise for three people is 300 each, and for one person it's all of it"""
    _same(split_equal(900, ["asha", "ben", "chen"]), {"asha": 300, "ben": 300, "chen": 300}, "900 for three people")
    _same(split_equal(901, ["asha"]), {"asha": 901}, "901 for one person")

def test_less_than_one_each():
    """2 paise for three people, and 5 paise for three"""
    _same(split_equal(2, ["asha", "ben", "chen"]), {"asha": 1, "ben": 1, "chen": 0}, "2 for three people")
    _same(split_equal(5, ["asha", "ben", "chen"]), {"asha": 2, "ben": 2, "chen": 1}, "5 for three people")

def test_percent():
    """2000 paise, 50, 25 and 25 percent"""
    got = split_percent(2000, {"asha": 50, "ben": 25, "chen": 25})
    _same(got, {"asha": 1000, "ben": 500, "chen": 500}, "2000 by 50, 25 and 25 percent")

def test_percent_leftover():
    """99 paise, 33, 33 and 34 percent. Rounded down that's only 97, so the first two bear one more"""
    got = split_percent(99, {"asha": 33, "ben": 33, "chen": 34})
    _same(got, {"asha": 33, "ben": 33, "chen": 33}, "99 by 33, 33 and 34 percent")

def test_not_a_hundred():
    """50 and 40 percent. Who pays the rest?"""
    for percents in ({"asha": 50, "ben": 40}, {"asha": 60, "ben": 50}):
        try:
            split_percent(1000, percents)
        except ValueError:
            continue
        raise AssertionError(f"With {sum(percents.values())} percent in all, it should raise a ValueError")
