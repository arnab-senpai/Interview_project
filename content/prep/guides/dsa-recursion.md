---
id: dsa-recursion
title: "Recursion, before lists and trees"
track: dsa
kind: primer
minutes: 30
summary: "Trust the smaller call: a base case, one step of work, and a recursive call on a smaller input. Draw the call tree before you code, and know when Python's stack runs out."
sources:
  - { title: "Python docs, functools.cache", url: "https://docs.python.org/3/library/functools.html#functools.cache" }
  - { title: "Python docs, sys.setrecursionlimit", url: "https://docs.python.org/3/library/sys.html#sys.setrecursionlimit" }
  - { title: "LeetCode 206, Reverse Linked List", url: "https://leetcode.com/problems/reverse-linked-list/" }
lastVerified: 2026-12-21
---

## Why now

Linked lists next week, then trees, backtracking and dynamic programming: all of them are recursion. If recursion feels shaky after years away, every one of those weeks feels harder than it is. Thirty minutes here pays back for the rest of the plan.

## The three parts of every recursive function

1. **Base case:** the smallest input, answered directly. Empty list, `None` node, `n == 0`.
2. **One step of work** on the current item.
3. **A call on a smaller input,** whose answer you **trust** is right.

The third part is the hard one. Do not trace the whole chain in your head. Assume the call on the rest already works, and ask only: "given that answer, how do I finish mine?"

```python
def total(nums: list[int], i: int = 0) -> int:
    if i == len(nums):                 # 1. base case: nothing left
        return 0
    return nums[i] + total(nums, i + 1)  # 2. my item + 3. trust the rest

assert total([3, 1, 4]) == 8
assert total([]) == 0
```

Pass an index (`i + 1`) rather than a slice (`nums[1:]`): each slice copies, which turns O(n) into O(n²).

## Draw the call tree first

When a function calls itself more than once, draw the calls before you code. The tree tells you the cost.

```
fib(4)
├── fib(3)
│   ├── fib(2)
│   │   ├── fib(1)
│   │   └── fib(0)
│   └── fib(1)
└── fib(2)          <- computed again
    ├── fib(1)
    └── fib(0)
```

Two calls per level and depth n means about 2ⁿ calls. The repeated `fib(2)` is the clue: the same question is asked twice. Remember the answers and each value is computed once, so the cost drops to O(n). That is memoisation, and it is the first step of every dynamic-programming problem in weeks 8 and 9.

```python
from functools import cache

calls = 0

def fib_slow(n: int) -> int:
    global calls
    calls += 1
    return n if n < 2 else fib_slow(n - 1) + fib_slow(n - 2)

fib_slow(20)
assert calls == 21891                  # exponential

@cache
def fib_fast(n: int) -> int:
    return n if n < 2 else fib_fast(n - 1) + fib_fast(n - 2)

assert fib_fast(90) == 2880067194370816120   # instant
```

## Two ways to carry information

**Return values up.** Each call returns its answer and the caller combines them. Use this when the answer for a node is built from the answers of its children: height of a tree, sum of a list.

**Pass state down.** Each call receives what the callers above it know: the depth so far, the path so far, the largest value seen on the way down. Use this when a decision depends on the route taken: "count nodes that are the largest on their path from the root".

```python
from typing import Optional

class TreeNode:
    def __init__(self, val: int = 0, left: "Optional[TreeNode]" = None, right: "Optional[TreeNode]" = None):
        self.val, self.left, self.right = val, left, right

def height(node: Optional[TreeNode]) -> int:          # returns up
    if node is None:
        return 0
    return 1 + max(height(node.left), height(node.right))

def count_good(node: Optional[TreeNode], best: float = float("-inf")) -> int:   # passes down
    if node is None:
        return 0
    good = 1 if node.val >= best else 0
    best = max(best, node.val)
    return good + count_good(node.left, best) + count_good(node.right, best)

#        3
#       / \
#      1   4
#     /   / \
#    3   1   5
root = TreeNode(3, TreeNode(1, TreeNode(3)), TreeNode(4, TreeNode(1), TreeNode(5)))
assert height(root) == 3
assert count_good(root) == 4           # 3, the lower 3, 4 and 5
```

Many tree problems use both at once: pass a bound down, return a value up. Validate Binary Search Tree in week 4 is the classic.

## Reversing a list, recursively and not

Reverse Linked List is the warm-up next week. Writing it both ways shows how the recursive version works.

```python
class ListNode:
    def __init__(self, val: int = 0, next: "Optional[ListNode]" = None):
        self.val, self.next = val, next

def reverse_rec(head: Optional[ListNode]) -> Optional[ListNode]:
    if head is None or head.next is None:  # base case: 0 or 1 node
        return head
    new_head = reverse_rec(head.next)      # trust: the rest is reversed, its tail is head.next
    head.next.next = head                  # hang myself after that tail
    head.next = None
    return new_head

def reverse_iter(head: Optional[ListNode]) -> Optional[ListNode]:
    prev = None
    while head:
        head.next, prev, head = prev, head, head.next
    return prev

def values(head: Optional[ListNode]) -> list[int]:
    out = []
    while head:
        out.append(head.val)
        head = head.next
    return out

def build(vals: list[int]) -> Optional[ListNode]:
    head = None
    for v in reversed(vals):
        head = ListNode(v, head)
    return head

assert values(reverse_rec(build([1, 2, 3, 4]))) == [4, 3, 2, 1]
assert values(reverse_iter(build([1, 2, 3, 4]))) == [4, 3, 2, 1]
assert reverse_rec(None) is None
```

In an interview, offer the iterative one: O(1) memory and no stack limit. Mention that the recursive one uses O(n) stack.

## When Python's stack runs out

Python allows about 1,000 nested calls by default. That is fine for balanced trees (depth about 17 for 10⁵ nodes) and dangerous for anything shaped like a line: a linked list of 10⁴ nodes, a skewed tree, a DFS through a long corridor in a grid.

```python
import sys

def depth_rec(n: int) -> int:
    return 0 if n == 0 else 1 + depth_rec(n - 1)

try:
    depth_rec(5000)
    raised = False
except RecursionError:
    raised = True
assert raised or sys.getrecursionlimit() > 5000

def depth_stack(n: int) -> int:        # the same walk with an explicit stack
    stack, deepest = [(n, 0)], 0
    while stack:
        k, d = stack.pop()
        deepest = max(deepest, d)
        if k > 0:
            stack.append((k - 1, d + 1))
    return deepest

assert depth_stack(5000) == 5000
```

Say this out loud when the input can be deep: "Recursion is clearest here; for a 10⁵-long chain I would switch to an explicit stack or raise the recursion limit."

## Complexity to say out loud

- Time: number of calls times the work per call. Draw the tree to count calls.
- Space: the deepest chain of calls (the stack), plus anything you store. A balanced tree is O(log n) deep; a list is O(n).

## Bugs that cost people the round

- No base case, or a base case that the input never reaches (`n == 0` when n can go negative).
- Slicing on every call, quietly making it O(n²).
- Forgetting to `return` the recursive call's result, so the function returns `None`.
- Sharing one mutable list across branches without copying it (see "Python for interviews").

## Practice

Climbing Stairs and Fibonacci Number with `@cache`, Reverse Linked List both ways, Maximum Depth of Binary Tree. Draw the call tree for each before you code.
