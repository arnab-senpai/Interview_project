from abc import ABC, abstractmethod


class Item(ABC):
    def __init__(self, title):
        self.title = title

    @abstractmethod
    def days(self):
        """How long may it stay out?"""


class Book(Item):
    def days(self):
        return 21


class Dvd(Item):
    def days(self):
        return 7


class Member:
    LIMIT = 3

    def __init__(self, name):
        self.name = name
        self._items = []

    @property
    def count(self):
        return len(self._items)

    def borrow(self, item):
        if self.count >= self.LIMIT:
            raise ValueError(f"{self.name} already has {self.LIMIT} items")
        self._items.append(item)
        return item.days()

    def give_back(self, item):
        if item not in self._items:
            raise ValueError(f"{self.name} doesn't have {item.title}")
        self._items.remove(item)
