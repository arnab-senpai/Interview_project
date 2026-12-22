import unittest

from tiffin.cart import Cart

from .helpers import new_api, order


class HiddenTest(unittest.TestCase):
    def setUp(self):
        self.api = new_api()

    def test_two_new_carts_share_nothing(self):
        first, second = Cart(), Cart()
        first.lines["dal"] = 1
        self.assertEqual(second.lines, {})

    def test_the_coupon_ignores_the_delivery_fee_at_any_percent(self):
        self.api.request("PUT", "/cart/dal", "asha", {"quantity": 1})
        self.api.request("PUT", "/cart/coupon", "asha", {"code": "FIRST50"})
        _, cart = self.api.request("GET", "/cart", "asha")
        self.assertEqual((cart["discount"], cart["total"]), (45, 85))

    def test_the_highest_discount_still_holds(self):
        self.api.request("PUT", "/cart/paneer", "asha", {"quantity": 5})
        self.api.request("PUT", "/cart/coupon", "asha", {"code": "FIRST50"})
        self.assertEqual(self.api.request("GET", "/cart", "asha")[1]["discount"], 150)

    def test_every_order_is_on_exactly_one_page(self):
        for _ in range(12):
            order(self.api, "asha")
        order(self.api, "ravi")
        seen = [o["id"] for n in (1, 2, 3, 4) for o in self.api.request("GET", f"/orders/page/{n}", "asha")[1]["orders"]]
        self.assertEqual(seen, list(range(12, 0, -1)))

    def test_cancelling_twice_returns_the_meals_once(self):
        placed = order(self.api, "asha", "dal", 3)
        self.api.request("POST", f"/orders/{placed['id']}/cancel", "asha")
        status, _ = self.api.request("POST", f"/orders/{placed['id']}/cancel", "asha")
        self.assertEqual((status, self.api.store.meals["dal"].stock), (409, 50))

    def test_nobody_cancels_another_customers_order(self):
        placed = order(self.api, "asha", "dal", 3)
        status, _ = self.api.request("POST", f"/orders/{placed['id']}/cancel", "ravi")
        self.assertEqual((status, self.api.store.meals["dal"].stock), (404, 47))

    def test_cancelling_an_unknown_order(self):
        self.assertEqual(self.api.request("POST", "/orders/99/cancel", "asha")[0], 404)
