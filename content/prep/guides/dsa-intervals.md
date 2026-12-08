---
id: dsa-intervals
title: "Intervals"
track: dsa
kind: primer
patternId: intervals
minutes: 25
summary: "Sort by start (or by end, when you are choosing which to keep), then make one pass comparing each interval with the last one you kept."
sources:
  - { title: "Kleinberg and Tardos, Algorithm Design (2005), section 4.1: interval scheduling, the greedy algorithm stays ahead" }
  - { title: "Python docs, sorting how-to (key functions)", url: "https://docs.python.org/3/howto/sorting.html" }
lastVerified: 2026-12-08
---

## When to reach for it

- Meetings, bookings, ranges, time slots: anything given as [start, end] pairs.
- "Merge overlapping", "insert into a sorted list of ranges", "how many rooms", "remove the fewest so none overlap", "can one person attend all".

First question to ask: do [1, 2] and [2, 3] overlap? LeetCode's Merge Intervals says yes (they touch and merge into [1, 3]); for meetings, a meeting ending at 2 and one starting at 2 usually do not clash. The answer decides `<` versus `<=`. Say which one you use.

## Template 1: sort by start, merge into the last kept

```python
def merge(intervals: list[list[int]]) -> list[list[int]]:
    out: list[list[int]] = []
    for start, end in sorted(intervals):          # sorts by start, then end
        if out and start <= out[-1][1]:           # overlaps (or touches) the last kept
            out[-1][1] = max(out[-1][1], end)     # max: the new one may sit inside
        else:
            out.append([start, end])
    return out

assert merge([[1, 3], [2, 6], [8, 10], [15, 18]]) == [[1, 6], [8, 10], [15, 18]]
assert merge([[1, 4], [4, 5]]) == [[1, 5]]
assert merge([[1, 10], [2, 3]]) == [[1, 10]]      # contained: the max matters
```

## Template 1b: insert into sorted, non-overlapping ranges

Three phases in one pass: ranges entirely before the new one, ranges that overlap it (absorb them), ranges after it. O(n), no sort needed.

```python
def insert(intervals: list[list[int]], new: list[int]) -> list[list[int]]:
    out, i, n = [], 0, len(intervals)
    start, end = new
    while i < n and intervals[i][1] < start:      # ends before the new one starts
        out.append(intervals[i]); i += 1
    while i < n and intervals[i][0] <= end:       # overlaps: grow the new one
        start, end = min(start, intervals[i][0]), max(end, intervals[i][1]); i += 1
    out.append([start, end])
    out.extend(intervals[i:])
    return out

assert insert([[1, 3], [6, 9]], [2, 5]) == [[1, 5], [6, 9]]
assert insert([[1, 2], [3, 5], [6, 7], [8, 10], [12, 16]], [4, 8]) == [[1, 2], [3, 10], [12, 16]]
assert insert([], [5, 7]) == [[5, 7]]
```

## Template 2: sort by end, keep what finishes first

To keep the most non-overlapping intervals (and so remove the fewest), always keep the one that ends earliest: it leaves the most room for the rest. This is the classic greedy proof (see the greedy primer): swapping any chosen interval for one that ends earlier never makes the answer worse.

```python
def erase_overlap_intervals(intervals: list[list[int]]) -> int:
    removed, last_end = 0, float("-inf")
    for start, end in sorted(intervals, key=lambda iv: iv[1]):
        if start >= last_end:                     # touching is fine on this problem
            last_end = end
        else:
            removed += 1                          # overlaps the kept one, which ends sooner
    return removed

assert erase_overlap_intervals([[1, 2], [2, 3], [3, 4], [1, 3]]) == 1
assert erase_overlap_intervals([[1, 2], [1, 2], [1, 2]]) == 2
assert erase_overlap_intervals([[1, 2], [2, 3]]) == 0
```

Traced on [[1, 2], [2, 3], [3, 4], [1, 3]], sorted by end: [1, 2], [2, 3], [1, 3], [3, 4].

| interval | last end before | keep or remove | last end after |
| --- | --- | --- | --- |
| [1, 2] | -inf | keep | 2 |
| [2, 3] | 2 | keep (touching) | 3 |
| [1, 3] | 3 | remove | 3 |
| [3, 4] | 3 | keep | 4 |

## Template 3: count overlaps with a sweep

"How many rooms" is "the most intervals open at one moment". Sort starts and ends separately, walk through time, +1 at a start, -1 at an end. Process an end before a start at the same time if a meeting ending at 10 frees the room for one starting at 10.

```python
def min_rooms(meetings: list[list[int]]) -> int:
    events = sorted([(s, 1) for s, _ in meetings] + [(e, -1) for _, e in meetings])
    # (10, -1) sorts before (10, 1): the room frees before the next meeting takes it
    best = cur = 0
    for _, delta in events:
        cur += delta
        best = max(best, cur)
    return best

assert min_rooms([[0, 30], [5, 10], [15, 20]]) == 2
assert min_rooms([[7, 10], [2, 4]]) == 1
assert min_rooms([[1, 10], [10, 20]]) == 1
```

The other common answer keeps a min-heap of end times: sort by start, pop every room whose meeting has ended, push the new end; the heap's largest size is the answer. Same O(n log n).

## Complexity to say out loud

O(n log n) for the sort, O(n) for the pass. Insert into an already sorted list is O(n).

## Bugs that cost people the round

- Touching intervals: decide `<` or `<=` from the problem, not by habit.
- Forgetting `max` when merging, so a contained interval shrinks the merged one.
- Sorting by start when choosing what to keep (Template 2 needs sort by end).
- Mutating the input list in place when the caller still needs it; copy if unsure.

## Order to solve this week

Merge Intervals, Insert Interval, Non-overlapping Intervals. Also try Meeting Rooms and Meeting Rooms II on LeetCode if your account has them, or as the `min_rooms` drill above. Stretch: Minimum Interval to Include Each Query (sort the queries too, and use a heap).
