def _house(boats=("Lotus", "Swan"), max_waiting=2):
    told = []
    house = BoatHouse(list(boats), max_waiting, lambda person, boat: told.append((person, boat, house.lock.closed)))
    return house, told

def _refuses(call, when):
    try:
        call()
    except ValueError:
        return
    raise AssertionError(f"{when}, it should raise a ValueError")

def test_rent_and_give_back():
    """Two boats for two people, and a boat that comes back can be rented again"""
    house, _ = _house()
    got = [house.rent("asha"), house.rent("ravi")]
    assert sorted(got) == ["Lotus", "Swan"], f"They got {got}, expected both boats"
    house.give_back(got[0])
    again = house.rent("meena")
    assert again == got[0], f"Meena got {again}, expected {got[0]}"

def test_the_first_one_waiting():
    """The boat goes to whoever has waited longest, and doesn't become free in between"""
    house, told = _house(["Lotus"])
    got = [house.rent(p) for p in ("asha", "ravi", "meena")]
    assert got == ["Lotus", None, None], f"They got {got}, expected Lotus, None, None"
    house.give_back("Lotus")
    assert [t[:2] for t in told] == [("ravi", "Lotus")], f"Told: {told}, expected Ravi"
    house.give_back("Lotus")
    assert [t[:2] for t in told] == [("ravi", "Lotus"), ("meena", "Lotus")], f"Told: {told}, expected Ravi and then Meena"
    house.give_back("Lotus")
    got = house.rent("anil")
    assert got == "Lotus", f"Nobody is waiting any more, and Anil got {got}, expected Lotus"

def test_too_many_waiting():
    """Two may wait, and the third is refused"""
    house, _ = _house(["Lotus"])
    for p in ("asha", "ravi", "meena"):
        house.rent(p)
    _refuses(lambda: house.rent("anil"), "When two are waiting already")

def test_boats_that_are_not_out():
    """A boat can't come back twice, and a strange one can't at all"""
    house, _ = _house()
    boat = house.rent("asha")
    house.give_back(boat)
    _refuses(lambda: house.give_back(boat), "For a boat that's back already")
    _refuses(lambda: house.give_back("Titanic"), "For a boat we don't have")

def test_the_lock():
    """rent and give_back hold the lock, and it's open again afterwards, even after an error"""
    house, _ = _house(["Lotus"], 0)
    house.rent("asha")
    assert house.lock.used == 1, "rent doesn't use self.lock"
    _refuses(lambda: house.rent("ravi"), "When nobody may wait")
    assert not house.lock.closed, "The lock is still closed after an error. Use with self.lock"
    house.give_back("Lotus")
    assert house.lock.used >= 3, "give_back doesn't use self.lock"
    assert not house.lock.closed, "The lock is still closed after give_back"

def test_messages_without_the_lock():
    """While the message is sent, others can rent a boat"""
    house, told = _house(["Lotus"])
    house.rent("asha")
    house.rent("ravi")
    house.give_back("Lotus")
    assert told, "Ravi heard nothing"
    assert not told[0][2], "notify was called while the lock was closed. Everybody has to wait for the network"
