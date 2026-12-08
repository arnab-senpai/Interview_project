---
id: dsa-two-pointers
title: "Two pointers"
track: dsa
kind: primer
patternId: two-pointers
minutes: 25
summary: "On sorted input, or pairs from both ends: move the pointer that can only improve the answer."
sources:
  - { title: "Python docs, list.sort and sorted", url: "https://docs.python.org/3/howto/sorting.html" }
lastVerified: 2026-12-08
---

## When to reach for it

- The input is sorted, or sorting it does not break the question (you need values, not original positions).
- You compare or combine a pair: a sum, a difference, a palindrome check from both ends.
- You must work in place with O(1) extra memory.

The idea: with one pointer at each end, every comparison lets you throw away one candidate for good. That turns O(n²) pairs into O(n) steps.

## Template: opposite ends

```python
def pair_sum_sorted(nums: list[int], target: int) -> tuple[int, int] | None:
    lo, hi = 0, len(nums) - 1
    while lo < hi:
        s = nums[lo] + nums[hi]
        if s == target:
            return lo, hi
        if s < target:
            lo += 1          # need a bigger sum: only moving lo right can give one
        else:
            hi -= 1          # need a smaller sum: only moving hi left can give one
    return None
```

Why it is safe to move `lo` when the sum is too small: `nums[lo]` paired with the largest remaining value is still too small, so `nums[lo]` pairs with nothing. It can be dropped.

## Template: fixed outer loop plus two pointers (3Sum)

```python
def three_sum(nums: list[int]) -> list[list[int]]:
    nums.sort()
    out: list[list[int]] = []
    for i in range(len(nums) - 2):
        if i > 0 and nums[i] == nums[i - 1]:
            continue                        # skip a duplicate first value
        lo, hi = i + 1, len(nums) - 1
        while lo < hi:
            s = nums[i] + nums[lo] + nums[hi]
            if s < 0:
                lo += 1
            elif s > 0:
                hi -= 1
            else:
                out.append([nums[i], nums[lo], nums[hi]])
                lo += 1
                while lo < hi and nums[lo] == nums[lo - 1]:
                    lo += 1                 # skip duplicate second values
                hi -= 1
    return out
```

## Traced example 1: Valid Palindrome

s = "A man, a plan, a canal: Panama". Keep only letters and digits and lower-case them, and it reads "amanaplanacanalpanama", which is a palindrome.

Skip characters that are not letters or digits as you go, instead of building a new string, to keep O(1) memory:

```python
def is_palindrome(s: str) -> bool:
    lo, hi = 0, len(s) - 1
    while lo < hi:
        if not s[lo].isalnum():
            lo += 1
        elif not s[hi].isalnum():
            hi -= 1
        elif s[lo].lower() != s[hi].lower():
            return False
        else:
            lo, hi = lo + 1, hi - 1
    return True
```

## Traced example 2: Two Sum II

numbers = [2, 7, 11, 15], target = 9

| lo | hi | sum | action |
| --- | --- | --- | --- |
| 0 (2) | 3 (15) | 17 | too big, hi -= 1 |
| 0 (2) | 2 (11) | 13 | too big, hi -= 1 |
| 0 (2) | 1 (7) | 9 | found: return [1, 2] (the problem is 1-indexed) |

## Complexity to say out loud

- Opposite-end scan: O(n) time, O(1) memory.
- 3Sum: O(n log n) to sort plus O(n²) for the scans, so O(n²).

## Bugs that cost people the round

- `while lo <= hi` when a pair needs two different elements. Use `<`.
- Forgetting to skip duplicates in 3Sum, so the same triple appears twice.
- Sorting when the answer needs original indexes. Sort pairs of (value, index) instead, or use the hash map approach.
- Returning 0-indexed answers when the problem asks for 1-indexed ones.

## Order to solve this week

Valid Palindrome, Two Sum II, 3Sum. Stretch: Container With Most Water, Trapping Rain Water.
