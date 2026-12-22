An order in the Thali app goes through a few stages. Write a class `Order` with these methods:

- `cook()`: from placed to cooking.
- `deliver()`: from cooking to delivered.
- `cancel()`: from placed or cooking to cancelled. It returns the refund in percent: 100 if the order was only placed, and 50 if it was already cooking.
- `status()`: returns `"placed"`, `"cooking"`, `"delivered"` or `"cancelled"`.

A new order is placed. **Everything else isn't allowed**: raise a `ValueError` that contains the current status, and change nothing.

Use a class for each stage. It would be shorter with ifs, but soon there will be more stages.
