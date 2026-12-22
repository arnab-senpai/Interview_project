**Finance is looking for something.** In a list of payments and refunds, how many stretches of neighbours add up to exactly a given amount?

With the running total you can test any one stretch in one step. But there are far too many stretches: about n²/2.

So use what you learned about dicts. Don't try all stretches. At each place, ask: **which earlier total would make this work?**

## Watch it on a different problem

A wallet starts with ₹100. Was there a time when payments and top-ups cancelled out? You see that when a balance **comes back**.

```replay
same-balance
```

The balance is a running total. When the same total comes up twice, the stretch between them adds up to 0.

## Now any amount

Your stretches must add up to `target`, not to 0. So the earlier total isn't the same as the one now. It is **smaller by `target`**.

```task
ask-the-past
```

```task
from-the-start
```
