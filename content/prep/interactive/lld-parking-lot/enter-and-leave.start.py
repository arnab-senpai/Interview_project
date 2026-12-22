import itertools


class NearestFirst:
    def pick(self, spots, size):
        pass


class Lot:
    def __init__(self, spots, rule):
        self.spots = spots
        self.rule = rule
        self.active = {}                    # number -> ticket
        self.numbers = itertools.count(1)   # 1, 2, 3, ...

    def enter(self, plate, size):
        pass

    def leave(self, number):
        pass
