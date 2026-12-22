"Show me the third-cheapest delivery."

Write `kth_cheapest(root, k)`: the k-th smallest fee in a binary search tree. `k` starts at 1 and is never larger than the number of fees.

- In a tree with the fees 10, 20, 30, 35, 40, 50, 60, `k = 3` gives 30.
- The tree can be very large, and `k` is usually small. Try to stop as soon as you know the answer.
- The left side can be a long chain of 5,000 nodes. Python's recursion stops at about 1,000 calls.

`Node(val, left, right)` is ready, as before.
