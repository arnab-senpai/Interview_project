---
id: dsa-trees
title: "Trees, on Thali's delivery-area map"
track: dsa
kind: primer
format: lesson
patternId: trees
minutes: 50
summary: "Most tree problems are one of two shapes: a DFS where each node combines answers from its children, or a BFS that walks the tree one level at a time. Learned on the tree Thali uses to split a city into delivery areas."
sources:
  - { title: "Python docs, collections.deque", url: "https://docs.python.org/3/library/collections.html#collections.deque" }
  - { title: "Python docs, sys.setrecursionlimit (recursion depth)", url: "https://docs.python.org/3/library/sys.html#sys.setrecursionlimit" }
  - { title: "Thali, its areas and its numbers are a made-up app used as a running example" }
lastVerified: 2026-12-21
---

## Before you start

Read "Recursion, before lists and trees" from week 3 first if you skipped it: this lesson leans on "trust the smaller call". You also need `collections.deque`. About 50 minutes with the exercises.

## The situation: splitting a city into areas

Thali plans riders by area. It starts with a whole city, say Hyderabad, and keeps cutting: the city into two halves, each half into two smaller areas, and so on, until an area is small enough for one hub. The result is a tree:

```
                  Hyderabad (0)
                 /             \
           West (40)          East (25)
           /      \           /       \
   Gachibowli   Kukatpally  Uppal    LB Nagar
      (120)        (90)      (60)      (75)
```

Each node is an area; the number is how many orders are waiting **in that area itself** (orders not yet assigned to a smaller area). Each area has at most two sub-areas, so this is a **binary tree**: nodes with a `left` and a `right` child, and a single **root** at the top. A node with no children is a **leaf**.

```python
from __future__ import annotations
from collections import deque
from dataclasses import dataclass
from typing import Optional

@dataclass
class Area:
    name: str
    orders: int = 0
    left: Optional[Area] = None
    right: Optional[Area] = None

hyd = Area("Hyderabad", 0,
           Area("West", 40, Area("Gachibowli", 120), Area("Kukatpally", 90)),
           Area("East", 25, Area("Uppal", 60), Area("LB Nagar", 75)))
assert hyd.left.right.name == "Kukatpally"
```

LeetCode's `TreeNode` is the same shape with one field, `val`, in place of `name` and `orders`.

The operations team asks four questions this week:

1. How many orders are waiting under an area, all its sub-areas included?
2. How many levels deep does the split go?
3. What is the longest chain of areas a dispatcher might hand an order through?
4. Show the map one level at a time, for the planning screen.

## Shape 1: ask the children, then answer

:::think
Before reading on: write `total(area)` for question 1. Do not think about the whole tree. Assume someone already gave you the totals for the left and right sub-areas. What one line gives the total here? And what is the total of "no area" (`None`)?
:::

### The obvious fix, and why it hurts

People coming back to trees often try to walk the tree with loops and a list of "nodes to visit", keeping counters by hand. It works, but the bookkeeping is where the bugs are, and the code hides the simple idea. Questions like "the total under every area" make it worse: you need a separate walk per area, which is O(n²) for n areas.

### The idea: the answer here comes from the answers below

A tree is a node plus two smaller trees. So almost every tree answer is: "combine my children's answers with my own value". Write that one line, add the `None` case, and recursion does the walking.

```python
def total(a: Optional[Area]) -> int:
    if a is None:                                  # no area, no orders
        return 0
    return a.orders + total(a.left) + total(a.right)

def depth(a: Optional[Area]) -> int:
    if a is None:
        return 0
    return 1 + max(depth(a.left), depth(a.right))

assert total(hyd) == 410
assert total(hyd.left) == 250                      # West with its two areas
assert depth(hyd) == 3
assert depth(None) == 0
```

Every node is visited once, and its answer is built from answers already computed below it. That is a **post-order** walk: children first, then the node. It is O(n) time, and the memory is the depth of the recursion, which is the tree's **height**.

The same one-line method answers LeetCode's warm-ups: Maximum Depth is `depth`; Invert Binary Tree swaps the inverted children; Same Tree compares two trees at once.

```python
def mirror(a: Optional[Area]) -> Optional[Area]:      # Invert Binary Tree
    if a:
        a.left, a.right = mirror(a.right), mirror(a.left)
    return a

def same(a: Optional[Area], b: Optional[Area]) -> bool:  # Same Tree
    if a is None or b is None:
        return a is b                                 # both missing: same; one missing: not
    return a.name == b.name and same(a.left, b.left) and same(a.right, b.right)

m = mirror(Area("X", 0, Area("L"), Area("R")))
assert m.left.name == "R" and m.right.name == "L"
assert same(Area("A", 0, Area("B")), Area("A", 0, Area("B")))
assert not same(Area("A", 0, Area("B")), Area("A", 0, None, Area("B")))
```

## Shape 1b: return one thing, remember another

Question 3: the longest chain of areas between any two areas, counted in steps (edges). From Gachibowli up to West, up to Hyderabad, down to East, down to LB Nagar is 4 steps.

:::think
The longest chain may pass through any node, bending there: up from one side, down the other. What does a parent need from its child to work out chains through itself? Is it the child's longest chain, or something else?
:::

A chain bending at a node goes down its deepest left path and its deepest right path. So what a parent needs from each child is the child's **height**, not the child's best chain. The best chain is something you remember on the side as you go:

```python
def longest_chain(root: Optional[Area]) -> int:
    best = 0
    def height(a: Optional[Area]) -> int:
        nonlocal best
        if a is None:
            return 0
        left, right = height(a.left), height(a.right)
        best = max(best, left + right)      # the chain that bends here, in steps
        return 1 + max(left, right)         # what my parent needs
    height(root)
    return best

assert longest_chain(hyd) == 4
assert longest_chain(Area("solo")) == 0
```

This is LeetCode's Diameter of Binary Tree. The same "return the height, track the best" shape solves Balanced Binary Tree (return -1 as soon as a subtree is unbalanced) and the hard Binary Tree Maximum Path Sum (return the best downward sum, track the best bending sum).

### Watch it run

For the tree `1` with left child `2` (whose children are `4` and `5`) and right child `3`:

| node | left height | right height | chain bending here | returns |
| --- | --- | --- | --- | --- |
| 4 | 0 | 0 | 0 | 1 |
| 5 | 0 | 0 | 0 | 1 |
| 2 | 1 | 1 | 2 | 2 |
| 3 | 0 | 0 | 0 | 1 |
| 1 | 2 | 1 | 3 | 3 |

The best is 3, bending at the root: 4 → 2 → 1 → 3.

## Shape 2: one level at a time

Question 4 is different: the planning screen shows the city, then its halves, then their areas, one row per level. DFS dives to the bottom of one side first, which is the wrong order. You want **breadth-first search (BFS)**: visit everything at depth 1, then depth 2, and so on, using a queue.

The trick for "one row per level": at the start of each round, the queue holds exactly one level. Read its length once, pop that many nodes, and push their children for the next round.

```python
def by_level(root: Optional[Area]) -> list[list[str]]:
    if root is None:
        return []
    rows, queue = [], deque([root])
    while queue:
        row = []
        for _ in range(len(queue)):          # only the nodes of this level
            a = queue.popleft()
            row.append(a.name)
            if a.left:
                queue.append(a.left)
            if a.right:
                queue.append(a.right)
        rows.append(row)
    return rows

assert by_level(hyd) == [["Hyderabad"], ["West", "East"], ["Gachibowli", "Kukatpally", "Uppal", "LB Nagar"]]
assert [row[-1] for row in by_level(hyd)] == ["Hyderabad", "East", "LB Nagar"]   # Right Side View
```

Use `deque.popleft()`, which is O(1). `list.pop(0)` shifts the whole list and makes BFS O(n²).

:::qa
? How do I choose between DFS and BFS?
If the answer is built from the subtrees (sizes, heights, sums, "is it balanced"), use DFS. If the question mentions levels, rows, "nearest", "shallowest" or "the view from one side", use BFS.
? What is the difference between pre-order, in-order and post-order?
When you handle the node itself: before its children (pre), between left and right (in), or after both (post). "Combine the children's answers" is post-order. "Pass something down", like the depth so far, is pre-order. In-order matters for binary search trees, which is the next lesson.
? Will recursion overflow on a big tree?
Recursion depth equals the tree's height. A balanced tree of a million nodes is about 20 deep: fine. A tree where every node has one child (a chain) of 10,000 nodes is 10,000 deep, and Python stops near 1,000. Say so, and offer an explicit stack (Interview notes shows one).
? Why `nonlocal best`?
The inner function assigns to `best`, which belongs to the outer function. Without `nonlocal`, Python would treat it as a new local variable and fail. A one-item list or an attribute also works; `nonlocal` is the clearest.
? How do I test locally when LeetCode gives me `[3, 9, 20, null, null, 15, 7]`?
That is level order with gaps. The `build` helper in Interview notes turns it into nodes, so you can assert on your functions before you submit.
:::

## When not to use them

- The data is a general graph (an area can have two parents, or roads loop): a tree walk can visit a node twice or never end. Use graph BFS or DFS with a visited set (week 7).
- You need "the node with a given value" many times in an unordered tree: an O(n) walk each time. Build a dict from value to node once instead.
- Deep, chain-shaped trees in Python: switch the recursion for an explicit stack.

## Try it

:::exercise Which shape?
For each question, say DFS (combine children) or BFS (level by level), and what each call returns: (a) is every area's left and right depth within 1 of each other; (b) the first area, from the top, that has more than 100 orders; (c) the number of areas with no sub-areas.
--- answer
(a) DFS: return the height, or -1 as soon as a subtree is unbalanced (Balanced Binary Tree). (b) BFS: walk level by level and stop at the first area over 100; the first one found is the shallowest. (c) DFS: return 1 for a leaf, otherwise the sum of the children's counts.
:::

:::exercise Find the busiest region
Operations want to know which region, with all its sub-areas, has the most orders waiting. Finish `busiest(root)`: return the largest total of orders under any single area (that area plus everything below it). Use the `Area` class from the lesson. Visit each area once.
--- starter python
```python
def busiest(root):
    ...   # your code
```
--- examples
```python
def test_hyderabad():
    """The whole city is the busiest region"""
    assert busiest(hyd) == 410

def test_one_area():
    """A single area is its own region"""
    assert busiest(Area("solo", 7)) == 7
```
--- tests
```python
def test_empty_map():
    """No areas: 0"""
    assert busiest(None) == 0

def test_a_sub_region_can_win():
    """Negative adjustments (orders moved away) can make a sub-region busier than the whole"""
    city = Area("C", -500, Area("A", 30, Area("A1", 20)), Area("B", 10))
    assert busiest(city) == 50

def test_visits_each_area_once():
    """A 600-area chain, checked 30 times, finishes quickly (needs O(n), not a total per area)"""
    root = node = Area("n0", 1)
    for i in range(1, 600):
        node.left = Area(f"n{i}", 1)
        node = node.left
    for _ in range(30):
        assert busiest(root) == 600
```
--- hint
Write a helper that returns the total under an area (like `total`), and while it runs, remember the best total seen, like `longest_chain` remembers the best chain.
--- hint
Start `best` at minus infinity, not 0, if totals can be negative; return 0 for an empty map.
--- answer
```python
def busiest(root):
    if root is None:
        return 0
    best = float("-inf")
    def under(a):
        nonlocal best
        if a is None:
            return 0
        t = a.orders + under(a.left) + under(a.right)
        best = max(best, t)
        return t
    under(root)
    return best
```
:::

## Your toolbox

Added in this lesson:

- DFS that combines: "my answer from my children's answers", plus the `None` case. Height, size, sums, same, mirror.
- Return one thing, track another: return what the parent needs (a height), update the best answer on the side (diameter, max path sum, balanced).
- BFS by level: a deque, and the queue's length read once per round.
- Recursion depth equals the height; chains need an explicit stack in Python.

## Interview notes

### What to say out loud

1. "If I knew the answer for the left and right subtrees, the answer here would be ... ." Say that line, then the `None` base case.
2. When the answer can bend through a node: "The DFS returns what the parent needs (a height), and I update the best answer on the side."
3. For levels: "BFS with a deque; I read the queue's length at the start of each round, which is exactly one level."
4. "Recursion depth is the tree's height: fine when balanced, but a 10⁴-deep chain needs an explicit stack in Python."
5. "O(n) time, every node once; O(h) memory for DFS, O(width) for BFS."

### When to reach for it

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

### Shape 1: DFS that returns a value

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

### Shape 1b: return one thing, track another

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

### Shape 2: BFS one level at a time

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

### Recursion depth in Python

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

### Complexity to say out loud

O(n) time: every node is visited once. Memory is O(h) for DFS, where h is the height (log n when balanced, n in the worst case), and O(w) for BFS, where w is the widest level (up to n/2 in a full tree).

### Bugs that cost people the round

- Forgetting the `None` base case, or returning the wrong value for it (0 for height, True for "balanced", `a is b` for "same").
- Measuring the diameter in nodes when the problem counts edges, or the other way round. Check with a two-node tree.
- In BFS, reading `len(queue)` inside the loop instead of once per level.
- Mutating the tree when the problem does not allow it (invert does; most others should not).

### Order to solve this week

Invert Binary Tree, Maximum Depth of Binary Tree, Same Tree, Subtree of Another Tree (same_tree at every node), Balanced Binary Tree, Diameter of Binary Tree, Binary Tree Level Order Traversal, Binary Tree Right Side View. Stretch: Count Good Nodes, Construct Binary Tree from Preorder and Inorder, Binary Tree Maximum Path Sum (diameter's shape with values), Serialize and Deserialize.
