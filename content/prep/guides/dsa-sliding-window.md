---
id: dsa-sliding-window
title: "Sliding window"
track: dsa
kind: primer
patternId: sliding-window
minutes: 30
summary: "The best contiguous run: grow the right edge, shrink the left edge while the window breaks the rule."
sources:
  - { title: "Python docs, collections.Counter and defaultdict", url: "https://docs.python.org/3/library/collections.html" }
lastVerified: 2026-12-08
---

## When to reach for it

- The answer is a contiguous subarray or substring: "longest", "shortest", "contains all of", "at most k distinct".
- A brute force checks every (start, end) pair, which is O(n²) or worse.
- Moving the end right can only make the window "more"; moving the start right can only make it "less". That one-way property is what makes the window valid.

## Template: variable-size window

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

## Traced example 1: Longest Substring Without Repeating Characters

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

## Traced example 2: Longest Repeating Character Replacement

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

## Fixed-size windows

When the size is fixed (k), add `s[right]`, and once `right >= k` remove `s[right - k]`. Permutation in String is this: compare the window's counts with the target's counts.

## Complexity to say out loud

O(n) time: each index enters and leaves the window once. Memory is the size of `state`, often O(1) for a fixed alphabet (26 letters).

## Bugs that cost people the round

- Window length off by one: it is `right - left + 1`.
- Recording the answer before shrinking, so an invalid window counts.
- Leaving zero counts in the dict, so `len(state)` (number of distinct values) is wrong.
- Using `if` instead of `while` to shrink.

## Order to solve this week

Best Time to Buy and Sell Stock, Longest Substring Without Repeating Characters, Longest Repeating Character Replacement, Permutation in String, Minimum Window Substring. Stretch: Sliding Window Maximum (needs a monotonic deque, which links to the stack pattern).
