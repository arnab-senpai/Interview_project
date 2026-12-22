class Game:
    def __init__(self, board, names, roll, rules):
        self.board = board
        self.roll = roll
        self.rules = rules
        self.order = list(names)
        self.places = {name: 0 for name in names}
        self.winner = None

    def turn(self):
        name = self.order.pop(0)
        self.order.append(name)
        roll = self.roll()
        self.places[name] = self.board.move(self.places[name], roll)
        if self.places[name] == self.board.size:
            self.winner = name
