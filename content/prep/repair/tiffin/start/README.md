# Tiffin

A small service for ordering home-cooked meals. Customers fill a cart, use a coupon, place an order, and look at their past orders.

It needs Python 3.10 or later and nothing else. Run the tests from this folder:

    python -m unittest

## Where things are

| File | What it does |
|---|---|
| `tiffin/api.py` | Takes a request (method, path, customer, body) and calls the right function |
| `tiffin/cart.py` | One cart per customer |
| `tiffin/pricing.py` | Item total, coupon, delivery fee |
| `tiffin/orders.py` | Placing, listing and cancelling orders |
| `tiffin/store.py` | Keeps everything in memory |

## Open tickets

1. **"My cart had somebody else's food in it."** A new customer opened the app and saw two paneer meals they never added.
2. **"The coupon gives too much."** With TIFFIN10 the discount is a little higher than 10% of the food.
3. **"I see the same order twice."** The second page of past orders starts with the last order of the first page.
4. **Cancelling is not finished.** `POST /orders/<id>/cancel` answers with an error. The rules are in the comment in `orders.py`.
