---
id: dsa-bst
title: "Binary search trees"
track: dsa
kind: primer
patternId: bst
minutes: 25
summary: "Two facts solve almost every BST question: an in-order walk visits values in sorted order, and every node must sit inside a (low, high) range set by its ancestors."
sources:
  - { title: "Cormen, Leiserson, Rivest, Stein, Introduction to Algorithms (3rd ed.), chapter 12: binary search trees" }
lastVerified: 2026-12-08
---

## When to reach for it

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

## Fact 1: the range travels down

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

## Fact 2: in-order is sorted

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

## Walking by value: search, insert, lowest common ancestor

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

## Complexity to say out loud

Search, insert and LCA are O(h): O(log n) when the tree is balanced, O(n) when it degenerates into a chain (insert sorted values into a plain BST and you get one). Validation is O(n). The kth smallest is O(h + k).

## Bugs that cost people the round

- Comparing only with the parent instead of carrying the range.
- Using 0 or -1 as "no bound": node values can be any int. Use `None` checks or infinities.
- Forgetting that a node can be its own ancestor in LCA (p = 2, q = 4 above returns 2).
- Recursive in-order on a 10^4-node chain hits Python's recursion limit; the iterative stack does not.

## Order to solve this week

Lowest Common Ancestor of a BST, Validate Binary Search Tree, Kth Smallest Element in a BST, Insert into a Binary Search Tree. Stretch: Delete Node in a BST (three cases: no child, one child, two children, where you replace with the in-order successor).
