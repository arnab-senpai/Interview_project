def _game(rules, *rolls, size=100, jumps=None):
    left = list(rolls)
    def roll():
        assert left, f"The rolls {list(rolls)} were used up, and somebody rolled once more"
        return left.pop(0)
    game = Game(Board(size, jumps or {}), ["asha", "ravi"], roll, rules)
    game.left = left
    return game

def _after(game, turns, want, rolls_left=0):
    for _ in range(turns):
        game.turn()
    assert game.places == want, f"After {turns} turns, the places are {game.places}, expected {want}"
    assert len(game.left) == rolls_left, f"There are {len(game.left)} rolls left, expected {rolls_left}"

def test_rule_off():
    """The Khans: a six is a number like any other"""
    _after(_game(Rules(), 6, 6, 6), 3, {"asha": 12, "ravi": 6})

def test_six_again():
    """The Raos: Asha rolls 6 and 3 in one turn, and then it's Ravi's turn"""
    _after(_game(Rules(six_again=True), 6, 3, 2), 2, {"asha": 9, "ravi": 2})
    _after(_game(Rules(six_again=True), 6, 3, jumps={6: 20}), 1, {"asha": 23, "ravi": 0})

def test_win_with_a_six():
    """Asha reaches the end with a six. Nobody rolls again"""
    game = _game(Rules(six_again=True), 6, 5, size=6)
    _after(game, 1, {"asha": 6, "ravi": 0}, rolls_left=1)
    assert game.winner == "asha", f"The winner is {game.winner}, expected asha"

def test_third_six():
    """Asha is on 5. Then she rolls three sixes, and she's on 5 again. Next is Ravi"""
    game = _game(Rules(True, 3), 5, 1, 6, 6, 6, 4)
    _after(game, 3, {"asha": 5, "ravi": 1}, rolls_left=1)
    _after(game, 1, {"asha": 5, "ravi": 5})

def test_two_sixes_are_fine():
    """Two sixes and a 2 count, and in the next turn the counting starts again"""
    game = _game(Rules(True, 3), 6, 6, 2, 1, 6, 6, 1)
    _after(game, 3, {"asha": 27, "ravi": 1})

def test_rule_for_two():
    """In this house, two sixes are too many already"""
    _after(_game(Rules(True, 2), 6, 6, 3), 2, {"asha": 0, "ravi": 3})

def test_no_limit():
    """With 0, there's no limit"""
    _after(_game(Rules(True, 0), 6, 6, 6, 6, 1), 1, {"asha": 25, "ravi": 0})
