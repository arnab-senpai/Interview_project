**A request from the rider app.** The app keeps today's orders in a list, and a cancelled order is set to 0. Before it syncs, the live orders have to be at the front, in the same order. The phone has little memory, so **no second list**.

Deleting each 0 with `orders.pop(i)` looks easy. But everything behind it then has to move one place forward, every time. For a long list that's O(n²).

## The idea: two fingers

Put one finger on the place you are **reading**, and one on the next place to **write**. The reading finger goes over everything. The writing finger moves only when there's something to keep.

## Watch it on a different problem

A sorted list has names that appear more than once. Keep one of each.

```replay
tidy-doubles
```

## Now the orders

```task
compact
```
