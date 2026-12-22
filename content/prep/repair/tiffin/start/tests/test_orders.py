import unittest

from .helpers import new_api, order


class OrderTest(unittest.TestCase):
    def setUp(self):
        self.api = new_api()

    def test_an_order_takes_stock_and_empties_the_cart(self):
        placed = order(self.api, "asha", "dal", 2)
        self.assertEqual((placed["total"], placed["status"]), (220, "PLACED"))
        self.assertEqual(self.api.store.meals["dal"].stock, 48)
        self.assertEqual(self.api.request("GET", "/cart", "asha")[1]["lines"], {})

    def test_an_empty_cart(self):
        self.assertEqual(self.api.request("POST", "/orders", "meera")[0], 400)

    def test_first_page_is_newest_first(self):
        for _ in range(7):
            order(self.api, "asha")
        _, body = self.api.request("GET", "/orders", "asha")
        self.assertEqual([o["id"] for o in body["orders"]], [7, 6, 5, 4, 3])

    def test_second_page_goes_on_where_the_first_ended(self):
        for _ in range(7):
            order(self.api, "asha")
        _, body = self.api.request("GET", "/orders/page/2", "asha")
        self.assertEqual([o["id"] for o in body["orders"]], [2, 1])


class CancelTest(unittest.TestCase):
    def setUp(self):
        self.api = new_api()

    def test_cancel_puts_meals_back(self):
        placed = order(self.api, "asha", "dal", 3)
        status, body = self.api.request("POST", f"/orders/{placed['id']}/cancel", "asha")
        self.assertEqual((status, body.get("status")), (200, "CANCELLED"))
        self.assertEqual(self.api.store.meals["dal"].stock, 50)
