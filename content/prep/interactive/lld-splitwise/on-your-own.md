Colleagues drive to work together. All get in at the same place, but they get out at different ones. The driver pays for the fuel, and once a month they settle up.

Write one class, `Carpool()`. All amounts are whole paise.

- `ride(driver, price, riders)`: `price` is what **one kilometre** costs. `riders` says how many kilometres each passenger rode, for example `{"asha": 2, "ravi": 1}`. It returns a number for this ride, and all numbers are different
- `undo(ride)`: the ride never happened. If the number is unknown or was undone already, it's a `ValueError`
- `balance(name)`: above zero, this person gets money back, and below zero they owe it. For somebody unknown it's 0
- `settle()`: a list of payments `(from, to, amount)` that brings everybody to zero. With n people, that's at most n − 1 payments. It changes no balance

**Who bears what?** Each kilometre is shared equally by everybody who's in the car during it, and the driver counts as well. Each passenger's share is rounded **down**, and the driver bears the rest. The ride ends when the last passenger gets out.

If there are no passengers, if somebody rode less than 1 km, or if the driver is among the passengers, `ride` raises a `ValueError` and changes nothing.
