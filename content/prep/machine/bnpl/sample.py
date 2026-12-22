from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import date, timedelta

PAY_WITHIN = timedelta(days=30)
MAX_DELAYED = 3


class ShopError(Exception):
    """The shop refused, and nothing changed."""


@dataclass
class Order:
    id: str
    method: str
    amount: int  # the price of the day it was made
    bought_on: date
    paid: bool

    def status(self, on: date) -> str:
        if self.paid:
            return "PAID"
        return "DELAYED" if on > self.bought_on + PAY_WITHIN else "PENDING"


class Customer:
    def __init__(self, user_id: str, credit_limit: int) -> None:
        self.id = user_id
        self._limit = credit_limit
        self._orders: dict[str, Order] = {}

    @property
    def orders(self) -> list[Order]:
        return list(self._orders.values())

    @property
    def credit_left(self) -> int:
        return self._limit - sum(o.amount for o in self.dues())

    def dues(self) -> list[Order]:
        return sorted((o for o in self.orders if not o.paid), key=lambda o: o.bought_on)

    def add(self, order: Order) -> None:
        self._orders[order.id] = order

    def pay(self, order_ids: list[str]) -> None:
        due = {o.id: o for o in self.dues()}
        if not order_ids or len(set(order_ids)) != len(order_ids) or any(i not in due for i in order_ids):
            raise ShopError("Every order must be one of yours, unpaid, and named once")
        for i in order_ids:
            due[i].paid = True

    def is_blocked(self, on: date) -> bool:
        return sum(o.status(on) == "DELAYED" for o in self.dues()) >= MAX_DELAYED


class Inventory:
    def __init__(self) -> None:
        self._count: dict[str, int] = {}
        self._price: dict[str, int] = {}

    def add(self, name: str, count: int, price: int) -> None:
        self._count[name] = self._count.get(name, 0) + count
        self._price[name] = price

    def rows(self) -> list[dict]:
        return [{"name": n, "count": self._count[n], "price": self._price[n]} for n in sorted(self._count)]

    def take(self, items: dict[str, int]) -> int:
        """Take the whole basket or nothing. Returns what it costs today."""
        if not items or any(n not in self._count or not 0 < q <= self._count[n] for n, q in items.items()):
            raise ShopError("The basket is empty, or an item is unknown or out of stock")
        for name, quantity in items.items():
            self._count[name] -= quantity
        return sum(self._price[n] * q for n, q in items.items())

    def give_back(self, items: dict[str, int]) -> None:
        for name, quantity in items.items():
            self._count[name] += quantity


class PaymentMethod(ABC):
    @abstractmethod
    def pay(self, customer: Customer, amount: int, on: date) -> bool:
        """Settle the amount or raise ShopError. Returns whether the money has arrived."""


class Prepaid(PaymentMethod):
    def __init__(self, charge) -> None:
        self._charge = charge

    def pay(self, customer: Customer, amount: int, on: date) -> bool:
        if not self._charge(customer.id, amount):
            raise ShopError("The payment failed")
        return True


class PayLater(PaymentMethod):
    def pay(self, customer: Customer, amount: int, on: date) -> bool:
        if customer.is_blocked(on):
            raise ShopError("Too many delayed orders")
        if amount > customer.credit_left:
            raise ShopError("Not enough credit left")
        return False


class Shop:
    def __init__(self, charge) -> None:
        self._inventory = Inventory()
        self._customers: dict[str, Customer] = {}
        self._methods: dict[str, PaymentMethod] = {"PREPAID": Prepaid(charge), "BNPL": PayLater()}
        self._order_count = 0

    def seed_inventory(self, name: str, count: int, price: int) -> None:
        self._inventory.add(name, count, price)

    def view_inventory(self) -> list[dict]:
        return self._inventory.rows()

    def register_user(self, user_id: str, credit_limit: int) -> None:
        if user_id in self._customers:
            raise ShopError(f"{user_id} is already registered")
        self._customers[user_id] = Customer(user_id, credit_limit)

    def buy(self, user_id: str, items: dict[str, int], method: str, on: date) -> str:
        customer = self._customer(user_id)
        if method not in self._methods:
            raise ShopError(f"Unknown payment method {method}")
        amount = self._inventory.take(items)  # before the payment, so nobody else can buy these
        try:
            paid = self._methods[method].pay(customer, amount, on)
        except Exception:
            self._inventory.give_back(items)
            raise
        self._order_count += 1
        order = Order(f"order-{self._order_count}", method, amount, on, paid)
        customer.add(order)
        return order.id

    def view_dues(self, user_id: str, on: date) -> list[dict]:
        return [{"order_id": o.id, "amount": o.amount, "bought_on": o.bought_on, "status": o.status(on)}
                for o in self._customer(user_id).dues()]

    def clear_dues(self, user_id: str, order_ids: list[str], on: date) -> None:
        self._customer(user_id).pay(order_ids)

    def order_status(self, user_id: str, on: date) -> dict:
        customer = self._customer(user_id)
        return {"credit_left": customer.credit_left,
                "orders": [{"order_id": o.id, "method": o.method, "amount": o.amount, "status": o.status(on)}
                           for o in customer.orders]}

    def blocked_users(self, on: date) -> list[str]:
        return sorted(c.id for c in self._customers.values() if c.is_blocked(on))

    def _customer(self, user_id: str) -> Customer:
        if user_id not in self._customers:
            raise ShopError(f"{user_id} is not registered")
        return self._customers[user_id]
