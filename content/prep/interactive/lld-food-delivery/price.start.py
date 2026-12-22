import math


class Standard:
    def lines(self, items, km):
        """items is a list of (price, count). Returns [(text, paise)]."""
        return []


class Coupon:
    def __init__(self, inner, percent, most, from_food):
        self.inner = inner              # another price with lines()
        self.percent = percent
        self.most = most
        self.from_food = from_food

    def lines(self, items, km):
        return []
