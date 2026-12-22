A rider in the hills wants the way that's easiest on the legs. `heights` is a map with the height of each block. Going from one block to the next one, up or down, costs as much effort as the difference in height. What counts for the whole way is only the **hardest single step**.

Write `easiest_way(heights)`. It returns the smallest possible hardest step from the top left to the bottom right. The rider can go up, down, left and right.

```python
easiest_way([[1, 2, 2],
             [3, 8, 2],
             [5, 3, 5]])      # 2: over 1, 3, 5, 3, 5
```

There can be 100 × 100 blocks.
