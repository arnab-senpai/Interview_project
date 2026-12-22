class Game:
    def __init__(self, board, names, roll):
        self.board = board
        self.roll = roll                # a function that returns a number
        self.order = list(names)        # the first one is next
        self.places = {name: 0 for name in names}
        self.winner = None
        self.watchers = []              # functions (name, roll, old, new)

    def turn(self):
        if self.winner:
            raise ValueError("the game is over")
        name = self.order.pop(0)
        self.order.append(name)
        roll = self.roll()
        old = self.places[name]
        new = self.board.move(old, roll)
        self.places[name] = new
        if new == self.board.size:
            self.winner = name
        for watcher in self.watchers:
            watcher(name, roll, old, new)
