import math


class Standard:
    def lines(self, items, km):
        """items is a list of (price, count). Returns [(text, paise)]."""
        food = sum(price * count for price, count in items)
        extra = max(0, math.ceil(km - 2))
        return [
            ("food", food),
            ("delivery", 2000 + 1000 * extra),
            ("tax", food * 5 // 100),
        ]


class Coupon:
    def __init__(self, inner, percent, most, from_food):
        self.inner = inner              # another price with lines()
        self.percent = percent
        self.most = most
        self.from_food = from_food

    def lines(self, items, km):
        lines = self.inner.lines(items, km)
        food = dict(lines)["food"]
        if food < self.from_food:
            return lines
        off = min(food * self.percent // 100, self.most)
        return [*lines, ("coupon", -off)]
