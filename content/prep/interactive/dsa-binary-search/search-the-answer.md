**Diwali evening in Pune.** A kitchen has five piles of open orders: `30, 11, 23, 4, 20`. There are 6 hours left. The cook works on one pile at a time, at `k` orders an hour. What is the **slowest** speed that is enough?

There's no sorted list to search here. But write down the possible answers, and for each the question "is it enough?":

| Speed k | 1 | 2 | … | 22 | 23 | 24 | … | 30 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Hours needed | 88 | 45 | … | 7 | 6 | 6 | … | 5 |
| Enough? | no | no | no | no | **yes** | yes | yes | yes |

It's the broken app again: no, no, no, yes, yes, yes. A faster cook never needs longer, so the answer changes **only once**. You want the first yes.

So first write the test. Then search the speeds.

```task
count-hours
```

```task
smallest-speed
```
