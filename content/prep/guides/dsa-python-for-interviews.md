---
id: dsa-python-for-interviews
title: "Python for interviews"
track: dsa
kind: primer
minutes: 30
summary: "Turn work Python into interview Python: the Python you need first, the standard-library tools, what each operation costs, the solve loop, and the traps that lose points."
sources:
  - { title: "Python docs, collections: Counter, defaultdict, deque", url: "https://docs.python.org/3/library/collections.html" }
  - { title: "Python docs, heapq", url: "https://docs.python.org/3/library/heapq.html" }
  - { title: "Python docs, bisect", url: "https://docs.python.org/3/library/bisect.html" }
  - { title: "Python docs, functools.cache", url: "https://docs.python.org/3/library/functools.html#functools.cache" }
  - { title: "Python wiki, TimeComplexity", url: "https://wiki.python.org/moin/TimeComplexity" }
lastVerified: 2026-12-21
---

## How to use this page

**New to interview problems?** Read "The Python you need first" and "What operations cost" today, and skim the rest. Words such as heap and backtracking get a lesson of their own later. Come back to a section when a problem needs it.

**You write Python at work, and interviews are years ago?** You have not lost the engineering. You have lost speed with a small toolbox: `Counter`, `deque`, `heapq`, `bisect`, slicing, and a few traps that quietly make code slow or wrong. Skip the next section, and read the others once now.

## The Python you need first

An interview problem is nearly always **one function**. Something goes in, something comes out, and hidden tests call it many times. There is no web page and no file.

You can solve most easy problems with what is in this one function:

```python
def busy_days(orders: list[int], limit: int) -> dict[int, int]:
    """Which days had more orders than the limit? Day number -> orders."""
    busy = {}                                  # a dictionary: key -> value
    for day, count in enumerate(orders):       # the position and the item, together
        if count > limit:
            busy[day] = count                  # add or change an entry
    return busy

assert busy_days([4, 9, 2, 7], 5) == {1: 9, 3: 7}   # says nothing when it is right
assert busy_days([], 5) == {}                       # always try the empty input
```

Read it once more, and find these five things:

- **`list[int]` and `-> dict[int, int]`** are type hints. They tell the reader what goes in and what comes out. Python does not check them.
- **`for day, count in enumerate(orders)`** gives you position and item at once. Positions start at **0**, so four items have the positions 0 to 3.
- **`{}`** makes an empty dictionary. `day in busy` asks whether a key is there, and `busy.get(day, 0)` gives 0 when it is not.
- **`return`** ends the function at once, also from inside a loop.
- **`assert`** is a small test. It stops the program when the condition is false. Write two for each function.

And these are the pieces of a list that you will use every day:

```python
scores = [31, 78, 12]
scores.append(50)                 # add at the end
assert scores[0] == 31            # the first item
assert scores[-1] == 50           # the last item
assert scores[1:3] == [78, 12]    # from position 1 up to, not including, 3
assert len(scores) == 4
assert list(range(3)) == [0, 1, 2]
```

If all of this was easy to read, you know enough Python to start. If a line was new, change it in the editor of any exercise and see what happens. That teaches more than reading on.

## The solve loop, every problem

Interviewers score the same four things on every problem: problem solving, code, testing and communication. This loop hits all four.

1. **Restate.** Inputs, output, constraints. Ask: sorted? duplicates? negatives? empty input?
2. **Read the constraints for the target complexity** (table below).
3. **Brute force first, out loud,** with its complexity. Then name what makes it slow.
4. **Name the pattern.** Write the plan as 3 to 5 comments.
5. **Code it, then dry-run** one normal case and two edge cases by hand before you press Run.
6. **Say time and space.**

Timebox: easy 15 minutes, medium 25, hard 40. Stuck at the end? Read only the approach, never the code, then close it and write the code yourself. Log it as "hint" so it comes back for a re-solve.

## Constraints tell you the complexity

| n up to | What fits in about a second | Usual patterns |
| --- | --- | --- |
| 20 | O(2ⁿ) or O(n!) for n ≤ 10 | Backtracking, bitmasks |
| 500 | O(n³) | DP over intervals or pairs |
| 10⁴ | O(n²) | Two nested loops, 2-D DP |
| 10⁵ to 10⁶ | O(n log n) or O(n) | Sorting, heap, hashing, two pointers, sliding window |
| Answer up to 10⁹ with a yes/no test | O(n log(range)) | Binary search on the answer |

Python runs roughly 10⁷ simple steps a second, so stay a little under these numbers.

## What operations cost

| Operation | Cost | Watch for |
| --- | --- | --- |
| `list.append`, `list.pop()` | O(1) amortized | |
| `list.pop(0)`, `list.insert(0, x)`, `x in list` | O(n) | Use `deque` or a `set` instead |
| `dict` and `set`: get, set, `in` | O(1) average | |
| Slicing `a[i:j]` | O(j - i) | It copies |
| `s += ch` in a loop | Up to O(n²) in total | Append to a list, then `"".join` |
| `sorted()`, `list.sort()` | O(n log n) | `.sort()` returns `None` |
| `heappush`, `heappop` | O(log n) | Min-heap only |
| `heapify` | O(n) | |
| `bisect_left`, `bisect_right` | O(log n) | `insort` is O(n) because it shifts the list |
| `deque.append`, `deque.popleft` | O(1) | |

## The toolbox in one block

```python
from collections import Counter, defaultdict, deque
import heapq
from bisect import bisect_left, bisect_right
from functools import cache

counts = Counter("banana")                     # Counter({'a': 3, 'n': 2, 'b': 1})
assert counts.most_common(1) == [("a", 3)]
assert Counter("listen") == Counter("silent")  # anagram check in one line

groups = defaultdict(list)                     # no KeyError on first use
for word in ["eat", "tea", "tan"]:
    groups["".join(sorted(word))].append(word)
assert groups["aet"] == ["eat", "tea"]

q = deque([1, 2])                              # a queue: O(1) at both ends
q.append(3)
assert q.popleft() == 1

heap = [5, 1, 4]
heapq.heapify(heap)                            # min-heap in place, O(n)
heapq.heappush(heap, -10)                      # for a max-heap, push negatives
assert heapq.heappop(heap) == -10
assert heapq.nsmallest(2, [7, 3, 9, 1]) == [1, 3]

nums = [1, 2, 2, 2, 5]                         # bisect needs sorted input
assert bisect_left(nums, 2) == 1               # first index where 2 could go
assert bisect_right(nums, 2) == 4              # one past the last 2

pairs = [("b", 2), ("a", 2), ("c", 1)]
pairs.sort(key=lambda p: (-p[1], p[0]))        # by count descending, then name
assert pairs == [("a", 2), ("b", 2), ("c", 1)]

@cache                                         # memoise a recursive function
def fib(n: int) -> int:
    return n if n < 2 else fib(n - 1) + fib(n - 2)
assert fib(60) == 1548008755920
```

## Node classes you must write from memory

LeetCode gives you these, but a live round or an OA may not. Write them in under a minute.

```python
from typing import Optional

class ListNode:
    def __init__(self, val: int = 0, next: "Optional[ListNode]" = None):
        self.val = val
        self.next = next

class TreeNode:
    def __init__(self, val: int = 0, left: "Optional[TreeNode]" = None, right: "Optional[TreeNode]" = None):
        self.val = val
        self.left = left
        self.right = right

def build_list(values: list[int]) -> Optional[ListNode]:
    dummy = tail = ListNode()
    for v in values:
        tail.next = ListNode(v)
        tail = tail.next
    return dummy.next

def to_values(head: Optional[ListNode]) -> list[int]:
    out = []
    while head:
        out.append(head.val)
        head = head.next
    return out

assert to_values(build_list([1, 2, 3])) == [1, 2, 3]
```

## Traps that cost points

Each block below runs, and shows the wrong result next to the right one.

```python
# 1. Grids: [[0] * n] * m makes m references to ONE row.
bad = [[0] * 3] * 2
bad[0][0] = 1
assert bad == [[1, 0, 0], [1, 0, 0]]           # both rows changed
good = [[0] * 3 for _ in range(2)]
good[0][0] = 1
assert good == [[1, 0, 0], [0, 0, 0]]

# 2. // floors toward minus infinity; int(a / b) truncates toward zero.
assert -7 // 2 == -4
assert int(-7 / 2) == -3                       # what Evaluate Reverse Polish Notation wants

# 3. A mutable default argument is shared by every call.
def add_bad(x, acc=[]):
    acc.append(x)
    return acc
add_bad(1)
assert add_bad(2) == [1, 2]                    # surprise
def add_good(x, acc=None):
    acc = [] if acc is None else acc
    acc.append(x)
    return acc
add_good(1)
assert add_good(2) == [2]

# 4. In backtracking, store a copy of the path.
res, path = [], []
for x in (1, 2):
    path.append(x)
    res.append(path)                           # bug: the same list twice
assert res == [[1, 2], [1, 2]]
res, path = [], []
for x in (1, 2):
    path.append(x)
    res.append(path[:])                        # fix: a snapshot
assert res == [[1], [1, 2]]

# 5. Heap tuples compare item by item; add a tiebreak before anything uncomparable.
import heapq
class Job:
    pass
heap = []
heapq.heappush(heap, (1, 0, Job()))            # (priority, counter, object)
heapq.heappush(heap, (1, 1, Job()))            # without the counter: TypeError
assert heap[0][1] == 0
```

Two more you cannot show in a small block:

- **Recursion limit.** Python stops at about 1,000 nested calls. A DFS on a path-shaped tree or grid with 10⁴ cells needs an explicit stack, or `sys.setrecursionlimit` plus a note to the interviewer.
- **Integer size.** Python ints never overflow. Problems that say "32-bit" (Reverse Integer, Sum of Two Integers) need you to mask with `0xFFFFFFFF` yourself.

## Reading input in an online assessment

LeetCode calls your function. HackerRank-style OAs often hand you raw text on standard input instead. Practise this shape once so it is not new on the day:

```python
import sys

def solve(nums: list[int], k: int) -> int:
    return sum(sorted(nums, reverse=True)[:k])

def main(text: str) -> str:
    data = text.split()                        # every token, across all lines
    n, k = int(data[0]), int(data[1])
    nums = list(map(int, data[2:2 + n]))
    return str(solve(nums, k))

assert main("5 2\n4 1 9 3 7\n") == "16"

if __name__ == "__main__":
    print(main(sys.stdin.read()))
```

Read everything at once with `sys.stdin.read()`; calling `input()` once per line is slow for 10⁵ lines. Keep `solve` separate from parsing, so you can test it with `assert` before you submit. Hidden tests in OAs love empty input, one element, all equal values and the largest n.

## Done when

- You can write `ListNode`, `TreeNode`, a heap of tuples, a `Counter` comparison and a BFS skeleton with `deque` from a blank editor.
- You can solve 3 easy problems in 45 minutes without looking anything up. That is checkpoint 0 in week 2.
