MENU = ("biryani", "biryani rice", "bisi bele bath", "bhel puri", "dosa")

def _suggest(typed, want, *more):
    got = suggest(ready(*MENU), typed, *more)
    assert got == want, f"For {typed!r} it returned {got}, expected {want}"

def test_collect():
    """In alphabetical order, and the word itself counts"""
    _suggest("bir", ["biryani", "biryani rice"])
    _suggest("biryani", ["biryani", "biryani rice"])
    _suggest("bi", ["biryani", "biryani rice", "bisi bele bath"])

def test_nothing_fits():
    """No dish begins with x or with dosas"""
    _suggest("x", [])
    _suggest("dosas", [])

def test_limit():
    """Four dishes begin with b, and there's room for three"""
    _suggest("b", ["bhel puri", "biryani", "biryani rice"])
    _suggest("b", ["bhel puri"], 1)
    _suggest("", ["bhel puri", "biryani", "biryani rice", "bisi bele bath", "dosa"], 9)

def test_visits_few():
    """5,000 dishes: for three of them you don't go through the whole tree"""
    looks = 0
    class Counted(Node):
        def __getattribute__(self, name):
            nonlocal looks
            if name == "end":
                looks += 1
            return super().__getattribute__(name)
    root = Counted()
    for k in range(5000):
        node = root
        for letter in f"dish {k:04d}":
            node = node.kids.setdefault(letter, Counted())
        node.end = True
    looks = 0
    got = suggest(root, "dish")
    assert got == ["dish 0000", "dish 0001", "dish 0002"], f"It returned {got}"
    assert looks < 100, f"You visited about {looks} nodes for three words. Stop when you have enough"
