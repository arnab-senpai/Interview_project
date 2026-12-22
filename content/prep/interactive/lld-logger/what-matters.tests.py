def _logger(level):
    return Logger("gate", level, lambda: "09:00")

def _written(level):
    log = _logger(level)
    kept = []
    for one in ("DEBUG", "INFO", "WARNING", "ERROR"):
        before = len(log.lines)
        log.log(one, "something happened")
        if len(log.lines) > before:
            kept.append(one)
    return kept

def test_errors_stay():
    """From INFO on, an ERROR is written, and a WARNING, too"""
    got = _written("INFO")
    assert got == ["INFO", "WARNING", "ERROR"], f"With level INFO, these were written: {got}, expected ['INFO', 'WARNING', 'ERROR']"

def test_harmless_ones_go():
    """With WARNING, only two are left. With DEBUG, all four"""
    got = _written("WARNING")
    assert got == ["WARNING", "ERROR"], f"With level WARNING, these were written: {got}, expected ['WARNING', 'ERROR']"
    got = _written("DEBUG")
    assert len(got) == 4, f"With level DEBUG, these were written: {got}, expected all four"
    got = _written("ERROR")
    assert got == ["ERROR"], f"With level ERROR, these were written: {got}, expected ['ERROR']"

def test_unknown_level():
    """Somebody writes EROR. That should be noticed at once"""
    try:
        _logger("INFO").log("EROR", "barrier stuck")
    except ValueError:
        return
    raise AssertionError("For the level 'EROR', it should raise a ValueError")

def test_the_whole_line():
    """Time, level, name and message"""
    log = _logger("INFO")
    log.log("ERROR", "barrier stuck")
    want = ["09:00 ERROR gate: barrier stuck"]
    assert log.lines == want, f"The lines are {log.lines}, expected {want}"

def test_clock_moves():
    """The clock is asked again for each line"""
    times = iter(["09:00", "09:05"])
    log = Logger("pay", "DEBUG", lambda: next(times))
    log.log("ERROR", "card refused")
    log.log("ERROR", "card refused again")
    want = ["09:00 ERROR pay: card refused", "09:05 ERROR pay: card refused again"]
    assert log.lines == want, f"The lines are {log.lines}, expected {want}"
