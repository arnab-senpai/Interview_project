def _balance(group, want):
    got = dict(group.balance)
    assert got == want, f"The balance is {got}, expected {want}"

def _refused(group, payer, amount, split, why):
    before = dict(group.balance)
    try:
        group.add(payer, amount, split)
    except ValueError:
        assert dict(group.balance) == before, f"{why}: the bill was refused, but the balance is {dict(group.balance)}, expected {before}"
        return
    raise AssertionError(f"{why}, so it should raise a ValueError")

def test_dinner():
    """Asha pays 900 for three. She has eaten for 300 herself, so she gets 600 back"""
    group = Group("asha", "ben", "chen")
    group.add("asha", 900, Equal(["asha", "ben", "chen"]))
    _balance(group, {"asha": 600, "ben": -300, "chen": -300})

def test_payer_did_not_eat():
    """Asha pays 500 for the other two"""
    group = Group("asha", "ben", "chen")
    group.add("asha", 500, Exact({"ben": 200, "chen": 300}))
    _balance(group, {"asha": 500, "ben": -200, "chen": -300})

def test_two_bills():
    """Then Ben pays 1000 for three. The sum of all numbers stays 0"""
    group = Group("asha", "ben", "chen")
    group.add("asha", 900, Equal(["asha", "ben", "chen"]))
    group.add("ben", 1000, Equal(["asha", "ben", "chen"]))
    _balance(group, {"asha": 266, "ben": 367, "chen": -633})

def test_shares_must_add_up():
    """The bill is 1000, but the shares make 999"""
    group = Group("asha", "ben")
    _refused(group, "asha", 1000, Exact({"asha": 500, "ben": 499}), "The shares make 999 and the bill is 1000")

def test_strangers():
    """Zoya isn't in the group. She can't pay, and she can't share"""
    group = Group("asha", "ben")
    _refused(group, "zoya", 1000, Equal(["asha", "ben"]), "Zoya isn't in the group and pays")
    _refused(group, "asha", 1000, Equal(["asha", "ben", "zoya"]), "Zoya isn't in the group and shares")

def test_parts():
    """10000 paise, 3 parts to 2"""
    got = Parts({"asha": 3, "ben": 2}).shares(10000)
    assert got == {"asha": 6000, "ben": 4000}, f"3 to 2 of 10000: it returned {got}, expected {{'asha': 6000, 'ben': 4000}}"
    group = Group("asha", "ben")
    group.add("ben", 10000, Parts({"asha": 3, "ben": 2}))
    _balance(group, {"asha": -6000, "ben": 6000})

def test_parts_leftover():
    """100 paise in 1, 1 and 1 parts. One paisa is left"""
    got = Parts({"asha": 1, "ben": 1, "chen": 1}).shares(100)
    assert got == {"asha": 34, "ben": 33, "chen": 33}, f"Three equal parts of 100: it returned {got}, expected 34, 33 and 33"
