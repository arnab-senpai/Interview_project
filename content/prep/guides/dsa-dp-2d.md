---
id: dsa-dp-2d
title: "Dynamic programming, 2-D"
track: dsa
kind: primer
patternId: dp-2d
minutes: 45
summary: "Two indexes in the state: two strings, a grid, or items against a capacity. Same four steps as 1-D (state sentence, recurrence, base cases, order), with a table you can often squeeze to one row."
sources:
  - { title: "Cormen, Leiserson, Rivest, Stein, Introduction to Algorithms, 4th ed., section 14.4: Longest common subsequence" }
  - { title: "LeetCode 72, Edit Distance", url: "https://leetcode.com/problems/edit-distance/" }
  - { title: "LeetCode 518, Coin Change II", url: "https://leetcode.com/problems/coin-change-ii/" }
  - { title: "Python docs, functools.cache", url: "https://docs.python.org/3/library/functools.html#functools.cache" }
lastVerified: 2026-12-08
---

## When to reach for it

- Two sequences compared position by position: longest common subsequence, edit distance, interleaving, distinct subsequences. State: dp[i][j] about the prefixes a[:i] and b[:j].
- A grid walked right and down: unique paths, minimum path sum. State: dp[r][c] about reaching that cell.
- Items and a budget: coin change II, target sum, knapsack. State: dp[i][t] about the first i items making total t.
- A sequence with a small number of modes (holding stock, cooling down): a few 1-D arrays side by side is really a 2-D table with a tiny second dimension.

## The four steps, again

Last week's steps still apply. Two habits matter more now: draw the table with the empty prefix as row and column 0, and write which neighbours a cell reads (left, up, diagonal). That tells you the fill order and whether one row is enough.

## Grid: unique paths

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

## Two strings: longest common subsequence, traced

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

## Edit distance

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

## Items and a budget: counting combinations, not orders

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

## A few modes per day: stock with cooldown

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

## Memoised DFS on a grid: Longest Increasing Path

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

## Complexity to say out loud

- Two strings of lengths m and n: O(m * n) time; O(n) space with one or two rows.
- Items against a budget: O(items * budget).
- Memoised grid DFS: O(rows * cols), each cell computed once.

## Bugs that cost people the round

- Forgetting the empty-prefix row and column, so base cases end up inside the loop.
- Squeezing to one row when a cell reads the diagonal, which gets overwritten.
- Loop order in counting problems: coins outside counts combinations; amounts outside counts orders.
- 0/1 items looped upwards, which lets an item be used twice.

## Order to solve this week

Unique Paths, Longest Common Subsequence, Best Time to Buy and Sell Stock with Cooldown, Coin Change II, Target Sum, Interleaving String, Edit Distance, Longest Increasing Path in a Matrix. Stretch: Distinct Subsequences, Burst Balloons, Regular Expression Matching.
