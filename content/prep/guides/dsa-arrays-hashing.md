---
id: dsa-arrays-hashing
title: "Arrays and hashing"
track: dsa
kind: primer
patternId: arrays-hashing
minutes: 30
summary: "Trade memory for time: a dict or set turns a nested loop into one pass."
sources:
  - { title: "Python docs, collections: Counter, defaultdict, deque", url: "https://docs.python.org/3/library/collections.html" }
  - { title: "Python wiki, TimeComplexity of list, dict and set operations", url: "https://wiki.python.org/moin/TimeComplexity" }
lastVerified: 2026-12-08
---

## When to reach for it

You see one of these signals in the problem:

- "Has this value been seen before?" (duplicates, a pair that sums to a target, the first repeat).
- "How many times does each value appear?" (frequencies, anagrams, top k).
- "Group items that share something" (same letters, same key after a transform).
- A brute force with two nested loops over the same array. A dict or set usually removes the inner loop.

The trade is always the same: O(n) extra memory buys O(1) average lookups, so O(n²) becomes O(n).

## The three templates

**Seen-before (set or dict of value to index)**

```python
def has_pair_with_sum(nums: list[int], target: int) -> tuple[int, int] | None:
    seen: dict[int, int] = {}          # value -> index where we saw it
    for i, x in enumerate(nums):
        need = target - x
        if need in seen:               # O(1) average
            return seen[need], i
        seen[x] = i                    # store AFTER the check, so x never pairs with itself
    return None
```

**Count (Counter)**

```python
from collections import Counter

def is_anagram(s: str, t: str) -> bool:
    return len(s) == len(t) and Counter(s) == Counter(t)
```

**Group by a key (defaultdict(list))**

```python
from collections import defaultdict

def group_anagrams(words: list[str]) -> list[list[str]]:
    groups: defaultdict[tuple[int, ...], list[str]] = defaultdict(list)
    for w in words:
        key = [0] * 26
        for ch in w:
            key[ord(ch) - ord("a")] += 1
        groups[tuple(key)].append(w)   # lists are not hashable; tuples are
    return list(groups.values())
```

## Traced example 1: Two Sum

nums = [3, 2, 4], target = 6

| i | x | need = 6 - x | need in seen? | seen after |
| --- | --- | --- | --- | --- |
| 0 | 3 | 3 | no (seen is empty) | {3: 0} |
| 1 | 2 | 4 | no | {3: 0, 2: 1} |
| 2 | 4 | 2 | yes, at index 1 | return (1, 2) |

At i = 0 the value 3 needs another 3. Because we check before we store, 3 does not pair with itself. That is the whole reason for the order of the two lines.

## Traced example 2: Top K Frequent Elements

nums = [1, 1, 1, 2, 2, 3], k = 2

1. Count: {1: 3, 2: 2, 3: 1}.
2. Bucket by count: index = frequency, so buckets[3] = [1], buckets[2] = [2], buckets[1] = [3]. Frequencies run from 1 to n, so n + 1 buckets are enough.
3. Walk buckets from high to low and collect until you have k: [1, 2].

```python
from collections import Counter

def top_k_frequent(nums: list[int], k: int) -> list[int]:
    count = Counter(nums)
    buckets: list[list[int]] = [[] for _ in range(len(nums) + 1)]
    for value, freq in count.items():
        buckets[freq].append(value)
    out: list[int] = []
    for freq in range(len(buckets) - 1, 0, -1):
        for value in buckets[freq]:
            out.append(value)
            if len(out) == k:
                return out
    return out
```

This is O(n). `Counter(nums).most_common(k)` is shorter and fine in an interview (it uses a heap, O(n log k)); say which one you chose and why.

## Complexity to say out loud

- dict and set lookups, inserts and deletes: O(1) on average, O(n) in the worst case.
- `x in some_list` is O(n). Turn the list into a set first when you check many times.
- Sorting is O(n log n). A hash approach is O(n) but costs O(n) memory; sorting can work in place.

## Bugs that cost people the round

- Storing before checking in Two Sum, so a value pairs with itself.
- Using a list as a dict key. Convert to a tuple, or to a string such as `"#".join(...)`.
- Mutating a dict while iterating over it. Iterate over `list(d.items())` if you must delete.
- Forgetting that `Counter` returns 0 for a missing key, while a plain dict raises `KeyError`.

## Python notes for this pattern

- `enumerate(nums)` gives index and value together; no `range(len(...))`.
- `defaultdict(int)` for counts by hand, `defaultdict(list)` for groups.
- `Counter(a) == Counter(b)` compares counts; `Counter(a) - Counter(b)` drops zero and negative counts.
- Sets: `a & b`, `a | b`, `a - b` are intersection, union and difference.

## Order to solve this week

Contains Duplicate, Valid Anagram, Two Sum, Group Anagrams, Top K Frequent Elements. Try each for 10 minutes before any hint. If you need the hint, log it as "with a hint"; it will come back in 3 days.
