Thali's dashboard shows how long each day's record has held.

`orders` has the number of orders for each day. The **span** of a day is the number of days in a row, ending with that day, that had **no more** orders than it. The day itself counts.

Write `busy_spans(orders)`: the span of each day.

- `busy_spans([100, 80, 60, 70, 60, 75, 85])` gives `[1, 1, 1, 2, 1, 4, 6]`. The day with 75 beats the 60, the 70 and the 60 before it, so its span is 4
- `busy_spans([5, 5, 5])` gives `[1, 2, 3]`
- There can be 100,000 days, so counting back from every day is too slow.
