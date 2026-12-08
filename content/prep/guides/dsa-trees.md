---
id: dsa-trees
title: "Trees: DFS and BFS"
track: dsa
kind: primer
patternId: trees
minutes: 35
summary: "Most tree problems are one of two shapes: a DFS where each node combines answers from its children, or a BFS that walks the tree one level at a time."
sources:
  - { title: "Python docs, collections.deque", url: "https://docs.python.org/3/library/collections.html#collections.deque" }
  - { title: "Python docs, sys.setrecursionlimit (recursion depth)", url: "https://docs.python.org/3/library/sys.html#sys.setrecursionlimit" }
lastVerified: 2026-12-08
---

## When to reach for it

- Anything about height, depth, balance, a path, or "for every node": DFS that returns a value from each subtree.
- "Level by level", "the view from the side", "the shallowest node", "zigzag": BFS with a queue, one level per loop.
- Comparing two trees (same, mirror, subtree): DFS over both at once.

LeetCode gives you `TreeNode`. The helper below builds a tree from the level-order list LeetCode prints (with `None` for gaps), so you can test locally.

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
    """Level order, None for a missing child, as LeetCode shows trees: [3, 9, 20, None, None, 15, 7]."""
    if not values or values[0] is None:
        return None
    root = TreeNode(values[0])
    queue = deque([root])
    i = 1
    while queue and i < len(values):
        node = queue.popleft()
        for side in ("left", "right"):
            if i < len(values) and values[i] is not None:
                child = TreeNode(values[i])
                setattr(node, side, child)
                queue.append(child)
            i += 1
    return root

t = build([3, 9, 20, None, None, 15, 7])
assert t.val == 3 and t.left.val == 9 and t.right.left.val == 15 and t.left.left is None
```

## Shape 1: DFS that returns a value

Ask: "if I knew the answer for the left subtree and the right subtree, what is the answer for this node?" Write that line, then the base case for `None`. That is the whole method.

```python
def max_depth(root: Optional[TreeNode]) -> int:
    if not root:
        return 0
    return 1 + max(max_depth(root.left), max_depth(root.right))

def invert(root: Optional[TreeNode]) -> Optional[TreeNode]:
    if root:
        root.left, root.right = invert(root.right), invert(root.left)
    return root

def same_tree(a: Optional[TreeNode], b: Optional[TreeNode]) -> bool:
    if not a or not b:
        return a is b                     # both None is True; one None is False
    return a.val == b.val and same_tree(a.left, b.left) and same_tree(a.right, b.right)

assert max_depth(build([3, 9, 20, None, None, 15, 7])) == 3 and max_depth(None) == 0
assert same_tree(invert(build([4, 2, 7, 1, 3, 6, 9])), build([4, 7, 2, 9, 6, 3, 1]))
```

## Shape 1b: return one thing, track another

Some answers do not pass straight up the tree. The diameter (the longest path between any two nodes) may bend at any node, but what a parent needs from a child is only the child's height. So the DFS returns the height and updates the best path on the side.

```python
def diameter(root: Optional[TreeNode]) -> int:
    best = 0
    def height(node: Optional[TreeNode]) -> int:
        nonlocal best
        if not node:
            return 0
        left, right = height(node.left), height(node.right)
        best = max(best, left + right)    # the longest path that bends here, in edges
        return 1 + max(left, right)       # what the parent needs
    height(root)
    return best

def balanced(root: Optional[TreeNode]) -> bool:
    def height(node: Optional[TreeNode]) -> int:
        """Height, or -1 as soon as any subtree is unbalanced (stops early)."""
        if not node:
            return 0
        left, right = height(node.left), height(node.right)
        if left < 0 or right < 0 or abs(left - right) > 1:
            return -1
        return 1 + max(left, right)
    return height(root) >= 0

assert diameter(build([1, 2, 3, 4, 5])) == 3          # 4 -> 2 -> 1 -> 3
assert balanced(build([3, 9, 20, None, None, 15, 7])) and not balanced(build([1, 2, 2, 3, 3, None, None, 4, 4]))
```

Traced for diameter on [1, 2, 3, 4, 5] (node 2 has children 4 and 5, node 1 has children 2 and 3):

| node | left height | right height | path bending here | returns |
| --- | --- | --- | --- | --- |
| 4 | 0 | 0 | 0 | 1 |
| 5 | 0 | 0 | 0 | 1 |
| 2 | 1 | 1 | 2 | 2 |
| 3 | 0 | 0 | 0 | 1 |
| 1 | 2 | 1 | 3 | 3 |

The best is 3, at node 1.

## Shape 2: BFS one level at a time

Take the queue's length at the start of each round: that is exactly one level. Use `collections.deque`; `list.pop(0)` is O(n) per pop.

```python
def level_order(root: Optional[TreeNode]) -> list[list[int]]:
    if not root:
        return []
    out, queue = [], deque([root])
    while queue:
        level = []
        for _ in range(len(queue)):       # only the nodes that were in the queue when this level started
            node = queue.popleft()
            level.append(node.val)
            if node.left:
                queue.append(node.left)
            if node.right:
                queue.append(node.right)
        out.append(level)
    return out

def right_side_view(root: Optional[TreeNode]) -> list[int]:
    return [level[-1] for level in level_order(root)]

assert level_order(build([3, 9, 20, None, None, 15, 7])) == [[3], [9, 20], [15, 7]]
assert right_side_view(build([1, 2, 3, None, 5, None, 4])) == [1, 3, 4]
```

## Recursion depth in Python

CPython stops at about 1,000 nested calls by default. A balanced tree of a million nodes is only about 20 deep, so recursion is fine. A degenerate tree (every node has one child, like a linked list) of 10^4 nodes is 10^4 deep and raises `RecursionError`. Say so in the interview, and offer either `sys.setrecursionlimit` (quick, but deep C recursion can still crash) or an explicit stack:

```python
def max_depth_iterative(root: Optional[TreeNode]) -> int:
    best, stack = 0, [(root, 1)] if root else []
    while stack:
        node, depth = stack.pop()
        best = max(best, depth)
        for child in (node.left, node.right):
            if child:
                stack.append((child, depth + 1))
    return best

chain = TreeNode(0)
node = chain
for i in range(1, 5000):                  # a 5,000-deep chain: plain recursion would fail
    node.left = TreeNode(i)
    node = node.left
assert max_depth_iterative(chain) == 5000 and max_depth_iterative(None) == 0
```

## Complexity to say out loud

O(n) time: every node is visited once. Memory is O(h) for DFS, where h is the height (log n when balanced, n in the worst case), and O(w) for BFS, where w is the widest level (up to n/2 in a full tree).

## Bugs that cost people the round

- Forgetting the `None` base case, or returning the wrong value for it (0 for height, True for "balanced", `a is b` for "same").
- Measuring the diameter in nodes when the problem counts edges, or the other way round. Check with a two-node tree.
- In BFS, reading `len(queue)` inside the loop instead of once per level.
- Mutating the tree when the problem does not allow it (invert does; most others should not).

## Order to solve this week

Invert Binary Tree, Maximum Depth of Binary Tree, Same Tree, Subtree of Another Tree (same_tree at every node), Balanced Binary Tree, Diameter of Binary Tree, Binary Tree Level Order Traversal, Binary Tree Right Side View. Stretch: Count Good Nodes, Construct Binary Tree from Preorder and Inorder, Binary Tree Maximum Path Sum (diameter's shape with values), Serialize and Deserialize.
