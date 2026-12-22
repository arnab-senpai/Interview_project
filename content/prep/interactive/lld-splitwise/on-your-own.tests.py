def _balances(pool, want):
    got = {name: pool.balance(name) for name in want}
    assert got == want, f"The balances are {got}, expected {want}"

def _refuses(call, when):
    try:
        call()
    except ValueError:
        return
    raise AssertionError(f"{when}, it should raise a ValueError")

def test_one_passenger():
    """2 km for 1000 paise each. The driver bears half"""
    pool = Carpool()
    pool.ride("meena", 1000, {"asha": 2})
    _balances(pool, {"meena": 1000, "asha": -1000, "nobody": 0})

def test_getting_out_early():
    """Ravi gets out after 1 km. The first km is for three, and the second for two"""
    pool = Carpool()
    pool.ride("meena", 1000, {"asha": 2, "ravi": 1})
    _balances(pool, {"meena": 1166, "asha": -833, "ravi": -333})

def test_different_drivers():
    """Meena drives one day, and Asha the next"""
    pool = Carpool()
    pool.ride("meena", 900, {"asha": 1, "ravi": 1})
    pool.ride("asha", 1000, {"meena": 3})
    _balances(pool, {"meena": -900, "asha": 1200, "ravi": -300})

def test_undo():
    """The first ride is taken back, and the second stays. It can't be taken back twice"""
    pool = Carpool()
    first = pool.ride("meena", 900, {"asha": 1, "ravi": 1})
    second = pool.ride("asha", 1000, {"meena": 3})
    assert first != second, f"Both rides have the number {first}, and they should be different"
    pool.undo(first)
    _balances(pool, {"meena": -1500, "asha": 1500, "ravi": 0})
    _refuses(lambda: pool.undo(first), "If a ride was undone already")
    _refuses(lambda: pool.undo("nonsense"), "For an unknown ride")

def test_wrong_rides():
    """No passengers, 0 km, and a driver who is also a passenger. Nothing changes"""
    pool = Carpool()
    _refuses(lambda: pool.ride("meena", 900, {}), "Without passengers")
    _refuses(lambda: pool.ride("meena", 900, {"asha": 2, "ravi": 0}), "For 0 km")
    _refuses(lambda: pool.ride("meena", 900, {"asha": 2, "meena": 2}), "If the driver is a passenger, too")
    _balances(pool, {"meena": 0, "asha": 0, "ravi": 0})

def test_settle():
    """After five rides, few payments bring everybody to zero. The balances stay as they are"""
    pool = Carpool()
    pool.ride("meena", 700, {"asha": 9, "ravi": 4, "sara": 6})
    pool.ride("asha", 700, {"meena": 9, "anil": 3})
    pool.ride("ravi", 500, {"asha": 12, "sara": 1})
    pool.ride("meena", 710, {"anil": 7})
    pool.undo(pool.ride("sara", 710, {"anil": 7}))
    names = ["meena", "asha", "ravi", "sara", "anil"]
    before = {name: pool.balance(name) for name in names}
    assert sum(before.values()) == 0, f"All balances together make {sum(before.values())}, expected 0"
    payments = pool.settle()
    assert len(payments) <= 4, f"For five people, it returned {len(payments)} payments, expected at most 4"
    after = dict(before)
    for debtor, lender, amount in payments:
        assert amount > 0, f"There's a payment of {amount}, expected only amounts above 0"
        after[debtor] += amount
        after[lender] -= amount
    assert not any(after.values()), f"After the payments, the balances are {after}, expected all 0"
    _balances(pool, before)
