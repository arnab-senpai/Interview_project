**Marketing plans offers** for the next year: "₹20 off from day 1 to day 3", "₹10 off from day 2 to day 5", and thousands more. What is the total discount on each day?

You could go through every day of every offer. For an offer that runs for the whole year, that's 365 steps to write the same number.

## The idea: only the edges matter

On the days in the middle of an offer, nothing **changes**. Something changes on only two days: the day it starts, and the day after it ends.

| Day | 0 | 1 | 2 | 3 | 4 | 5 |
| --- | --- | --- | --- | --- | --- | --- |
| ₹20 off, days 1 to 3 | | +20 | | | −20 | |
| Discount that day | 0 | 20 | 20 | 20 | 0 | 0 |

The second row is the running total of the first. You already know how to make that.

```task
apply-offers
```
