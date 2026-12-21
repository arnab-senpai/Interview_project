---
id: dsa-graphs
title: "Graphs, on Thali's city map and kitchen prep"
track: dsa
kind: primer
format: lesson
patternId: graphs
minutes: 55
summary: "Grids, routes and prerequisites are all graphs. BFS finds the fewest steps, DFS finds what is connected, multi-source BFS spreads from many starts at once, and Kahn's algorithm orders tasks by their dependencies and finds cycles. Learned on a Kolkata street grid, delivery zones, dark-store coverage and a kitchen's prep list."
sources:
  - { title: "Cormen, Leiserson, Rivest, Stein, Introduction to Algorithms, 4th ed., chapter 20: Elementary graph algorithms" }
  - { title: "Python docs, collections.deque", url: "https://docs.python.org/3/library/collections.html#collections.deque" }
  - { title: "Python docs, graphlib.TopologicalSorter", url: "https://docs.python.org/3/library/graphlib.html" }
  - { title: "LeetCode 207, Course Schedule", url: "https://leetcode.com/problems/course-schedule/" }
  - { title: "Thali, its city maps and its numbers are a made-up app used as a running example" }
lastVerified: 2026-12-21
---

## Before you start

You need dicts and sets, tuples as dict keys, and `collections.deque` (a queue with fast pops from the left, shown in "Python for interviews"). The recursion lesson helps for DFS. About 55 minutes with the exercises.

## The situation: the fewest blocks to the customer

A Thali rider in north Kolkata picks up at a restaurant `R` and delivers to `C`. The old city's lanes form a grid of blocks; some are closed (`#`) for a festival pandal. The rider can move up, down, left or right one block at a time. The app should show the **fewest blocks** to ride.

```
R . . #
# # . #
. . . .
. # # C
```

Here the answer is 6: right, right, down, down, right, down.

:::think
Before reading on: one way is to try every path from R and keep the shortest. How many paths are there on a 50 × 50 grid with few closures? Now imagine dropping a stone into a pond at R. In what order do the ripples reach the blocks?
:::

## The obvious fix, and why it hurts

Try every path depth first, never stepping on a block twice in the same path, and keep the shortest that reaches C:

```python
def fewest_slow(grid: list[str]) -> int:
    rows, cols = len(grid), len(grid[0])
    start = next((r, c) for r in range(rows) for c in range(cols) if grid[r][c] == "R")
    best = [float("inf")]

    def go(r: int, c: int, steps: int, on_path: set) -> None:
        if grid[r][c] == "C":
            best[0] = min(best[0], steps)
            return
        for nr, nc in ((r + 1, c), (r - 1, c), (r, c + 1), (r, c - 1)):
            if 0 <= nr < rows and 0 <= nc < cols and grid[nr][nc] != "#" and (nr, nc) not in on_path:
                on_path.add((nr, nc))
                go(nr, nc, steps + 1, on_path)
                on_path.remove((nr, nc))

    go(*start, 0, {start})
    return -1 if best[0] == float("inf") else best[0]

kolkata = ["R..#", "##.#", "....", ".##C"]
assert fewest_slow(kolkata) == 6
```

It is correct, and on this tiny map it is fine. But the number of simple paths grows exponentially with the open area: an open 6 × 6 grid already has over a million paths between opposite corners. A real city map is hundreds of blocks wide.

## The idea: a graph, explored in rings

First, the vocabulary. A **graph** is a set of **nodes** joined by **edges**. Here each open block is a node, and two blocks are joined if they are next to each other. Two questions come before any code: are the edges **directed** (one-way streets) and **weighted** (different costs)? Here they are neither.

**Breadth-first search (BFS)** explores in rings, like ripples: first every block 1 step from R, then every block 2 steps away, and so on. The first time it reaches C, that is the fewest steps, because every shorter distance was finished first. It visits each block once: O(rows × cols).

The tool is a queue (`deque`): take from the front, add new blocks to the back. Mark a block as seen **when you add it**, so it can't be added twice.

```python
from collections import deque

STEPS = ((1, 0), (-1, 0), (0, 1), (0, -1))

def fewest_blocks(grid: list[str]) -> int:
    rows, cols = len(grid), len(grid[0])
    start = next((r, c) for r in range(rows) for c in range(cols) if grid[r][c] == "R")
    q = deque([start])
    seen = {start}
    steps = 0
    while q:
        for _ in range(len(q)):                     # one ring = one more step
            r, c = q.popleft()
            if grid[r][c] == "C":
                return steps
            for dr, dc in STEPS:
                nr, nc = r + dr, c + dc
                if 0 <= nr < rows and 0 <= nc < cols and grid[nr][nc] != "#" and (nr, nc) not in seen:
                    seen.add((nr, nc))              # mark on push
                    q.append((nr, nc))
        steps += 1
    return -1                                        # C can't be reached

assert fewest_blocks(kolkata) == 6
assert fewest_blocks(["R#C"]) == -1
assert fewest_blocks(["R" + "." * 98 + "C"] * 100) == 99
```

The `for _ in range(len(q))` loop handles one ring at a time, which is how you count steps. If you marked blocks when you **popped** them instead, the same block could be added several times from different neighbours, and on a big open grid the queue balloons.

### When the graph is not a grid

Problems often give edges as a list instead: `[[0, 1], [1, 2]]`. Build an **adjacency list** (each node's list of neighbours) once, and the loops above stay the same, with `graph[node]` in place of the four steps.

```python
def adjacency(n: int, edges: list[list[int]], directed: bool = False) -> dict[int, list[int]]:
    graph: dict[int, list[int]] = {i: [] for i in range(n)}
    for a, b in edges:
        graph[a].append(b)
        if not directed:
            graph[b].append(a)
    return graph

assert adjacency(3, [[0, 1], [1, 2]]) == {0: [1], 1: [0, 2], 2: [1]}
```

## The change request: how many delivery zones?

Thali serves only some blocks of a city (`1`), and the served blocks form separate zones. Ops wants the number of zones and the size of the biggest one, to plan one hub per zone.

```
1 1 0 0 0
1 1 0 1 1
0 0 0 1 0
1 0 0 0 0
```

That is 3 zones; the biggest has 4 blocks.

Scan every block. When you find a served block not yet seen, that is a new zone: explore everything connected to it and mark it, so the scan never counts it again. "Everything connected" doesn't need ring order, so **depth-first search (DFS)** with a stack is enough. A stack instead of recursion matters in Python: the default recursion limit is 1,000, and one zone on a 300 × 300 map can be 90,000 blocks deep.

```python
def zones(grid: list[str]) -> tuple[int, int]:
    rows, cols = len(grid), len(grid[0])
    seen: set[tuple[int, int]] = set()
    count = biggest = 0
    for r in range(rows):
        for c in range(cols):
            if grid[r][c] != "1" or (r, c) in seen:
                continue
            count += 1                               # a new zone starts here
            size, stack = 0, [(r, c)]
            seen.add((r, c))
            while stack:
                cr, cc = stack.pop()
                size += 1
                for dr, dc in STEPS:
                    nr, nc = cr + dr, cc + dc
                    if 0 <= nr < rows and 0 <= nc < cols and grid[nr][nc] == "1" and (nr, nc) not in seen:
                        seen.add((nr, nc))
                        stack.append((nr, nc))
            biggest = max(biggest, size)
    return count, biggest

assert zones(["11000", "11011", "00010", "10000"]) == (3, 4)
assert zones(["000"]) == (0, 0)
```

This is Number of Islands and Max Area of Island in one function.

## A second change request: distance to the nearest dark store

Thali keeps groceries in small "dark stores" (`S`). For every open block, ops wants the distance to the **nearest** store, to promise "10-minute delivery" only where it is true.

Running one BFS per store and taking the minimum works but repeats the whole map for every store. Instead, put **every store in the queue at the start**, all at distance 0, and run one BFS. The rings now grow from all stores together, so the first ring to reach a block comes from its nearest store. That is **multi-source BFS** (Rotting Oranges, Walls and Gates).

```python
def store_distance(grid: list[str]) -> dict[tuple[int, int], int]:
    rows, cols = len(grid), len(grid[0])
    dist = {(r, c): 0 for r in range(rows) for c in range(cols) if grid[r][c] == "S"}
    q = deque(dist)                                  # every store starts at 0
    while q:
        r, c = q.popleft()
        for dr, dc in STEPS:
            nr, nc = r + dr, c + dc
            if 0 <= nr < rows and 0 <= nc < cols and grid[nr][nc] != "#" and (nr, nc) not in dist:
                dist[(nr, nc)] = dist[(r, c)] + 1    # the dict is also the seen set
                q.append((nr, nc))
    return dist

d = store_distance(["S..#", "...#", "#..S"])
assert d[(0, 2)] == 2 and d[(1, 2)] == 2 and d[(2, 1)] == 2
assert (0, 3) not in d                              # closed blocks get no distance
```

Here the distance is stored per block, so no ring loop is needed: each block's distance is its parent's plus one.

## A third change request: what to cook first

Anna's Kitchen preps a wedding order. Some items need others first: the biryani needs the fried onions and the marinated chicken; the raita needs the cut cucumber; the chicken needs the marinade. In what order should the cooks work, and is the list even possible?

This is a **directed** graph: an edge from A to B means "A before B". An order that respects every edge is a **topological order**. **Kahn's algorithm** finds one:

1. count each item's prerequisites (its **in-degree**);
2. start with every item that has none;
3. each time you finish an item, take one off the count of every item that needed it; any that reach zero are ready.

If some items never become ready, they wait on each other in a **cycle**, and no order exists.

```python
def prep_order(needs: dict[str, list[str]]) -> list[str]:
    """needs[item] = the items that must be done before it."""
    items = set(needs) | {p for pres in needs.values() for p in pres}
    indegree = {i: 0 for i in items}
    unlocks: dict[str, list[str]] = {i: [] for i in items}
    for item, pres in needs.items():
        for p in pres:
            unlocks[p].append(item)
            indegree[item] += 1
    ready = deque(sorted(i for i in items if indegree[i] == 0))
    order = []
    while ready:
        item = ready.popleft()
        order.append(item)
        for nxt in unlocks[item]:
            indegree[nxt] -= 1
            if indegree[nxt] == 0:
                ready.append(nxt)
    return order if len(order) == len(items) else []    # leftovers sit on a cycle

wedding = {"biryani": ["fried onions", "chicken"], "chicken": ["marinade"], "raita": ["cucumber"]}
order = prep_order(wedding)
assert order.index("marinade") < order.index("chicken") < order.index("biryani")
assert order.index("cucumber") < order.index("raita") and len(order) == 6
assert prep_order({"gravy": ["stock"], "stock": ["gravy"]}) == []
```

This is Course Schedule (can every course be finished?) and Course Schedule II (give an order). Python's standard library has `graphlib.TopologicalSorter`, worth mentioning, but write Kahn's in the interview.

:::qa
? BFS or DFS?
For fewest steps on an unweighted graph, BFS, always. For "what is connected" or "how many groups", either; DFS with a stack is a little shorter.
? Why does BFS give the fewest steps?
It finishes every node at distance k before it touches any node at distance k + 1. So the first time it reaches a node, no shorter route exists.
? Do I need a separate seen set?
Something must remember visited nodes, or cycles loop forever. A set, a distance dict, or overwriting the grid cell (if you may change the input) all work.
? What if roads have different lengths?
Then BFS is wrong: two short hops can beat one long one. That is Dijkstra, next week.
:::

## When not to use it

- Edges with different weights: Dijkstra (next week), not BFS.
- Edges keep arriving and you only ask "are these connected now?": union-find, later this week, answers each in near-constant time without rerunning a search.
- The "graph" is a tree given as parent and children: the tree lessons' recursion is simpler.

## Try it

:::exercise Which search?
For each, say BFS, multi-source BFS, DFS or Kahn's algorithm: (a) the fewest changes from "cold" to "warm", one letter at a time, through a list of words; (b) how many separate groups of friends a referral list contains; (c) how many minutes until a power cut spreads from three failed substations to every connected one; (d) whether the order in which Thali's microservices must start has a loop.
--- answer
(a) BFS: words are nodes, one-letter changes are edges, and the question is fewest steps (Word Ladder). (b) DFS (or BFS), counting how many searches you start. (c) Multi-source BFS from all three substations at once. (d) Kahn's algorithm on "A must start before B" edges: if not every service gets taken, there is a loop.
:::

:::exercise The farthest block from a dark store
Finish `worst_block(grid)`: `grid` is a list of strings with `S` for a dark store, `.` for an open block and `#` for a closed one. Moves are up, down, left and right through open blocks and stores. Return the largest distance from any open block to its nearest store. Return `-1` if some open block can't reach any store, or if there are no stores. With no open blocks at all, return 0.
--- starter python
```python
def worst_block(grid: list[str]) -> int:
    ...   # your code
```
--- examples
```python
def test_two_stores():
    """The bottom-left block is 3 from the nearest store"""
    assert worst_block(["S...", "##..", "...S"]) == 3
```
--- tests
```python
def test_cut_off_block():
    """A block walled off from every store"""
    assert worst_block(["S.#.", "..#."]) == -1

def test_no_store():
    """No stores at all"""
    assert worst_block(["..", ".."]) == -1

def test_only_stores():
    """No open blocks: nothing is far"""
    assert worst_block(["SS", "S#"]) == 0

def test_detour():
    """The wall forces a long way round"""
    assert worst_block(["S.....", "#####.", "......"]) == 12

def test_nearest_not_first():
    """Each block counts from its nearest store, not the first one found"""
    assert worst_block(["S........S"]) == 4

def test_big_city():
    """A 300 × 300 open map with one store in the corner"""
    grid = ["S" + "." * 299] + ["." * 300] * 299
    assert worst_block(grid) == 598
```
--- hint
Put every store in a `deque` at distance 0 and run one BFS. Store each block's distance in a dict when you first reach it.
--- hint
After the BFS, count the open blocks. If the dict holds fewer open blocks than the grid has, one was never reached: return -1. Otherwise return the largest distance (0 if there are none).
--- answer
```python
from collections import deque

def worst_block(grid: list[str]) -> int:
    rows, cols = len(grid), len(grid[0])
    dist = {(r, c): 0 for r in range(rows) for c in range(cols) if grid[r][c] == "S"}
    open_blocks = sum(row.count(".") for row in grid)
    if not dist:
        return 0 if open_blocks == 0 else -1
    q = deque(dist)
    worst = reached = 0
    while q:
        r, c = q.popleft()
        for nr, nc in ((r + 1, c), (r - 1, c), (r, c + 1), (r, c - 1)):
            if 0 <= nr < rows and 0 <= nc < cols and grid[nr][nc] == "." and (nr, nc) not in dist:
                dist[(nr, nc)] = dist[(r, c)] + 1
                worst = max(worst, dist[(nr, nc)])
                reached += 1
                q.append((nr, nc))
    return worst if reached == open_blocks else -1
```
:::

## Your toolbox

Added in this lesson:

- Name the graph first: what is a node, what is an edge, directed or not, weighted or not.
- Fewest steps, unweighted: BFS with a `deque`, ring by ring, mark on push.
- Connected groups and their sizes: DFS with an explicit stack.
- Nearest of many sources: put them all in the queue at distance 0.
- Order with prerequisites: Kahn's algorithm; leftovers mean a cycle.
- O(V + E) for all of them; on a grid, O(rows × cols).

## Interview notes

### What to say out loud

1. "This is a graph: the nodes are ..., and two nodes are joined when ...." On a grid: "each cell is a node, and its up, down, left and right cells are its neighbours."
2. "Directed or undirected? Weighted or not?" Unweighted fewest steps is BFS; weighted is Dijkstra (next week).
3. "BFS with a deque, layer by layer; I mark a node seen when I push it, not when I pop it."
4. "For connected groups, DFS with an explicit stack, so a 300 × 300 grid doesn't hit Python's recursion limit."
5. For dependencies: "Kahn's algorithm: start from everything with no prerequisites; if I can't take every node, the rest are on a cycle."
6. "O(V + E) time and O(V) space; on a grid that is O(rows × cols)."

### When to reach for it

- A grid of cells where neighbours matter (islands, rotting oranges, flood fill): each cell is a node, up, down, left and right are edges.
- "Fewest steps", "shortest transformation", "minimum minutes": **BFS**, because it visits nodes in order of distance.
- "Is it reachable", "how many groups", "size of each region": **DFS** or BFS, either works.
- "In what order", "can all courses be finished", "prerequisites": a directed graph and a **topological sort**.

Two questions first, out loud: is the graph directed, and are the edges weighted? Unweighted means BFS for shortest paths. Weighted is next week's Dijkstra.

### Building the graph

Problems give edges as a list. Turn them into an adjacency list (a dict of lists) once, then every algorithm is a loop over neighbours.

```python
from collections import defaultdict, deque

def adjacency(n: int, edges: list[list[int]], directed: bool) -> dict[int, list[int]]:
    graph: dict[int, list[int]] = {i: [] for i in range(n)}
    for a, b in edges:
        graph[a].append(b)
        if not directed:
            graph[b].append(a)
    return graph

g = adjacency(4, [[0, 1], [1, 2], [2, 3]], directed=False)
assert g[1] == [0, 2] and g[3] == [2]
```

### DFS: count and measure regions

Number of Islands: scan every cell; each unvisited land cell starts a DFS that marks its whole island. The number of DFS starts is the answer. An explicit stack avoids Python's recursion limit on a 300 x 300 grid.

```python
def num_islands(grid: list[list[str]]) -> int:
    rows, cols = len(grid), len(grid[0])
    seen: set[tuple[int, int]] = set()
    count = 0
    for r in range(rows):
        for c in range(cols):
            if grid[r][c] != "1" or (r, c) in seen:
                continue
            count += 1
            stack = [(r, c)]
            seen.add((r, c))
            while stack:
                cr, cc = stack.pop()
                for nr, nc in ((cr + 1, cc), (cr - 1, cc), (cr, cc + 1), (cr, cc - 1)):
                    if 0 <= nr < rows and 0 <= nc < cols and grid[nr][nc] == "1" and (nr, nc) not in seen:
                        seen.add((nr, nc))          # mark when pushed, not when popped
                        stack.append((nr, nc))
    return count

grid = [list("11000"), list("11000"), list("00100"), list("00011")]
assert num_islands(grid) == 3
```

Max Area of Island is the same loop, counting cells popped in each DFS and keeping the largest.

### BFS: fewest steps, one layer at a time

BFS uses a queue. Process the queue one **layer** at a time (`for _ in range(len(q))`) and each layer is one more step. Rotting Oranges is **multi-source BFS**: every rotten orange starts in the queue at minute 0, and they all spread together.

```python
def oranges_rotting(grid: list[list[int]]) -> int:
    rows, cols = len(grid), len(grid[0])
    q = deque((r, c) for r in range(rows) for c in range(cols) if grid[r][c] == 2)
    fresh = sum(row.count(1) for row in grid)
    minutes = 0
    while q and fresh:
        for _ in range(len(q)):                 # one layer = one minute
            r, c = q.popleft()
            for nr, nc in ((r + 1, c), (r - 1, c), (r, c + 1), (r, c - 1)):
                if 0 <= nr < rows and 0 <= nc < cols and grid[nr][nc] == 1:
                    grid[nr][nc] = 2
                    fresh -= 1
                    q.append((nr, nc))
        minutes += 1
    return -1 if fresh else minutes

assert oranges_rotting([[2, 1, 1], [1, 1, 0], [0, 1, 1]]) == 4
assert oranges_rotting([[2, 1, 1], [0, 1, 1], [1, 0, 1]]) == -1     # bottom-left can never rot
assert oranges_rotting([[0, 2]]) == 0
```

### Traced example: Word Ladder

From "hit" to "cog", changing one letter at a time, every word in the list ["hot", "dot", "dog", "lot", "log", "cog"]. Words are nodes; two words are joined if they differ by one letter. Fewest steps means BFS.

Layer 1: "hit". Its neighbours in the list: "hot". Layer 2: "hot" gives "dot" and "lot". Layer 3: "dot" gives "dog"; "lot" gives "log". Layer 4: "dog" gives "cog". Found at layer 5, so the answer is 5 words. Building every pair of edges up front is O(n^2 * L); instead, for each word try all 26 letters at each position and keep those in the word set, which is O(n * L * 26).

```python
def ladder_length(begin: str, end: str, words: list[str]) -> int:
    word_set = set(words)
    if end not in word_set:
        return 0
    q, seen, steps = deque([begin]), {begin}, 1
    while q:
        for _ in range(len(q)):
            w = q.popleft()
            if w == end:
                return steps
            for i in range(len(w)):
                for ch in "abcdefghijklmnopqrstuvwxyz":
                    nxt = w[:i] + ch + w[i + 1:]
                    if nxt in word_set and nxt not in seen:
                        seen.add(nxt)
                        q.append(nxt)
        steps += 1
    return 0

assert ladder_length("hit", "cog", ["hot", "dot", "dog", "lot", "log", "cog"]) == 5
assert ladder_length("hit", "cog", ["hot", "dot", "dog", "lot", "log"]) == 0
```

### Topological sort: Kahn's algorithm

Course Schedule: edge b -> a means "take b before a". Count each node's incoming edges (its in-degree). Start with every node that has none; each time you take one, remove its outgoing edges, and any node that drops to zero joins the queue. If you took every node, the order is valid. If some are left, they sit on a cycle and can never be taken.

```python
def find_order(n: int, prerequisites: list[list[int]]) -> list[int]:
    graph: dict[int, list[int]] = defaultdict(list)
    indegree = [0] * n
    for course, pre in prerequisites:
        graph[pre].append(course)
        indegree[course] += 1
    q = deque(i for i in range(n) if indegree[i] == 0)
    order = []
    while q:
        node = q.popleft()
        order.append(node)
        for nxt in graph[node]:
            indegree[nxt] -= 1
            if indegree[nxt] == 0:
                q.append(nxt)
    return order if len(order) == n else []        # leftovers are on a cycle

order = find_order(4, [[1, 0], [2, 0], [3, 1], [3, 2]])
assert order[0] == 0 and order[-1] == 3 and len(order) == 4
assert find_order(2, [[1, 0], [0, 1]]) == []          # 0 needs 1 and 1 needs 0
can_finish = lambda n, pre: len(find_order(n, pre)) == n
assert can_finish(2, [[1, 0]]) and not can_finish(2, [[1, 0], [0, 1]])

from graphlib import TopologicalSorter                # the standard library has it too
assert list(TopologicalSorter({"b": {"a"}, "c": {"b"}}).static_order()) == ["a", "b", "c"]
```

### Clone Graph: a map from old node to new

Walk the graph (BFS or DFS) and keep `old -> copy` in a dict. The dict doubles as the visited set, and it is what stops infinite loops on cycles.

```python
class Node:
    def __init__(self, val: int, neighbors: list["Node"] | None = None) -> None:
        self.val, self.neighbors = val, neighbors or []

def clone_graph(node: Node | None) -> Node | None:
    if node is None:
        return None
    copies = {node: Node(node.val)}
    q = deque([node])
    while q:
        cur = q.popleft()
        for nb in cur.neighbors:
            if nb not in copies:
                copies[nb] = Node(nb.val)
                q.append(nb)
            copies[cur].neighbors.append(copies[nb])
    return copies[node]

a, b = Node(1), Node(2)
a.neighbors, b.neighbors = [b], [a]                   # a cycle
ca = clone_graph(a)
assert ca is not a and ca.neighbors[0].val == 2 and ca.neighbors[0].neighbors[0] is ca
```

### Complexity to say out loud

- BFS and DFS: O(V + E). On a grid, V = rows * cols and E is about 4V, so O(rows * cols).
- Kahn's algorithm: O(V + E).
- Space: the visited set and the queue or stack, O(V).

### Bugs that cost people the round

- Marking a node visited when it is popped instead of when it is pushed: the same cell enters the queue many times and BFS distances break.
- Recursive DFS on a big grid hitting Python's recursion limit (1,000 by default). Use a stack.
- Forgetting multi-source: starting BFS from one rotten orange at a time gives wrong minutes.
- Topological sort that never checks `len(order) == n`, so cycles go unnoticed.

### Order to solve this week

Number of Islands, Max Area of Island, Clone Graph, Rotting Oranges, Pacific Atlantic Water Flow (BFS inward from each ocean, then intersect), Surrounded Regions (mark border-connected O's first), Course Schedule, Course Schedule II, Word Ladder. Stretch: Minimum Height Trees.
