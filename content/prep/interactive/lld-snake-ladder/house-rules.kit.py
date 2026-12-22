class Board:
    def __init__(self, size, jumps):
        for start, end in jumps.items():
            if not 0 < start < size or end in jumps:
                raise ValueError(f"bad jump from {start} to {end}")
        self.size = size
        self.jumps = jumps

    def move(self, at, roll):
        if at + roll > self.size:
            return at
        return self.jumps.get(at + roll, at + roll)


class Rules:
    def __init__(self, six_again=False, most_sixes=0):
        self.six_again = six_again
        self.most_sixes = most_sixes
