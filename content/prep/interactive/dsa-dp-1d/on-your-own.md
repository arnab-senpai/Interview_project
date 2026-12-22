Thali wants to show restaurants their "best climb". From the orders of each day, pick days **in order**, so that each picked day has more orders than the one before. Days in between may be left out.

Write `longest_climb(orders)`: how many days does the longest climb have?

```python
longest_climb([10, 9, 2, 5, 3, 7, 101, 18])     # 4: 2, 3, 7, 18
```

The same number twice isn't a climb. There can be 2,000 days, and with no days at all the answer is 0.
