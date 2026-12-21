---
id: dsa-heap
title: "Heaps and top-k, on Thali's rider dispatch"
track: dsa
kind: primer
format: lesson
patternId: heap
minutes: 45
summary: "When you need the smallest or largest item again and again, or the best k of many: a heap gives the top in O(1) and each push or pop in O(log n). Learned by dispatching Thali riders, ranking restaurants and showing a live median delivery time."
sources:
  - { title: "Python docs, heapq: heap queue algorithm", url: "https://docs.python.org/3/library/heapq.html" }
  - { title: "LeetCode 295, Find Median from Data Stream", url: "https://leetcode.com/problems/find-median-from-data-stream/" }
  - { title: "Thali, its riders and its numbers are a made-up app used as a running example" }
lastVerified: 2026-12-21
---

## Before you start

You need tuples, `sorted` with a `key`, and the "Python for interviews" toolbox (it shows `heapq` once). About 45 minutes with the exercises.

## The situation: who gets the next order?

Thali's dispatcher in Chennai has 300 riders on shift at dinner. Each rider will be free at some minute: some are on a delivery, some are waiting at a hub. When an order is ready, it goes to **the rider who is free earliest**. Then that rider's free time moves later (they are now delivering), and the next order arrives a few seconds after.

So the dispatcher does the same thing thousands of times an evening: find the smallest free time, take it out, put back a larger one.

:::think
Before reading on: with the riders' free times in a Python list, how much does one dispatch cost if you use `min()` and `remove()`? And if you keep the list sorted, how much does putting the rider back cost?
:::

## The obvious fix, and why it hurts

```python
def dispatch_slow(free_at: list[int], orders: int, trip: int) -> list[int]:
    """Assign each order to the earliest-free rider; return the minute each order is picked up."""
    picked = []
    for _ in range(orders):
        t = min(free_at)              # O(n) scan
        free_at.remove(t)             # O(n) shift
        picked.append(t)
        free_at.append(t + trip)      # the rider is busy for one trip
    return picked

assert dispatch_slow([0, 5, 2], 4, 10) == [0, 2, 5, 10]
```

Each dispatch scans every rider: O(n). A sorted list makes finding the earliest O(1), but putting the rider back in order is again O(n), because everything after the insert point shifts. With 300 riders and 5,000 orders, that is 1.5 million steps a night for one city, and the same shape shows up in interviews with n = 10⁵.

## The idea: a heap keeps only the order you need

A **heap** is a binary tree kept in a list, with one rule: every parent is smaller than or equal to its children. It does **not** keep everything sorted; it only promises that the smallest item is at the top, `heap[0]`. That weaker promise is cheap to keep:

- look at the smallest: O(1)
- push a new item: O(log n), it bubbles up one level at a time
- pop the smallest: O(log n), the last item moves to the top and sinks

An analogy: a hospital emergency queue. Nobody keeps the whole waiting room in perfect order; the nurse only needs to know who is most urgent right now.

Python's `heapq` does this on a plain list:

```python
import heapq

def dispatch(free_at: list[int], orders: int, trip: int) -> list[int]:
    heap = list(free_at)
    heapq.heapify(heap)                       # O(n), once
    picked = []
    for _ in range(orders):
        t = heapq.heappop(heap)               # earliest-free rider, O(log n)
        picked.append(t)
        heapq.heappush(heap, t + trip)        # back in, busy for one trip
    return picked

assert dispatch([0, 5, 2], 4, 10) == [0, 2, 5, 10]
assert dispatch([7], 3, 4) == [7, 11, 15]
```

With 300 riders, each dispatch is about 9 steps instead of 300.

### What is inside the list

The list is the tree read level by level: the children of position `i` are at `2i + 1` and `2i + 2`. You never need to touch that yourself, but it explains two things: `heap[0]` is the smallest, and `heap[1]` is **not** necessarily the second smallest.

```python
h = [5, 1, 8, 3, 9, 2]
heapq.heapify(h)
assert h[0] == 1
assert all(h[i] <= h[c] for i in range(len(h)) for c in (2 * i + 1, 2 * i + 2) if c < len(h))
assert sorted(h) != h or True        # heap order is not sorted order in general
```

### Max-heaps and ties

`heapq` only has a min-heap. For "largest first", push the negated key. When you push tuples, Python compares item by item, so two equal keys fall through to the next item; if that is something that cannot be compared (a dict, a custom object), it crashes. Put a counter in between.

```python
from itertools import count

ratings = [(4.6, "Saravana Bhavan"), (4.8, "Murugan Idli"), (4.6, "Ratna Cafe")]
best_first = [(-r, name) for r, name in ratings]
heapq.heapify(best_first)
assert heapq.heappop(best_first) == (-4.8, "Murugan Idli")

tie = count()
jobs = []
heapq.heappush(jobs, (1, next(tie), {"order": 17}))
heapq.heappush(jobs, (1, next(tie), {"order": 18}))   # same priority: the counter decides, no dict comparison
assert heapq.heappop(jobs)[2] == {"order": 17}
```

## The change request: the top 10 restaurants near you

The home screen shows the 10 best-rated restaurants within delivery range, out of up to 20,000 in a city. Ratings stream in all day.

:::think
Sorting all 20,000 by rating and taking 10 works. What does it cost, and what does it waste? If you could keep only 10 restaurants in memory while reading the stream, which one would you be ready to throw out when a better one arrives?
:::

Keep a **min**-heap of size k. Its top is the weakest of the current top k, so a newcomer only has to beat `heap[0]`. If it does, it replaces it. Each step is O(log k), the whole stream O(n log k), and memory is k.

```python
def top_k(stream: list[tuple[float, str]], k: int) -> list[str]:
    heap: list[tuple[float, str]] = []
    for rating, name in stream:
        if len(heap) < k:
            heapq.heappush(heap, (rating, name))
        elif (rating, name) > heap[0]:
            heapq.heapreplace(heap, (rating, name))   # pop the weakest and push, one O(log k) step
    return [name for rating, name in sorted(heap, reverse=True)]

stream = [(4.1, "A"), (4.9, "B"), (3.8, "C"), (4.5, "D"), (4.7, "E")]
assert top_k(stream, 3) == ["B", "E", "D"]
```

For n = 20,000 and k = 10: about 20,000 × 4 steps against 20,000 × 15 for a full sort, and the heap version works on a stream you never hold in full. `heapq.nlargest(k, items)` does the same in one call, which is fine to use if you say what it does.

## A second change request: the live median

The tracking screen shows "most orders arrive in about 32 minutes", the **median** delivery time, updated after every delivery. An average is pulled up by one stuck order; a median is not.

The trick is two heaps: a max-heap holding the lower half of the times, and a min-heap holding the upper half. Keep their sizes equal or the lower one bigger by one. The median is then at the top of one or both.

```python
class LiveMedian:
    def __init__(self) -> None:
        self.low: list[int] = []     # max-heap, stored negated
        self.high: list[int] = []    # min-heap

    def add(self, minutes: int) -> None:
        heapq.heappush(self.low, -minutes)
        heapq.heappush(self.high, -heapq.heappop(self.low))   # move low's largest up
        if len(self.high) > len(self.low):
            heapq.heappush(self.low, -heapq.heappop(self.high))

    def median(self) -> float:
        if len(self.low) > len(self.high):
            return float(-self.low[0])
        return (-self.low[0] + self.high[0]) / 2

m = LiveMedian()
for t in (30, 45, 28):
    m.add(t)
assert m.median() == 30.0
m.add(90)                            # a stuck order barely moves it
assert m.median() == 37.5
```

Each delivery costs O(log n); the median is O(1) to read.

:::qa
? Is a heap the same as a sorted list?
No. It only promises the smallest is first. That is why push and pop are O(log n) instead of O(n). If you need everything in order once, sort; if you need the smallest again and again while things change, use a heap.
? Why a min-heap for the k largest?
Because the item you must be ready to throw out is the weakest of your current top k, and a min-heap keeps exactly that one at the top.
? How do I change a rider's free time that is already inside the heap?
`heapq` cannot find or update an item. The usual trick is lazy deletion: push the new entry, remember which one is current (for example in a dict), and skip stale entries when they reach the top. Dijkstra in week 8 does exactly this.
? `heappushpop` or `heapreplace`?
`heapreplace` pops first, then pushes, so the new item always goes in. `heappushpop` pushes first, then pops, so a new item smaller than the top comes straight back out. For "keep the k largest", check `x > heap[0]` and use `heapreplace`, or just call `heappushpop` without the check.
:::

## When not to use it

- You need the k-th smallest once, on data you already have: sorting, or quickselect (average O(n)), is simpler.
- You need to search for arbitrary items or iterate in order: a heap cannot; use a sorted structure or a BST.
- Only the single minimum, with no changes: `min()` is O(n) once and clearer.
- k is close to n: sorting is just as fast and easier to read.

## Try it

:::exercise Which heap?
For each, say min-heap or max-heap and what goes in it: (a) the 5 cheapest dishes from a stream of prices; (b) always serve the order that has waited longest; (c) the 3 restaurants farthest from a hub.
--- answer
(a) A **max**-heap of size 5 (push negated prices): its top is the most expensive of the 5 cheapest, the one to throw out. (b) A min-heap keyed by the time the order arrived: the oldest is the smallest time. (c) A **min**-heap of size 3 keyed by distance: its top is the nearest of the 3 farthest.
:::

:::exercise Rank restaurants by orders
Finish `top_restaurants(orders, k)`: `orders` is a list of restaurant names, one per order placed today. Return the `k` names with the most orders, most first; when two have the same count, the name that comes first alphabetically goes first. Use a heap of size k or `heapq`'s helpers; do not sort every restaurant by hand if you can avoid it.
--- starter python
```python
def top_restaurants(orders: list[str], k: int) -> list[str]:
    ...   # your code
```
--- examples
```python
def test_most_orders_first():
    """Counts 3, 2, 1: the top two by count"""
    assert top_restaurants(["Dosa", "Biryani", "Dosa", "Chaat", "Biryani", "Dosa"], 2) == ["Dosa", "Biryani"]
```
--- tests
```python
def test_ties_go_alphabetically():
    """Equal counts: alphabetical order decides"""
    assert top_restaurants(["Kebab", "Appam", "Kebab", "Appam", "Momo"], 2) == ["Appam", "Kebab"]

def test_k_covers_everyone():
    """k as large as the number of restaurants returns them all, in order"""
    assert top_restaurants(["B", "A", "B"], 2) == ["B", "A"]

def test_single_order():
    """One order, one restaurant"""
    assert top_restaurants(["Idli"], 1) == ["Idli"]

def test_large_day():
    """50,000 orders over 2,000 restaurants"""
    names = [f"R{i % 2000:04d}" for i in range(50_000)] + ["R1999"] * 5 + ["R0001"] * 5
    assert top_restaurants(names, 3) == ["R0001", "R1999", "R0000"]
```
--- hint
Count with `collections.Counter`. Then rank by count descending and name ascending: a key such as `(-count, name)` puts the best first.
--- hint
`heapq.nsmallest(k, counts.items(), key=lambda item: (-item[1], item[0]))` keeps only k at a time.
--- answer
```python
from collections import Counter
import heapq

def top_restaurants(orders: list[str], k: int) -> list[str]:
    counts = Counter(orders)
    best = heapq.nsmallest(k, counts.items(), key=lambda item: (-item[1], item[0]))
    return [name for name, _ in best]
```
:::

## Your toolbox

Added in this lesson:

- The smallest (or largest) again and again while items change: a heap, O(log n) per push or pop.
- `heapq` is a min-heap on a list; negate keys for a max-heap; add a counter to break ties between uncomparable items.
- Top k of a stream: a min-heap of size k, O(n log k), memory k.
- Running median: two heaps for the lower and upper halves.
- Changing an item inside a heap: push the new version and skip stale ones when they surface.

## Interview notes

### What to say out loud

1. "I need the smallest (or largest) item repeatedly, so a heap: O(1) to look at the top, O(log n) to push or pop."
2. For top k: "Sorting is O(n log n). A min-heap of size k is O(n log k) and works on a stream; the heap's top is the weakest of the current top k, so a newcomer only has to beat it."
3. "Python's heapq is a min-heap; for a max-heap I push negated keys."
4. "If two keys tie and the items can't be compared, I add a counter as a tie-breaker in the tuple."
5. For a running median: "Two heaps, a max-heap for the lower half and a min-heap for the upper half, kept within one of each other in size."

### When to reach for it

- "The k largest / smallest / closest / most frequent": keep a heap of size k.
- Repeatedly take the biggest or smallest, change it, put it back (Last Stone Weight, task scheduling, merging k sorted lists).
- A running median or a running best as numbers stream in.

Sorting also answers "top k" in O(n log n). A heap of size k does it in O(n log k) and works on a stream you cannot hold in memory. Say both.

### Python's heapq in five lines

`heapq` is a min-heap on a plain list: `heap[0]` is the smallest. There is no max-heap; push negated numbers (or tuples with a negated key).

```python
import heapq

h: list[int] = []
for x in (5, 1, 8, 3):
    heapq.heappush(h, x)
assert h[0] == 1                                  # peek the smallest, O(1)
assert heapq.heappop(h) == 1 and h[0] == 3        # pop, O(log n)

nums = [5, 1, 8, 3, 9, 2]
heapq.heapify(nums)                               # O(n), in place
assert [heapq.heappop(nums) for _ in range(3)] == [1, 2, 3]

maxh = [-x for x in (5, 1, 8)]                    # max-heap by negating
heapq.heapify(maxh)
assert -maxh[0] == 8
assert heapq.nlargest(2, [5, 1, 8, 3]) == [8, 5] and heapq.nsmallest(2, [5, 1, 8, 3]) == [1, 3]
```

Tuples compare item by item, so `(priority, item)` works until two priorities tie and the items cannot be compared (two dicts, two custom objects). Add a counter as a tie-breaker: `(priority, next(counter), item)`.

### Template: top k with a heap of size k

To keep the k largest, keep a **min**-heap of size k: its smallest is the weakest of the current top k, so a newcomer only has to beat `heap[0]`.

```python
def k_largest(nums: list[int], k: int) -> list[int]:
    heap: list[int] = []
    for x in nums:
        if len(heap) < k:
            heapq.heappush(heap, x)
        elif x > heap[0]:
            heapq.heapreplace(heap, x)            # pop the smallest and push x, one O(log k) step
    return sorted(heap, reverse=True)

assert k_largest([3, 2, 1, 5, 6, 4], 2) == [6, 5]
assert k_largest([3, 2, 3, 1, 2, 4, 5, 5, 6], 4) == [6, 5, 5, 4]
```

The k closest points to the origin flip it: keep a max-heap of size k on distance (push the negated distance), and drop the farthest when a closer point arrives.

```python
def k_closest(points: list[list[int]], k: int) -> list[list[int]]:
    heap: list[tuple[int, int, int]] = []          # (-distance², x, y)
    for x, y in points:
        d = x * x + y * y                         # no sqrt needed to compare
        if len(heap) < k:
            heapq.heappush(heap, (-d, x, y))
        elif -d > heap[0][0]:                     # closer than the farthest kept
            heapq.heapreplace(heap, (-d, x, y))
    return sorted([[x, y] for _, x, y in heap])

assert k_closest([[1, 3], [-2, 2]], 1) == [[-2, 2]]
assert k_closest([[3, 3], [5, -1], [-2, 4]], 2) == [[-2, 4], [3, 3]]
```

### Traced example: Last Stone Weight

Smash the two heaviest stones; if they differ, the difference goes back. Stones [2, 7, 4, 1, 8, 1].

```python
def last_stone_weight(stones: list[int]) -> int:
    heap = [-s for s in stones]
    heapq.heapify(heap)
    while len(heap) > 1:
        a, b = -heapq.heappop(heap), -heapq.heappop(heap)    # a >= b
        if a != b:
            heapq.heappush(heap, -(a - b))
    return -heap[0] if heap else 0

assert last_stone_weight([2, 7, 4, 1, 8, 1]) == 1 and last_stone_weight([1]) == 1 and last_stone_weight([3, 3]) == 0
```

| heap (as weights) | smash | back in |
| --- | --- | --- |
| 8 7 4 2 1 1 | 8 and 7 | 1 |
| 4 2 1 1 1 | 4 and 2 | 2 |
| 2 1 1 1 | 2 and 1 | 1 |
| 1 1 1 | 1 and 1 | nothing |
| 1 | done | answer 1 |

### Two heaps: the running median

Keep the lower half in a max-heap and the upper half in a min-heap, with sizes equal or the lower half one bigger. The median is the top of the lower half, or the average of both tops.

```python
class MedianFinder:
    def __init__(self) -> None:
        self.low: list[int] = []                  # max-heap (negated)
        self.high: list[int] = []                 # min-heap

    def add(self, x: int) -> None:
        heapq.heappush(self.low, -x)
        heapq.heappush(self.high, -heapq.heappop(self.low))    # largest of low moves up
        if len(self.high) > len(self.low):
            heapq.heappush(self.low, -heapq.heappop(self.high))

    def median(self) -> float:
        if len(self.low) > len(self.high):
            return float(-self.low[0])
        return (-self.low[0] + self.high[0]) / 2

m = MedianFinder()
seen = []
for x in (5, 15, 1, 3):
    m.add(x)
    seen.append(m.median())
assert seen == [5.0, 10.0, 5.0, 4.0]
```

### Complexity to say out loud

Push and pop O(log n), peek O(1), `heapify` O(n). Top k over n items with a size-k heap: O(n log k) time, O(k) memory. Two-heap median: O(log n) per add, O(1) per query.

### Bugs that cost people the round

- Using a min-heap of size k for the k smallest (you need a max-heap there, and the other way round).
- Forgetting to negate back when reading a max-heap.
- Tuples whose second item cannot be compared when the first ties.
- Calling `heapq.heappop` on an empty list, or reading `heap[0]` of an empty heap.
- For Kth Largest in an Array, mention Quickselect: O(n) on average, O(n²) worst case, and harder to write correctly. The heap answer is the safe one in a round.

### Order to solve this week

Kth Largest Element in a Stream, Last Stone Weight, K Closest Points to Origin, Kth Largest Element in an Array. Stretch: Task Scheduler (max-heap plus a cooldown queue, or the counting formula), Find Median from Data Stream.
