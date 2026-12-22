---
id: dsa-arrays-hashing
title: "Arrays and hashing, on Thali's checkout"
track: dsa
kind: primer
format: lesson
patternId: arrays-hashing
minutes: 45
summary: "Trade memory for time: a dict or set turns a nested loop into one pass. Learned on double-tapped payments, a two-dish voucher and grouping addresses that customers type differently."
sources:
  - { title: "Python docs, collections: Counter, defaultdict, deque", url: "https://docs.python.org/3/library/collections.html" }
  - { title: "Python wiki, TimeComplexity of list, dict and set operations", url: "https://wiki.python.org/moin/TimeComplexity" }
  - { title: "Thali, its orders and its numbers are a made-up app used as a running example" }
lastVerified: 2026-12-22
---

## Before you start

This is the first pattern in the plan. You need Python lists, loops and `enumerate`, which the "Python for interviews" guide covers, and O(n) and O(n²), which the Big-O lesson explains from zero. About 45 minutes with the exercises.

How these lessons work: each one follows a made-up food delivery app, Thali, through a few change requests. Try each "think" box before reading on; the struggle is where the learning happens. The **Interview notes** at the end are the short version to revise before an interview.

## The situation: the double-tapped payment

On a slow network, customers tap "Pay" twice, and Thali receives the same payment request ID twice. Each night a job checks the day's 200,000 payment requests: is any ID there more than once?

:::think
Before reading on: how would you check with two loops? How many comparisons is that for 200,000 IDs? Then think of a bouncer at a party with a guest list: what does the bouncer keep track of to stop someone entering twice?
:::

## The obvious fix, and why it hurts

Compare every request with every later one:

```python
def has_repeat_slow(ids: list[int]) -> bool:
    for i in range(len(ids)):
        for j in range(i + 1, len(ids)):
            if ids[i] == ids[j]:
                return True
    return False

assert has_repeat_slow([101, 102, 103, 102])
assert not has_repeat_slow([101, 102, 103])
```

For n requests that is n(n - 1)/2 comparisons: about **20 billion** for 200,000. Python does maybe 30 million simple steps a second, so the job would take over ten minutes, and it grows four times longer each time the day's orders double. Interview inputs of 10⁵ hit the same wall: O(n²) is too slow.

## The idea: remember what you have seen

Keep a **set** of the IDs you have already met. For each new ID, ask the set "have I seen you?" and then add it.

Why is that fast? A set (and a dict) is a **hash table**: it turns each value into a number, its hash, and uses that number to jump straight to the slot where the value would be. Checking `x in seen` doesn't look at the other values at all, so it is O(1) on average, whatever the size. A list has no such shortcut: `x in some_list` checks every item, O(n).

An analogy: the bouncer with a clipboard of names already inside, sorted into pages by first letter. They don't walk through the party looking for you; they turn to your page.

```python
def has_repeat(ids: list[int]) -> bool:
    seen: set[int] = set()
    for x in ids:
        if x in seen:                  # O(1) on average
            return True
        seen.add(x)
    return False

assert has_repeat([101, 102, 103, 102])
assert not has_repeat(list(range(200_000)))    # one pass, a fraction of a second
assert len(set([101, 102, 102])) == 2          # the one-line version: compare lengths
```

The trade: O(n) extra memory buys O(n) time instead of O(n²). Almost every problem in this pattern is that trade. This is Contains Duplicate.

## The change request: two dishes for the voucher

Thali runs a "two dishes for exactly ₹500" voucher. Given the prices on a restaurant's menu, find two **different** dishes whose prices add up to exactly the target, and return their positions.

`prices = [220, 180, 340, 280]`, target 500: 220 + 280. Answer (0, 3).

:::think
Before reading on: for the dish at ₹220, what price are you looking for? If you had a dict from price to position, how would you find the partner? What could go wrong with a ₹250 dish and a ₹500 target?
:::

Walk the menu once. For each price, the partner you need is `target - price`. Ask a dict whether you have already passed that price; if so, you're done. If not, store this price and its position for later dishes.

```python
def voucher_pair(prices: list[int], target: int) -> tuple[int, int] | None:
    where: dict[int, int] = {}             # price -> position already passed
    for i, p in enumerate(prices):
        need = target - p
        if need in where:                  # check first ...
            return where[need], i
        where[p] = i                       # ... then store
    return None

assert voucher_pair([220, 180, 340, 280], 500) == (0, 3)
assert voucher_pair([250, 120], 500) is None        # one ₹250 dish can't be used twice
assert voucher_pair([250, 120, 250], 500) == (0, 2)
```

| i | price | need | in `where`? | `where` after |
| --- | --- | --- | --- | --- |
| 0 | 220 | 280 | no | {220: 0} |
| 1 | 180 | 320 | no | {220: 0, 180: 1} |
| 2 | 340 | 160 | no | {..., 340: 2} |
| 3 | 280 | 220 | yes, at 0 | return (0, 3) |

The order of the two lines is the whole trick: checking **before** storing means a ₹250 dish never pairs with itself. This is Two Sum, the most asked warm-up there is.

## A second change request: the same address, typed five ways

Customers type addresses however they like: "Flat 4B, Sea View", "flat 4b sea view", "FLAT 4-B SEAVIEW". Ops wants the orders grouped by real address, so one rider takes all orders for one building.

Comparing every pair of addresses with a "looks similar" rule is O(n²) again. Instead, turn each address into a **key**: the same key for addresses that belong together. Then put each order in the bucket for its key. `collections.defaultdict(list)` makes a missing bucket automatically.

```python
from collections import defaultdict

def address_key(text: str) -> str:
    return "".join(ch for ch in text.lower() if ch.isalnum())    # drop case, spaces, punctuation

def group_by_address(orders: list[tuple[int, str]]) -> list[list[int]]:
    groups: defaultdict[str, list[int]] = defaultdict(list)
    for order_id, address in orders:
        groups[address_key(address)].append(order_id)
    return list(groups.values())

orders = [(1, "Flat 4B, Sea View"), (2, "Gokul Niwas 12"), (3, "flat 4b sea view"), (4, "FLAT 4-B SEAVIEW")]
assert group_by_address(orders) == [[1, 3, 4], [2]]
```

The question is always: what do the items that belong together have in common **after a transform**? For anagrams ("listen" and "silent"), the key is the sorted letters, or a tuple of 26 letter counts. A key must be hashable: a string or a tuple, never a list. This is Group Anagrams.

### Counting is grouping's cousin

"How many orders per dish today?" is a dict from dish to count. `collections.Counter` does it in one line and has `most_common`:

```python
from collections import Counter

today = ["dosa", "biryani", "dosa", "idli", "dosa", "biryani"]
counts = Counter(today)
assert counts["dosa"] == 3 and counts["pizza"] == 0       # missing keys count as 0
assert counts.most_common(2) == [("dosa", 3), ("biryani", 2)]
assert Counter("listen") == Counter("silent")              # anagram check by counts
```

That is Top K Frequent Elements and Valid Anagram.

:::qa
? Is a dict lookup really O(1)?
On average, yes. In the worst case, when many keys land in the same slot, it is O(n), but Python's hashing makes that very unlikely for normal data. Say "O(1) on average".
? Set or dict?
A set when you only need "have I seen it?". A dict when you need something attached to the value: its position, its count, its group.
? Can I use a list as a key?
No: lists can change, so they have no stable hash. Use a tuple, or join into a string.
? When would I sort instead?
Sorting puts equal values next to each other, so duplicates and pairs can be found with O(1) extra memory in O(n log n). If the interviewer says memory is tight, offer that.
:::

## When not to use it

- The values are a small range of numbers (ages, ratings 1 to 5): a plain list indexed by value is simpler and faster than a dict.
- Memory is the constraint and O(n log n) is fine: sort and scan.
- The question needs order, like "the k smallest" or "the next bigger": a heap or a sorted structure, not a hash table.

## Try it

:::exercise Set, dict or Counter?
For each, say which you'd use and what goes in it: (a) has any rider been assigned two orders at the same minute; (b) the first restaurant name in today's list that appears twice; (c) which three cuisines were ordered most this week; (d) for each customer, the list of their order IDs.
--- answer
(a) A set of (rider, minute) tuples; a repeat means a clash. (b) A set of names seen so far; return the first name already in it. (c) A `Counter` of cuisines, then `most_common(3)`. (d) A `defaultdict(list)` from customer to order IDs.
:::

:::exercise The longest ordering streak
Finish `longest_streak(days)`: `days` lists the day numbers on which a customer ordered (in any order, with repeats when they ordered twice in a day). Return the length of the longest run of **consecutive** days. For example, days 3, 4, 5 and 6 are a run of 4. Aim for O(n): no sorting.
--- starter python
```python
def longest_streak(days: list[int]) -> int:
    ...   # your code
```
--- examples
```python
def test_four_in_a_row():
    """Days 1, 2, 3, 4 in a jumbled list"""
    assert longest_streak([100, 4, 200, 1, 3, 2]) == 4
```
--- tests
```python
def test_repeats_count_once():
    """Two orders on day 2 don't make the run longer"""
    assert longest_streak([1, 2, 2, 3]) == 3

def test_no_orders():
    """An empty history"""
    assert longest_streak([]) == 0

def test_single_day():
    """One order"""
    assert longest_streak([42]) == 1

def test_two_runs():
    """The longer run wins"""
    assert longest_streak([10, 11, 1, 2, 3, 12, 13, 14, 15]) == 6

def test_big_history():
    """200,000 days in reverse with one gap"""
    days = list(range(200_000, 0, -1))
    days.remove(150_000)
    assert longest_streak(days) == 149_999
```
--- hint
Put the days in a set. A day starts a run only if the day before it is not in the set.
--- hint
From each start, count upwards while the next day is in the set. Every day is counted at most once as part of a run, so the whole thing is O(n).
--- answer
```python
def longest_streak(days: list[int]) -> int:
    have = set(days)
    best = 0
    for d in have:
        if d - 1 in have:
            continue                   # not the start of a run
        length = 1
        while d + length in have:
            length += 1
        best = max(best, length)
    return best
```
:::

## Your toolbox

Added in this lesson:

- A nested loop that searches for something: remember what you've seen in a set or dict; O(n²) becomes O(n).
- `x in set_or_dict` is O(1) on average; `x in list` is O(n).
- Pairs: check for the partner before storing the current value.
- Groups: a key that is the same for items that belong together; `defaultdict(list)`.
- Counts: `Counter`, `most_common(k)`; missing keys count as 0.
- Keys must be hashable: tuples and strings, not lists.

## Interview notes

### What to say out loud

1. "The brute force compares every pair, O(n²). If I remember what I've seen in a set or dict, each lookup is O(1) on average, so one pass: O(n) time, O(n) memory."
2. For pairs: "I check for the partner before I store the current value, so a value never pairs with itself."
3. For counts: "`Counter`, or a `defaultdict(int)`."
4. For groups: "Group by a key: what do the items that belong together have in common after a transform? The key must be hashable, so a tuple or string, not a list."
5. "Sorting would also work in O(n log n) with less memory; I'll take the hash version unless memory is tight."

### When to reach for it

You see one of these signals in the problem:

- "Has this value been seen before?" (duplicates, a pair that sums to a target, the first repeat).
- "How many times does each value appear?" (frequencies, anagrams, top k).
- "Group items that share something" (same letters, same key after a transform).
- A brute force with two nested loops over the same array. A dict or set usually removes the inner loop.

The trade is always the same: O(n) extra memory buys O(1) average lookups, so O(n²) becomes O(n).

### The three templates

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

### Traced example 1: Two Sum

nums = [3, 2, 4], target = 6

| i | x | need = 6 - x | need in seen? | seen after |
| --- | --- | --- | --- | --- |
| 0 | 3 | 3 | no (seen is empty) | {3: 0} |
| 1 | 2 | 4 | no | {3: 0, 2: 1} |
| 2 | 4 | 2 | yes, at index 1 | return (1, 2) |

At i = 0 the value 3 needs another 3. Because we check before we store, 3 does not pair with itself. That is the whole reason for the order of the two lines.

### Traced example 2: Top K Frequent Elements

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

### Complexity to say out loud

- dict and set lookups, inserts and deletes: O(1) on average, O(n) in the worst case.
- `x in some_list` is O(n). Turn the list into a set first when you check many times.
- Sorting is O(n log n). A hash approach is O(n) but costs O(n) memory; sorting can work in place.

### Bugs that cost people the round

- Storing before checking in Two Sum, so a value pairs with itself.
- Using a list as a dict key. Convert to a tuple, or to a string such as `"#".join(...)`.
- Mutating a dict while iterating over it. Iterate over `list(d.items())` if you must delete.
- Forgetting that `Counter` returns 0 for a missing key, while a plain dict raises `KeyError`.

### Python notes for this pattern

- `enumerate(nums)` gives index and value together; no `range(len(...))`.
- `defaultdict(int)` for counts by hand, `defaultdict(list)` for groups.
- `Counter(a) == Counter(b)` compares counts; `Counter(a) - Counter(b)` drops zero and negative counts.
- Sets: `a & b`, `a | b`, `a - b` are intersection, union and difference.

### Order to solve this week

Contains Duplicate, Valid Anagram, Two Sum, Group Anagrams, Top K Frequent Elements. Try each for 10 minutes before any hint. If you need the hint, log it as "with a hint"; it will come back in 3 days.
