---
id: dsa-bst
title: "Binary search trees, on Thali's delivery-fee index"
track: dsa
kind: primer
format: lesson
patternId: bst
minutes: 45
summary: "Two facts solve almost every BST question: an in-order walk visits values in sorted order, and every node must sit inside a (low, high) range set by its ancestors. Learned on the index Thali keeps of restaurants by delivery fee."
sources:
  - { title: "Cormen, Leiserson, Rivest, Stein, Introduction to Algorithms (3rd ed.), chapter 12: binary search trees" }
  - { title: "LeetCode 98, Validate Binary Search Tree", url: "https://leetcode.com/problems/validate-binary-search-tree/" }
  - { title: "Thali, its fees and its restaurants are a made-up app used as a running example" }
lastVerified: 2026-12-21
---

## Before you start

This lesson builds on the trees lesson from the same week: read it first. You need recursion with extra arguments and a stack. About 45 minutes with the exercises.

## The situation: restaurants by delivery fee

The Thali app has a filter: "delivery fee between ₹20 and ₹40". Behind it, each city keeps an index of restaurants by fee. Restaurants join and leave all day, so the index must stay ordered while it changes. A sorted Python list keeps the order, but every insert in the middle shifts everything after it: O(n) for each new restaurant.

The index is a **binary search tree (BST)** instead: a binary tree with one rule.

**Every value in a node's left subtree is smaller than the node, and every value in its right subtree is larger.**

```
               30
             /    \
           20      45
          /  \    /  \
        10   25  40   60
```

```python
from __future__ import annotations
from dataclasses import dataclass
from typing import Optional

@dataclass
class Fee:
    val: int                                   # the delivery fee in rupees
    left: Optional[Fee] = None
    right: Optional[Fee] = None

index = Fee(30, Fee(20, Fee(10), Fee(25)), Fee(45, Fee(40), Fee(60)))
```

`Fee` is LeetCode's `TreeNode` with a Thali name. The rule makes every question about order cheap. This week has four of them:

1. Is the index still correct after a bug in the import job?
2. What is the k-th cheapest fee?
3. Add a new restaurant's fee.
4. Count the restaurants with a fee in a range.

## Walking by value: search and insert

Searching works like binary search on a sorted list: compare with the node and go left or right. Each step discards a whole subtree.

```python
def contains(node: Optional[Fee], x: int) -> bool:
    while node:
        if x == node.val:
            return True
        node = node.left if x < node.val else node.right
    return False

def insert(root: Optional[Fee], x: int) -> Fee:
    if root is None:
        return Fee(x)
    node = root
    while True:
        if x < node.val:
            if node.left is None:
                node.left = Fee(x)
                return root
            node = node.left
        else:
            if node.right is None:
                node.right = Fee(x)
                return root
            node = node.right

assert contains(index, 40) and not contains(index, 35)
insert(index, 35)
assert contains(index, 35) and index.right.left.left.val == 35   # 35 > 30, < 45, < 40
```

Each step goes one level down, so both cost O(h), where h is the tree's height. A balanced tree of a million fees is about 20 levels: 20 steps instead of a million.

## Fact 1: the range travels down

:::think
Before reading on: a bug in the import job may have broken the rule. Write `is_valid(root)`. A first idea is "check that each left child is smaller than its parent and each right child is larger". Try it on the tree below. Does it catch the bug?

```
        30
       /  \
     20    45
          /
        25
```
:::

### The obvious fix, and why it hurts

```python
def is_valid_local(node: Optional[Fee]) -> bool:
    if node is None:
        return True
    if node.left and node.left.val >= node.val:
        return False
    if node.right and node.right.val <= node.val:
        return False
    return is_valid_local(node.left) and is_valid_local(node.right)

broken = Fee(30, Fee(20), Fee(45, Fee(25)))
assert is_valid_local(broken) is True          # wrong: it says the broken index is fine
```

25 is smaller than its parent 45, so the local check passes. But 25 sits in 30's **right** subtree, where every value must be larger than 30. A customer filtering "fees above ₹30" would never see it, or would see it in the wrong place. This is the classic wrong answer to Validate Binary Search Tree.

### The idea: pass the allowed range down

Each node does not just have a parent; it has a range it must fall inside, set by **all** its ancestors. Going left, the node's value becomes the new upper bound. Going right, it becomes the new lower bound.

```python
def is_valid(root: Optional[Fee]) -> bool:
    def ok(node: Optional[Fee], low: float, high: float) -> bool:
        if node is None:
            return True
        if not (low < node.val < high):        # strict: no duplicate fees in this index
            return False
        return ok(node.left, low, node.val) and ok(node.right, node.val, high)
    return ok(root, float("-inf"), float("inf"))

assert is_valid(index)
assert not is_valid(broken)
```

| node | allowed range | inside? |
| --- | --- | --- |
| 30 | (−∞, ∞) | yes |
| 20 | (−∞, 30) | yes |
| 45 | (30, ∞) | yes |
| 25 | (30, 45) | no: stop |

This is the trees lesson's "pass state down" shape (pre-order), where the state is a range.

## Fact 2: in-order is sorted

Visit the left subtree, then the node, then the right subtree. In a BST that visits the fees in increasing order, because everything smaller is on the left.

```python
def in_order(node: Optional[Fee]) -> list[int]:
    return in_order(node.left) + [node.val] + in_order(node.right) if node else []

assert in_order(index) == [10, 20, 25, 30, 35, 40, 45, 60]
```

That answers question 2 directly: the k-th cheapest fee is the k-th value visited. Building the whole list is O(n) memory and wasted work when k is small. Walk in-order with your own stack and stop at k:

```python
def kth_cheapest(root: Optional[Fee], k: int) -> int:
    stack: list[Fee] = []
    node = root
    while stack or node:
        while node:                 # go as far left as possible, remembering the way back
            stack.append(node)
            node = node.left
        node = stack.pop()          # the next fee in sorted order
        k -= 1
        if k == 0:
            return node.val
        node = node.right           # then everything just above it
    raise ValueError("fewer than k fees")

assert kth_cheapest(index, 1) == 10
assert kth_cheapest(index, 4) == 30
```

This costs O(h + k): down to the smallest, then k steps.

:::qa
? Why `float("-inf")` and not 0 for "no bound"?
Fees here are positive, but LeetCode's node values can be any integer, including negatives and the smallest int. An infinity is never wrong. `None` checks work too.
? Can I validate with in-order instead?
Yes: the in-order values must be strictly increasing. Keep the previous value and compare as you go. Both are good answers; the range version is easier to explain, and the in-order one is easy to stop early.
? Is a BST always fast?
Only when it is balanced. Insert fees in sorted order (10, 20, 30, ...) into a plain BST and every node goes right: a chain, with O(n) search. Real indexes use self-balancing trees (red-black, AVL) or B-trees, as in the storage engines lesson in HLD week 5. Interviews rarely ask you to balance one, but say the worst case.
? Python has no built-in BST. What do I use outside interviews?
A sorted list with `bisect` when reads dominate, or the third-party `sortedcontainers.SortedList`. Databases use B-trees on disk.
? What about duplicates?
Pick a side (for example, equal values go right) and say so. LeetCode's BST problems usually promise no duplicates.
:::

## Lowest common ancestor, by value

A dispatcher wants the smallest fee band that contains two restaurants' fees, say ₹25 and ₹40: the lowest node that has both under it (or is one of them). In a BST the values say which way to go. If both are smaller, go left; if both are larger, go right; otherwise they split here.

```python
def lca(root: Fee, p: int, q: int) -> Fee:
    node = root
    while True:
        if p < node.val and q < node.val:
            node = node.left
        elif p > node.val and q > node.val:
            node = node.right
        else:
            return node              # they split here, or one of them is this node

assert lca(index, 25, 40).val == 30
assert lca(index, 40, 60).val == 45
assert lca(index, 20, 25).val == 20  # a node can be its own ancestor
```

In a plain binary tree (not a BST) you would have to search both sides; that is the stretch problem Lowest Common Ancestor of a Binary Tree.

## When not to use it

- You only need the minimum or maximum, again and again: a heap is simpler (week 5).
- No order questions at all, just "is this fee present?": a set is O(1).
- The data never changes after loading: a sorted list with `bisect` is simpler and faster in Python.
- The tree is not a BST: none of these shortcuts apply; use the trees lesson's DFS.

## Try it

:::exercise Spot the range
Insert 35 into `index` (fees 10, 20, 25, 30, 40, 45, 60) on paper. Then give the allowed range for the new node, as `is_valid` would compute it, and explain why 35 can never end up in 20's subtree.
--- answer
35 > 30, so right; 35 < 45, so left; 35 < 40, so left: it becomes 40's left child. Its range is (30, 40): above 30 from going right at the root, below 45 and then below 40 from going left twice. 20's subtree has the range (−∞, 30), and 35 is not below 30.
:::

:::exercise Count restaurants in a fee band
Finish `count_in_band(root, low, high)`: how many fees in the index are between `low` and `high`, both included. Use the BST rule to skip whole subtrees that cannot have any fee in the band, so that a narrow band in a big index stays fast.
--- starter python
```python
def count_in_band(root, low, high):
    ...   # your code
```
--- examples
```python
def test_twenty_to_forty():
    """Fees 20, 25, 30 and 40 are in the band (35 is not in this index)"""
    idx = Fee(30, Fee(20, Fee(10), Fee(25)), Fee(45, Fee(40), Fee(60)))
    assert count_in_band(idx, 20, 40) == 4
```
--- tests
```python
def test_empty_index():
    """No restaurants: 0"""
    assert count_in_band(None, 0, 100) == 0

def test_band_with_no_fee():
    """A band between two fees counts nothing"""
    idx = Fee(30, Fee(20, Fee(10), Fee(25)), Fee(45, Fee(40), Fee(60)))
    assert count_in_band(idx, 26, 29) == 0

def test_ends_are_included():
    """A fee equal to low or high counts"""
    idx = Fee(30, Fee(20, Fee(10), Fee(25)), Fee(45, Fee(40), Fee(60)))
    assert count_in_band(idx, 10, 10) == 1 and count_in_band(idx, 60, 60) == 1

def test_narrow_band_skips_subtrees():
    """In a balanced index of 4,095 fees, a narrow band must not visit every node"""
    visits = 0
    class Counted(Fee):
        def __getattribute__(self, name):
            nonlocal visits
            if name == "val":
                visits += 1
            return object.__getattribute__(self, name)
    def build(lo, hi):
        if lo > hi:
            return None
        mid = (lo + hi) // 2
        return Counted(mid * 10, build(lo, mid - 1), build(mid + 1, hi))
    big = build(1, 4095)
    assert count_in_band(big, 20_000, 20_050) == 6
    assert visits < 500
```
--- hint
At a node with fee `v`: if `v < low`, nothing on the left can be in the band; only search right. If `v > high`, only search left. Otherwise count this node and search both sides.
--- answer
```python
def count_in_band(root, low, high):
    if root is None:
        return 0
    if root.val < low:
        return count_in_band(root.right, low, high)
    if root.val > high:
        return count_in_band(root.left, low, high)
    return 1 + count_in_band(root.left, low, high) + count_in_band(root.right, low, high)
```
:::

## Your toolbox

Added in this lesson:

- The BST rule: smaller on the left, larger on the right, for whole subtrees, not just children.
- Validate by passing a (low, high) range down; never by comparing only with the parent.
- In-order is sorted: k-th smallest with an explicit stack, stopping at k.
- Walk by value for search, insert, LCA and ranges, and skip subtrees that cannot matter: O(h).
- Say the worst case: a chain-shaped BST is O(n); balanced trees and B-trees fix that.

## Interview notes

### What to say out loud

1. "It's a BST, so every node sits inside a range set by its ancestors, and an in-order walk is sorted. I'll use one of those two facts."
2. For validation: "Checking only the parent is not enough; I'll pass the allowed (low, high) range down."
3. For order questions: "In-order gives sorted values; for the kth smallest I'll walk in-order with a stack and stop at k."
4. For search, insert, range and LCA: "The value tells me which side to go, so I skip whole subtrees: O(h)."
5. "O(h) is O(log n) if balanced and O(n) if the tree is a chain; I'll mention that."

### When to reach for it

- The tree is a BST and the question is about order: the kth smallest, the next larger value, a range of values, or whether the order holds.
- Insert, search or delete by value: walk left or right, O(h).
- Lowest common ancestor in a BST: the values tell you which way to go, no need to search both sides.

The same `TreeNode` and `build` helper as the trees primer:

```python
from __future__ import annotations
from collections import deque
from dataclasses import dataclass
from typing import Optional

@dataclass
class TreeNode:
    val: int = 0
    left: Optional[TreeNode] = None
    right: Optional[TreeNode] = None

def build(values: list[Optional[int]]) -> Optional[TreeNode]:
    if not values or values[0] is None:
        return None
    root, queue, i = TreeNode(values[0]), deque(), 1
    queue.append(root)
    while queue and i < len(values):
        node = queue.popleft()
        for side in ("left", "right"):
            if i < len(values) and values[i] is not None:
                setattr(node, side, TreeNode(values[i]))
                queue.append(getattr(node, side))
            i += 1
    return root
```

### Fact 1: the range travels down

Checking only "left child is smaller, right child is larger" is the classic wrong answer. In [5, 4, 6, None, None, 3, 7], node 3 is the left child of 6 (fine locally) but it sits in 5's right subtree, so it must be bigger than 5. Pass the allowed range down instead.

```python
def is_valid_bst(root: Optional[TreeNode]) -> bool:
    def ok(node: Optional[TreeNode], low: float, high: float) -> bool:
        if not node:
            return True
        if not (low < node.val < high):           # strict: LeetCode's BST has no duplicates
            return False
        return ok(node.left, low, node.val) and ok(node.right, node.val, high)
    return ok(root, float("-inf"), float("inf"))

assert is_valid_bst(build([2, 1, 3]))
assert not is_valid_bst(build([5, 4, 6, None, None, 3, 7]))   # 3 is under 5's right side
assert not is_valid_bst(build([2, 2, 2]))
```

| node | allowed range | inside? |
| --- | --- | --- |
| 5 | (-inf, inf) | yes |
| 4 | (-inf, 5) | yes |
| 6 | (5, inf) | yes |
| 3 | (5, 6) | no: stop |

### Fact 2: in-order is sorted

Left subtree, node, right subtree visits a BST in increasing order. The kth smallest is the kth node visited; stop as soon as you reach it. The iterative version makes stopping easy.

```python
def kth_smallest(root: Optional[TreeNode], k: int) -> int:
    stack: list[TreeNode] = []
    node = root
    while stack or node:
        while node:                       # go as far left as possible
            stack.append(node)
            node = node.left
        node = stack.pop()                # the next value in sorted order
        k -= 1
        if k == 0:
            return node.val
        node = node.right
    raise ValueError("k is larger than the tree")

assert kth_smallest(build([3, 1, 4, None, 2]), 1) == 1
assert kth_smallest(build([5, 3, 6, 2, 4, None, None, 1]), 3) == 3
```

The same walk gives another way to validate: the in-order values must be strictly increasing. Either way is a good answer; the range version is easier to explain.

### Walking by value: search, insert, lowest common ancestor

```python
def insert(root: Optional[TreeNode], val: int) -> TreeNode:
    if not root:
        return TreeNode(val)
    node = root
    while True:
        side = "left" if val < node.val else "right"
        child = getattr(node, side)
        if not child:
            setattr(node, side, TreeNode(val))
            return root
        node = child

def lca(root: TreeNode, p: int, q: int) -> TreeNode:
    node = root
    while True:
        if p < node.val and q < node.val:
            node = node.left              # both on the left
        elif p > node.val and q > node.val:
            node = node.right             # both on the right
        else:
            return node                   # they split here, or one of them is this node

def in_order(node: Optional[TreeNode]) -> list[int]:
    return in_order(node.left) + [node.val] + in_order(node.right) if node else []

root = insert(build([4, 2, 7, 1, 3]), 5)
assert in_order(root) == [1, 2, 3, 4, 5, 7]
t = build([6, 2, 8, 0, 4, 7, 9, None, None, 3, 5])
assert lca(t, 2, 8).val == 6 and lca(t, 2, 4).val == 2 and lca(t, 3, 5).val == 4
```

### Complexity to say out loud

Search, insert and LCA are O(h): O(log n) when the tree is balanced, O(n) when it degenerates into a chain (insert sorted values into a plain BST and you get one). Validation is O(n). The kth smallest is O(h + k).

### Bugs that cost people the round

- Comparing only with the parent instead of carrying the range.
- Using 0 or -1 as "no bound": node values can be any int. Use `None` checks or infinities.
- Forgetting that a node can be its own ancestor in LCA (p = 2, q = 4 above returns 2).
- Recursive in-order on a 10^4-node chain hits Python's recursion limit; the iterative stack does not.

### Order to solve this week

Lowest Common Ancestor of a BST, Validate Binary Search Tree, Kth Smallest Element in a BST, Insert into a Binary Search Tree. Stretch: Delete Node in a BST (three cases: no child, one child, two children, where you replace with the in-order successor).
