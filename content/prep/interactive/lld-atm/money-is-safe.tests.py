def _machine(jams=False):
    bank, drawer = Bank({"asha": 1000}), Drawer(jams)
    return Atm(bank, drawer), bank, drawer

def _now(bank, drawer, account, paid, holds):
    got = (bank.accounts["asha"], drawer.paid, list(bank.holds.values()))
    want = (account, paid, holds)
    assert got == want, f"Account, notes paid out and holds are {got}, expected {want}"

def _raises(error, call, when):
    try:
        call()
    except error:
        return
    raise AssertionError(f"{when}, withdraw should raise a {error.__name__}")

def test_all_goes_well():
    """500 of 1000. The hold is taken in the end"""
    atm, bank, drawer = _machine()
    atm.withdraw("asha", 500)
    _now(bank, drawer, 500, [500], ["taken"])

def test_jammed():
    """The notes jam. The account is as full as before"""
    atm, bank, drawer = _machine(jams=True)
    _raises(Jammed, lambda: atm.withdraw("asha", 500), "If the notes jam")
    _now(bank, drawer, 1000, [], ["released"])

def test_not_enough():
    """2000 of 1000. No note comes out"""
    atm, bank, drawer = _machine()
    _raises(Refused, lambda: atm.withdraw("asha", 2000), "If the account is too empty")
    _now(bank, drawer, 1000, [], [])

def test_line_breaks():
    """The notes are out, and the line is dead. The customer notices nothing"""
    atm, bank, drawer = _machine()
    bank.line = False
    atm.withdraw("asha", 300)
    _now(bank, drawer, 700, [300], [("asha", 300)])
    assert len(atm.open) == 1, f"atm.open is {atm.open}, expected one hold"

def test_tidy_up():
    """The line is back. Both holds are taken, and the list is empty"""
    atm, bank, drawer = _machine()
    bank.line = False
    atm.withdraw("asha", 300)
    atm.withdraw("asha", 200)
    bank.line = True
    atm.tidy_up()
    _now(bank, drawer, 500, [300, 200], ["taken", "taken"])
    assert atm.open == [], f"atm.open is {atm.open}, expected []"

def test_tidy_up_without_a_line():
    """Still dead. Nothing gets lost, and the next time it works"""
    atm, bank, drawer = _machine()
    bank.line = False
    atm.withdraw("asha", 300)
    atm.tidy_up()
    assert len(atm.open) == 1, f"The line is still dead, and atm.open is {atm.open}, expected one hold"
    bank.line = True
    atm.tidy_up()
    _now(bank, drawer, 700, [300], ["taken"])
