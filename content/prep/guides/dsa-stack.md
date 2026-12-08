---
id: dsa-stack
title: "Stack and monotonic stack"
track: dsa
kind: primer
patternId: stack
minutes: 30
summary: "Matching pairs, or the next greater or smaller element: keep a stack of what is still waiting for an answer."
sources:
  - { title: "Python docs, using lists as stacks", url: "https://docs.python.org/3/tutorial/datastructures.html#using-lists-as-stacks" }
lastVerified: 2026-12-08
---

## When to reach for it

- Brackets, tags or anything that must close in the reverse order it opened.
- "The next greater (or smaller) element", "how many days until a warmer day", "the nearest bar shorter than this one".
- Evaluating an expression, or undo history.

In Python a list is the stack: `append` pushes and `pop` pops, both O(1). Peek with `stack[-1]`, and check `if stack` before you peek or pop.

## Template 1: matching

```python
def is_valid(s: str) -> bool:
    pairs = {")": "(", "]": "[", "}": "{"}
    stack: list[str] = []
    for ch in s:
        if ch in pairs:
            if not stack or stack.pop() != pairs[ch]:
                return False
        else:
            stack.append(ch)
    return not stack                     # anything left open is invalid
```

## Template 2: monotonic stack (next greater element)

Keep indexes whose answer is not known yet. Their values are in decreasing order from bottom to top. A new value that is bigger than the top answers the top, and maybe several below it.

```python
def next_greater(nums: list[int]) -> list[int]:
    answer = [-1] * len(nums)
    waiting: list[int] = []              # indexes, values decreasing
    for i, x in enumerate(nums):
        while waiting and nums[waiting[-1]] < x:
            answer[waiting.pop()] = x
        waiting.append(i)
    return answer
```

Each index is pushed once and popped at most once, so the whole loop is O(n), even with the inner `while`.

## Traced example 1: Daily Temperatures

temps = [73, 74, 75, 71, 69, 72, 76, 73]. The answer is how many days until a warmer day, so store `i - j` instead of the value.

| i | temp | pops (index: answer) | stack after (indexes) |
| --- | --- | --- | --- |
| 0 | 73 | none | [0] |
| 1 | 74 | 0: 1 | [1] |
| 2 | 75 | 1: 1 | [2] |
| 3 | 71 | none | [2, 3] |
| 4 | 69 | none | [2, 3, 4] |
| 5 | 72 | 4: 1, 3: 2 | [2, 5] |
| 6 | 76 | 5: 1, 2: 4 | [6] |
| 7 | 73 | none | [6, 7] |

Result: [1, 1, 4, 2, 1, 1, 0, 0]. Indexes 6 and 7 never find a warmer day and keep 0.

## Traced example 2: Min Stack

Push a pair (value, minimum so far), so `get_min` is O(1) and still right after pops.

```python
class MinStack:
    def __init__(self) -> None:
        self._items: list[tuple[int, int]] = []

    def push(self, val: int) -> None:
        low = min(val, self._items[-1][1]) if self._items else val
        self._items.append((val, low))

    def pop(self) -> None:
        self._items.pop()

    def top(self) -> int:
        return self._items[-1][0]

    def get_min(self) -> int:
        return self._items[-1][1]
```

On LeetCode the method is named `getMin`; keep their names when you submit.

## Complexity to say out loud

O(n) time for both templates, O(n) memory in the worst case (everything waits on the stack).

## Bugs that cost people the round

- Popping or peeking an empty stack. Guard with `if stack`.
- Storing values when you need distances. Store indexes; you can always read the value back.
- Strict versus non-strict comparison (`<` or `<=`) when equal values appear. Decide what "greater" means in the problem before you code.
- In Reverse Polish Notation, `int(a / b)` truncates toward zero as the problem wants; `a // b` floors and is wrong for negatives.

## Order to solve this week

Valid Parentheses, Min Stack, Evaluate Reverse Polish Notation, Daily Temperatures, Generate Parentheses (this one is really backtracking with a counter; solve it, and note the link). Stretch: Car Fleet, Largest Rectangle in Histogram.
