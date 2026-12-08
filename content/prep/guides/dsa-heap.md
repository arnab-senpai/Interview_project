---
id: dsa-heap
title: "Heaps and top-k"
track: dsa
kind: primer
patternId: heap
minutes: 30
summary: "When you need the smallest or largest item again and again, or the best k of many: a heap gives the top in O(1) and each push or pop in O(log n)."
sources:
  - { title: "Python docs, heapq: heap queue algorithm", url: "https://docs.python.org/3/library/heapq.html" }
lastVerified: 2026-12-08
---

## When to reach for it

- "The k largest / smallest / closest / most frequent": keep a heap of size k.
- Repeatedly take the biggest or smallest, change it, put it back (Last Stone Weight, task scheduling, merging k sorted lists).
- A running median or a running best as numbers stream in.

Sorting also answers "top k" in O(n log n). A heap of size k does it in O(n log k) and works on a stream you cannot hold in memory. Say both.

## Python's heapq in five lines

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

## Template: top k with a heap of size k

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

## Traced example: Last Stone Weight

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

## Two heaps: the running median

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

## Complexity to say out loud

Push and pop O(log n), peek O(1), `heapify` O(n). Top k over n items with a size-k heap: O(n log k) time, O(k) memory. Two-heap median: O(log n) per add, O(1) per query.

## Bugs that cost people the round

- Using a min-heap of size k for the k smallest (you need a max-heap there, and the other way round).
- Forgetting to negate back when reading a max-heap.
- Tuples whose second item cannot be compared when the first ties.
- Calling `heapq.heappop` on an empty list, or reading `heap[0]` of an empty heap.
- For Kth Largest in an Array, mention Quickselect: O(n) on average, O(n²) worst case, and harder to write correctly. The heap answer is the safe one in a round.

## Order to solve this week

Kth Largest Element in a Stream, Last Stone Weight, K Closest Points to Origin, Kth Largest Element in an Array. Stretch: Task Scheduler (max-heap plus a cooldown queue, or the counting formula), Find Median from Data Stream.
