class _Clock:
    def __init__(self):
        self.now = 0

    def __call__(self):
        return self.now

def _warn(service, region, severity, text, want):
    got = service.warn(region, severity, text)
    assert got == want, f"warn({region!r}, {severity!r}, {text!r}) returned {got}, expected {want}"

def _heard(who, lines, want):
    assert lines == want, f"{who} heard {lines}, expected {want}"

def test_one_subscriber():
    """Asha wants to know about Kerala, and hears the whole line"""
    service, asha = Warnings(_Clock()), []
    service.subscribe("india.kerala", "yellow", asha.append)
    _warn(service, "india.kerala", "red", "storm", 1)
    _heard("Asha", asha, ["RED india.kerala: storm"])

def test_how_bad():
    """Ravi wants orange and red only. In the alphabet, the order would be different"""
    service, ravi = Warnings(_Clock()), []
    service.subscribe("india", "orange", ravi.append)
    _warn(service, "india", "yellow", "rain", 0)
    _warn(service, "india", "orange", "rain", 1)
    _warn(service, "india", "red", "rain", 1)
    _heard("Ravi", ravi, ["ORANGE india: rain", "RED india: rain"])

def test_regions():
    """India hears about Kochi. Kochi doesn't hear about India. And goa2 isn't in goa"""
    service, india, kochi, goa = Warnings(_Clock()), [], [], []
    service.subscribe("india", "yellow", india.append)
    service.subscribe("india.kerala.kochi", "yellow", kochi.append)
    service.subscribe("india.goa", "yellow", goa.append)
    _warn(service, "india.kerala.kochi", "red", "flood", 2)
    _warn(service, "india", "red", "heat", 1)
    _warn(service, "india.goa2", "red", "wind", 1)
    _heard("Kochi", kochi, ["RED india.kerala.kochi: flood"])
    _heard("Goa", goa, [])

def test_no_repeats():
    """The same warning after 599 seconds goes to nobody, and after 600 it's sent again"""
    clock, asha = _Clock(), []
    service = Warnings(clock)
    service.subscribe("india", "yellow", asha.append)
    _warn(service, "india", "red", "storm", 1)
    clock.now = 599
    _warn(service, "india", "red", "storm", 0)
    _warn(service, "india", "orange", "storm", 1)
    clock.now = 600
    _warn(service, "india", "red", "storm", 1)

def test_a_channel_fails():
    """The first channel raises an error. The second still hears it, and the failure is counted"""
    def broken(text):
        raise RuntimeError("no network")
    service, asha = Warnings(_Clock()), []
    service.subscribe("india", "yellow", broken)
    service.subscribe("india", "yellow", asha.append)
    _warn(service, "india", "red", "storm", 1)
    _heard("Asha", asha, ["RED india: storm"])
    assert service.failed == 1, f"failed is {service.failed}, expected 1"

def test_unknown_severity():
    """Pink isn't a severity"""
    service = Warnings(_Clock())
    for call in (lambda: service.warn("india", "pink", "storm"), lambda: service.subscribe("india", "pink", print)):
        try:
            call()
        except ValueError:
            continue
        raise AssertionError("For the severity 'pink', it should raise a ValueError")
