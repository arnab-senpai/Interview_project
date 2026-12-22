def _pump():
    bank = Bank({"asha": 500000, "ravi": 500000, "poor": 100})
    return Pump(bank, 10, 300000), bank

def _account(bank, card, want, when):
    got = bank.accounts[card]
    assert got == want, f"{when}, {card} can spend {got}, expected {want}"

def _same(got, want, what):
    assert got == want, f"{what} returned {got}, expected {want}"

def _refuses(error, call, when):
    try:
        call()
    except error:
        return
    raise AssertionError(f"{when}, it should raise a {error.__name__}")

def test_twenty_litres():
    """3000 rupees are held, and 20 litres cost 2000. The rest is free again"""
    pump, bank = _pump()
    pump.insert("asha")
    _account(bank, "asha", 200000, "While Asha is filling up")
    _same(pump.flow(15000), 15000, "flow(15000)")
    _same(pump.flow(5000), 5000, "flow(5000)")
    _same(pump.hang_up(), 200000, "hang_up()")
    _account(bank, "asha", 300000, "After 20 litres")

def test_stops_at_the_limit():
    """The money is enough for 30 litres. Then nothing comes out"""
    pump, bank = _pump()
    pump.insert("asha")
    pump.flow(29000)
    _same(pump.flow(5000), 1000, "flow(5000) after 29 litres")
    _same(pump.flow(5000), 0, "flow(5000) after 30 litres")
    _same(pump.hang_up(), 300000, "hang_up()")
    _account(bank, "asha", 200000, "After 30 litres")

def test_nothing_taken():
    """Ravi hangs up at once, and pays nothing"""
    pump, bank = _pump()
    pump.insert("ravi")
    _same(pump.hang_up(), 0, "hang_up() without fuel")
    _account(bank, "ravi", 500000, "Without fuel")
    assert bank.holds == {}, f"These holds are still open: {bank.holds}"

def test_buttons():
    """No fuel without a card, no second card, and after hanging up it's free"""
    pump, bank = _pump()
    _refuses(ValueError, lambda: pump.flow(100), "flow without a card")
    _refuses(ValueError, pump.hang_up, "hang_up without a card")
    pump.insert("asha")
    _refuses(ValueError, lambda: pump.insert("ravi"), "A second card")
    pump.hang_up()
    _refuses(ValueError, lambda: pump.flow(100), "flow after hanging up")
    pump.insert("ravi")
    _same(pump.flow(100), 100, "flow(100) for the next customer")

def test_refused():
    """Too little money. The next customer can use the pump"""
    pump, bank = _pump()
    _refuses(Refused, lambda: pump.insert("poor"), "If the bank refuses the card")
    _refuses(ValueError, lambda: pump.flow(100), "flow after a refused card")
    pump.insert("asha")
    _same(pump.flow(100), 100, "flow(100) for the next customer")

def test_dead_line():
    """Two customers hang up while the line is dead. Later, each pays their own amount"""
    pump, bank = _pump()
    pump.insert("asha")
    pump.flow(1000)
    bank.line = False
    _same(pump.hang_up(), 10000, "hang_up() with a dead line")
    pump.insert("ravi")
    pump.hang_up()
    pump.tidy_up()
    assert len(bank.holds) == 2, f"The line is still dead, but only these holds are open: {bank.holds}"
    bank.line = True
    pump.tidy_up()
    pump.tidy_up()
    _account(bank, "asha", 490000, "After tidying up")
    _account(bank, "ravi", 500000, "After tidying up")
