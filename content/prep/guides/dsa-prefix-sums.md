---
id: dsa-prefix-sums
title: "Prefix sums, on Thali's order dashboard"
track: dsa
kind: primer
format: lesson
patternId: prefix-sums
minutes: 45
summary: "Store running totals once, then any range sum is one subtraction. Add a dict of totals seen so far and you can count stretches with a given sum, refunds and other negatives included. Learned on Thali's restaurant dashboard and wallet ledger."
sources:
  - { title: "Python docs, itertools.accumulate", url: "https://docs.python.org/3/library/itertools.html#itertools.accumulate" }
  - { title: "LeetCode 560, Subarray Sum Equals K", url: "https://leetcode.com/problems/subarray-sum-equals-k/" }
  - { title: "LeetCode 303, Range Sum Query - Immutable", url: "https://leetcode.com/problems/range-sum-query-immutable/" }
  - { title: "Thali, its dashboard and its numbers are a made-up app used as a running example" }
lastVerified: 2026-12-21
---

## Before you start

You need a Python `dict` and a `for` loop, nothing more. If "Python for interviews" from week 2 is still unread, read its toolbox block first. This lesson takes about 45 minutes with the exercises. Interview notes at the end are the short version to revise from.

## The situation: the dinner dashboard

Thali, the food-delivery app from the HLD lessons, gives every restaurant a dashboard. For each minute of the day it stores how many rupees of orders the restaurant took: `sales[0]` is 00:00 to 00:01, `sales[1439]` is 23:59. That is 1,440 numbers a day.

The owner of a busy biryani place in Mumbai keeps asking the same kind of question: "How much did we take between 19:15 and 21:40?" "And between 20:00 and 20:30?" The dashboard asks the server about 2,000 such questions a day per restaurant, and Thali has 50,000 restaurants.

:::think
Before reading on: write the simplest function that answers "sales between minute i and minute j". How many additions does one question cost in the worst case? And 2,000 questions?
:::

## The obvious fix, and why it hurts

The obvious answer adds up the range every time:

```python
def range_total_slow(sales: list[int], i: int, j: int) -> int:
    return sum(sales[i:j + 1])          # inclusive i..j

day = [0] * 1440
day[19 * 60 + 15] = 450                 # an order at 19:15 for 450 rupees
day[20 * 60 + 5] = 1200
assert range_total_slow(day, 19 * 60, 21 * 60) == 1650
```

It is correct, and for one question it is fine. But a question about "the whole evening" adds about 300 numbers, and a question about "the whole day" adds 1,440. With 2,000 questions a day that is up to 2.9 million additions per restaurant, for numbers that never change once the day is over. Every question re-adds the same minutes that the previous question already added.

In an interview the same thing appears as "n up to 10⁵ numbers and 10⁵ queries". Re-summing is then O(n) per query and O(n × q) = 10¹⁰ steps in total: far too slow.

## The idea: write down running totals once

Walk the day once and write down the total so far after each minute. Call it `prefix`, with one extra slot at the front holding 0:

- `prefix[0] = 0` (nothing sold before midnight)
- `prefix[1] = sales[0]`
- `prefix[2] = sales[0] + sales[1]`
- ...
- `prefix[t]` = everything sold in the first t minutes.

Now "sales from minute i to minute j" is "everything up to the end of minute j" minus "everything before minute i":

**sum of sales[i..j] = prefix[j + 1] − prefix[i]**

An analogy: a car's odometer. To know how far you drove between Pune and Lonavala, you do not re-drive the road; you subtract two odometer readings. `prefix` is the odometer of the sales.

```python
from itertools import accumulate

def build_prefix(nums: list[int]) -> list[int]:
    return [0] + list(accumulate(nums))     # prefix[t] = sum of the first t numbers

def range_total(prefix: list[int], i: int, j: int) -> int:
    return prefix[j + 1] - prefix[i]        # sum of nums[i..j], both ends included

sales = [3, 0, 4, 1, 5]
p = build_prefix(sales)
assert p == [0, 3, 3, 7, 8, 13]
assert range_total(p, 1, 3) == 0 + 4 + 1
assert range_total(p, 0, 4) == sum(sales)
assert range_total(p, 2, 2) == 4            # a single minute
```

Building `prefix` costs one pass, O(n). Each question is now two lookups and one subtraction, O(1), whatever the range. For the dashboard: 1,440 additions once, then 2,000 subtractions, instead of up to 2.9 million additions.

### Why the extra 0 at the front

Without it, a range that starts at minute 0 needs a special case ("if i == 0 return prefix[j]"). The 0 is the reading of the odometer before the trip started. Interviewers watch for that special case; the leading 0 makes it disappear.

## The change request: refunds and the wallet ledger

A week later the payments team comes with a different problem. Every customer has a Thali wallet. Its ledger is a list of changes: `+500` for a top-up, `-180` for an order, `+180` back for a refund. Fraud checks want to know:

"How many unbroken stretches of a customer's ledger add up to exactly k rupees?"

A stretch is a contiguous part of the list, like `ledger[3..7]`. This is LeetCode's Subarray Sum Equals K.

:::think
Last week you met the sliding window: grow the right edge, shrink the left while the window breaks the rule. Try it here on the ledger [+500, -180, +180, -500] with k = 0. What goes wrong when you decide whether to shrink?
:::

The sliding window relies on one promise: making the window bigger only makes the sum bigger. Ledger entries can be negative, so that promise is broken. A window whose sum is too large might come back down to k if you grow it further, so you cannot know when to shrink. With negatives allowed, the window is the wrong tool.

## The idea, part two: look back with a dict

Walk the ledger and keep the running total `s`. A stretch that **ends here** sums to k exactly when, at some earlier point, the running total was `s − k`. The stretch is everything between that point and here, and the odometer rule says its sum is `s − (s − k) = k`.

So at each step ask one question: "How many times have I seen the running total `s − k` before?" A dict that counts every running total seen so far answers it in O(1).

Step by step:

1. Start with `seen = {0: 1}`: before anything, the running total 0 has been seen once (the leading 0 again).
2. For each entry, add it to `s`.
3. Add `seen[s − k]` to the count: each earlier time the total was `s − k` starts one stretch that ends here.
4. Only then record `s` in `seen`, so a stretch can never be empty.

```python
from collections import defaultdict

def count_stretches(ledger: list[int], k: int) -> int:
    seen = defaultdict(int)
    seen[0] = 1                    # the empty prefix
    s = count = 0
    for x in ledger:
        s += x
        count += seen[s - k]       # earlier totals that leave exactly k
        seen[s] += 1               # record after counting
    return count

assert count_stretches([500, -180, 180, -500], 0) == 2   # [-180, 180] and the whole ledger
assert count_stretches([1, 1, 1], 2) == 2
```

### Watch it run

Ledger [3, 4, 7, 2, -3, 1, 4, 2], k = 7. The table is the whole algorithm: one pass, one dict lookup per step.

| entry | running s | looking for s − 7 | seen before | count |
| --- | --- | --- | --- | --- |
| 3 | 3 | -4 | 0 | 0 |
| 4 | 7 | 0 | 1 (the empty start) | 1 |
| 7 | 14 | 7 | 1 | 2 |
| 2 | 16 | 9 | 0 | 2 |
| -3 | 13 | 6 | 0 | 2 |
| 1 | 14 | 7 | 1 | 3 |
| 4 | 18 | 11 | 0 | 3 |
| 2 | 20 | 13 | 1 | 4 |

The four stretches are [3, 4], [7], [7, 2, -3, 1] and [1, 4, 2]. The third one is the one a sliding window misses: the -3 pulls the sum down in the middle.

```python
assert count_stretches([3, 4, 7, 2, -3, 1, 4, 2], 7) == 4
```

### Prove it is faster

The brute force tries every start and every end: about n²/2 stretches. Count the steps both ways on a ledger of 1,000 entries:

```python
def count_brute(ledger: list[int], k: int) -> tuple[int, int]:
    count = steps = 0
    for i in range(len(ledger)):
        s = 0
        for j in range(i, len(ledger)):
            s += ledger[j]
            steps += 1
            if s == k:
                count += 1
    return count, steps

import random
rng = random.Random(7)
ledger = [rng.choice([500, -180, 180, -250, 250, 100]) for _ in range(1000)]
slow_count, slow_steps = count_brute(ledger, 250)
assert slow_count == count_stretches(ledger, 250)
assert slow_steps == 1000 * 1001 // 2        # 500,500 steps, against 1,000 for the dict version
```

Half a million steps against a thousand. At 10⁵ entries the brute force needs 5 × 10⁹ steps, which is minutes in Python; the dict version still needs 10⁵.

## Variants: change what the dict remembers

The walk never changes. What you store in the dict, and what you look up, does.

- **Count stretches** (sum equals k): store how many times each total was seen.
- **Longest stretch** (sum equals k): store the **first** index where each total appeared, and never overwrite it; the earliest start gives the longest stretch.
- **Equal 0s and 1s** (Contiguous Array): count 0 as -1, then it is "longest stretch with sum 0".
- **Divisible by k**: store totals modulo k. Two totals with the same remainder enclose a stretch divisible by k.

```python
def longest_balanced(bits: list[int]) -> int:      # Contiguous Array
    first = {0: -1}                    # total -> first index it appeared
    s = best = 0
    for i, b in enumerate(bits):
        s += 1 if b == 1 else -1
        if s in first:
            best = max(best, i - first[s])
        else:
            first[s] = i               # keep the earliest, for the longest stretch
    return best

assert longest_balanced([0, 1, 1, 0, 1, 1, 1, 0]) == 4
assert longest_balanced([1, 1, 1]) == 0
```

:::qa
? Why `seen[0] = 1` and not an empty dict?
A stretch that starts at the very first entry has nothing before it, so the earlier total it needs is the total of "nothing", which is 0. Without that entry, [3, 4] in the table above would not be counted.
? Why record `s` after counting and not before?
If you record first, then when k is 0 the current total finds itself and counts an empty stretch. Counting first means every stretch found has at least one entry.
? Can I use prefix sums when the array changes?
Not cheaply: one change shifts every running total after it, which is O(n) per update. If updates and queries mix, use a Fenwick tree or a segment tree (Range Sum Query - Mutable), which is beyond this plan.
? Is the prefix array the same as `itertools.accumulate`?
Almost: `accumulate` gives the totals without the leading 0. Put the 0 in front yourself, as `build_prefix` does.
? When the numbers are all positive, which pattern should I use?
For "longest or shortest stretch with sum at most or at least k", a sliding window, which needs O(1) memory. For "count stretches with sum exactly k", the dict still works and is just as fast; both are fine to say.
:::

## When not to use it

- The array changes between questions: use a Fenwick or segment tree.
- One question only: just sum the range. Building the prefix array is wasted work.
- "Longest stretch with sum at most k" and every number is positive: a sliding window is simpler and needs no dict.
- The question is about a product or a maximum, not a sum: running totals do not subtract for those (a running maximum cannot be "un-maxed").

## Try it

:::exercise Trace the dashboard by hand
sales = [2, 0, 5, 1, 3]. Write out `prefix`, then answer "sales from minute 1 to minute 3" with one subtraction. Which two entries of `prefix` did you use, and why is the second index 1 and not 0?
--- answer
`prefix = [0, 2, 2, 7, 8, 11]`. Minutes 1 to 3 are `prefix[4] - prefix[1] = 8 - 2 = 6`, which is 0 + 5 + 1. The second index is `i` = 1, because `prefix[1]` is everything **before** minute 1 (just minute 0), and that is what has to be taken away.
:::

:::exercise Count balanced stretches in the wallet ledger
Fraud checks flag a customer when money goes in and straight back out. Finish `count_zero_stretches`: return how many contiguous stretches of `ledger` add up to exactly 0. Aim for O(n).
--- starter python
```python
def count_zero_stretches(ledger: list[int]) -> int:
    ...   # your code
```
--- examples
```python
def test_top_up_then_spend():
    """A top-up spent in full is one stretch"""
    assert count_zero_stretches([500, -500]) == 1

def test_refund_in_the_middle():
    """An order and its refund inside a longer ledger"""
    assert count_zero_stretches([500, -180, 180, -500]) == 2
```
--- tests
```python
def test_empty_ledger():
    """No entries, no stretches"""
    assert count_zero_stretches([]) == 0

def test_zero_entries_count_alone():
    """A single 0 entry is a stretch on its own"""
    assert count_zero_stretches([0, 0]) == 3

def test_no_balanced_stretch():
    """All positive: nothing balances"""
    assert count_zero_stretches([100, 200, 300]) == 0

def test_matches_brute_force_on_a_long_ledger():
    """Same answer as trying every stretch, on 150 random entries"""
    import random
    rng = random.Random(3)
    ledger = [rng.choice([-2, -1, 0, 1, 2]) for _ in range(150)]
    brute = sum(1 for i in range(len(ledger)) for j in range(i, len(ledger)) if sum(ledger[i:j + 1]) == 0)
    assert count_zero_stretches(ledger) == brute
```
--- hint
It is `count_stretches` with k = 0. You are looking for an earlier running total equal to the current one.
--- hint
Start the dict with `{0: 1}`, count before you record.
--- answer
```python
def count_zero_stretches(ledger: list[int]) -> int:
    seen = {0: 1}
    s = count = 0
    for x in ledger:
        s += x
        count += seen.get(s, 0)
        seen[s] = seen.get(s, 0) + 1
    return count
```
:::

## Your toolbox

Added in this lesson:

- Many range-sum questions on data that does not change: build running totals with a leading 0, then each answer is `prefix[j + 1] - prefix[i]`.
- Count or find stretches with sum k, negatives allowed: one pass with a running total and a dict of totals seen; look up `s - k`, then record `s`.
- Change what the dict stores for the variant: counts for "how many", first index for "longest", remainders for "divisible by k".
- Negatives in the input are the signal to drop the sliding window and reach for prefix sums.

## Interview notes

### What to say out loud

1. "Many range-sum queries on an array that does not change, so I'll precompute running totals: O(n) once, then O(1) per query."
2. For counting: "A subarray ending at j sums to k exactly when some earlier running total equals the current total minus k. I'll keep a count of every running total seen so far."
3. "The numbers can be negative, so a sliding window does not work: adding an element can make the sum smaller."
4. "I start the map with total 0 seen once, so subarrays that start at index 0 count."
5. "O(n) time, O(n) extra space for the map."

### When to reach for it

- Many questions about the sum of a range `nums[i..j]`, and the array does not change.
- "Count (or find the longest) subarray whose sum equals k, or is divisible by k", **and the numbers can be negative**.
- "Equal number of 0s and 1s": turn 0 into -1 and it becomes "subarray with sum 0".

The test against sliding window: a window needs "growing the window only makes the sum bigger". Negative numbers break that, because adding an element can make the sum smaller. When negatives are allowed, reach for prefix sums instead.

### The idea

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

### Template: prefix sum plus a hash map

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

### Variants with the same skeleton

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

### 2-D: sums of a rectangle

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

### Complexity to say out loud

O(n) time and O(n) extra memory for the map or the prefix array. Range queries are O(1) each after an O(n) build, against O(n) each for summing every time. If the array changes between queries, prefix sums stop working: that is when a Fenwick or segment tree comes in (Range Sum Query - Mutable, beyond this plan).

### Bugs that cost people the round

- Forgetting `seen[0] = 1` (or `first = {0: -1}`), so subarrays that start at index 0 are missed.
- Recording the running total before counting it, so an empty subarray counts when k is 0.
- For "longest", overwriting the first index with a later one.
- Reaching for a sliding window when the input has negatives.

### Order to solve this week

Range Sum Query - Immutable, then Subarray Sum Equals K. Stretch: Find Pivot Index, Contiguous Array, Subarray Sums Divisible by K, Range Sum Query 2D - Immutable.
