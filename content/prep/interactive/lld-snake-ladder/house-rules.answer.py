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
        start = self.places[name]
        sixes = 0
        while True:
            roll = self.roll()
            if roll == 6:
                sixes += 1
                if sixes == self.rules.most_sixes:
                    self.places[name] = start
                    return
            self.places[name] = self.board.move(self.places[name], roll)
            if self.places[name] == self.board.size:
                self.winner = name
                return
            if roll != 6 or not self.rules.six_again:
                return
