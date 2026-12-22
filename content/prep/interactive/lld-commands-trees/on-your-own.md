A cart in the Thali app. Write these classes:

- `Dish(name, cost)` with `price()`.
- `Combo(name, items, percent_off)` with `price()`: all its items together, minus the percentage. Whole rupees, rounded down. The items are dishes, **or other combos**.
- `Cart()`, which starts empty.

The cart has these methods:

- `add(item)` puts an item at the end.
- `remove(name)` takes out the first item with this name. If there's none, raise a `ValueError`.
- `undo()` takes back the last `add` or `remove`. If there's nothing to undo, nothing happens.
- `names()` returns the list of names in order, and `total()` the sum of all prices.

After an undo, the cart has to be **exactly** as it was before, in the same order.
