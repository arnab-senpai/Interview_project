"""One cart per customer."""

from __future__ import annotations

from .errors import ServiceError
from .store import Store


class Cart:
    def __init__(self, lines: dict[str, int] | None = None) -> None:
        self.lines = {} if lines is None else lines
        self.coupon: str | None = None


def cart_of(store: Store, customer: str) -> Cart:
    if customer not in store.carts:
        store.carts[customer] = Cart()
    return store.carts[customer]


def set_quantity(store: Store, customer: str, meal_id: str, quantity: int) -> Cart:
    """Put this many of a meal in the cart. 0 takes the meal out."""
    meal = store.meals.get(meal_id)
    if meal is None:
        raise ServiceError(404, "There is no such meal")
    if quantity < 0:
        raise ServiceError(400, "The quantity cannot be negative")
    if quantity > meal.stock:
        raise ServiceError(409, f"Only {meal.stock} left")
    cart = cart_of(store, customer)
    if quantity == 0:
        cart.lines.pop(meal_id, None)
    else:
        cart.lines[meal_id] = quantity
    return cart
