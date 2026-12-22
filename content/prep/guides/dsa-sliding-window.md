---
id: dsa-sliding-window
title: "Sliding window, on a rider's pickups and the dinner rush"
track: dsa
kind: primer
format: lesson
patternId: sliding-window
minutes: 45
summary: "The best contiguous run: grow the right edge, shrink the left edge while the window breaks the rule, and each item enters and leaves once. Learned on a rider's two-compartment bag, a home-screen carousel and the busiest half hour of the dinner rush."
sources:
  - { title: "Python docs, collections.Counter and defaultdict", url: "https://docs.python.org/3/library/collections.html" }
  - { title: "Thali, its riders and its numbers are a made-up app used as a running example" }
lastVerified: 2026-12-22
---

## Before you start

You need last week's two pointers (same-direction read and write pointers) and arrays and hashing (`Counter`, dicts). About 45 minutes with the exercises.

## The situation: two compartments, one long run

A Thali rider's bag has **two** insulated compartments, and orders from one restaurant must share a compartment. So at any moment the rider can carry orders from at most two restaurants. The app lists the rider's next pickups in order; the rider wants the **longest run of consecutive pickups** they can do in one trip.

`pickups = ["Anand", "Bawarchi", "Anand", "Chutneys", "Chutneys", "Anand", "Chutneys", "Bawarchi"]`

The longest run with at most two restaurants is positions 2 to 6: Anand, Chutneys, Chutneys, Anand, Chutneys. Five pickups.

:::think
Before reading on: the brute force tries every start and every end. Suppose the run from position 2 to 6 is fine and position 7 (Bawarchi) breaks it. Does a run starting at 2 ever become fine again if you extend it further? What must you do to the **start** instead?
:::

## The obvious fix, and why it hurts

```python
def longest_run_slow(pickups: list[str]) -> int:
    best = 0
    for start in range(len(pickups)):
        for end in range(start, len(pickups)):
            if len(set(pickups[start:end + 1])) <= 2:
                best = max(best, end - start + 1)
    return best

pickups = ["Anand", "Bawarchi", "Anand", "Chutneys", "Chutneys", "Anand", "Chutneys", "Bawarchi"]
assert longest_run_slow(pickups) == 5
```

O(n²) pairs, and each builds a set: O(n³) as written. Even the O(n²) version is too slow for a day's 50,000 pickups across a city.

## The idea: a window that grows on the right and shrinks on the left

Two facts make one pass enough:

- adding a pickup on the right can only add restaurants, never remove them;
- dropping a pickup on the left can only remove restaurants.

So keep a **window** `[left, right]`. Move `right` forward one pickup at a time. If the window now has three restaurants, move `left` forward until it has two again. Then the window is the longest valid run that ends at `right`; record it.

An analogy: a caterpillar crawling along a branch. The head stretches forward; when the body is too long for the rule, the tail pulls in.

To know how many restaurants are in the window without rebuilding a set, keep a `Counter` of pickups per restaurant, and delete a restaurant when its count drops to 0.

```python
from collections import Counter

def longest_run(pickups: list[str]) -> int:
    in_bag: Counter[str] = Counter()
    left = best = 0
    for right, r in enumerate(pickups):
        in_bag[r] += 1                         # 1. take pickups[right] in
        while len(in_bag) > 2:                 # 2. too many restaurants: pull the tail in
            out = pickups[left]
            in_bag[out] -= 1
            if in_bag[out] == 0:
                del in_bag[out]                # or len() still counts it
            left += 1
        best = max(best, right - left + 1)     # 3. a valid window: record it
    return best

assert longest_run(pickups) == 5
assert longest_run([]) == 0
assert longest_run(["Anand"] * 50_000) == 50_000
```

| right | pickup | restaurants in window | left | length | best |
| --- | --- | --- | --- | --- | --- |
| 0 | Anand | A | 0 | 1 | 1 |
| 1 | Bawarchi | A, B | 0 | 2 | 2 |
| 2 | Anand | A, B | 0 | 3 | 3 |
| 3 | Chutneys | A, B, C, so shrink | 2 | 2 | 3 |
| 4 | Chutneys | A, C | 2 | 3 | 3 |
| 5 | Anand | A, C | 2 | 4 | 4 |
| 6 | Chutneys | A, C | 2 | 5 | 5 |
| 7 | Bawarchi | A, B, C, so shrink | 6 | 2 | 5 |

At right = 3, `left` moves past position 0 (Anand, count 2 to 1) and position 1 (Bawarchi, count 1 to 0, deleted), and stops at 2.

The inner `while` looks like it could make this O(n²), but `left` only ever moves forward, at most n times in total. Every pickup enters the window once and leaves once: O(n).

## The change request: a carousel with no repeats

The home screen shows a carousel of restaurant banners in a fixed sequence. Marketing wants the longest stretch of consecutive banners in which **no restaurant appears twice**.

Same window, different rule: "no repeats". You could shrink one step at a time with a Counter, but there is a shortcut: remember each restaurant's **last position**, and when it repeats inside the window, jump `left` straight past the earlier copy.

```python
def longest_no_repeat(banners: list[str]) -> int:
    last: dict[str, int] = {}
    left = best = 0
    for right, b in enumerate(banners):
        if b in last and last[b] >= left:      # a repeat inside the window
            left = last[b] + 1
        last[b] = right
        best = max(best, right - left + 1)
    return best

assert longest_no_repeat(list("abcabcbb")) == 3
assert longest_no_repeat(["Anand", "Bawarchi", "Chutneys", "Anand", "Dakshin"]) == 4
assert longest_no_repeat(list("abba")) == 2      # the old 'a' is outside the window by then
```

The check `last[b] >= left` matters: a copy seen **before** the window started is not a repeat. On "abba", without it, the second 'a' would jump `left` backwards. This is Longest Substring Without Repeating Characters.

## A second change request: the busiest half hour

Ops has the number of orders placed in each minute of dinner, and wants the **busiest 30 consecutive minutes**. The window size is fixed now, so there is nothing to decide: add the minute entering on the right, subtract the one leaving on the left.

```python
def busiest(per_minute: list[int], k: int) -> int:
    window = sum(per_minute[:k])
    best = window
    for right in range(k, len(per_minute)):
        window += per_minute[right] - per_minute[right - k]   # one in, one out
        best = max(best, window)
    return best

assert busiest([3, 8, 2, 9, 4, 1, 7], 3) == 19        # 8 + 2 + 9
assert busiest(list(range(180)), 30) == sum(range(150, 180))
```

O(n), whatever k is. Permutation in String uses a fixed window too, with a Counter instead of a sum.

### Shortest instead of longest

When the question asks for the **shortest** window that satisfies a rule ("the fewest minutes that together reach 100 orders"), flip the loop: grow `right` until the window is valid, then **shrink while it stays valid**, recording inside the loop. You'll do exactly that in the exercise.

:::qa
? How do I know it is a sliding window and not two pointers from both ends?
The answer is a **contiguous** run (subarray or substring), and a window that breaks the rule can be fixed by moving its left edge forward. Opposite-end pointers are for pairs in sorted data.
? Does a sliding window work with negative numbers?
Not for sums: with negatives, adding a number on the right can make the sum smaller, so "shrink when it is too big" stops being safe. Prefix sums (week 3) handle that case.
? Why delete counts that reach 0?
`len(counter)` counts keys, including keys with count 0. Delete them, or the window looks like it has more restaurants than it does.
? `if` or `while` to shrink?
`while`: one step on the left may not be enough to make the window valid again.
:::

## When not to use it

- The items don't have to be contiguous (pick any orders, not a run): that is a subset question, often DP or greedy.
- Sums with negative values: prefix sums with a dict (week 3).
- You need the maximum **inside** every window of size k: a plain window can't drop the max when it leaves; use a deque (Sliding Window Maximum, a stretch problem).

## Try it

:::exercise Grow, shrink, or fixed?
For each, say variable or fixed window, and the rule that makes a window invalid: (a) the longest run of consecutive days with at most 3 late deliveries; (b) the most orders in any 7 consecutive days; (c) the shortest run of consecutive minutes whose orders total at least 200.
--- answer
(a) Variable: grow right; while the window has more than 3 late days, move left; record the length. (b) Fixed, size 7: add the day entering, subtract the day leaving. (c) Variable, "shortest": grow right until the total reaches 200, then shrink while it is still at least 200, recording the length inside the shrinking loop.
:::

:::exercise The fewest minutes to reach a target
Finish `fewest_minutes(per_minute, target)`: `per_minute` lists the orders placed in each minute (all ≥ 0). Return the length of the shortest run of consecutive minutes whose orders add up to **at least** `target`, or 0 if no run does.
--- starter python
```python
def fewest_minutes(per_minute: list[int], target: int) -> int:
    ...   # your code
```
--- examples
```python
def test_two_minutes():
    """4 + 3 = 7 in two minutes is the shortest"""
    assert fewest_minutes([2, 3, 1, 2, 4, 3], 7) == 2
```
--- tests
```python
def test_one_big_minute():
    """A single minute reaches the target"""
    assert fewest_minutes([1, 4, 4], 4) == 1

def test_never():
    """The whole evening falls short"""
    assert fewest_minutes([1, 1, 1, 1], 11) == 0

def test_whole_evening():
    """Only all of it is enough"""
    assert fewest_minutes([1, 2, 3, 4, 5], 15) == 5

def test_quiet_minutes():
    """Minutes with no orders inside the best run"""
    assert fewest_minutes([5, 0, 0, 5, 1, 9], 10) == 2

def test_empty():
    """No minutes at all"""
    assert fewest_minutes([], 5) == 0

def test_long_evening():
    """200,000 quiet minutes, then a burst"""
    minutes = [1] * 200_000 + [50, 50]
    assert fewest_minutes(minutes, 100) == 2
    assert fewest_minutes([1] * 200_000, 150_000) == 150_000
```
--- hint
Keep a running `total` of the window. Add `per_minute[right]` each step.
--- hint
While `total >= target`, the window is valid: record `right - left + 1`, then subtract `per_minute[left]` and move `left` forward to try a shorter one. Start the best at infinity and return 0 if it never changed.
--- answer
```python
def fewest_minutes(per_minute: list[int], target: int) -> int:
    best = float("inf")
    total = left = 0
    for right, x in enumerate(per_minute):
        total += x
        while total >= target:
            best = min(best, right - left + 1)
            total -= per_minute[left]
            left += 1
    return 0 if best == float("inf") else best
```
:::

## Your toolbox

Added in this lesson:

- A contiguous run with a rule: a window `[left, right]`; grow right, shrink left while the rule breaks, record.
- O(n): each item enters and leaves once, whatever the inner `while` looks like.
- Distinct things in the window: a Counter, deleting keys at 0.
- No repeats: last position of each item; jump `left` past a repeat inside the window.
- Fixed size k: add the one entering, subtract the one leaving.
- Shortest valid window: shrink while still valid, record inside the loop.

## Interview notes

### What to say out loud

1. "The answer is a contiguous run, and the brute force tries every start and end, O(n²). Growing the window can only make it 'more' and shrinking can only make it 'less', so a sliding window works."
2. "I grow `right` one step at a time; while the window breaks the rule, I move `left` forward; then I record the window."
3. "Each index enters once and leaves once, so O(n) even with the inner `while`."
4. "The window's length is `right - left + 1`." For "shortest window that satisfies X": "shrink while it is still valid, and record inside the loop."
5. "Memory is what describes the window: a Counter, a set, or a running sum."

### When to reach for it

- The answer is a contiguous subarray or substring: "longest", "shortest", "contains all of", "at most k distinct".
- A brute force checks every (start, end) pair, which is O(n²) or worse.
- Moving the end right can only make the window "more"; moving the start right can only make it "less". That one-way property is what makes the window valid.

### Template: variable-size window

```python
def longest_valid(s: str) -> int:
    best = 0
    left = 0
    state: dict[str, int] = {}               # whatever describes the window
    for right, ch in enumerate(s):
        state[ch] = state.get(ch, 0) + 1     # 1. take s[right] in
        while not ok(state):                 # 2. shrink until the window is valid again
            out = s[left]
            state[out] -= 1
            if state[out] == 0:
                del state[out]
            left += 1
        best = max(best, right - left + 1)   # 3. record the valid window
    return best
```

`ok(state)` is the rule for the problem. For "no repeated characters" it is "every count is 1". The loop body runs O(n) times in total, because `left` only moves forward.

For "shortest window that satisfies X", flip it: shrink while the window is still valid, and record inside the `while`.

### Traced example 1: Longest Substring Without Repeating Characters

s = "abcabcbb". Keep the last index of each character, and jump `left` past a repeat.

```python
def length_of_longest_substring(s: str) -> int:
    last: dict[str, int] = {}
    left = best = 0
    for right, ch in enumerate(s):
        if ch in last and last[ch] >= left:
            left = last[ch] + 1
        last[ch] = right
        best = max(best, right - left + 1)
    return best
```

| right | ch | repeat inside window? | left | window | best |
| --- | --- | --- | --- | --- | --- |
| 0 | a | no | 0 | a | 1 |
| 1 | b | no | 0 | ab | 2 |
| 2 | c | no | 0 | abc | 3 |
| 3 | a | yes, at 0 | 1 | bca | 3 |
| 4 | b | yes, at 1 | 2 | cab | 3 |
| 5 | c | yes, at 2 | 3 | abc | 3 |
| 6 | b | yes, at 4 | 5 | cb | 3 |
| 7 | b | yes, at 6 | 7 | b | 3 |

The check `last[ch] >= left` matters: a character seen before the window started is not a repeat.

### Traced example 2: Longest Repeating Character Replacement

You may change at most k characters. A window is valid when `window length - count of its most common letter <= k`.

```python
def character_replacement(s: str, k: int) -> int:
    count: dict[str, int] = {}
    left = top = best = 0
    for right, ch in enumerate(s):
        count[ch] = count.get(ch, 0) + 1
        top = max(top, count[ch])
        while (right - left + 1) - top > k:
            count[s[left]] -= 1
            left += 1
        best = max(best, right - left + 1)
    return best
```

`top` is never decreased when the window shrinks. That is safe: the answer only grows when a letter reaches a new highest count, so a stale `top` can never produce a wrong larger answer. Be ready to explain that; interviewers ask.

### Fixed-size windows

When the size is fixed (k), add `s[right]`, and once `right >= k` remove `s[right - k]`. Permutation in String is this: compare the window's counts with the target's counts.

### Complexity to say out loud

O(n) time: each index enters and leaves the window once. Memory is the size of `state`, often O(1) for a fixed alphabet (26 letters).

### Bugs that cost people the round

- Window length off by one: it is `right - left + 1`.
- Recording the answer before shrinking, so an invalid window counts.
- Leaving zero counts in the dict, so `len(state)` (number of distinct values) is wrong.
- Using `if` instead of `while` to shrink.

### Order to solve this week

Best Time to Buy and Sell Stock, Longest Substring Without Repeating Characters, Longest Repeating Character Replacement, Permutation in String, Minimum Window Substring. Stretch: Sliding Window Maximum (needs a monotonic deque, which links to the stack pattern).
