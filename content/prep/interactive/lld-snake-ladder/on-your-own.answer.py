class Greed:
    def __init__(self, players, roll, goal):
        self.players = players
        self.roll = roll
        self.goal = goal
        self.order = list(players)
        self.bank = {name: 0 for name in players}
        self.winner = None
        self.watchers = []

    def turn(self):
        if self.winner is not None:
            raise ValueError("the game is over")
        name = self.order.pop(0)
        self.order.append(name)
        points = self.collect(self.players[name], self.bank[name])
        self.bank[name] += points
        if self.bank[name] >= self.goal:
            self.winner = name
        for watcher in self.watchers:
            watcher(name, points, self.bank[name])

    def collect(self, goes_on, bank):
        """One turn: the points that can go into the bank."""
        points = 0
        while True:
            roll = self.roll()
            if roll == 1:
                return 0
            points += roll
            if bank + points >= self.goal or not goes_on(points, bank):
                return points

    def play(self):
        while self.winner is None:
            self.turn()
        return self.winner
