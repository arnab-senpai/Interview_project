---
id: dsa-dp-2d
title: "Dynamic programming, 2-D, on Thali's rider grid and search box"
track: dsa
kind: primer
format: lesson
patternId: dp-2d
minutes: 55
summary: "Two indexes in the state: a grid, two strings, or items against a capacity. Same four steps as 1-D (state sentence, recurrence, base cases, order), with a table you can often squeeze to one row. Learned on a rider's one-way grid, typo-tolerant dish search and packing a delivery bag."
sources:
  - { title: "Cormen, Leiserson, Rivest, Stein, Introduction to Algorithms, 4th ed., section 14.4: Longest common subsequence" }
  - { title: "LeetCode 72, Edit Distance", url: "https://leetcode.com/problems/edit-distance/" }
  - { title: "LeetCode 518, Coin Change II", url: "https://leetcode.com/problems/coin-change-ii/" }
  - { title: "Python docs, functools.cache", url: "https://docs.python.org/3/library/functools.html#functools.cache" }
  - { title: "Thali, its riders and its numbers are a made-up app used as a running example" }
lastVerified: 2026-12-22
---

## Before you start

You need last week's 1-D dynamic programming lesson: the four steps (state, recurrence, base cases, order), `@cache`, and the table version. About 55 minutes with the exercises.

## The situation: the least-delayed route on one-way streets

In a Hyderabad neighbourhood, the lanes Thali's riders use are one-way: east or south only. The restaurant is at the top-left block, the customer at the bottom-right. Each block has a delay in minutes at dinner (traffic, a signal, a market). The app should pick the route with the **least total delay**.

```
3 1 4 2
2 5 1 3
6 1 2 1
```

The best route is 3, 1, 4, 1, 2, 1 = 12 minutes: east, east, south, south, east.

:::think
Before reading on: write "least delay to reach block (r, c)" in terms of the blocks you could have come from. Which two are they? How many different routes does a 20 × 20 grid have, and how many different "least delay to (r, c)" questions?
:::

## The obvious fix, and why it hurts

Try every route recursively:

```python
def least_delay_slow(grid: list[list[int]], r: int = 0, c: int = 0) -> int:
    rows, cols = len(grid), len(grid[0])
    if (r, c) == (rows - 1, cols - 1):
        return grid[r][c]
    options = []
    if r + 1 < rows:
        options.append(least_delay_slow(grid, r + 1, c))
    if c + 1 < cols:
        options.append(least_delay_slow(grid, r, c + 1))
    return grid[r][c] + min(options)

hyd = [[3, 1, 4, 2], [2, 5, 1, 3], [6, 1, 2, 1]]
assert least_delay_slow(hyd) == 12
```

A grid with m rows and n columns has C(m + n - 2, m - 1) routes: 10 here, but 35 billion on a 20 × 20 grid. There are only 400 different blocks, so the recursion is asking the same question over and over: overlapping subproblems again, now with **two** numbers in each question.

## The idea: a table with one cell per question

Same four steps as last week, with two indexes:

1. **State**: best[r][c] is the least delay to reach block (r, c), counting its own delay.
2. **Recurrence**: you arrive from the block above or the block to the left, so best[r][c] = grid[r][c] + min(best[r - 1][c], best[r][c - 1]).
3. **Base cases**: best[0][0] = grid[0][0]; the top row can only be reached from the left, the left column only from above.
4. **Order and answer**: fill row by row, left to right, so "above" and "left" are always ready. The answer is the bottom-right cell.

An analogy: a spreadsheet where each cell's formula points at the cell above and the cell to the left. Fill it top to bottom and every formula has what it needs.

```python
def least_delay(grid: list[list[int]]) -> int:
    rows, cols = len(grid), len(grid[0])
    best = [[0] * cols for _ in range(rows)]
    for r in range(rows):
        for c in range(cols):
            if r == 0 and c == 0:
                best[r][c] = grid[0][0]
            elif r == 0:
                best[r][c] = grid[r][c] + best[r][c - 1]
            elif c == 0:
                best[r][c] = grid[r][c] + best[r - 1][c]
            else:
                best[r][c] = grid[r][c] + min(best[r - 1][c], best[r][c - 1])
    return best[-1][-1]

assert least_delay(hyd) == 12
```

The filled table:

| | col 0 | col 1 | col 2 | col 3 |
| --- | --- | --- | --- | --- |
| row 0 | 3 | 4 | 8 | 10 |
| row 1 | 5 | 9 | 9 | 12 |
| row 2 | 11 | 10 | 11 | **12** |

Cost: O(rows × cols), 400 cells instead of 35 billion routes.

### Squeeze it to one row

Each cell reads only the row above and the cell to its left. Keep one row: before you overwrite `row[c]`, it still holds "above", and `row[c - 1]` already holds "left" for this row.

```python
def least_delay_row(grid: list[list[int]]) -> int:
    INF = float("inf")
    row = [INF] * len(grid[0])
    row[0] = 0
    for r in range(len(grid)):
        for c in range(len(grid[0])):
            left = row[c - 1] if c else INF
            row[c] = grid[r][c] + min(row[c], left)    # row[c] is still "above"
    return row[-1]

assert least_delay_row(hyd) == 12
assert least_delay_row([[1] * 300 for _ in range(300)]) == 599
```

Counting routes instead of minimising delay is the same table with `+` instead of `min` (Unique Paths).

## The change request: typo-tolerant search

Customers mistype: "idly" for "idli", "biriyani" for "biryani", "panir" for "paneer". Search should rank dishes by how many single-letter edits (insert, delete or replace a letter) turn the typed word into the dish name. That number is the **edit distance**.

:::think
Before reading on: compare the **last letters** of the two words. If they are equal, what is left to fix? If not, what are the three things the last edit could have been?
:::

1. **State**: dist[i][j] is the fewest edits turning the first i letters of `typed` into the first j letters of `dish`.
2. **Recurrence**: if the last letters match, dist[i][j] = dist[i - 1][j - 1]. Otherwise 1 + the smallest of: replace (dist[i - 1][j - 1]), delete from typed (dist[i - 1][j]), insert into typed (dist[i][j - 1]).
3. **Base cases**: row 0 and column 0 are the **empty prefix**: turning "" into j letters takes j inserts, and i letters into "" takes i deletes.
4. **Order**: row by row; each cell reads up, left and the diagonal. The answer is dist[len(typed)][len(dish)].

```python
def edits(typed: str, dish: str) -> int:
    prev = list(range(len(dish) + 1))                  # row 0: "" into dish[:j]
    for i in range(1, len(typed) + 1):
        cur = [i] + [0] * len(dish)                     # column 0: typed[:i] into ""
        for j in range(1, len(dish) + 1):
            if typed[i - 1] == dish[j - 1]:
                cur[j] = prev[j - 1]                    # diagonal: nothing to fix here
            else:
                cur[j] = 1 + min(prev[j - 1], prev[j], cur[j - 1])   # replace, delete, insert
        prev = cur
    return prev[-1]

assert edits("idly", "idli") == 1
assert edits("biriyani", "biryani") == 1
assert edits("panir", "paneer") == 2
assert edits("", "dosa") == 4

def closest(typed: str, menu: list[str]) -> str:
    return min(menu, key=lambda d: (edits(typed, d), d))

assert closest("panir", ["paneer tikka", "paneer", "pani puri"]) == "paneer"
```

The table for "idly" into "idli" (rows are "", i, id, idl, idly; columns are "", i, id, idl, idli):

| | "" | i | d | l | i |
| --- | --- | --- | --- | --- | --- |
| "" | 0 | 1 | 2 | 3 | 4 |
| i | 1 | 0 | 1 | 2 | 3 |
| d | 2 | 1 | 0 | 1 | 2 |
| l | 3 | 2 | 1 | 0 | 1 |
| y | 4 | 3 | 2 | 1 | **1** |

Here two rows are kept, `prev` and `cur`, because each cell reads the **diagonal**, `prev[j - 1]`, which a single row would already have overwritten. Cost: O(len(typed) × len(dish)).

A close cousin is the **longest common subsequence**: the longest list of letters (or stops, or events) that appears in both, in order. Same table, with "match: diagonal + 1, else max(up, left)". The Interview notes trace it.

## A second change request: pack the delivery bag

A rider's insulated bag holds 10 kg. Five orders are waiting at a cloud kitchen, each with a weight and the tip it pays: (6 kg, ₹90), (4 kg, ₹60), (3 kg, ₹50), (2 kg, ₹40), (5 kg, ₹70). Each order goes in whole or not at all. Which orders give the biggest tip?

This is the **0/1 knapsack**. The state has two indexes: how many orders you have considered, and how much capacity is used.

1. **State**: best[i][w] is the biggest tip from the first i orders using at most w kg.
2. **Recurrence**: skip order i (best[i - 1][w]) or take it if it fits (best[i - 1][w - weight] + tip).
3. **Base**: best[0][w] = 0 (no orders, no tip).
4. **Answer**: best[n][capacity].

Each row reads only the row above, so one row is enough, **if you loop the capacity downwards**. Looping upwards would read a value that already includes this order, and pack the same order twice.

```python
def best_bag(orders: list[tuple[int, int]], capacity: int) -> int:
    best = [0] * (capacity + 1)                         # best[w] after the orders seen so far
    for weight, tip in orders:
        for w in range(capacity, weight - 1, -1):       # downwards: each order at most once
            best[w] = max(best[w], best[w - weight] + tip)
    return best[capacity]

kitchen = [(6, 90), (4, 60), (3, 50), (2, 40), (5, 70)]
assert best_bag(kitchen, 10) == 160                     # 3 + 2 + 5 kg: 50 + 40 + 70

def best_bag_wrong(orders, capacity):
    best = [0] * (capacity + 1)
    for weight, tip in orders:
        for w in range(weight, capacity + 1):           # upwards: an order can be reused
            best[w] = max(best[w], best[w - weight] + tip)
    return best[capacity]

assert best_bag_wrong(kitchen, 10) == 200               # five copies of the 2 kg order: wrong
```

Greedy by tip per kg also fails here: 2 kg at ₹20/kg first, then 3 kg at ₹16.7/kg, then 4 kg at ₹15/kg, total 9 kg and ₹150, short of ₹160. Week 8's `ways_to_pay` was the same table with "count" instead of "max" and reuse allowed (upwards).

:::qa
? How do I spot a 2-D DP?
The brute force recursion has **two** changing arguments: two positions in two strings, a row and a column, or an item index and a remaining budget. Each pair is one cell.
? Why the empty row and column?
They make the base cases ordinary cells, so the main loop needs no special cases for "first letter" or "no items". Most off-by-one bugs come from leaving them out.
? One row, two rows, or the full table?
Look at what a cell reads. Up and left only: one row. The diagonal too: two rows (or one row plus a saved variable). If you need to rebuild the actual route or edits afterwards, keep the full table.
? Top-down with `@cache` works too?
Yes, and it is quicker to write. Mind the recursion depth: two strings of 1,000 letters can recurse 2,000 deep, past Python's default limit of 1,000.
:::

## When not to use it

- Only one index really changes: it is 1-D; don't carry a dimension you don't need.
- Items may be split (half an order): sort by value per kg and take greedily (fractional knapsack).
- The grid allows moves in every direction with costs: that is a shortest-path problem (Dijkstra), because there is no fixed fill order.

## Try it

:::exercise Name the table
For each, give the state sentence and which neighbours a cell reads: (a) the number of ways a rider can cross a grid moving only east or south when some blocks are closed; (b) the longest sequence of stops two riders' routes share, in the same order; (c) can a subset of the day's order amounts add up to exactly ₹5,000?
--- answer
(a) ways[r][c] is the number of routes to (r, c); closed blocks are 0; it reads up and left (one row is enough). (b) common[i][j] is the longest shared sequence of the first i stops of one route and the first j of the other; it reads the diagonal (on a match, + 1) or up and left (otherwise). (c) can[i][t] is whether some of the first i amounts sum to t; it reads the row above at t and at t - amount; one row looped downwards.
:::

:::exercise Two restaurants, one printer
Finish `is_merged_log(a, b, log)`: two restaurants send order tickets to one shared kitchen printer. `a` and `b` are each restaurant's tickets in the order it sent them; `log` is what the printer printed. Return `True` if `log` could be the two lists merged, keeping each restaurant's own order (an interleaving), and `False` otherwise. Tickets are strings and can repeat.
--- starter python
```python
def is_merged_log(a: list[str], b: list[str], log: list[str]) -> bool:
    ...   # your code
```
--- examples
```python
def test_simple_merge():
    """Dosa then idli from one, chai from the other"""
    assert is_merged_log(["dosa", "idli"], ["chai"], ["dosa", "chai", "idli"])

def test_order_broken():
    """Idli printed before dosa: restaurant a's order is broken"""
    assert not is_merged_log(["dosa", "idli"], ["chai"], ["idli", "chai", "dosa"])
```
--- tests
```python
def test_greedy_trap():
    """Taking from a whenever it matches fails here; the right answer needs b first"""
    a = list("aabcc")
    b = list("dbbca")
    assert is_merged_log(a, b, list("aadbbcbcac"))
    assert not is_merged_log(a, b, list("aadbbbaccc"))

def test_length_mismatch():
    """Too many tickets in the log"""
    assert not is_merged_log(["x"], ["y"], ["x", "y", "y"])

def test_empty_lists():
    """Nothing sent, nothing printed"""
    assert is_merged_log([], [], [])
    assert is_merged_log([], ["tea"], ["tea"])

def test_many_equal_tickets():
    """300 identical tickets from each, and a stray last ticket"""
    a, b = ["vada"] * 300, ["vada"] * 300
    assert is_merged_log(a, b, ["vada"] * 600)
    assert not is_merged_log(a, b, ["vada"] * 599 + ["pav"])
```
--- hint
State: ok[i][j] is whether the first i tickets of `a` and the first j of `b` can make the first i + j of `log`. Check the lengths first.
--- hint
ok[i][j] is True if (ok[i - 1][j] and a[i - 1] == log[i + j - 1]) or (ok[i][j - 1] and b[j - 1] == log[i + j - 1]). ok[0][0] is True. Fill it bottom-up; a recursive version can hit Python's recursion limit on long lists.
--- answer
```python
def is_merged_log(a: list[str], b: list[str], log: list[str]) -> bool:
    m, n = len(a), len(b)
    if m + n != len(log):
        return False
    ok = [[False] * (n + 1) for _ in range(m + 1)]
    ok[0][0] = True
    for i in range(m + 1):
        for j in range(n + 1):
            if i and ok[i - 1][j] and a[i - 1] == log[i + j - 1]:
                ok[i][j] = True
            if j and ok[i][j - 1] and b[j - 1] == log[i + j - 1]:
                ok[i][j] = True
    return ok[m][n]
```
:::

## Your toolbox

Added in this lesson:

- Two changing arguments in the brute force: a 2-D table, one cell per pair.
- Put the empty prefix in row and column 0; base cases become ordinary cells.
- Grid moving east or south: cell = own cost + min(up, left); one row is enough.
- Two strings: match means diagonal; otherwise the best of up, left (and diagonal for replace).
- Items and a capacity, each item once: loop the capacity downwards; reuse allowed: upwards.
- Squeeze rows only after checking what each cell reads; keep the full table to rebuild the answer.

## Interview notes

### What to say out loud

1. "The state needs two numbers: dp[i][j] is ... for the first i of one thing and the first j of the other" (or "for reaching cell (r, c)").
2. "Row and column 0 are the empty prefix; that is where the base cases live."
3. Say which neighbours a cell reads: "up, left and the diagonal." That fixes the fill order.
4. "It only reads the previous row, so I keep one or two rows: O(n) space." Mention the diagonal if you keep one row.
5. For items and a capacity: "each item at most once, so I loop the capacity downwards."
6. "O(m × n) time": the number of cells times the work per cell.

### When to reach for it

- Two sequences compared position by position: longest common subsequence, edit distance, interleaving, distinct subsequences. State: dp[i][j] about the prefixes a[:i] and b[:j].
- A grid walked right and down: unique paths, minimum path sum. State: dp[r][c] about reaching that cell.
- Items and a budget: coin change II, target sum, knapsack. State: dp[i][t] about the first i items making total t.
- A sequence with a small number of modes (holding stock, cooling down): a few 1-D arrays side by side is really a 2-D table with a tiny second dimension.

### The four steps, again

Last week's steps still apply. Two habits matter more now: draw the table with the empty prefix as row and column 0, and write which neighbours a cell reads (left, up, diagonal). That tells you the fill order and whether one row is enough.

### Grid: unique paths

dp[r][c] is the number of ways to reach (r, c) moving only right or down: dp[r][c] = dp[r - 1][c] + dp[r][c - 1]. Each cell reads up and left, so one row updated left to right is enough.

```python
def unique_paths(m: int, n: int) -> int:
    row = [1] * n                                  # top row: one way to each cell
    for _ in range(1, m):
        for c in range(1, n):
            row[c] += row[c - 1]                   # row[c] still holds "up"; row[c - 1] is "left"
    return row[-1]

assert unique_paths(3, 7) == 28 and unique_paths(3, 2) == 3
```

### Two strings: longest common subsequence, traced

dp[i][j] is the length of the LCS of a[:i] and b[:j]. If a[i - 1] == b[j - 1], extend the diagonal: dp[i - 1][j - 1] + 1. Otherwise drop a character from one side: max(dp[i - 1][j], dp[i][j - 1]).

a = "abcde", b = "ace". Row for "a": matches "a" at j = 1, so 1, 1, 1. Row "ab": no new match, 1, 1, 1. Row "abc": "c" matches b[1], diagonal 1 + 1 = 2, so 1, 2, 2. Row "abcd": 1, 2, 2. Row "abcde": "e" matches b[2], diagonal 2 + 1 = 3. Answer 3 ("ace").

```python
def lcs(a: str, b: str) -> int:
    prev = [0] * (len(b) + 1)
    for i in range(1, len(a) + 1):
        cur = [0] * (len(b) + 1)
        for j in range(1, len(b) + 1):
            if a[i - 1] == b[j - 1]:
                cur[j] = prev[j - 1] + 1             # diagonal
            else:
                cur[j] = max(prev[j], cur[j - 1])    # up or left
        prev = cur
    return prev[-1]

assert lcs("abcde", "ace") == 3 and lcs("abc", "def") == 0
```

The diagonal read is why two rows are kept here: updating one row in place would overwrite prev[j - 1] before it is used.

### Edit distance

dp[i][j] is the fewest edits turning a[:i] into b[:j]. Base cases: dp[i][0] = i (delete everything), dp[0][j] = j (insert everything). If the last characters match, dp[i - 1][j - 1]; otherwise 1 + the minimum of replace (diagonal), delete (up) and insert (left).

```python
def edit_distance(a: str, b: str) -> int:
    prev = list(range(len(b) + 1))
    for i in range(1, len(a) + 1):
        cur = [i] + [0] * len(b)
        for j in range(1, len(b) + 1):
            if a[i - 1] == b[j - 1]:
                cur[j] = prev[j - 1]
            else:
                cur[j] = 1 + min(prev[j - 1], prev[j], cur[j - 1])   # replace, delete, insert
        prev = cur
    return prev[-1]

assert edit_distance("horse", "ros") == 3 and edit_distance("intention", "execution") == 5
assert edit_distance("", "abc") == 3
```

### Items and a budget: counting combinations, not orders

Coin Change II counts the ways to make an amount, where 1 + 2 and 2 + 1 are the same way. Loop over **coins outside, amounts inside**: each coin is considered once, in a fixed order, so orders are not double counted. Swap the loops and you count orders instead (that is a different problem, Combination Sum IV).

```python
def change(amount: int, coins: list[int]) -> int:
    ways = [1] + [0] * amount                      # one way to make 0: no coins
    for c in coins:                                # coins outside: combinations
        for a in range(c, amount + 1):
            ways[a] += ways[a - c]
    return ways[amount]

def count_orders(amount: int, coins: list[int]) -> int:
    ways = [1] + [0] * amount
    for a in range(1, amount + 1):                 # amounts outside: orders
        for c in coins:
            if c <= a:
                ways[a] += ways[a - c]
    return ways[amount]

assert change(5, [1, 2, 5]) == 4                   # 5, 2+2+1, 2+1+1+1, 1+1+1+1+1
assert count_orders(4, [1, 2, 3]) == 7             # orders differ, so more
```

Target Sum (assign + or - to each number to hit a target) reduces to this: if P is the sum of the plus group, P - (total - P) = target, so P = (total + target) / 2, and you count subsets summing to P. Each number is used at most once, so loop the amount **downwards**.

```python
def find_target_sum_ways(nums: list[int], target: int) -> int:
    total = sum(nums)
    if abs(target) > total or (total + target) % 2:
        return 0
    goal = (total + target) // 2
    ways = [1] + [0] * goal
    for x in nums:
        for a in range(goal, x - 1, -1):           # downwards: each number at most once
            ways[a] += ways[a - x]
    return ways[goal]

assert find_target_sum_ways([1, 1, 1, 1, 1], 3) == 5 and find_target_sum_ways([1], 2) == 0
```

### A few modes per day: stock with cooldown

Three states per day: holding a stock, just sold (cooldown next day), resting (free to buy). Each day's values come from yesterday's.

```python
def max_profit_cooldown(prices: list[int]) -> int:
    hold, sold, rest = float("-inf"), 0, 0
    for p in prices:
        hold, sold, rest = max(hold, rest - p), hold + p, max(rest, sold)
    return max(sold, rest)

assert max_profit_cooldown([1, 2, 3, 0, 2]) == 3   # buy at 1, sell at 2, cool down, buy at 0, sell at 2
assert max_profit_cooldown([1]) == 0
```

### Memoised DFS on a grid: Longest Increasing Path

When the order to fill a table is not obvious (paths can go in any direction), use top-down: the longest path starting at a cell is 1 + the best neighbour that is larger. Strictly increasing means no cycles, so the cache is safe.

```python
from functools import cache

def longest_increasing_path(matrix: list[list[int]]) -> int:
    rows, cols = len(matrix), len(matrix[0])

    @cache
    def longest_from(r: int, c: int) -> int:
        best = 1
        for nr, nc in ((r + 1, c), (r - 1, c), (r, c + 1), (r, c - 1)):
            if 0 <= nr < rows and 0 <= nc < cols and matrix[nr][nc] > matrix[r][c]:
                best = max(best, 1 + longest_from(nr, nc))
        return best

    return max(longest_from(r, c) for r in range(rows) for c in range(cols))

assert longest_increasing_path([[9, 9, 4], [6, 6, 8], [2, 1, 1]]) == 4      # 1, 2, 6, 9
```

### Complexity to say out loud

- Two strings of lengths m and n: O(m * n) time; O(n) space with one or two rows.
- Items against a budget: O(items * budget).
- Memoised grid DFS: O(rows * cols), each cell computed once.

### Bugs that cost people the round

- Forgetting the empty-prefix row and column, so base cases end up inside the loop.
- Squeezing to one row when a cell reads the diagonal, which gets overwritten.
- Loop order in counting problems: coins outside counts combinations; amounts outside counts orders.
- 0/1 items looped upwards, which lets an item be used twice.

### Order to solve this week

Unique Paths, Longest Common Subsequence, Best Time to Buy and Sell Stock with Cooldown, Coin Change II, Target Sum, Interleaving String, Edit Distance, Longest Increasing Path in a Matrix. Stretch: Distinct Subsequences, Burst Balloons, Regular Expression Matching.
