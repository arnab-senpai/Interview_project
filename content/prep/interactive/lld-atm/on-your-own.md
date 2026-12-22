A petrol pump takes cards. Nobody knows beforehand how much fuel somebody will take.

Write one class, `Pump(bank, price, most)`. `price` is what **one millilitre** costs, in paise. `most` is the largest amount for one customer, in paise.

The bank is there already:

- `bank.hold(card, amount)` returns the name of the hold, or raises `Refused`
- `bank.commit(hold, amount)` takes `amount`, which may be **less** than was held. The rest is free again
- `bank.release(hold)` lets everything go
- `commit` and `release` raise `NoLine` if the bank can't be reached

Your pump can do this:

- `insert(card)`: holds `most`. If the bank refuses, the `Refused` goes on to the caller, and the pump stays free
- `flow(millilitres)`: fuel flows. It returns how much **really** came out, because it stops when the held money is used up
- `hang_up()`: the bank takes what the fuel costs. If nothing came out, the hold is released. Then the pump is free for the next one. It returns the cost
- `tidy_up()`: tries again whatever the bank couldn't be told. What still doesn't work stays for the next time

If a button makes no sense now, it's a `ValueError`: `insert` while somebody is filling up, and `flow` or `hang_up` without a card. A dead line in `hang_up` is **no** error for the customer.
