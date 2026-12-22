## What to build

An online shop that keeps everything in memory. No database, no web server, no input from the keyboard.

- The shop has items. Each has a name, a count and a price in whole rupees.
- A customer registers with a **credit limit**.
- A customer buys one or more items, either **PREPAID** or **BNPL** (Buy Now Pay Later).
- PREPAID takes the money at once. BNPL takes nothing now. It lowers the credit the customer has left.
- A BNPL order must be paid **within 30 days**. Day 30 is still on time. From day 31 it is **DELAYED**.
- A customer pays for one or more orders at a time, and gets that credit back.

## What the tests call

Start from an empty file. The tests use one class, `Shop`. Everything behind it is your design: how many classes, what they are called, who knows what.

```python
from datetime import date

class ShopError(Exception): ...   # raise this for anything the shop refuses

class Shop:
    def __init__(self, charge): ...
    def seed_inventory(self, name: str, count: int, price: int): ...
    def view_inventory(self) -> list[dict]: ...
    def register_user(self, user_id: str, credit_limit: int): ...
    def buy(self, user_id: str, items: dict[str, int], method: str, on: date) -> str: ...
    def view_dues(self, user_id: str, on: date) -> list[dict]: ...
    def clear_dues(self, user_id: str, order_ids: list[str], on: date): ...
    def order_status(self, user_id: str, on: date) -> dict: ...
```

| Call | What it does |
|---|---|
| `charge(user_id, amount)` | Given to you. Takes money for a PREPAID order and returns `True` or `False`. It can take seconds, and other people keep using the shop while it runs. |
| `seed_inventory` | Adds stock. For an item that exists, the count is added and the price replaced. |
| `view_inventory` | `[{"name", "count", "price"}]`, by name. Items with nothing left stay in the list with count 0. |
| `buy` | Returns the new order's id. `method` is `"PREPAID"` or `"BNPL"`. |
| `view_dues` | Unpaid BNPL orders, oldest first: `[{"order_id", "amount", "bought_on", "status"}]`. Status is `"PENDING"` or `"DELAYED"`. |
| `clear_dues` | Pays these orders in full. |
| `order_status` | `{"credit_left": int, "orders": [{"order_id", "method", "amount", "status"}]}`, all orders in the order they were made. A paid order is `"PAID"`. |

Two rules hold everywhere:

1. When the shop refuses something, it raises `ShopError` and **changes nothing**.
2. An order keeps the price of the day it was made.

## How this is judged

Working features come first. Then an interviewer opens your code and asks for a change. So keep `Shop` thin, give each rule one home, and do not build things nobody asked for.

A plan that works for many people: 10 minutes to list the classes, 35 minutes to the first running `buy`, 30 minutes for dues, the rest for edge cases.
