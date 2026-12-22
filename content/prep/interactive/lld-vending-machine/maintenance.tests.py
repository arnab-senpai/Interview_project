def _refuses(call, when):
    try:
        call()
    except ValueError:
        return
    raise AssertionError(f"{when}, it should raise a ValueError")

def test_nothing_works():
    """In maintenance, insert and select are refused and cancel gives 0"""
    m = Machine(price=15, stock=2)
    m.state = Maintenance()
    _refuses(lambda: m.insert(10), "insert in maintenance")
    _refuses(m.select, "select in maintenance")
    got = m.cancel()
    assert got == 0, f"cancel returned {got}, expected 0"

def test_key_gives_money_back():
    """The key goes on while 10 rupees are in the machine"""
    m = Machine(price=15, stock=2)
    m.insert(10)
    got = key_on(m)
    assert got == 10, f"key_on returned {got}, expected 10"
    assert m.money == 0, f"There are still {m.money} rupees in the machine"
    _refuses(lambda: m.insert(10), "insert after key_on")

def test_key_off():
    """After the repair, the machine sells again"""
    m = Machine(price=15, stock=2)
    got = key_on(m)
    assert got == 0, f"key_on returned {got}, expected 0"
    key_off(m)
    m.insert(20)
    got = m.select()
    assert got == 5, f"select returned {got}, expected 5"
