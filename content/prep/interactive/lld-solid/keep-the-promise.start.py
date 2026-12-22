from abc import ABC, abstractmethod


class Customer:
    def __init__(self, amount):
        self.amount = amount

    def to_pay(self):
        """Promises a number of rupees."""
        return self.amount


class PassHolder(Customer):
    def to_pay(self):
        raise RuntimeError("pass holders don't pay")


class Report:
    def total(self, customers):
        return sum(c.to_pay() for c in customers)


class Terminal(ABC):
    @abstractmethod
    def print_ticket(self): ...

    @abstractmethod
    def open_drawer(self): ...


class EntryKiosk(Terminal):
    def print_ticket(self):
        return "ticket"

    def open_drawer(self):
        raise RuntimeError("there is no drawer")


class ExitBooth(Terminal):
    def print_ticket(self):
        return "ticket"

    def open_drawer(self):
        return "drawer open"
