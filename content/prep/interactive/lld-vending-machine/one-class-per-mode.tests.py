def _refuses(call, when):
    try:
        call()
    except ValueError:
        return
    raise AssertionError(f"{when}, it should raise a ValueError")

def _same(got, want):
    assert got == want, f"It returned {got}, expected {want}"

def test_first_coin():
    """The first coin puts the machine into HasMoney"""
    m = Machine(price=15, stock=2)
    _same(m.insert(10), 10)
    assert isinstance(m.state, HasMoney), f"The state is {type(m.state).__name__}, expected HasMoney"

def test_select_without_money():
    """Select without money is refused"""
    m = Machine(price=15, stock=2)
    _refuses(m.select, "Without money")
    assert m.stock == 2, f"The stock is {m.stock}, expected 2"

def test_cancel_without_money():
    """Cancel without money gives back 0"""
    _same(Machine(price=15, stock=2).cancel(), 0)

def test_buy_with_change():
    """Two tens for a snack at 15: 5 back, and one less in stock"""
    m = Machine(price=15, stock=2)
    m.insert(10)
    _same(m.insert(10), 20)
    _same(m.select(), 5)
    assert (m.stock, m.money) == (1, 0), f"Stock {m.stock} and money {m.money}, expected 1 and 0"
    assert isinstance(m.state, Idle), "After the sale, the machine should be Idle"

def test_too_little_money():
    """Too little: refused, and the money stays in"""
    m = Machine(price=15, stock=2)
    m.insert(10)
    _refuses(m.select, "With too little money")
    assert m.money == 10, f"The money is {m.money}, expected 10"
    m.insert(5)
    _same(m.select(), 0)

def test_sold_out():
    """Nothing left: refused, and the customer can still cancel"""
    m = Machine(price=15, stock=0)
    m.insert(20)
    _refuses(m.select, "When it's sold out")
    _same(m.cancel(), 20)

def test_cancel_gives_it_back():
    """Cancel gives all the money back, once"""
    m = Machine(price=15, stock=2)
    m.insert(10)
    m.insert(2)
    _same(m.cancel(), 12)
    _same(m.cancel(), 0)
