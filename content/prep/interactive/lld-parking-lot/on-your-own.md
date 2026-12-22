A shop puts up lockers where people pick up their parcels.

Write two classes:

- `SmallestFirst`, with `pick(lockers, size)`: the smallest free locker that is big enough, or `None`
- `LockerStation(lockers, rule)`:
  - `drop(parcel, size)`: puts the parcel into the locker that the rule picks, and returns a **code**. All codes are different. If nothing fits, it's a `ValueError`
  - `pick_up(code)`: returns the parcel and frees the locker. A code works **once**. After that, or if it's wrong, it's a `ValueError`
  - `subscribe(listener)`: after each drop, each listener's `parcel_ready(parcel, code)` is called. An error in a listener must not stop the drop

`Locker(name, size)` is there already. It has a field `parcel`, which is `None` when it's free.

One rule for the code: don't use the locker's name. The same locker is used again tomorrow, and yesterday's code must not open it.
