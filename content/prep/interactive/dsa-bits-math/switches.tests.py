def _fits(tags, want, ban, expected):
    got = matches(tags, want, ban)
    assert got == expected, f"For tags {tags:04b}, want {want:04b} and ban {ban:04b} it returned {got}, expected {expected}"

def test_all_wanted():
    """Everything that's wanted has to be there. More is fine"""
    _fits(VEG | SPICY, VEG, 0, True)
    _fits(VEG | SPICY, VEG | JAIN, 0, False)
    _fits(VEG | JAIN | SPICY, VEG | JAIN, 0, True)

def test_none_banned():
    """One banned tag is enough for a no"""
    _fits(VEG | NUTS, VEG, NUTS, False)
    _fits(VEG | NUTS, VEG, NUTS | SPICY, False)
    _fits(VEG | JAIN, VEG, NUTS | SPICY, True)

def test_no_wishes():
    """Without wishes, everything fits, even a dish without tags"""
    _fits(0, 0, 0, True)
    _fits(SPICY, 0, 0, True)
    _fits(0, VEG, 0, False)

def _changed(tags, on, off, want):
    got = change(tags, on, off)
    assert got == want, f"It returned {got}, expected {want}"

def test_on():
    """What's on already stays on"""
    _changed(VEG, SPICY, 0, VEG | SPICY)
    _changed(VEG | SPICY, SPICY, 0, VEG | SPICY)

def test_off():
    """What's off already stays off"""
    _changed(VEG | NUTS, 0, NUTS, VEG)
    _changed(VEG, 0, NUTS, VEG)
    _changed(VEG | NUTS, SPICY, NUTS, VEG | SPICY)
