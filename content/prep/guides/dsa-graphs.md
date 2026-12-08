---
id: dsa-graphs
title: "Graphs: BFS, DFS and topological sort"
track: dsa
kind: primer
patternId: graphs
minutes: 40
summary: "Grids, word ladders and course prerequisites are all graphs. BFS finds the fewest steps, DFS finds what is reachable, multi-source BFS spreads from many starts at once, and Kahn's algorithm orders tasks by their dependencies and detects cycles."
sources:
  - { title: "Cormen, Leiserson, Rivest, Stein, Introduction to Algorithms, 4th ed., chapter 20: Elementary graph algorithms" }
  - { title: "Python docs, collections.deque", url: "https://docs.python.org/3/library/collections.html#collections.deque" }
  - { title: "Python docs, graphlib.TopologicalSorter", url: "https://docs.python.org/3/library/graphlib.html" }
  - { title: "LeetCode 207, Course Schedule", url: "https://leetcode.com/problems/course-schedule/" }
lastVerified: 2026-12-08
---

## When to reach for it

- A grid of cells where neighbours matter (islands, rotting oranges, flood fill): each cell is a node, up, down, left and right are edges.
- "Fewest steps", "shortest transformation", "minimum minutes": **BFS**, because it visits nodes in order of distance.
- "Is it reachable", "how many groups", "size of each region": **DFS** or BFS, either works.
- "In what order", "can all courses be finished", "prerequisites": a directed graph and a **topological sort**.

Two questions first, out loud: is the graph directed, and are the edges weighted? Unweighted means BFS for shortest paths. Weighted is next week's Dijkstra.

## Building the graph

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

## DFS: count and measure regions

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

## BFS: fewest steps, one layer at a time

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

## Traced example: Word Ladder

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

## Topological sort: Kahn's algorithm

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

## Clone Graph: a map from old node to new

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

## Complexity to say out loud

- BFS and DFS: O(V + E). On a grid, V = rows * cols and E is about 4V, so O(rows * cols).
- Kahn's algorithm: O(V + E).
- Space: the visited set and the queue or stack, O(V).

## Bugs that cost people the round

- Marking a node visited when it is popped instead of when it is pushed: the same cell enters the queue many times and BFS distances break.
- Recursive DFS on a big grid hitting Python's recursion limit (1,000 by default). Use a stack.
- Forgetting multi-source: starting BFS from one rotten orange at a time gives wrong minutes.
- Topological sort that never checks `len(order) == n`, so cycles go unnoticed.

## Order to solve this week

Number of Islands, Max Area of Island, Clone Graph, Rotting Oranges, Pacific Atlantic Water Flow (BFS inward from each ocean, then intersect), Surrounded Regions (mark border-connected O's first), Course Schedule, Course Schedule II, Word Ladder. Stretch: Minimum Height Trees.
