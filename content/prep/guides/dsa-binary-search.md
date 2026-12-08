---
id: dsa-binary-search
title: "Binary search"
track: dsa
kind: primer
patternId: binary-search
minutes: 35
summary: "Sorted input, or an answer you can test with yes or no: keep a range where the answer must be, and halve it every step."
sources:
  - { title: "Python docs, bisect: array bisection algorithm", url: "https://docs.python.org/3/library/bisect.html" }
  - { title: "Jon Bentley, Programming Pearls (2nd ed.), column 4: writing correct programs" }
lastVerified: 2026-12-08
---

## When to reach for it

- The input is sorted (or sorted and then rotated) and you need a position, a first or last match, or a value.
- The question asks for the smallest or largest value that works ("minimum speed", "least capacity", "smallest divisor"), and you can check one candidate in O(n). The check is a yes or no that flips once as the candidate grows. That is binary search on the answer.
- n is up to 10^5 or more and an O(n^2) scan is too slow, but O(n log n) fits.

## One template for everything: the first True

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

## Classic search with the template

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

## Traced example 1: binary search on the answer (Koko Eating Bananas)

piles = [3, 6, 7, 11], h = 8. At speed k, a pile p takes ceil(p / k) hours. The test "can she finish within h hours at speed k?" is False for small k and True from some k on. Candidates run from 1 to max(piles) = 11.

```python
def min_eating_speed(piles: list[int], h: int) -> int:
    def ok(k: int) -> bool:
        return sum((p + k - 1) // k for p in piles) <= h   # ceil without floats
    return first_true(1, max(piles), ok)

assert min_eating_speed([3, 6, 7, 11], 8) == 4
assert min_eating_speed([30, 11, 23, 4, 20], 5) == 30
assert min_eating_speed([30, 11, 23, 4, 20], 6) == 23
```

| lo | hi (open) | mid | hours at mid | ok(mid) | next range |
| --- | --- | --- | --- | --- | --- |
| 1 | 12 | 6 | 1+1+2+2 = 6 | True | [1, 6) |
| 1 | 6 | 3 | 1+2+3+4 = 10 | False | [4, 6) |
| 4 | 6 | 5 | 1+2+2+3 = 8 | True | [4, 5) |
| 4 | 5 | 4 | 1+2+2+3 = 8 | True | [4, 4) |

The range is empty at lo = 4: the answer is 4. Time is O(n log m) where m is the largest pile.

## Traced example 2: rotated sorted array (find the minimum)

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

## Complexity to say out loud

O(log n) steps for a search over n positions. On the answer: O(log(range) x cost of one test). Memory O(1).

## Bugs that cost people the round

- A loop that never ends: `lo = mid` with `mid = (lo + hi) // 2` gets stuck when `hi = lo + 1`. The template above never sets `lo = mid`.
- A test that is not monotonic. Before coding, say why "works at k" means "works at every bigger k".
- The wrong range on the answer: the smallest possible answer is often 1, not 0, and the largest is often `max(...)` or `sum(...)`.
- Floats for ceilings: `math.ceil(p / k)` is fine in Python 3, but `(p + k - 1) // k` stays exact for huge numbers.
- Returning `lo` without checking it is in range and actually equals the target.

## Order to solve this week

Binary Search, Search a 2D Matrix (treat it as one sorted list of rows x cols), Koko Eating Bananas, Find Minimum in Rotated Sorted Array, Search in Rotated Sorted Array. Stretch: Time Based Key-Value Store (bisect on timestamps), Median of Two Sorted Arrays.
