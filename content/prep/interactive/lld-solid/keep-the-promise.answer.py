from abc import ABC, abstractmethod


class Customer:
    def __init__(self, amount):
        self.amount = amount

    def to_pay(self):
        """Promises a number of rupees."""
        return self.amount


class PassHolder(Customer):
    def to_pay(self):
        return 0


class Report:
    def total(self, customers):
        return sum(c.to_pay() for c in customers)


class Printer(ABC):
    @abstractmethod
    def print_ticket(self): ...


class CashDrawer(ABC):
    @abstractmethod
    def open_drawer(self): ...


class EntryKiosk(Printer):
    def print_ticket(self):
        return "ticket"


class ExitBooth(Printer, CashDrawer):
    def print_ticket(self):
        return "ticket"

    def open_drawer(self):
        return "drawer open"
