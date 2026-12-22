def _settled(balance):
    now = dict(balance)
    payments = settle(dict(balance))
    for debtor, lender, amount in payments:
        assert amount > 0, f"For {balance}, there's a payment of {amount}: {payments}"
        now[debtor] += amount
        now[lender] -= amount
    zero = {name: 0 for name in balance}
    assert now == zero, f"For {balance}, it returned {payments}. After that, the numbers are {now}, expected all 0"
    most = max(0, len(balance) - 1)
    assert len(payments) <= most, f"For {len(balance)} people, it returned {len(payments)} payments, expected at most {most}"
    return payments

def test_one_gets_money():
    """Asha has paid for everything. Two payments are enough"""
    _settled({"asha": 60, "ben": -40, "chen": -20})

def test_two_get_money():
    """Asha and Chen get money back. Ben owes the most, and Asha gets the most, so that's the first payment"""
    got = settle({"asha": 600, "ben": -500, "chen": 100, "dev": -200})
    want = [("ben", "asha", 500), ("dev", "asha", 100), ("dev", "chen", 100)]
    assert [tuple(p) for p in got] == want, f"It returned {got}, expected {want}"

def test_everybody_at_zero():
    """Six people, and all kinds of numbers"""
    _settled({"asha": 710, "ben": -333, "chen": 45, "dev": -400, "esha": -7, "farid": -15})
    _settled({"asha": -900, "ben": 300, "chen": 300, "dev": 300})
    _settled({"asha": 1, "ben": -1, "chen": 0})

def test_nobody_owes():
    """Everybody is at zero already"""
    got = settle({"asha": 0, "ben": 0})
    assert got == [], f"If nobody owes anything, it returned {got}, expected []"

def test_input_stays():
    """The numbers in the group are still the same afterwards"""
    balance = {"asha": 60, "ben": -40, "chen": -20}
    settle(balance)
    assert balance == {"asha": 60, "ben": -40, "chen": -20}, f"After settle, the group's numbers are {balance}, expected the same as before"
