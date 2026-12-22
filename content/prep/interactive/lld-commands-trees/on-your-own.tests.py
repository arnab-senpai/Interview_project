def _price(item, want):
    got = item.price()
    assert got == want, f"The price of {item.name} is {got}, expected {want}"

def _cart(*names):
    cart = Cart()
    for name in names:
        cart.add(Dish(name, 100))
    return cart

def _names(cart, want):
    got = cart.names()
    assert got == want, f"The cart has {got}, expected {want}"

def test_prices():
    """A dish, a combo, and a combo inside a combo"""
    lunch = Combo("lunch", [Dish("dosa", 80), Dish("chai", 20)], 10)
    _price(Dish("dosa", 80), 80)
    _price(lunch, 90)
    _price(Combo("family", [lunch, lunch, Dish("cake", 105)], 20), 228)

def test_total():
    """Dishes and combos in one cart"""
    cart = _cart("idli")
    cart.add(Combo("pair", [Dish("dosa", 80), Dish("vada", 40)], 50))
    got = cart.total()
    assert got == 160, f"The total is {got}, expected 160"
    assert Cart().total() == 0, "An empty cart costs 0"

def test_undo_add():
    """The last one goes, and undo on an empty cart is harmless"""
    cart = _cart("idli", "dosa")
    cart.undo()
    _names(cart, ["idli"])
    cart.undo()
    cart.undo()
    _names(cart, [])

def test_undo_remove():
    """The item comes back to the place where it was"""
    cart = _cart("idli", "dosa", "chai")
    cart.remove("idli")
    _names(cart, ["dosa", "chai"])
    cart.remove("dosa")
    cart.undo()
    _names(cart, ["dosa", "chai"])
    cart.undo()
    _names(cart, ["idli", "dosa", "chai"])

def test_same_dish_twice():
    """Only the first of the two goes, and it comes back to the front"""
    cart = _cart("dosa", "chai", "dosa")
    cart.remove("dosa")
    _names(cart, ["chai", "dosa"])
    cart.undo()
    _names(cart, ["dosa", "chai", "dosa"])

def test_not_in_the_cart():
    """A remove that fails is nothing you can undo"""
    cart = _cart("idli")
    try:
        cart.remove("pizza")
    except ValueError:
        pass
    else:
        raise AssertionError("Removing pizza should raise a ValueError")
    _names(cart, ["idli"])
    cart.undo()
    _names(cart, [])
