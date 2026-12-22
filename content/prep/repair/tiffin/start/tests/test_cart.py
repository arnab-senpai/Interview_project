import unittest

from .helpers import new_api


class CartTest(unittest.TestCase):
    def setUp(self):
        self.api = new_api()

    def test_add_and_change(self):
        self.api.request("PUT", "/cart/paneer", "asha", {"quantity": 2})
        status, cart = self.api.request("PUT", "/cart/paneer", "asha", {"quantity": 1})
        self.assertEqual((status, cart["lines"]), (200, {"paneer": 1}))

    def test_more_than_the_stock(self):
        status, body = self.api.request("PUT", "/cart/sweet", "asha", {"quantity": 4})
        self.assertEqual((status, body["error"]), (409, "Only 3 left"))

    def test_carts_are_separate(self):
        self.api.request("PUT", "/cart/paneer", "asha", {"quantity": 2})
        _, cart = self.api.request("GET", "/cart", "ravi")
        self.assertEqual(cart["lines"], {}, "ravi added nothing")


class BillTest(unittest.TestCase):
    def setUp(self):
        self.api = new_api()

    def cart(self, meal, quantity, code=None):
        self.api.request("PUT", f"/cart/{meal}", "asha", {"quantity": quantity})
        if code:
            self.api.request("PUT", "/cart/coupon", "asha", {"code": code})
        return self.api.request("GET", "/cart", "asha")[1]

    def test_delivery_fee(self):
        self.assertEqual(self.cart("paneer", 1)["total"], 220)

    def test_free_delivery(self):
        self.assertEqual(self.cart("paneer", 3)["delivery"], 0)

    def test_coupon_is_ten_percent_of_the_food(self):
        cart = self.cart("paneer", 2, "TIFFIN10")
        self.assertEqual(cart["discount"], 36, "10% of 360")
        self.assertEqual(cart["total"], 360 + 40 - 36)

    def test_unknown_coupon(self):
        status, _ = self.api.request("PUT", "/cart/coupon", "asha", {"code": "FREE"})
        self.assertEqual(status, 400)
