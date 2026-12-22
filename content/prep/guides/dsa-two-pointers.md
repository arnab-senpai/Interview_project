---
id: dsa-two-pointers
title: "Two pointers, on Thali's sorted menu"
track: dsa
kind: primer
format: lesson
patternId: two-pointers
minutes: 40
summary: "On sorted input, or pairs from both ends: move the pointer that can only improve the answer, and drop one candidate for good with every step. Learned on a price-sorted menu, cleaning cancelled orders out of a list in place and three-dish combos."
sources:
  - { title: "Python docs, list.sort and sorted", url: "https://docs.python.org/3/howto/sorting.html" }
  - { title: "Thali, its menus and its numbers are a made-up app used as a running example" }
lastVerified: 2026-12-22
---

## Before you start

You need the arrays and hashing lesson from this week (the voucher pair with a dict) and `sorted`. About 40 minutes with the exercises.

## The situation: the voucher pair, on a sorted menu, with no extra memory

The voucher from the hashing lesson is back: two dishes for exactly ₹500. This time the restaurant's menu already comes **sorted by price**, and the check runs on the restaurant's cheap tablet, so the team asks for **no extra memory**: no dict of every price.

`menu = [120, 180, 220, 260, 280, 340]`, target 500.

:::think
Before reading on: look at the cheapest dish (120) and the most expensive (340). Their sum is 460, too small. Is there **any** dish that 120 could pair with to make 500? What can you conclude about 120, and what do you do next?
:::

## The obvious fix, and why it hurts

Try every pair:

```python
def voucher_pair_slow(menu: list[int], target: int) -> tuple[int, int] | None:
    for i in range(len(menu)):
        for j in range(i + 1, len(menu)):
            if menu[i] + menu[j] == target:
                return i, j
    return None

menu = [120, 180, 220, 260, 280, 340]
assert voucher_pair_slow(menu, 500) == (2, 4)
```

O(n²) time. The dict version from the hashing lesson is O(n) time but O(n) memory. Neither uses the fact that the menu is sorted.

## The idea: squeeze from both ends

Put one pointer on the cheapest dish (`lo`) and one on the most expensive (`hi`):

- sum too small: `menu[lo]` is too cheap even with the priciest dish left, so it pairs with nothing. Drop it: `lo += 1`.
- sum too big: `menu[hi]` is too pricey even with the cheapest left. Drop it: `hi -= 1`.
- equal: found.

Every step throws one dish away for good, so at most n steps: O(n) time, O(1) memory.

An analogy: two friends start at opposite ends of a shelf sorted by price, each holding one item. If their total is short, the one at the cheap end steps up to a pricier item; if it's over, the one at the pricey end steps down.

```python
def voucher_pair(menu: list[int], target: int) -> tuple[int, int] | None:
    lo, hi = 0, len(menu) - 1
    while lo < hi:                       # two different dishes: <, not <=
        total = menu[lo] + menu[hi]
        if total == target:
            return lo, hi
        if total < target:
            lo += 1                      # menu[lo] pairs with nothing
        else:
            hi -= 1                      # menu[hi] pairs with nothing
    return None

assert voucher_pair(menu, 500) == (2, 4)
assert voucher_pair([250, 300], 500) is None     # 250 can't be used twice
```

| lo | hi | sum | action |
| --- | --- | --- | --- |
| 0 (120) | 5 (340) | 460 | too small: lo += 1 |
| 1 (180) | 5 (340) | 520 | too big: hi -= 1 |
| 1 (180) | 4 (280) | 460 | too small: lo += 1 |
| 2 (220) | 4 (280) | 500 | found (2, 4) |

This is Two Sum II. The reason each move is safe is what interviewers want to hear; say it in one sentence.

## The change request: clean cancelled orders out, in place

The rider app keeps today's order IDs in a list; cancelled ones are set to 0. Before a sync, the app must move the live orders to the front, **keeping their order**, without making a new list (the phone is low on memory). The tail can hold anything.

Two pointers again, but both moving the **same direction**: a **read** pointer scans every slot, and a **write** pointer marks where the next live order goes.

```python
def compact(orders: list[int]) -> int:
    """Move non-zero IDs to the front in their order; return how many there are."""
    write = 0
    for read in range(len(orders)):
        if orders[read] != 0:
            orders[write] = orders[read]
            write += 1
    for i in range(write, len(orders)):
        orders[i] = 0                    # tidy the tail
    return write

today = [41, 0, 0, 57, 0, 63, 72]
assert compact(today) == 4 and today == [41, 57, 63, 72, 0, 0, 0]
```

`write` never passes `read`, so nothing is overwritten before it is read. One pass, O(1) extra memory. This is Move Zeroes; Remove Duplicates from Sorted Array uses the same read/write pair.

## A second change request: three-dish combos

The festive combo is **three** dishes for exactly ₹600. List every different set of three prices (no repeats in the answer), from an unsorted menu that can contain equal prices.

Fix the first dish with a loop, and run the voucher squeeze on the dishes to its right for the remaining amount. Sort first, so equal prices sit together and can be skipped.

```python
def three_dish_combos(prices: list[int], target: int) -> list[list[int]]:
    p = sorted(prices)
    out: list[list[int]] = []
    for i in range(len(p) - 2):
        if i > 0 and p[i] == p[i - 1]:
            continue                     # same first price as last time: same combos
        lo, hi = i + 1, len(p) - 1
        while lo < hi:
            total = p[i] + p[lo] + p[hi]
            if total < target:
                lo += 1
            elif total > target:
                hi -= 1
            else:
                out.append([p[i], p[lo], p[hi]])
                lo += 1
                while lo < hi and p[lo] == p[lo - 1]:
                    lo += 1              # skip equal second prices
                hi -= 1
    return out

assert three_dish_combos([300, 100, 200, 200, 100, 400], 600) == [[100, 100, 400], [100, 200, 300]]
assert three_dish_combos([200, 200, 200], 600) == [[200, 200, 200]]
```

O(n log n) to sort plus O(n) squeezes of O(n) each: O(n²). This is 3Sum (with target 0).

:::qa
? When do I use two pointers instead of a dict?
When the input is sorted (or you may sort it), and especially when memory matters. If the answer needs the **original** positions of an unsorted list, the dict is simpler, because sorting moves things.
? Why `lo < hi` and not `lo <= hi`?
When they meet, there is only one dish left, and a pair needs two different dishes.
? Does sorting break "return the positions"?
Yes: the positions are now in the sorted list. Sort `(price, position)` pairs if you need the originals, or use the hashing version.
? Same-direction pointers: is that still "two pointers"?
Yes. Opposite ends squeeze pairs; read/write pointers clean up in place; next lesson's sliding window is two same-direction pointers with a window between them.
:::

## When not to use it

- The input is unsorted and you need the original positions: a dict (hashing lesson).
- You need every pair, not one: the output alone can be O(n²).
- The question is about a contiguous stretch with a running condition ("the longest run of orders under ₹1,000 total"): that is a sliding window, next week.

## Try it

:::exercise Which move is safe?
On the sorted prices [90, 150, 210, 260, 330, 400] with target ₹480: (a) trace the voucher squeeze step by step; (b) explain why, at the first step, dropping 90 is safe but dropping 400 is not.
--- answer
(a) 90 + 400 = 490, too big: drop 400. 90 + 330 = 420, too small: drop 90. 150 + 330 = 480: found (1, 4). (b) At the first step the sum is 490, too big. 400 with the cheapest dish left (90) is already too big, so 400 pairs with nothing and can go. 90 can't be dropped yet: 90 + 330 or 90 + 260 might still have worked.
:::

:::exercise Best pair within budget
Finish `best_pair_within(prices, budget)`: return the largest total of two **different** dishes that is at most `budget`, or -1 if no two dishes fit. `prices` is not sorted. Aim for O(n log n) time and O(1) extra memory apart from the sort.
--- starter python
```python
def best_pair_within(prices: list[int], budget: int) -> int:
    ...   # your code
```
--- examples
```python
def test_just_under():
    """No pair makes exactly 500; 220 + 260 = 480 is the best"""
    assert best_pair_within([340, 120, 260, 220], 500) == 480
```
--- tests
```python
def test_exact_budget():
    """A pair that hits the budget exactly"""
    assert best_pair_within([200, 300, 150], 500) == 500

def test_nothing_fits():
    """Every pair is over"""
    assert best_pair_within([400, 300, 350], 500) == -1

def test_one_dish():
    """A pair needs two dishes"""
    assert best_pair_within([100], 500) == -1

def test_same_price_twice():
    """Two different dishes may cost the same"""
    assert best_pair_within([250, 250, 600], 500) == 500

def test_big_menu():
    """100,000 dishes"""
    prices = list(range(1, 100_001))
    assert best_pair_within(prices, 150_000) == 150_000
    assert best_pair_within(prices, 3) == 3
    assert best_pair_within(prices, 2) == -1
```
--- hint
Sort, then squeeze from both ends. If the pair is within budget, record its total and try a bigger sum. If it is over, try a smaller one.
--- hint
Within budget: `best = max(best, total)` and `lo += 1`. Over budget: `hi -= 1`. Start `best` at -1.
--- answer
```python
def best_pair_within(prices: list[int], budget: int) -> int:
    p = sorted(prices)
    lo, hi = 0, len(p) - 1
    best = -1
    while lo < hi:
        total = p[lo] + p[hi]
        if total <= budget:
            best = max(best, total)
            lo += 1
        else:
            hi -= 1
    return best
```
:::

## Your toolbox

Added in this lesson:

- Sorted input and a pair: pointers at both ends; move the one that can only improve the answer.
- Say why a move is safe: the dropped value pairs with nothing that is left.
- `while lo < hi` for two different items.
- In-place clean-up: a read pointer scans, a write pointer marks the next kept slot.
- Triples: fix one value, squeeze the rest, skip equal values: O(n²).
- Need original positions of unsorted input: use a dict instead.

## Interview notes

### What to say out loud

1. "The input is sorted (or I can sort it, because I need values, not original positions), so two pointers from both ends."
2. Give the reason a move is safe: "If the sum is too small, the smallest value can't pair with anything, even the largest, so I drop it."
3. "Each step drops one candidate, so O(n) time and O(1) memory; O(n log n) if I sort first."
4. For in-place clean-ups: "a read pointer scans, a write pointer marks where the next kept item goes."
5. For triples: "fix one value, then run two pointers on the rest, skipping duplicates: O(n²)."

### When to reach for it

- The input is sorted, or sorting it does not break the question (you need values, not original positions).
- You compare or combine a pair: a sum, a difference, a palindrome check from both ends.
- You must work in place with O(1) extra memory.

The idea: with one pointer at each end, every comparison lets you throw away one candidate for good. That turns O(n²) pairs into O(n) steps.

### Template: opposite ends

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

### Template: fixed outer loop plus two pointers (3Sum)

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

### Traced example 1: Valid Palindrome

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

### Traced example 2: Two Sum II

numbers = [2, 7, 11, 15], target = 9

| lo | hi | sum | action |
| --- | --- | --- | --- |
| 0 (2) | 3 (15) | 17 | too big, hi -= 1 |
| 0 (2) | 2 (11) | 13 | too big, hi -= 1 |
| 0 (2) | 1 (7) | 9 | found: return [1, 2] (the problem is 1-indexed) |

### Complexity to say out loud

- Opposite-end scan: O(n) time, O(1) memory.
- 3Sum: O(n log n) to sort plus O(n²) for the scans, so O(n²).

### Bugs that cost people the round

- `while lo <= hi` when a pair needs two different elements. Use `<`.
- Forgetting to skip duplicates in 3Sum, so the same triple appears twice.
- Sorting when the answer needs original indexes. Sort pairs of (value, index) instead, or use the hash map approach.
- Returning 0-indexed answers when the problem asks for 1-indexed ones.

### Order to solve this week

Valid Palindrome, Two Sum II, 3Sum. Stretch: Container With Most Water, Trapping Rain Water.
