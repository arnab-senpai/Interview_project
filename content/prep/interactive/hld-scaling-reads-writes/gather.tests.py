def _writes(database, writes, likes):
    got = (database.writes, database.likes)
    assert got == (writes, likes), f"Writes and likes in the database are {got}, expected {(writes, likes)}"

def test_one_write_for_many():
    """The basket holds 100. After 99 likes nothing is written, and after 100 there's one write"""
    database = Database()
    basket = Basket(database.save, 100, 1)
    for n in range(99):
        basket.add("dosa" if n % 3 else "idli", 0)
    _writes(database, 0, {})
    basket.add("idli", 0)
    _writes(database, 1, {"idli": 34, "dosa": 66})

def test_empty_after_writing():
    """After writing, the counting starts again. No like is written twice"""
    database = Database()
    basket = Basket(database.save, 10, 1)
    for _ in range(35):
        basket.add("dosa", 0)
    _writes(database, 3, {"dosa": 30})
    assert basket.waiting == {"dosa": 5}, f"In the basket is {basket.waiting}, expected {{'dosa': 5}}"

def test_after_a_second():
    """One like at second 10. At 10.5 it's still waiting if something was written at 10, and at 11 it's written"""
    database = Database()
    basket = Basket(database.save, 2, 1)
    basket.add("dosa", 9)
    basket.add("dosa", 10)
    basket.add("idli", 10)
    basket.tick(10.5)
    _writes(database, 1, {"dosa": 2})
    basket.tick(11)
    _writes(database, 2, {"dosa": 2, "idli": 1})

def test_nothing_to_write():
    """A quiet night. An empty basket isn't written"""
    database = Database()
    basket = Basket(database.save, 100, 1)
    for now in range(50):
        basket.tick(now)
    _writes(database, 0, {})
    basket.add("dosa", 50)
    basket.tick(50)
    _writes(database, 1, {"dosa": 1})
    basket.tick(60)
    _writes(database, 1, {"dosa": 1})

def test_save_fails():
    """The database is away for a moment. Nothing gets lost, and nothing is counted twice"""
    database, away = Database(), [True]
    def save(batch):
        if away[0]:
            raise OSError("no answer")
        database.save(batch)
    basket = Basket(save, 3, 1)
    for _ in range(3):
        try:
            basket.add("dosa", 5)
        except OSError:
            raise AssertionError("The error came out of add(), expected that the basket catches it")
    assert basket.waiting == {"dosa": 3}, f"After the failure, {basket.waiting} is in the basket, expected {{'dosa': 3}}"
    away[0] = False
    basket.tick(6)
    _writes(database, 1, {"dosa": 3})
