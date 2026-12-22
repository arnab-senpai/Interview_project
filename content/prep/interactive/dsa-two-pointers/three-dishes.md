**The festival voucher** is for **three** dishes at exactly ₹600. Marketing wants the list of all possible combos.

Three unknowns look much harder than two. But hold the first dish still for a moment. If it costs 100, then you need **two** dishes that make 500. You solved that one already.

So the plan is:

1. Sort the prices.
2. For each dish, squeeze the dishes **to its right** for what is missing.

Why only to the right? Combos with an earlier dish were found when that dish was held.

There's no example this time.

```task
fix-one
```

```task
no-doubles
```
