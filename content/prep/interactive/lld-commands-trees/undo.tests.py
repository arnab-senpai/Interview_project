def _status(spot, want, when):
    assert spot.status == want, f"{when}, the spot is {spot.status!r}, expected {want!r}"

class _Note:
    """A command that the console has never seen: it writes a letter down."""
    def __init__(self, text, letter):
        self.text, self.letter = text, letter
    def execute(self):
        self.text.append(self.letter)
    def undo(self):
        self.text.pop()

def test_block():
    """Before execute nothing happens, and after it the spot is blocked"""
    spot = Spot("A2")
    command = Block(spot)
    _status(spot, "free", "Before execute")
    command.execute()
    _status(spot, "blocked", "After execute")

def test_undo_puts_back_what_was_there():
    """A free spot becomes free again, and a reserved one reserved"""
    for before in ("free", "reserved"):
        spot = Spot("A2", before)
        command = Block(spot)
        command.execute()
        _status(spot, "blocked", "After execute")
        command.undo()
        _status(spot, before, "After undo")

def test_undo_and_redo():
    """Back and forth"""
    spot, console = Spot("A1", "reserved"), Console()
    console.run(Block(spot))
    _status(spot, "blocked", "After run")
    console.undo()
    _status(spot, "reserved", "After undo")
    console.redo()
    _status(spot, "blocked", "After redo")
    console.undo()
    _status(spot, "reserved", "After a second undo")

def test_nothing_to_undo():
    """With empty lists nothing happens. And with one command, only one can be undone"""
    text, console = [], Console()
    console.undo()
    console.redo()
    console.run(_Note(text, "a"))
    assert text == ["a"], f"After run, the text is {text}, expected ['a']"
    console.undo()
    console.undo()
    assert text == [], f"After undo, the text is {text}, expected []"

def test_new_command_clears_redo():
    """a, undo, b, redo: the old a must not come back"""
    text, console = [], Console()
    console.run(_Note(text, "a"))
    console.undo()
    console.run(_Note(text, "b"))
    console.redo()
    assert text == ["b"], f"The text is {text}, expected ['b']"

def test_any_command():
    """The console works with a command that you've never seen"""
    text, console = [], Console()
    for letter in "abc":
        console.run(_Note(text, letter))
    console.undo()
    console.undo()
    console.redo()
    assert text == ["a", "b"], f"The text is {text}, expected ['a', 'b']"
