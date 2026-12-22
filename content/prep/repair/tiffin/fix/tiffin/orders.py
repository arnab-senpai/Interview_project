"""Placing, listing and cancelling orders."""

from __future__ import annotations

from .cart import Cart, cart_of
from .errors import ServiceError
from .pricing import bill
from .store import Order, Store

PAGE_SIZE = 5


def place(store: Store, customer: str) -> Order:
    """Turn the cart into an order. Checks every meal first, so a refused order takes nothing."""
    cart = cart_of(store, customer)
    if not cart.lines:
        raise ServiceError(400, "The cart is empty")
    for meal_id, quantity in cart.lines.items():
        if quantity > store.meals[meal_id].stock:
            raise ServiceError(409, f"{store.meals[meal_id].name} is sold out")
    total = bill(store, cart.lines, cart.coupon)["total"]
    for meal_id, quantity in cart.lines.items():
        store.meals[meal_id].stock -= quantity
    order = Order(store.next_order_id(), customer, cart.lines, total)
    store.orders.append(order)
    store.carts[customer] = Cart({})
    return order


def page(store: Store, customer: str, number: int) -> list[Order]:
    """One page of a customer's orders, newest first. Pages are numbered from 1."""
    mine = [o for o in reversed(store.orders) if o.customer == customer]
    start = (number - 1) * PAGE_SIZE
    return mine[start:start + PAGE_SIZE]


def cancel(store: Store, customer: str, order_id: int) -> Order:
    """Cancel a PLACED order and put its meals back into stock."""
    order = next((o for o in store.orders if o.id == order_id and o.customer == customer), None)
    if order is None:
        raise ServiceError(404, "There is no such order")
    if order.status != "PLACED":
        raise ServiceError(409, f"This order is {order.status}")
    for meal_id, quantity in order.lines.items():
        store.meals[meal_id].stock += quantity
    order.status = "CANCELLED"
    return order
