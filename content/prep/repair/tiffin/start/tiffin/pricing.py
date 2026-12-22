"""What a cart costs. All amounts are whole rupees."""

from __future__ import annotations

from .errors import ServiceError
from .store import Store

DELIVERY_FEE = 40
FREE_DELIVERY_FROM = 500  # food total, before any coupon

# code -> (percent off the food, highest discount in rupees)
COUPONS = {"TIFFIN10": (10, 100), "FIRST50": (50, 150)}


def food_total(store: Store, lines: dict[str, int]) -> int:
    return sum(store.meals[meal_id].price * n for meal_id, n in lines.items())


def bill(store: Store, lines: dict[str, int], coupon: str | None) -> dict[str, int]:
    food = food_total(store, lines)
    delivery = 0 if food >= FREE_DELIVERY_FROM or not lines else DELIVERY_FEE
    subtotal = food + delivery
    discount = 0
    if coupon is not None:
        percent, highest = _coupon(coupon)
        discount = min(subtotal * percent // 100, highest)
    return {"food": food, "delivery": delivery, "discount": discount, "total": subtotal - discount}


def _coupon(code: str) -> tuple[int, int]:
    if code not in COUPONS:
        raise ServiceError(400, "This coupon is not valid")
    return COUPONS[code]
