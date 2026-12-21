---
id: dsa-intervals
title: "Intervals, on Thali's kitchen slots and rider shifts"
track: dsa
kind: primer
format: lesson
patternId: intervals
minutes: 45
summary: "Anything given as [start, end]: sort by start to merge, sort by end to choose what to keep, and sweep through the starts and ends to count overlaps. Learned on a restaurant's busy slots, a new booking and the riders needed at the dinner peak."
sources:
  - { title: "Kleinberg and Tardos, Algorithm Design (2005), section 4.1: interval scheduling, the greedy algorithm stays ahead" }
  - { title: "Python docs, sorting how-to (key functions)", url: "https://docs.python.org/3/howto/sorting.html" }
  - { title: "Thali, its restaurants and its numbers are a made-up app used as a running example" }
lastVerified: 2026-12-21
---

## Before you start

You need `sorted` with a `key`, tuples, and lists of lists. About 45 minutes with the exercises. Times in this lesson are minutes after the restaurant opens, so 0 is opening time and 600 is ten hours later.

## The situation: when is the kitchen busy?

Anna's Kitchen, a Thali restaurant in Bengaluru, blocks out kitchen time on its tablet: a bulk office lunch from minute 120 to 180, a catering prep from 150 to 200, a deep clean from 400 to 430. Three cooks add blocks during the day, in any order, and blocks overlap.

The app has to show the owner one clean line: "kitchen busy 120 to 200, 400 to 430". So you need to **merge** overlapping blocks.

:::think
Before reading on: how would you merge them if the blocks arrive in random order? How many pairs would you compare? Now imagine the blocks were already in order of start time. What is the only block a new one could overlap with?
:::

## The obvious fix, and why it hurts

Compare every block with every other block; whenever two overlap, replace them with one bigger block, and start again until nothing changes.

```python
def merge_slow(blocks: list[list[int]]) -> list[list[int]]:
    blocks = [b[:] for b in blocks]
    changed = True
    while changed:
        changed = False
        for i in range(len(blocks)):
            for j in range(i + 1, len(blocks)):
                a, b = blocks[i], blocks[j]
                if a[0] <= b[1] and b[0] <= a[1]:          # they overlap
                    blocks[i] = [min(a[0], b[0]), max(a[1], b[1])]
                    del blocks[j]
                    changed = True
                    break
            if changed:
                break
    return sorted(blocks)

assert merge_slow([[400, 430], [150, 200], [120, 180]]) == [[120, 200], [400, 430]]
```

It works, but every merge restarts an O(n²) scan, so the worst case is about O(n³). With a few thousand bookings across a city's restaurants, that is too slow, and the code is hard to trust.

## The idea: sort by start, then look only at the last block you kept

Once the blocks are sorted by start, a new block can only overlap **the last block you kept**: every earlier kept block ends before that one starts. So one pass is enough:

- if the new block starts before (or when) the last kept one ends, stretch the last one;
- otherwise, it starts a new busy period.

An analogy: painting stripes on a wall from left to right. You only ever look at the stripe you just painted; if the next one starts inside it, you paint on, otherwise you leave a gap.

```python
def merge(blocks: list[list[int]]) -> list[list[int]]:
    out: list[list[int]] = []
    for start, end in sorted(blocks):              # by start, then end
        if out and start <= out[-1][1]:            # overlaps (or touches) the last kept
            out[-1][1] = max(out[-1][1], end)      # max: the new one may sit inside
        else:
            out.append([start, end])
    return out

assert merge([[400, 430], [150, 200], [120, 180]]) == [[120, 200], [400, 430]]
assert merge([[120, 300], [150, 200]]) == [[120, 300]]   # contained: without max it would shrink
```

Step by step on [[400, 430], [150, 200], [120, 180]], sorted to [120, 180], [150, 200], [400, 430]:

| block | last kept before | overlaps? | out after |
| --- | --- | --- | --- |
| [120, 180] | none | no | [[120, 180]] |
| [150, 200] | [120, 180] | 150 ≤ 180, yes | [[120, 200]] |
| [400, 430] | [120, 200] | 400 > 200, no | [[120, 200], [400, 430]] |

O(n log n) for the sort and O(n) for the pass.

### Touching blocks: decide on purpose

Do [120, 180] and [180, 200] overlap? For the kitchen screen, showing "busy 120 to 200" is right, so they merge (`<=`). For a rider, a delivery ending at minute 180 and one starting at 180 do **not** clash (`<`). Interviewers watch for this: say which one you use and why. LeetCode's Merge Intervals merges touching intervals.

## The change request: add one booking

A customer books a party prep from 190 to 410. The kitchen's busy list is already merged and sorted: [[120, 200], [400, 430], [500, 520]]. You could append and re-run `merge`, but the list is already in order, so one O(n) pass will do. Walk it in three phases:

1. blocks that end before the new one starts: copy them;
2. blocks that overlap it: absorb them into the new one;
3. everything after: copy.

```python
def insert(blocks: list[list[int]], new: list[int]) -> list[list[int]]:
    out, i, n = [], 0, len(blocks)
    start, end = new
    while i < n and blocks[i][1] < start:         # entirely before
        out.append(blocks[i]); i += 1
    while i < n and blocks[i][0] <= end:          # overlapping: grow the new one
        start, end = min(start, blocks[i][0]), max(end, blocks[i][1]); i += 1
    out.append([start, end])
    out.extend(blocks[i:])                        # entirely after
    return out

assert insert([[120, 200], [400, 430], [500, 520]], [190, 410]) == [[120, 430], [500, 520]]
assert insert([[120, 200]], [10, 20]) == [[10, 20], [120, 200]]
```

## A second change request: how many riders at the peak?

Ops in Bengaluru wants to know how many riders must be on shift at dinner. Each delivery is [pickup, drop]. A rider who drops at minute 610 can pick up at 610. The answer is the **most deliveries happening at the same moment**.

:::think
Sorting by pickup and merging does not answer this: merging tells you when riders are busy, not how many. What would you track if you walked through the evening minute by minute?
:::

Walk through time and keep a counter: +1 when a delivery starts, -1 when it ends. The highest the counter ever reaches is the answer. You do not need every minute, only the moments when something changes, so turn each delivery into two **events** and sort them. Think of a turnstile at a stadium gate: you only need the clicks in and out to know the biggest crowd.

```python
def peak(deliveries: list[list[int]]) -> int:
    events = [(s, 1) for s, _ in deliveries] + [(e, -1) for _, e in deliveries]
    events.sort()              # at the same minute, (610, -1) sorts before (610, 1): drop first
    best = cur = 0
    for _, change in events:
        cur += change
        best = max(best, cur)
    return best

dinner = [[600, 630], [605, 640], [610, 625], [625, 650], [640, 660]]
assert peak(dinner) == 3
assert peak([[600, 610], [610, 620]]) == 1        # touching: one rider does both
```

| minute | event | riders out |
| --- | --- | --- |
| 600 | pickup | 1 |
| 605 | pickup | 2 |
| 610 | pickup | **3** |
| 625 | drop | 2 |
| 625 | pickup | 3 |
| 630 | drop | 2 |
| 640 | drop | 1 |
| 640 | pickup | 2 |
| 650 | drop | 1 |
| 660 | drop | 0 |

The tie rule matters: if pickups sorted before drops at the same minute, [[600, 610], [610, 620]] would wrongly need 2 riders. This is the same answer as Meeting Rooms II; the other common solution keeps a min-heap of end times (week 5's heap lesson).

## A third change request: one rider, the most deliveries

A part-time rider can take pickups from a list of offered slots but can only do one at a time. Which should they accept to finish the **most** deliveries?

Sort by **end** and take every slot that starts after the last accepted one ends. The slot that ends first leaves the most of the evening free; swapping any accepted slot for one that ends earlier never makes things worse. That argument is the heart of the greedy lesson, which comes next this week.

```python
def most_deliveries(slots: list[list[int]]) -> int:
    taken, free_at = 0, float("-inf")
    for start, end in sorted(slots, key=lambda s: s[1]):
        if start >= free_at:
            taken += 1
            free_at = end
    return taken

assert most_deliveries([[600, 700], [610, 620], [620, 640], [650, 660]]) == 3
```

Sorting by start here would grab [600, 700] first and lose two deliveries. "Remove the fewest so none overlap" (Non-overlapping Intervals) is the same thing: total minus `most_deliveries`.

:::qa
? Why not sort by end for merging too?
Merging needs every block that overlaps the current busy period to arrive next to it. Sorted by end, a long block that started early can come after short blocks it covers, and one pass misses the overlap. Sort by start to merge; sort by end to choose.
? Do I sort `[start, end]` lists with a key?
`sorted(blocks)` already sorts by start, then by end, because lists compare item by item. Use `key=lambda b: b[1]` only when you want end first.
? What if the input is already sorted?
Say so and skip the sort: Insert Interval is O(n) because of it. Ask the interviewer if you are not told.
? Does `merge` change the input?
Not as written: it unpacks `start, end` and appends a new list, so `out` never shares a list with the input. Write `out.append(block)` instead and the later `out[-1][1] = ...` quietly changes the caller's block.
:::

## When not to use it

- The question is about single points (which minutes are busy, with small numbers): a difference array or a simple count per minute can be simpler.
- You need "which booking overlaps this one?" many times while bookings change: an interval tree or a sorted structure, not a re-sort each time.
- You need the most **value** of non-overlapping slots (each with a different payout), not the most slots: sorting by end is no longer enough; that is dynamic programming (weighted interval scheduling).

## Try it

:::exercise Sort by what?
For each, say what you sort by and which template you use: (a) show a rider's busy periods on their shift screen; (b) the fewest delivery vans so that no two orders in the same van overlap; (c) accept the most catering bookings for one kitchen.
--- answer
(a) Sort by start and merge (touching periods merge, since the screen shows busy time). (b) Events sorted by time, drops before pickups at the same minute; the peak count is the number of vans. (c) Sort by end and keep each booking that starts after the last accepted one ends.
:::

:::exercise Free windows for a walk-in order
Finish `free_windows(busy, open_at, close_at)`: `busy` is a list of `[start, end]` kitchen blocks in any order, possibly overlapping, and some may start before opening or run past closing. Return the windows inside `[open_at, close_at]` when the kitchen is free, sorted, as `[start, end]` lists. Blocks that touch leave no free window between them, and a window of zero length is not a window.
--- starter python
```python
def free_windows(busy: list[list[int]], open_at: int, close_at: int) -> list[list[int]]:
    ...   # your code
```
--- examples
```python
def test_two_gaps():
    """Busy 120-200 and 400-430 inside a 0-600 day"""
    assert free_windows([[400, 430], [150, 200], [120, 180]], 0, 600) == [[0, 120], [200, 400], [430, 600]]
```
--- tests
```python
def test_touching_blocks_leave_no_gap():
    """[100, 200] and [200, 300] touch: no zero-length window between them"""
    assert free_windows([[200, 300], [100, 200]], 100, 400) == [[300, 400]]

def test_blocks_outside_hours_are_clipped():
    """A block before opening and one past closing"""
    assert free_windows([[-30, 40], [550, 700]], 0, 600) == [[40, 550]]

def test_no_blocks():
    """Nothing booked: the whole day is free"""
    assert free_windows([], 0, 600) == [[0, 600]]

def test_fully_booked():
    """One block covers the day"""
    assert free_windows([[0, 300], [250, 600]], 0, 600) == []

def test_contained_block():
    """A small block inside a big one must not shorten it"""
    assert free_windows([[100, 500], [200, 300]], 0, 600) == [[0, 100], [500, 600]]

def test_input_not_changed():
    """The caller's list keeps its order and values"""
    busy = [[300, 400], [100, 350]]
    free_windows(busy, 0, 600)
    assert busy == [[300, 400], [100, 350]]

def test_many_blocks():
    """20,000 blocks of 5 minutes every 10 minutes"""
    busy = [[t, t + 5] for t in range(0, 200_000, 10)][::-1]
    out = free_windows(busy, 0, 200_000)
    assert len(out) == 20_000 and out[0] == [5, 10] and out[-1] == [199_995, 200_000]
```
--- hint
Merge first (sort by start, compare with the last kept, copy each block so the input stays as it was). The free windows are then the gaps between consecutive merged blocks.
--- hint
Walk the merged blocks with a cursor that starts at `open_at`: if a block starts after the cursor, `[cursor, min(start, close_at)]` is free; then move the cursor to `max(cursor, end)`. At the end, `[cursor, close_at]` is free if the cursor is still before closing.
--- answer
```python
def free_windows(busy: list[list[int]], open_at: int, close_at: int) -> list[list[int]]:
    merged: list[list[int]] = []
    for start, end in sorted(busy):
        if merged and start <= merged[-1][1]:
            merged[-1][1] = max(merged[-1][1], end)
        else:
            merged.append([start, end])
    out, cursor = [], open_at
    for start, end in merged:
        if start > cursor and cursor < close_at:
            out.append([cursor, min(start, close_at)])
        cursor = max(cursor, end)
    if cursor < close_at:
        out.append([cursor, close_at])
    return out
```
:::

## Your toolbox

Added in this lesson:

- Merge or insert: sort by start, compare only with the last kept, take the `max` of the ends.
- Already sorted? Insert in one O(n) pass: before, overlapping, after.
- How many at once (rooms, riders, vans): +1/-1 events, sorted, running count; decide the tie order on purpose.
- Keep the most non-overlapping: sort by end, take whatever finishes first.
- Touching intervals: ask, then choose `<` or `<=`.

## Interview notes

### What to say out loud

1. "First, do intervals that touch, like [1, 2] and [2, 3], count as overlapping here? That decides `<` or `<=`."
2. For merging or inserting: "Sort by start; then each interval only needs comparing with the last one I kept. O(n log n) for the sort, O(n) for the pass."
3. For keeping the most (removing the fewest): "Sort by end and keep whatever finishes first; it leaves the most room. Swapping any choice for one that ends earlier never hurts."
4. For "how many at once" (rooms, riders, cars): "Turn every interval into a +1 at its start and a -1 at its end, sort the events, and track the running count; the peak is the answer."
5. "I'll copy the input before sorting if the caller still needs it in the original order."

### When to reach for it

- Meetings, bookings, ranges, time slots: anything given as [start, end] pairs.
- "Merge overlapping", "insert into a sorted list of ranges", "how many rooms", "remove the fewest so none overlap", "can one person attend all".

First question to ask: do [1, 2] and [2, 3] overlap? LeetCode's Merge Intervals says yes (they touch and merge into [1, 3]); for meetings, a meeting ending at 2 and one starting at 2 usually do not clash. The answer decides `<` versus `<=`. Say which one you use.

### Template 1: sort by start, merge into the last kept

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

### Template 1b: insert into sorted, non-overlapping ranges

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

### Template 2: sort by end, keep what finishes first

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

### Template 3: count overlaps with a sweep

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

### Complexity to say out loud

O(n log n) for the sort, O(n) for the pass. Insert into an already sorted list is O(n).

### Bugs that cost people the round

- Touching intervals: decide `<` or `<=` from the problem, not by habit.
- Forgetting `max` when merging, so a contained interval shrinks the merged one.
- Sorting by start when choosing what to keep (Template 2 needs sort by end).
- Mutating the input list in place when the caller still needs it; copy if unsure.

### Order to solve this week

Merge Intervals, Insert Interval, Non-overlapping Intervals. Also try Meeting Rooms and Meeting Rooms II on LeetCode if your account has them, or as the `min_rooms` drill above. Stretch: Minimum Interval to Include Each Query (sort the queries too, and use a heap).
