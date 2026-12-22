class Game:
    def __init__(self, board, names, roll):
        self.board = board
        self.roll = roll                # a function that returns a number
        self.order = list(names)        # the first one is next
        self.places = {name: 0 for name in names}
        self.winner = None
        self.watchers = []              # functions (name, roll, old, new)

    def turn(self):
        pass
