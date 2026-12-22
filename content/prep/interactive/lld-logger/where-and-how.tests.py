class _Full:
    def write(self, line):
        raise OSError("disk full")

def _logger(form, *places):
    return Logger("gate", "INFO", lambda: "09:00", form, list(places))

def _has(place, want):
    kind = type(place).__name__
    assert place.lines == want, f"{kind} has {place.lines}, expected {want}"

def test_two_places():
    """The same line stands on the screen and in the file"""
    screen, file = Screen(), File()
    _logger(Plain(), screen, file).log("ERROR", "barrier stuck")
    _has(screen, ["09:00 ERROR gate: barrier stuck"])
    _has(file, ["09:00 ERROR gate: barrier stuck"])

def test_level_still_counts():
    """DEBUG goes nowhere, and INFO goes to the file"""
    file = File()
    log = _logger(Plain(), file)
    log.log("DEBUG", "sensor checked")
    log.log("INFO", "gate opened")
    _has(file, ["09:00 INFO gate: gate opened"])

def _read(line):
    assert isinstance(line, str), f"line returned {line!r}, expected a text"
    try:
        return json.loads(line)
    except ValueError:
        raise AssertionError(f"This isn't valid JSON: {line}")

def test_json():
    """Four keys, and no change in Logger"""
    got = _read(Json().line(Entry("09:00", "ERROR", "gate", "barrier stuck")))
    want = {"time": "09:00", "level": "ERROR", "name": "gate", "message": "barrier stuck"}
    assert got == want, f"The line says {got}, expected {want}"

def test_json_with_quotes():
    """A message with quotation marks and a line break is still one line"""
    line = Json().line(Entry("09:00", "INFO", "gate", 'driver: "open"\nagain'))
    got = _read(line)
    assert got["message"] == 'driver: "open"\nagain', f"The message is {got['message']!r}, expected the same as before"
    assert "\n" not in line, f"It returned more than one line: {line!r}, expected one"

def test_other_places_go_on():
    """The first place is full. The second one gets the line all the same"""
    file = File()
    _logger(Plain(), _Full(), file).log("ERROR", "barrier stuck")
    _has(file, ["09:00 ERROR gate: barrier stuck"])

def test_failures_are_counted():
    """Two messages, one broken place. That's two failures"""
    log = _logger(Plain(), _Full(), File())
    log.log("INFO", "gate opened")
    log.log("INFO", "gate closed")
    assert log.failed == 2, f"log.failed is {log.failed}, expected 2"
