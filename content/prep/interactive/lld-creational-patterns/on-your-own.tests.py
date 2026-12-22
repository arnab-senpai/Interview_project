class _Bat:
    pass

class _Troll:
    pass

def _factory():
    factory = EnemyFactory()
    factory.register("bat", _Bat)
    factory.register("troll", _Troll)
    return factory

def _refuses(call, when):
    try:
        call()
    except ValueError:
        return
    raise AssertionError(f"{when}, it should raise a ValueError")

def test_factory():
    """The factory makes the right kind, and refuses an unknown one"""
    factory = _factory()
    assert isinstance(factory.make("bat"), _Bat), "make('bat') should return a bat"
    _refuses(lambda: factory.make("dragon"), "For an unknown kind")

def test_a_level():
    """Two bats and a troll"""
    level = LevelBuilder(_factory()).name("Cave").add("bat", 2).add("troll", 1).build()
    kinds = [type(e).__name__ for e in level.enemies]
    assert level.name == "Cave" and kinds == ["_Bat", "_Bat", "_Troll"], f"The level is {level.name} with {kinds}"

def test_separate_enemies():
    """Two bats are two objects"""
    a, b = LevelBuilder(_factory()).name("Cave").add("bat", 2).build().enemies
    assert a is not b, "Both bats are the same object. If you hurt one, you hurt both"

def test_unfinished_levels():
    """No name, and then no enemies"""
    _refuses(LevelBuilder(_factory()).add("bat", 1).build, "Without a name")
    _refuses(LevelBuilder(_factory()).name("Cave").build, "Without enemies")

def test_two_builders():
    """Two builders don't share enemies"""
    one, two = LevelBuilder(_factory()).name("A").add("bat", 1), LevelBuilder(_factory()).name("B").add("troll", 1)
    got = len(one.build().enemies), len(two.build().enemies)
    assert got == (1, 1), f"The levels have {got} enemies, expected (1, 1)"

def test_a_finished_level_stays():
    """The builder goes on, and the finished level doesn't change"""
    builder = LevelBuilder(_factory()).name("Cave").add("bat", 1)
    easy = builder.build()
    hard = builder.add("troll", 2).build()
    got = len(easy.enemies), len(hard.enemies)
    assert got == (1, 3), f"The levels have {got} enemies, expected (1, 3)"
