def _die(*rolls):
    left = list(rolls)
    def roll():
        assert left, f"The die was rolled more than {len(rolls)} times"
        return left.pop(0)
    return roll

def _places(game, want):
    assert game.places == want, f"The places are {game.places}, expected {want}"

def test_turns():
    """Three players, five turns. After the third player, the first comes again"""
    game = Game(Board(100, {4: 14}), ["asha", "ravi", "meena"], _die(4, 2, 3, 1, 5))
    for _ in range(5):
        game.turn()
    _places(game, {"asha": 15, "ravi": 7, "meena": 3})

def test_winner():
    """Ravi reaches square 10 first"""
    game = Game(Board(10, {}), ["asha", "ravi"], _die(3, 5, 6, 5))
    for _ in range(3):
        game.turn()
    assert game.winner is None, f"Nobody is at the end yet, but the winner is {game.winner}"
    game.turn()
    assert game.winner == "ravi", f"The winner is {game.winner}, expected ravi"
    _places(game, {"asha": 9, "ravi": 10})

def test_watchers():
    """Two watchers hear every move, even when somebody has to stay"""
    a, b = [], []
    game = Game(Board(10, {2: 9}), ["asha", "ravi"], _die(2, 1, 5))
    game.watchers += [lambda *move: a.append(move), lambda *move: b.append(move)]
    for _ in range(3):
        game.turn()
    want = [("asha", 2, 0, 9), ("ravi", 1, 0, 1), ("asha", 5, 9, 9)]
    assert a == want, f"The first watcher heard {a}, expected {want}"
    assert b == want, f"The second watcher heard {b}, expected {want}"

def test_game_over():
    """After the end, nobody rolls any more"""
    game = Game(Board(3, {}), ["asha", "ravi"], _die(3))
    game.turn()
    try:
        game.turn()
    except ValueError:
        return
    raise AssertionError("After the game is over, turn() should raise a ValueError")
