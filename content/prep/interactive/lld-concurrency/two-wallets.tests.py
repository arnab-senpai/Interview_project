def _run(source, target, amount):
    Wallet.diary = []
    try:
        got = transfer(source, target, amount)
    finally:
        diary, Wallet.diary = Wallet.diary, None
    return got, diary

def _balances(a, b, want):
    got = (a.balance, b.balance)
    assert got == want, f"The balances are {got}, expected {want}"

def _open(*wallets):
    for w in wallets:
        assert not w.lock.closed, f"Wallet {w.number} is still locked. Use with"

def test_money_moves():
    """300 go from wallet 1 to wallet 2, while both are locked"""
    a, b = Wallet(1, 500), Wallet(2, 100)
    got, diary = _run(a, b, 300)
    assert got is True, f"It returned {got}, expected True"
    _balances(a, b, (200, 400))
    changes = [closed for what, _, closed in diary if what == "changed"]
    assert changes == [True, True], "A balance was changed while its wallet wasn't locked"
    locked = {n for what, n, _ in diary if what == "locked"}
    first = next(k for k, d in enumerate(diary) if d[0] == "changed")
    assert locked == {1, 2} and len([d for d in diary[:first] if d[0] == "locked"]) == 2, "Take both locks before you change anything"
    _open(a, b)

def test_not_enough():
    """Nothing moves, and afterwards both wallets are open again"""
    a, b = Wallet(1, 50), Wallet(2, 100)
    got, diary = _run(a, b, 300)
    assert got is False, f"It returned {got}, expected False"
    _balances(a, b, (50, 100))
    assert any(d[0] == "locked" for d in diary), "Look at the balance only when the wallet is locked. It can change until then"
    _open(a, b)

def test_there_and_back():
    """From 1 to 2 and from 2 to 1: both times the locks are taken in the same order"""
    a, b = Wallet(1, 500), Wallet(2, 500)
    orders = []
    for source, target in ((a, b), (b, a)):
        _, diary = _run(source, target, 100)
        orders.append([n for what, n, _ in diary if what == "locked"])
    assert len(orders[0]) == 2, "Take both locks"
    assert orders[0] == orders[1], f"One way it locks {orders[0]}, and the other way {orders[1]}. If both run at once, each can wait for the other for ever"
    _balances(a, b, (500, 500))

def test_to_yourself():
    """From a wallet to the same wallet: nothing changes, and nobody waits for themselves"""
    a = Wallet(1, 500)
    got, _ = _run(a, a, 100)
    assert got is True and a.balance == 500, f"It returned {got}, and the balance is {a.balance}, expected True and 500"
    _open(a)
