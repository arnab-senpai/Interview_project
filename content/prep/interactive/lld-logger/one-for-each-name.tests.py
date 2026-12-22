def _level(loggers, name, want):
    got = loggers.level_of(name)
    assert got == want, f"level_of({name!r}) returned {got}, expected {want}. These levels are set: {loggers.levels}"

def test_same_logger():
    """Two parts ask for "gate", and get the same object"""
    loggers = Loggers("INFO")
    a = loggers.get("gate")
    a.log("ERROR", "barrier stuck")
    b = loggers.get("gate")
    assert a is b, "get('gate') returned two different loggers, expected the same one twice"

def test_other_name():
    """Another name, or another Loggers object, gives another logger"""
    loggers = Loggers("INFO")
    a = loggers.get("gate")
    b = loggers.get("payment")
    assert (a.name, b.name) == ("gate", "payment"), f"The names are {a.name} and {b.name}, expected gate and payment"
    assert Loggers("INFO").get("gate") is not a, "A new Loggers object returned the old logger, expected a new one"
    assert loggers.get("gate") is a, "get('gate') returned a different logger the second time, expected the same one"

def test_default():
    """Nothing is set for this name, so the level for everybody counts"""
    loggers = Loggers("WARNING")
    loggers.set_level("payment", "DEBUG")
    _level(loggers, "gate", "WARNING")
    _level(loggers, "payment", "DEBUG")

def test_from_the_parent():
    """It's set for gate, and counts for the camera at the north gate"""
    loggers = Loggers("WARNING")
    loggers.set_level("gate", "INFO")
    _level(loggers, "gate.north", "INFO")
    _level(loggers, "gate.north.camera", "INFO")

def test_the_closest_counts():
    """gate says INFO, and gate.north says ERROR"""
    loggers = Loggers("WARNING")
    loggers.set_level("gate", "INFO")
    loggers.set_level("gate.north", "ERROR")
    _level(loggers, "gate.north.camera", "ERROR")
    _level(loggers, "gate.south", "INFO")

def test_change_while_running():
    """The logger was given out before the change, and it counts all the same"""
    loggers = Loggers("WARNING")
    camera = loggers.get("gate.north.camera")
    camera.log("DEBUG", "one")
    loggers.set_level("gate.north", "DEBUG")
    camera.log("DEBUG", "two")
    assert camera.lines == ["DEBUG two"], f"The camera has written {camera.lines}, expected ['DEBUG two']"

def test_not_just_the_same_letters():
    """gateway starts with the same letters as gate, but it isn't below it"""
    loggers = Loggers("WARNING")
    loggers.set_level("gate", "DEBUG")
    _level(loggers, "gateway", "WARNING")
    _level(loggers, "gate.north", "DEBUG")
