def _atm():
    atm = Atm(Bank({"asha": "4711", "ravi": "1234"}))
    atm.insert("asha")
    return atm

def _state(atm, want):
    got = type(atm.state).__name__
    assert got == want, f"The state is {got}, expected {want}"

def _refused(call, what):
    try:
        call()
    except NotNow:
        return
    raise AssertionError(f"{what}: it should raise a NotNow")

def test_right_pin():
    """The PIN is right at once"""
    atm = _atm()
    atm.pin("4711")
    _state(atm, "Ready")

def test_two_wrong_then_right():
    """Twice wrong, and then right. The card isn't kept"""
    atm = _atm()
    atm.pin("0000")
    atm.pin("1234")
    _state(atm, "CardIn")
    atm.pin("4711")
    _state(atm, "Ready")
    assert atm.kept == [], f"The machine has kept {atm.kept}, expected no card"

def test_third_wrong_pin():
    """Three times wrong: the card is gone, and the next customer starts with three tries again"""
    atm = _atm()
    for code in ("1", "2", "3"):
        atm.pin(code)
    assert atm.kept == ["asha"], f"The machine has kept {atm.kept}, expected ['asha']"
    _state(atm, "Idle")
    atm.insert("ravi")
    atm.pin("0")
    atm.pin("0")
    _state(atm, "CardIn")

def test_balance():
    """After the PIN, Asha sees her balance, as often as she likes"""
    atm = _atm()
    atm.pin("4711")
    got = (atm.balance(), atm.balance())
    assert got == (1000, 1000), f"The balance, asked twice, is {got}, expected (1000, 1000)"
    _state(atm, "Ready")

def test_cancel():
    """The card comes back, and the machine is free"""
    atm = _atm()
    atm.pin("4711")
    atm.cancel()
    _state(atm, "Idle")
    assert atm.card is None, f"The card {atm.card} is still in the machine"

def test_not_allowed():
    """No balance before the PIN. No second card and no second PIN after it"""
    atm = _atm()
    _refused(atm.balance, "The balance without a PIN")
    atm.pin("4711")
    _state(atm, "Ready")
    _refused(lambda: atm.insert("ravi"), "A second card")
    _refused(lambda: atm.pin("4711"), "A second PIN")
