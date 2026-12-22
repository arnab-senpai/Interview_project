---
id: dsa-stack
title: "Stack and monotonic stack, on Thali's kitchen printer and order counts"
track: dsa
kind: primer
format: lesson
patternId: stack
minutes: 45
summary: "Matching pairs, or the next greater or smaller element: keep a stack of what is still waiting for an answer. Learned on checking a kitchen ticket's nested notes, finding the next busier day for staffing and running a pricing rule written in postfix."
sources:
  - { title: "Python docs, using lists as stacks", url: "https://docs.python.org/3/tutorial/datastructures.html#using-lists-as-stacks" }
  - { title: "Thali, its kitchens and its numbers are a made-up app used as a running example" }
lastVerified: 2026-12-22
---

## Before you start

You need Python lists (`append`, `pop`, `[-1]`) and dicts. In Python a list **is** the stack: `append` pushes on top, `pop` takes from the top, both O(1). About 45 minutes with the exercises.

## The situation: the kitchen printer's nested notes

Restaurant tablets send order notes to the kitchen printer with nested brackets: `Biryani {extra raita (no onion) [pack separately]}`. A broken integration sometimes sends notes like `{extra raita (no onion}]`, and the printer garbles the whole ticket. Before printing, Thali should check that every bracket closes, with the right kind, in the right order.

:::think
Before reading on: counting opens and closes of each kind would pass `([)]`: one of each, all balanced. Why is it still wrong? When you meet a closing bracket, which opening bracket must it match?
:::

## The obvious fix, and why it hurts

```python
def balanced_by_counting(note: str) -> bool:
    return all(note.count(o) == note.count(c) for o, c in ("()", "[]", "{}"))

assert balanced_by_counting("{extra raita (no onion) [pack separately]}")
assert balanced_by_counting("([)]")          # passes, but the brackets cross: wrong
```

Counting knows **how many**, not **which order**. A closing bracket must match the **most recent** opening bracket that is still open. "Most recent still open" is exactly what a stack gives you.

## The idea: the last thing opened is the first thing closed

A **stack** is last in, first out. Push every opening bracket. At a closing bracket, pop the top: it must be the matching opener. At the end, nothing may be left open.

An analogy: a stack of plates at a buffet. You can only take the plate on top, the one put down last.

```python
PAIRS = {")": "(", "]": "[", "}": "{"}

def note_ok(note: str) -> bool:
    stack: list[str] = []
    for ch in note:
        if ch in "([{":
            stack.append(ch)                     # open: wait for its closer
        elif ch in PAIRS:
            if not stack or stack.pop() != PAIRS[ch]:
                return False                     # nothing open, or the wrong kind
    return not stack                             # anything still open is an error

assert note_ok("Biryani {extra raita (no onion) [pack separately]}")
assert not note_ok("([)]")
assert not note_ok("{extra raita (no onion}]")
assert not note_ok("(((")                        # never closed
assert not note_ok(")")                          # closed before anything opened
```

| char | action | stack after |
| --- | --- | --- |
| ( | push | ( |
| [ | push | ( [ |
| ) | pop [, expected ( | **mismatch**, return False |

O(n) time, O(n) memory. The two guards matter: `not stack` before popping, and `not stack` at the end. This is Valid Parentheses.

## The change request: how long until a busier day?

Thali's staffing team has the order count for each day. For every day, they want to know **how many days until a busier day**, to plan when to add riders. If no busier day comes, the answer is 0.

`orders = [73, 74, 75, 71, 69, 72, 76, 73]` (thousands). Answer: `[1, 1, 4, 2, 1, 1, 0, 0]`.

:::think
Before reading on: the brute force looks forward from every day: O(n²). Now walk through the days left to right. Which earlier days are still **waiting** for their answer when you reach day 5 (72)? Which of them does day 5 answer?
:::

Keep a stack of the days still waiting. A waiting day is only waiting because nothing since has beaten it, so the waiting days' counts go **down** from bottom to top: a **monotonic stack**. When a new day comes in, it answers every waiting day on top that it beats, popping them, and then waits itself.

```python
def days_until_busier(orders: list[int]) -> list[int]:
    answer = [0] * len(orders)
    waiting: list[int] = []                      # indexes, counts decreasing
    for i, x in enumerate(orders):
        while waiting and orders[waiting[-1]] < x:
            j = waiting.pop()
            answer[j] = i - j                    # day i is the first busier day after j
        waiting.append(i)
    return answer

assert days_until_busier([73, 74, 75, 71, 69, 72, 76, 73]) == [1, 1, 4, 2, 1, 1, 0, 0]
assert days_until_busier([5, 5, 5]) == [0, 0, 0]          # equal is not busier
```

| day | orders | answered (day: wait) | waiting after |
| --- | --- | --- | --- |
| 0 | 73 | none | [0] |
| 1 | 74 | 0: 1 | [1] |
| 2 | 75 | 1: 1 | [2] |
| 3 | 71 | none | [2, 3] |
| 4 | 69 | none | [2, 3, 4] |
| 5 | 72 | 4: 1, 3: 2 | [2, 5] |
| 6 | 76 | 5: 1, 2: 4 | [6] |
| 7 | 73 | none | [6, 7] |

The inner `while` looks like O(n²), but each day is pushed once and popped at most once: O(n) in total. Store **indexes**, not counts: you need `i - j`, and the count is always `orders[j]`. This is Daily Temperatures.

## A second change request: pricing rules in postfix

Thali's pricing engine stores rules in **postfix** (Reverse Polish Notation): the operator comes after its two numbers, so no brackets are ever needed. "Two biryanis at ₹250, minus a ₹50 coupon" is `250 2 * 50 -`.

Read left to right. Push numbers. At an operator, pop two numbers, apply it, push the result. The **first** pop is the right-hand number.

```python
def run_rule(tokens: list[str]) -> int:
    stack: list[int] = []
    for t in tokens:
        if t in {"+", "-", "*", "/"}:
            right, left = stack.pop(), stack.pop()      # order matters for - and /
            if t == "+":
                stack.append(left + right)
            elif t == "-":
                stack.append(left - right)
            elif t == "*":
                stack.append(left * right)
            else:
                stack.append(int(left / right))         # truncate toward zero
        else:
            stack.append(int(t))
    return stack[0]

assert run_rule("250 2 * 50 -".split()) == 450
assert run_rule(["7", "-2", "/"]) == -3                 # int(-3.5) is -3; -7 // 2 would be -4
```

`int(left / right)` truncates toward zero, which is what the problem wants; `//` floors, which differs for negatives. This is Evaluate Reverse Polish Notation.

:::qa
? Why a stack and not a queue?
A queue is first in, first out: it answers "who has waited longest?". Brackets and "the most recent unanswered day" need "last in, first out".
? Why does the monotonic stack stay in decreasing order?
Any day that is smaller than a later day has already been answered and popped. What is left waiting can only be days that nothing after them has beaten yet, so each is at least as big as the ones above it.
? Next **smaller** instead of next greater?
Flip the comparison: pop while the top is **greater** than the new value. The waiting values then increase from bottom to top.
? What about "previous greater" (looking back)?
Same stack, read differently: after popping everything smaller, the top of the stack (if any) is the nearest earlier value that is bigger. You'll use that in the exercise.
:::

## When not to use it

- You need the oldest item first (a print queue, BFS): a `deque` used as a queue.
- You need the maximum or minimum of everything, not of the most recent run: a heap or a running variable.
- Only one kind of bracket and no nesting order to check: a single counter is enough.

## Try it

:::exercise Stack or not?
For each, say stack, queue or neither, and what goes in it: (a) undo the last three changes to a cart; (b) hand out orders to riders in the order they were placed; (c) for each restaurant in a row on a street, the nearest restaurant to its right with a higher rating.
--- answer
(a) A stack of changes: undo pops the most recent. (b) A queue (`deque`): first placed, first assigned. (c) A monotonic stack of indexes with ratings decreasing: a higher rating pops and answers the waiting restaurants (next greater element).
:::

:::exercise The busy-day span
Finish `busy_spans(orders)`: for each day, return its **span**: the number of consecutive days ending today (including today) on which the order count was **at most** today's. A day after a busier day has span 1.
--- starter python
```python
def busy_spans(orders: list[int]) -> list[int]:
    ...   # your code
```
--- examples
```python
def test_a_week():
    """Day 6 (85) covers 75, 60, 70, 75 before it, plus itself"""
    assert busy_spans([100, 80, 60, 70, 60, 75, 85]) == [1, 1, 1, 2, 1, 4, 6]
```
--- tests
```python
def test_equal_days_count():
    """Equal counts are 'at most', so they join the span"""
    assert busy_spans([5, 5, 5]) == [1, 2, 3]

def test_falling():
    """Every day is quieter than the one before"""
    assert busy_spans([9, 7, 5, 3]) == [1, 1, 1, 1]

def test_rising():
    """Every day beats all before it"""
    assert busy_spans([1, 2, 3, 4]) == [1, 2, 3, 4]

def test_empty():
    """No days"""
    assert busy_spans([]) == []

def test_long_year():
    """200,000 rising days, then a dip and a record"""
    days = list(range(1, 200_001)) + [5, 300_000]
    out = busy_spans(days)
    assert out[199_999] == 200_000 and out[-2] == 1 and out[-1] == 200_002
```
--- hint
Keep a stack of indexes of days still "blocking": each one was busier than everything after it so far. For a new day, pop every index whose count is at most today's.
--- hint
After popping, the top of the stack (if any) is the nearest earlier day that was busier. The span is `i - top`, or `i + 1` when the stack is empty. Then push `i`.
--- answer
```python
def busy_spans(orders: list[int]) -> list[int]:
    spans = []
    blocking: list[int] = []
    for i, x in enumerate(orders):
        while blocking and orders[blocking[-1]] <= x:
            blocking.pop()
        spans.append(i - blocking[-1] if blocking else i + 1)
        blocking.append(i)
    return spans
```
:::

## Your toolbox

Added in this lesson:

- Things that close in reverse order of opening: a stack; check it's not empty before popping and is empty at the end.
- Next greater (or smaller): a stack of indexes still waiting; a new value answers and pops what it beats.
- Each index is pushed once and popped once: O(n).
- Store indexes, not values, when the answer is a distance.
- Postfix expressions: push numbers; at an operator pop right, then left.
- Previous greater: after popping, the top of the stack is the answer.

## Interview notes

### What to say out loud

1. "Things must close in the reverse order they opened, so a stack: push on open, pop and compare on close, and the stack must be empty at the end."
2. For "next greater": "I keep a stack of indexes still waiting for an answer, with their values decreasing. A bigger value answers the top, maybe several."
3. "Each index is pushed once and popped at most once, so O(n), even with the inner `while`."
4. "I store indexes, not values, because I can read the value back and I need distances."
5. "I guard every peek and pop with `if stack`."

### When to reach for it

- Brackets, tags or anything that must close in the reverse order it opened.
- "The next greater (or smaller) element", "how many days until a warmer day", "the nearest bar shorter than this one".
- Evaluating an expression, or undo history.

In Python a list is the stack: `append` pushes and `pop` pops, both O(1). Peek with `stack[-1]`, and check `if stack` before you peek or pop.

### Template 1: matching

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

### Template 2: monotonic stack (next greater element)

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

### Traced example 1: Daily Temperatures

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

### Traced example 2: Min Stack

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

### Complexity to say out loud

O(n) time for both templates, O(n) memory in the worst case (everything waits on the stack).

### Bugs that cost people the round

- Popping or peeking an empty stack. Guard with `if stack`.
- Storing values when you need distances. Store indexes; you can always read the value back.
- Strict versus non-strict comparison (`<` or `<=`) when equal values appear. Decide what "greater" means in the problem before you code.
- In Reverse Polish Notation, `int(a / b)` truncates toward zero as the problem wants; `a // b` floors and is wrong for negatives.

### Order to solve this week

Valid Parentheses, Min Stack, Evaluate Reverse Polish Notation, Daily Temperatures, Generate Parentheses (this one is really backtracking with a counter; solve it, and note the link). Stretch: Car Fleet, Largest Rectangle in Histogram.
