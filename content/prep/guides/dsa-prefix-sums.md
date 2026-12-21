---
id: dsa-prefix-sums
title: "Prefix sums"
track: dsa
kind: primer
patternId: prefix-sums
minutes: 30
summary: "Store running totals once, then any range sum is one subtraction. Add a hash map of totals seen so far and you can count subarrays with a given sum, negatives included."
sources:
  - { title: "Python docs, itertools.accumulate", url: "https://docs.python.org/3/library/itertools.html#itertools.accumulate" }
  - { title: "LeetCode 560, Subarray Sum Equals K", url: "https://leetcode.com/problems/subarray-sum-equals-k/" }
  - { title: "LeetCode 303, Range Sum Query - Immutable", url: "https://leetcode.com/problems/range-sum-query-immutable/" }
lastVerified: 2026-12-21
---

## When to reach for it

- Many questions about the sum of a range `nums[i..j]`, and the array does not change.
- "Count (or find the longest) subarray whose sum equals k, or is divisible by k", **and the numbers can be negative**.
- "Equal number of 0s and 1s": turn 0 into -1 and it becomes "subarray with sum 0".

The test against sliding window: a window needs "growing the window only makes the sum bigger". Negative numbers break that, because adding an element can make the sum smaller. When negatives are allowed, reach for prefix sums instead.

## The idea

`prefix[i]` is the sum of the first `i` numbers, with `prefix[0] = 0`. The sum of `nums[i..j]` (both ends included) is `prefix[j + 1] - prefix[i]`. Building the array is O(n); every query after that is O(1).

```python
from itertools import accumulate

def build_prefix(nums: list[int]) -> list[int]:
    return [0] + list(accumulate(nums))        # one extra slot so prefix[0] = 0

def range_sum(prefix: list[int], i: int, j: int) -> int:
    return prefix[j + 1] - prefix[i]           # sum of nums[i..j]

nums = [3, -1, 4, 1, 5]
p = build_prefix(nums)
assert p == [0, 3, 2, 6, 7, 12]
assert range_sum(p, 1, 3) == -1 + 4 + 1
assert range_sum(p, 0, 4) == sum(nums)
```

The leading 0 is not decoration: it is what makes "a range that starts at index 0" work without a special case.

## Template: prefix sum plus a hash map

To count subarrays summing to `k`: walking left to right with a running total `s`, a subarray ending here sums to `k` exactly when some earlier running total was `s - k`. Keep a count of every running total seen so far.

```python
from collections import defaultdict

def subarray_sum(nums: list[int], k: int) -> int:
    seen = defaultdict(int)
    seen[0] = 1                    # the empty prefix: lets a subarray start at index 0
    s = count = 0
    for x in nums:
        s += x
        count += seen[s - k]       # every earlier total that leaves exactly k
        seen[s] += 1               # record AFTER counting, so a subarray is never empty
    return count

assert subarray_sum([1, 1, 1], 2) == 2
assert subarray_sum([1, -1, 0], 0) == 3        # [1, -1], [0], [1, -1, 0]
assert subarray_sum([3, 4, 7, 2, -3, 1, 4, 2], 7) == 4
```

## Traced example: Subarray Sum Equals K

nums = [3, 4, 7, 2, -3, 1, 4, 2], k = 7.

| x | running s | s - k | times seen before | count | seen after |
| --- | --- | --- | --- | --- | --- |
| 3 | 3 | -4 | 0 | 0 | {0:1, 3:1} |
| 4 | 7 | 0 | 1 | 1 | + 7:1 |
| 7 | 14 | 7 | 1 | 2 | + 14:1 |
| 2 | 16 | 9 | 0 | 2 | + 16:1 |
| -3 | 13 | 6 | 0 | 2 | + 13:1 |
| 1 | 14 | 7 | 1 | 3 | 14 now 2 |
| 4 | 18 | 11 | 0 | 3 | + 18:1 |
| 2 | 20 | 13 | 1 | 4 | + 20:1 |

The four subarrays are [3, 4], [7], [7, 2, -3, 1] and [1, 4, 2]. A sliding window would miss [7, 2, -3, 1], because the -3 makes the sum go down.

## Variants with the same skeleton

What you store in the map changes; the walk does not.

```python
def longest_equal_zeros_ones(nums: list[int]) -> int:   # Contiguous Array
    first = {0: -1}                # running total -> FIRST index it appeared (longest needs the earliest)
    s = best = 0
    for i, x in enumerate(nums):
        s += 1 if x == 1 else -1
        if s in first:
            best = max(best, i - first[s])
        else:
            first[s] = i
    return best

def count_divisible(nums: list[int], k: int) -> int:     # Subarray Sums Divisible by K
    seen = {0: 1}
    s = count = 0
    for x in nums:
        s = (s + x) % k            # Python's % is never negative for k > 0, so no fix-up needed
        count += seen.get(s, 0)
        seen[s] = seen.get(s, 0) + 1
    return count

assert longest_equal_zeros_ones([0, 1, 1, 0, 1, 1, 1, 0]) == 4
assert count_divisible([4, 5, 0, -2, -3, 1], 5) == 7
```

In Java or C++ a negative number mod k is negative, so people add `k` before taking `% k`. In Python it is already in `0..k-1`: say that if the interviewer is a Java person.

## 2-D: sums of a rectangle

For a grid, `P[r][c]` is the sum of everything above and to the left. A rectangle's sum takes four lookups.

```python
def build_2d(grid: list[list[int]]) -> list[list[int]]:
    rows, cols = len(grid), len(grid[0])
    P = [[0] * (cols + 1) for _ in range(rows + 1)]
    for r in range(rows):
        for c in range(cols):
            P[r + 1][c + 1] = grid[r][c] + P[r][c + 1] + P[r + 1][c] - P[r][c]
    return P

def rect_sum(P, r1, c1, r2, c2) -> int:        # inclusive corners
    return P[r2 + 1][c2 + 1] - P[r1][c2 + 1] - P[r2 + 1][c1] + P[r1][c1]

g = [[3, 0, 1], [5, 6, 3], [1, 2, 0]]
P = build_2d(g)
assert rect_sum(P, 1, 1, 2, 2) == 6 + 3 + 2 + 0
assert rect_sum(P, 0, 0, 2, 2) == sum(map(sum, g))
```

The minus `P[r][c]` removes the corner that was added twice: inclusion and exclusion.

## Complexity to say out loud

O(n) time and O(n) extra memory for the map or the prefix array. Range queries are O(1) each after an O(n) build, against O(n) each for summing every time. If the array changes between queries, prefix sums stop working: that is when a Fenwick or segment tree comes in (Range Sum Query - Mutable, beyond this plan).

## Bugs that cost people the round

- Forgetting `seen[0] = 1` (or `first = {0: -1}`), so subarrays that start at index 0 are missed.
- Recording the running total before counting it, so an empty subarray counts when k is 0.
- For "longest", overwriting the first index with a later one.
- Reaching for a sliding window when the input has negatives.

## Order to solve this week

Range Sum Query - Immutable, then Subarray Sum Equals K. Stretch: Find Pivot Index, Contiguous Array, Subarray Sums Divisible by K, Range Sum Query 2D - Immutable.
