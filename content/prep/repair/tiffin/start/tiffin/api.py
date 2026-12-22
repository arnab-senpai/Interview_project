"""Takes a request and answers with (status, body), like a web framework would."""

from __future__ import annotations

from dataclasses import asdict

from . import orders
from .cart import cart_of, set_quantity
from .errors import ServiceError
from .pricing import bill
from .store import Store


class Api:
    def __init__(self, store: Store) -> None:
        self.store = store

    def request(self, method: str, path: str, customer: str, body: dict | None = None) -> tuple[int, dict]:
        try:
            return 200, self._route(method, path.strip("/").split("/"), customer, body or {})
        except ServiceError as error:
            return error.status, {"error": error.message}
        except NotImplementedError:
            return 501, {"error": "Not built yet"}

    def _route(self, method: str, parts: list[str], customer: str, body: dict) -> dict:
        match method, parts:
            case "GET", ["cart"]:
                return self._cart(customer)
            case "PUT", ["cart", "coupon"]:
                bill(self.store, {}, body.get("code"))  # refuses an unknown code
                cart_of(self.store, customer).coupon = body.get("code")
                return self._cart(customer)
            case "PUT", ["cart", meal_id]:
                set_quantity(self.store, customer, meal_id, int(body.get("quantity", 1)))
                return self._cart(customer)
            case "POST", ["orders"]:
                return asdict(orders.place(self.store, customer))
            case "GET", ["orders"]:
                return self._orders(customer, 1)
            case "GET", ["orders", "page", number]:
                return self._orders(customer, int(number))
            case "POST", ["orders", order_id, "cancel"]:
                return asdict(orders.cancel(self.store, customer, int(order_id)))
        raise ServiceError(404, "Not found")

    def _cart(self, customer: str) -> dict:
        cart = cart_of(self.store, customer)
        return {"lines": dict(cart.lines), "coupon": cart.coupon, **bill(self.store, cart.lines, cart.coupon)}

    def _orders(self, customer: str, number: int) -> dict:
        return {"orders": [asdict(o) for o in orders.page(self.store, customer, number)]}
