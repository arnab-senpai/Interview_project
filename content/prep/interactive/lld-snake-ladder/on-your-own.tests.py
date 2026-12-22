def _die(*rolls):
    left = list(rolls)
    def roll():
        assert left, f"The rolls {list(rolls)} were used up, and somebody rolled once more"
        return left.pop(0)
    return roll

def _once(turn, bank):
    return False

def _until(limit):
    return lambda turn, bank: turn < limit

def _bank(game, want):
    assert dict(game.bank) == want, f"The bank is {dict(game.bank)}, expected {want}"

def test_careful_and_bold():
    """Asha stops after one roll. Ravi goes on until 10"""
    game = Greed({"asha": _once, "ravi": _until(10)}, _die(4, 5, 3, 2, 6), 100)
    game.turn()
    _bank(game, {"asha": 4, "ravi": 0})
    game.turn()
    _bank(game, {"asha": 4, "ravi": 10})
    game.turn()
    _bank(game, {"asha": 10, "ravi": 10})

def test_a_one():
    """Ravi has 9 points in this turn, and then a one. What's in the bank stays there"""
    game = Greed({"ravi": _until(10), "asha": _once}, _die(6, 6, 2, 4, 5, 1), 100)
    game.turn()
    game.turn()
    _bank(game, {"ravi": 12, "asha": 2})
    game.turn()
    _bank(game, {"ravi": 12, "asha": 2})

def test_what_the_player_knows():
    """The function gets the points of this turn and those in the bank. After a one, nobody is asked"""
    asked = []
    def goes_on(turn, bank):
        asked.append((turn, bank))
        return turn < 6
    game = Greed({"asha": goes_on}, _die(5, 3, 2, 1, 6), 100)
    for _ in range(3):
        game.turn()
    want = [(5, 0), (8, 0), (2, 8), (6, 8)]
    assert asked == want, f"The player was asked with {asked}, expected {want}"

def test_win_without_asking():
    """Asha would always go on. With 20 points, she has won all the same"""
    game = Greed({"asha": lambda turn, bank: True, "ravi": _once}, _die(6, 6, 6, 3, 1), 20)
    game.turn()
    assert game.winner == "asha", f"The winner is {game.winner}, expected asha"
    _bank(game, {"asha": 21, "ravi": 0})
    try:
        game.turn()
    except ValueError:
        return
    raise AssertionError("After the game is over, turn() should raise a ValueError")

def test_play():
    """Until somebody has 12. Bank and turn count together"""
    game = Greed({"asha": _once, "ravi": _once}, _die(6, 5, 1, 4, 5, 6), 12)
    got = game.play()
    assert got == "ravi", f"play() returned {got}, expected ravi"
    _bank(game, {"asha": 11, "ravi": 15})

def test_watchers():
    """They hear each turn once, also the one that brought nothing"""
    heard = []
    game = Greed({"asha": _once, "ravi": _until(7)}, _die(6, 3, 1, 2), 100)
    game.watchers.append(lambda *turn: heard.append(turn))
    for _ in range(3):
        game.turn()
    want = [("asha", 6, 6), ("ravi", 0, 0), ("asha", 2, 8)]
    assert heard == want, f"The watcher heard {heard}, expected {want}"
