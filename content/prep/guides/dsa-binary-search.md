---
id: dsa-binary-search
title: "Binary search, on Thali's order log and the Diwali backlog"
track: dsa
kind: primer
format: lesson
patternId: binary-search
minutes: 50
summary: "Keep a range where the answer must be and halve it every step. One template, the first True, covers sorted lookups, rotated arrays and binary search on the answer. Learned by finding orders in Thali's log and sizing kitchens for a Diwali backlog."
sources:
  - { title: "Python docs, bisect: array bisection algorithm", url: "https://docs.python.org/3/library/bisect.html" }
  - { title: "Jon Bentley, Programming Pearls (2nd ed.), column 4: writing correct programs" }
  - { title: "LeetCode 875, Koko Eating Bananas", url: "https://leetcode.com/problems/koko-eating-bananas/" }
  - { title: "Thali, its order log and its numbers are a made-up app used as a running example" }
lastVerified: 2026-12-21
---

## Before you start

You need loops, integer division `//` and a function passed as an argument (a `lambda`). The recursion page is not needed here. This lesson takes about 50 minutes with the exercises.

## The situation: two million orders, one question

Thali keeps a log of every order from the last month, sorted by the time it was placed: about 2 million entries, each a timestamp in seconds. Support agents ask the log questions all day: "Show me the first order placed after 19:00 on the 14th." The order list is sorted, and nobody adds to the past.

:::think
Before reading on: how would you find the first order at or after a given time if you had a printed list of 2 million times, sorted? How many entries would you look at? (Think of a phone book.)
:::

## The obvious fix, and why it hurts

Scan from the start until you reach a time at or after the target:

```python
def first_at_or_after_slow(times: list[int], t: int) -> int:
    for i, x in enumerate(times):
        if x >= t:
            return i
    return len(times)                    # none: one past the end

log = [10, 20, 20, 35, 50, 80]
assert first_at_or_after_slow(log, 20) == 1
assert first_at_or_after_slow(log, 36) == 4
assert first_at_or_after_slow(log, 99) == 6
```

For an order late in the month that reads up to 2 million entries per question. The scan ignores the one thing we know: the list is sorted. Opening a phone book in the middle tells you which half your name is in; you throw away half the book with one look.

## The idea: keep a range where the answer must be

Look at the list through the question "is this time at or after t?":

| index | 0 | 1 | 2 | 3 | 4 | 5 |
| --- | --- | --- | --- | --- | --- | --- |
| time | 10 | 20 | 20 | 35 | 50 | 80 |
| at or after 36? | False | False | False | False | True | True |

Because the list is sorted, the answers are all False and then all True. They switch exactly once. We want the **first True**.

Keep a range `[lo, hi)` that is sure to contain the first True. Look at the middle:

- If the middle is True, the first True is the middle or something to its left: keep `[lo, mid]`, by setting `hi = mid`.
- If the middle is False, the first True is to its right: set `lo = mid + 1`.

Each look halves the range. 2 million entries need at most 21 looks, because 2²¹ is about 2.1 million.

```python
def first_true(lo: int, hi: int, ok) -> int:
    """Smallest x in [lo, hi] with ok(x) True; hi + 1 if none. ok must be False...False True...True."""
    hi += 1                          # work on the half-open range [lo, hi)
    while lo < hi:
        mid = (lo + hi) // 2         # lo <= mid < hi, so the range always shrinks
        if ok(mid):
            hi = mid                 # mid may be the answer: keep it
        else:
            lo = mid + 1             # mid is not: drop it and everything left of it
    return lo

def first_at_or_after(times: list[int], t: int) -> int:
    return first_true(0, len(times) - 1, lambda i: times[i] >= t)

assert first_at_or_after(log, 20) == 1
assert first_at_or_after(log, 36) == 4
assert first_at_or_after(log, 99) == 6      # none: one past the end
assert first_at_or_after([], 5) == 0
```

The rule that keeps this correct is called the **loop invariant**: a statement that is true before the loop, stays true after every step, and gives the answer at the end. Here it is "the first True is inside `[lo, hi)`, or there is none and it is `hi`". When the range is empty (`lo == hi`), the invariant says the answer is `lo`.

### Watch it run

Find the first time at or after 36 in `[10, 20, 20, 35, 50, 80]`:

| lo | hi | mid | times[mid] | ≥ 36? | new range |
| --- | --- | --- | --- | --- | --- |
| 0 | 6 | 3 | 35 | False | [4, 6) |
| 4 | 6 | 5 | 80 | True | [4, 5) |
| 4 | 5 | 4 | 50 | True | [4, 4) |

Three looks; the answer is 4.

### Prove it is faster

```python
looks = 0

def counted(times, t):  # first_true, counting how often it looks
    def ok(i):
        global looks
        looks += 1
        return times[i] >= t
    return first_true(0, len(times) - 1, ok)

big = range(0, 4_000_000, 2)                # 2,000,000 sorted even timestamps (a range indexes like a list)
assert counted(big, 3_999_999) == 2_000_000   # none at or after: one past the end
assert looks <= 21
```

At most 21 looks against up to 2 million for the scan. (A Python `range` supports `len` and indexing without building the list, which keeps the example quick.)

:::qa
? Why `hi += 1` and a half-open range?
So that "none found" has a place to land: one past the end. With `[lo, hi)` the loop stops at `lo == hi`, and there is exactly one comparison to get right.
? Why not `while lo <= hi` with three branches (less, equal, greater)?
That works for "find this exact value" but not for "first value that passes a test", which is what most interview questions really ask. One template for both means one shape to practise. Mixing styles in the room is how off-by-one bugs happen.
? Can `(lo + hi) // 2` overflow?
Not in Python, whose integers grow as needed. In Java or C++ it can, so they write `lo + (hi - lo) / 2`. Saying this out loud shows you know both.
? Should I just use `bisect_left`?
For a plain sorted list, yes: `bisect_left(times, t)` is exactly `first_at_or_after`. Say what it returns. Write the loop yourself when the test is anything other than "value at least t".
? What if `ok` is True, True, False, False instead?
Flip it: search for the first index where `not ok` is True, or rephrase the question so the True values come last.
:::

## The change request: the Diwali backlog

On Diwali evening a cloud-kitchen hub in Pune has piles of pending orders, one pile per brand: `[30, 11, 23, 4, 20]` orders. The hub has `h = 6` hours before the rush ends. A line cook works on one pile at a time and cooks `k` orders an hour; if a pile has fewer than `k` left, the rest of that hour is idle. Operations want **the smallest k** that clears every pile within h hours, because every extra order per hour means another cook to pay.

This is LeetCode's Koko Eating Bananas wearing an apron.

:::think
There is no sorted list here. What could you binary search over? Write down the smallest and largest speeds that make sense, and say why "if speed k works, k + 1 also works".
:::

## The idea, part two: search over answers

Line up every possible speed and ask the same kind of question: "can the hub finish at speed k?"

| k | 1 | ... | 22 | 23 | 24 | ... | 30 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| hours needed | 88 | ... | 7 | 6 | 6 | ... | 5 |
| ≤ 6 hours? | False | ... | False | True | True | ... | True |

Going faster never takes longer, so the answers switch from False to True exactly once. That is the same picture as the sorted log. We want the first True. The range of speeds is 1 (the slowest that makes sense) to `max(piles)` (at that speed every pile takes one hour; going faster cannot help).

Testing one speed means adding up the hours: a pile `p` at speed `k` takes `ceil(p / k)` hours, written `(p + k - 1) // k` to stay in whole numbers.

```python
def min_speed(piles: list[int], h: int) -> int:
    def ok(k: int) -> bool:
        return sum((p + k - 1) // k for p in piles) <= h
    return first_true(1, max(piles), ok)

assert min_speed([30, 11, 23, 4, 20], 6) == 23
assert min_speed([30, 11, 23, 4, 20], 5) == 30
assert min_speed([3, 6, 7, 11], 8) == 4
```

Each test costs O(n) for n piles, and there are about log₂(max pile) tests, so the whole thing is O(n log m). Trying every speed from 1 upward would be O(n × m).

This is called **binary search on the answer**. Its signal in a problem statement: "the minimum (or maximum) value such that something is possible", with a value range up to about 10⁹, and a check you can write in O(n). Capacity To Ship Packages, Split Array Largest Sum and Minimum Days to Make Bouquets are the same idea.

## A twist: the log was rotated

One more support question. A bug in an export rotated a sorted log: it starts in the middle of the day and wraps around, like `[40, 50, 60, 70, 10, 20, 30]`. Where is the earliest time?

Compare each entry with the **last** one: entries before the wrap are bigger than `times[-1]`, entries from the earliest time onward are not. So "`times[i] <= times[-1]`" is False, False, ..., True, True again, and the first True is the earliest time.

```python
def earliest(times: list[int]) -> int:
    return times[first_true(0, len(times) - 1, lambda i: times[i] <= times[-1])]

assert earliest([40, 50, 60, 70, 10, 20, 30]) == 10
assert earliest([10, 20, 30]) == 10          # not rotated: everything passes
assert earliest([2, 1]) == 1
```

Most binary search problems are this: find a yes/no question whose answers switch once, then reuse `first_true`.

## When not to use it

- The data is not sorted and you only ask once: a single O(n) scan beats sorting (O(n log n)) plus a search.
- The test is not monotonic. "Works at speed 5, fails at 6, works at 7" cannot be halved. Always say why "works at k" means "works at every bigger k" before coding.
- Data that changes constantly with inserts in the middle: a sorted Python list makes each insert O(n). Use a heap, a balanced tree or a database index instead.
- Very small inputs (a few dozen items): a scan is simpler and just as fast.

## Try it

:::exercise Which half?
In `[10, 20, 20, 35, 50, 80]` you search for the first time at or after 20. Write out each step (`lo`, `hi`, `mid`, and the test) like the table above. Which index do you land on, and why not index 2?
--- answer
Start `[0, 6)`: mid 3 is 35, True, so `[0, 3)`. mid 1 is 20, True, so `[0, 1)`. mid 0 is 10, False, so `[1, 1)`. The answer is 1. Index 2 also holds 20, but the template finds the **first** True, and the True at index 1 keeps `hi` from moving past it.
:::

:::exercise Size the delivery vans
Thali's grocery arm loads parcels onto one van in the order they are listed, a day's trip at a time; a trip takes parcels from the front of the list until the next one would exceed the van's capacity. Finish `min_capacity`: the smallest van capacity (in kg) that delivers every parcel within `days` trips. Every parcel must fit on its own, so the capacity is at least the heaviest parcel.
--- starter python
```python
def min_capacity(weights: list[int], days: int) -> int:
    ...   # your code
```
--- examples
```python
def test_ten_parcels_in_five_days():
    """The classic example: 15 kg is the smallest that works"""
    assert min_capacity([1, 2, 3, 4, 5, 6, 7, 8, 9, 10], 5) == 15

def test_one_day_takes_everything():
    """One trip must carry the whole list"""
    assert min_capacity([3, 2, 2, 4, 1, 4], 1) == 16
```
--- tests
```python
def test_enough_days_for_one_parcel_each():
    """With a day per parcel, the heaviest parcel decides"""
    assert min_capacity([3, 2, 2, 4, 1, 4], 6) == 4

def test_three_days():
    """A middle case"""
    assert min_capacity([3, 2, 2, 4, 1, 4], 3) == 6

def test_single_parcel():
    """One parcel, one day"""
    assert min_capacity([7], 1) == 7

def test_large_weights_stay_fast():
    """10,000 parcels of up to 500 kg: needs O(n log range), not a scan over every capacity"""
    weights = [(i * 37) % 500 + 1 for i in range(10_000)]
    cap = min_capacity(weights, 20)
    def trips(c):
        n, load = 1, 0
        for w in weights:
            if load + w > c:
                n, load = n + 1, 0
            load += w
        return n
    assert trips(cap) <= 20 and trips(cap - 1) > 20
```
--- hint
The test is "can it be done in at most `days` trips with capacity c?". Walk the parcels once, starting a new trip when the next parcel would not fit.
--- hint
The range is `max(weights)` (each parcel must fit) to `sum(weights)` (one trip carries everything). Use `first_true` from the lesson.
--- answer
```python
def min_capacity(weights: list[int], days: int) -> int:
    def ok(cap: int) -> bool:
        trips, load = 1, 0
        for w in weights:
            if load + w > cap:
                trips, load = trips + 1, 0
            load += w
        return trips <= days
    return first_true(max(weights), sum(weights), ok)
```
:::

## Your toolbox

Added in this lesson:

- Turn the question into a yes/no test whose answers switch once (False then True), then find the first True with one template.
- Keep `[lo, hi)`: `hi = mid` when the test passes, `lo = mid + 1` when it fails. It always ends, with the answer at `lo`.
- Binary search on the answer: "smallest value such that it is possible" plus an O(n) check means O(n log range).
- Rotated sorted input: compare with the last element to get a clean False/True split.
- Before coding, say why the test is monotonic and what the range of candidates is.

## Interview notes

### What to say out loud

1. "The input is sorted (or the answer is a number I can test), so I can halve the search space each step: O(log n)."
2. "I'll phrase it as: find the first index (or value) where `ok` is True. `ok` is False, False, ..., True, True, so the first True is the answer."
3. For the answer variant: "If speed k works, every faster speed works too, so the test is monotonic. The answer lies between 1 and max(piles)."
4. "Loop while lo < hi; if ok(mid), hi = mid, else lo = mid + 1. It always shrinks, so it ends with lo == hi."
5. "O(log n) for a lookup; O(n log range) when each test costs O(n). O(1) memory."

### When to reach for it

- The input is sorted (or sorted and then rotated) and you need a position, a first or last match, or a value.
- The question asks for the smallest or largest value that works ("minimum speed", "least capacity", "smallest divisor"), and you can check one candidate in O(n). The check is a yes or no that flips once as the candidate grows. That is binary search on the answer.
- n is up to 10^5 or more and an O(n^2) scan is too slow, but O(n log n) fits.

### One template for everything: the first True

Almost every binary search question becomes this: over a range of candidates `lo..hi`, a test `ok(x)` is False, False, ..., False, True, True, ... True. Find the first True.

```python
def first_true(lo: int, hi: int, ok) -> int:
    """Smallest x in [lo, hi] with ok(x) True; hi + 1 if there is none. ok must be False...False True...True."""
    hi += 1                         # search the half-open range [lo, hi)
    while lo < hi:
        mid = (lo + hi) // 2        # lo <= mid < hi, so the range always shrinks
        if ok(mid):
            hi = mid                # mid might be the answer: keep it
        else:
            lo = mid + 1            # mid is not: drop it
    return lo

assert first_true(0, 9, lambda x: x >= 7) == 7
assert first_true(0, 9, lambda x: x >= 100) == 10   # none: one past the end
assert first_true(0, 9, lambda x: True) == 0
```

Why this shape and not `while lo <= hi` with three branches: there is only one comparison to get right, the loop always ends with `lo == hi`, and "not found" falls out as `hi + 1`. Pick one template and use it every time; mixing two styles is how off-by-one bugs happen in the room.

In Python, `(lo + hi) // 2` cannot overflow. Say that out loud if the interviewer knows Java or C++, where `lo + (hi - lo) / 2` is the safe form.

### Classic search with the template

Find a target's index in a sorted list, or -1. The test is "is `nums[i]` at least the target", which is False then True.

```python
from bisect import bisect_left

def search(nums: list[int], target: int) -> int:
    i = first_true(0, len(nums) - 1, lambda i: nums[i] >= target)
    return i if i < len(nums) and nums[i] == target else -1

assert search([-1, 0, 3, 5, 9, 12], 9) == 4
assert search([-1, 0, 3, 5, 9, 12], 2) == -1
assert search([], 5) == -1
# bisect_left is the same idea in the standard library: first index with nums[i] >= target
assert bisect_left([-1, 0, 3, 5, 9, 12], 9) == 4
```

`bisect_left` and `bisect_right` are fine to use in an interview for plain sorted lists; say what they return. Write the loop yourself when the test is anything other than a plain comparison.

### Traced example 2: rotated sorted array (find the minimum)

nums = [4, 5, 6, 7, 0, 1, 2]. Compare each element with the last one: elements before the rotation point are bigger than `nums[-1]`, elements from the minimum on are not. So "nums[i] <= nums[-1]" is False, False, False, False, True, True, True, and the first True is the minimum.

```python
def find_min(nums: list[int]) -> int:
    return nums[first_true(0, len(nums) - 1, lambda i: nums[i] <= nums[-1])]

assert find_min([4, 5, 6, 7, 0, 1, 2]) == 0
assert find_min([3, 4, 5, 1, 2]) == 1
assert find_min([11, 13, 15, 17]) == 11      # not rotated: every element passes
assert find_min([2, 1]) == 1
```

To search for a target in a rotated array, find the minimum's index first, then run the classic search on the half that can hold the target. Two clean searches are easier to get right under pressure than one search with four cases.

### Complexity to say out loud

O(log n) steps for a search over n positions. On the answer: O(log(range) x cost of one test). Memory O(1).

### Bugs that cost people the round

- A loop that never ends: `lo = mid` with `mid = (lo + hi) // 2` gets stuck when `hi = lo + 1`. The template above never sets `lo = mid`.
- A test that is not monotonic. Before coding, say why "works at k" means "works at every bigger k".
- The wrong range on the answer: the smallest possible answer is often 1, not 0, and the largest is often `max(...)` or `sum(...)`.
- Floats for ceilings: `math.ceil(p / k)` is fine in Python 3, but `(p + k - 1) // k` stays exact for huge numbers.
- Returning `lo` without checking it is in range and actually equals the target.

### Order to solve this week

Binary Search, Search a 2D Matrix (treat it as one sorted list of rows x cols), Koko Eating Bananas, Find Minimum in Rotated Sorted Array, Search in Rotated Sorted Array. Stretch: Time Based Key-Value Store (bisect on timestamps), Median of Two Sorted Arrays.
