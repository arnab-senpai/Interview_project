**A new request.** Thali sells a voucher: any two dishes that cost exactly ₹500 together. Given the prices on a menu, which two?

| Position | 0 | 1 | 2 | 3 |
| --- | --- | --- | --- | --- |
| Price | 220 | 180 | 340 | 280 |

Here it's 220 and 280, so the answer is `(0, 3)`.

A set can tell you **that** you saw something. Now you also need to know **where**. For that, use a dict: the thing you'll search for is the key, and what you want to know about it is the value.

## Watch a dict remember positions

This is a different problem: what is the shortest gap between two orders from the same customer?

```replay
last-visit
```

## Now the voucher

Stop at the first dish, which costs 220. You don't need to try it with every other dish. Only **one** price would complete the voucher. Which one?

```task
need-it
```

```task
not-itself
```
