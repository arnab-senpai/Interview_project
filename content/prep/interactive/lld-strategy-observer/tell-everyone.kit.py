class Board:
    """A floor's display."""
    def __init__(self):
        self.shown = None

    def on_change(self, free):
        self.shown = free


class BrokenApp:
    """The app team's bad day."""
    def on_change(self, free):
        raise RuntimeError("bug in the app")
