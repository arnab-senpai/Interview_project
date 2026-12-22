"""Everything the service remembers. A real one would use a database."""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class Meal:
    id: str
    name: str
    price: int  # rupees
    stock: int


@dataclass
class Order:
    id: int
    customer: str
    lines: dict[str, int]  # meal id -> how many
    total: int
    status: str = "PLACED"


@dataclass
class Store:
    meals: dict[str, Meal] = field(default_factory=dict)
    carts: dict[str, object] = field(default_factory=dict)
    orders: list[Order] = field(default_factory=list)

    def add_meal(self, meal_id: str, name: str, price: int, stock: int) -> None:
        self.meals[meal_id] = Meal(meal_id, name, price, stock)

    def next_order_id(self) -> int:
        return len(self.orders) + 1
