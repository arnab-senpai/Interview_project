def test_two_restaurants_all_fit():
    """Four pickups from two restaurants all fit"""
    got = longest_run(["Anand", "Bawarchi", "Bawarchi", "Anand"])
    assert got == 4, f"It returned {got}, expected 4"

def test_no_pickups():
    """No pickups at all, and then a single one"""
    got = [longest_run([]), longest_run(["Anand"])]
    assert got == [0, 1], f"It returned {got[0]} and {got[1]}, expected 0 and 1"

def test_the_riders_list():
    """The rider's list: the longest run is 5"""
    a, b, c = "Anand", "Bawarchi", "Chutneys"
    got = longest_run([a, b, a, c, c, a, c, b])
    assert got == 5, f"It returned {got}, expected 5"

def test_one_step_is_not_enough():
    """The tail has to move three times: A A A B C"""
    a, b, c = "Anand", "Bawarchi", "Chutneys"
    got = longest_run([a, a, a, b, c])
    assert got == 4, f"It returned {got}, expected 4"
    got = longest_run([a, a, a, b, c, c, c, c])
    assert got == 5, f"It returned {got}, expected 5"

def test_a_whole_day_is_fast():
    """A day of 50,000 pickups"""
    names = ["Anand", "Bawarchi", "Chutneys", "Dakshin"]
    day = [names[i // 7 % 4] for i in range(50_000)]
    got = longest_run(day)
    assert got == 14, f"It returned {got}, expected 14"
