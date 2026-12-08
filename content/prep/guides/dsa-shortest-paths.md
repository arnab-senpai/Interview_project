---
id: dsa-shortest-paths
title: "Shortest paths and spanning trees"
track: dsa
kind: primer
patternId: shortest-paths
minutes: 35
summary: "Weighted edges need more than BFS: Dijkstra with a heap for non-negative weights, Bellman-Ford rounds when the number of edges in the path is capped, and Prim's algorithm for the cheapest way to connect everything."
sources:
  - { title: "Cormen, Leiserson, Rivest, Stein, Introduction to Algorithms, 4th ed., chapters 21 and 22: minimum spanning trees, single-source shortest paths" }
  - { title: "Python docs, heapq", url: "https://docs.python.org/3/library/heapq.html" }
  - { title: "LeetCode 743, Network Delay Time", url: "https://leetcode.com/problems/network-delay-time/" }
  - { title: "LeetCode 787, Cheapest Flights Within K Stops", url: "https://leetcode.com/problems/cheapest-flights-within-k-stops/" }
lastVerified: 2026-12-08
---

## When to reach for it

- Edges have costs (times, prices, effort) and you want the cheapest route: **Dijkstra**, as long as no cost is negative.
- "At most k stops" or "at most k edges": **Bellman-Ford** limited to k + 1 rounds. Dijkstra's "first time popped is final" breaks when a cheaper path may use too many stops.
- "Connect every point as cheaply as possible": a **minimum spanning tree**, with Prim (heap) or Kruskal (sort edges plus last week's union-find).
- All weights equal: plain BFS from last week. Weights 0 or 1: a deque, pushing 0-edges to the front.

## Dijkstra: always expand the cheapest known node

Keep a heap of (distance so far, node). Pop the smallest; if it is stale (we already found better), skip it; otherwise relax its edges. With non-negative weights, the first time a node is popped its distance is final.

```python
import heapq
from collections import defaultdict

def dijkstra(n: int, edges: list[tuple[int, int, int]], src: int) -> list[float]:
    graph: dict[int, list[tuple[int, int]]] = defaultdict(list)
    for u, v, w in edges:
        graph[u].append((v, w))
    dist = [float("inf")] * n
    dist[src] = 0
    heap = [(0, src)]
    while heap:
        d, u = heapq.heappop(heap)
        if d > dist[u]:
            continue                                  # stale entry: a shorter path was found later
        for v, w in graph[u]:
            if d + w < dist[v]:
                dist[v] = d + w
                heapq.heappush(heap, (dist[v], v))
    return dist

def network_delay_time(times: list[list[int]], n: int, k: int) -> int:
    dist = dijkstra(n + 1, [tuple(t) for t in times], k)[1:]
    worst = max(dist)
    return -1 if worst == float("inf") else int(worst)

assert network_delay_time([[2, 1, 1], [2, 3, 1], [3, 4, 1]], 4, 2) == 2
assert network_delay_time([[1, 2, 1]], 2, 2) == -1
```

## Traced example: Path With Minimum Effort

The cost of a path is its biggest single step (the largest height difference between neighbours), not the sum. Dijkstra still works: replace `d + w` with `max(d, w)`, because that cost also never decreases along a path.

Grid [[1, 2, 2], [3, 8, 2], [5, 3, 5]]. Start (0, 0) with effort 0. Neighbours: (0, 1) effort 1, (1, 0) effort 2. Pop (0, 1): (0, 2) effort max(1, 0) = 1, (1, 1) effort 6. Pop (0, 2): (1, 2) effort 1. Pop (1, 2): (2, 2) effort max(1, 3) = 3. Pop (1, 0) at 2: (2, 0) effort 2. Pop (2, 0): (2, 1) effort 2. Pop (2, 1): (2, 2) effort max(2, 2) = 2, better than 3. Pop (2, 2) at 2: done, the answer is 2.

```python
def minimum_effort_path(heights: list[list[int]]) -> int:
    rows, cols = len(heights), len(heights[0])
    best = [[float("inf")] * cols for _ in range(rows)]
    best[0][0] = 0
    heap = [(0, 0, 0)]
    while heap:
        effort, r, c = heapq.heappop(heap)
        if (r, c) == (rows - 1, cols - 1):
            return effort                             # popped means final
        if effort > best[r][c]:
            continue
        for nr, nc in ((r + 1, c), (r - 1, c), (r, c + 1), (r, c - 1)):
            if 0 <= nr < rows and 0 <= nc < cols:
                e = max(effort, abs(heights[nr][nc] - heights[r][c]))
                if e < best[nr][nc]:
                    best[nr][nc] = e
                    heapq.heappush(heap, (e, nr, nc))
    return 0

assert minimum_effort_path([[1, 2, 2], [3, 8, 2], [5, 3, 5]]) == 2
assert minimum_effort_path([[1, 2, 3], [3, 8, 4], [5, 3, 5]]) == 1
```

## Bellman-Ford with a stop limit

Cheapest Flights Within K Stops: at most k stops means at most k + 1 flights. Run k + 1 rounds; in each, relax every edge using a **copy** of last round's prices, so one round adds at most one flight. Without the copy, a round could chain several flights and break the limit.

```python
def find_cheapest_price(n: int, flights: list[list[int]], src: int, dst: int, k: int) -> int:
    prices = [float("inf")] * n
    prices[src] = 0
    for _ in range(k + 1):
        nxt = prices.copy()                           # use only last round's prices
        for u, v, w in flights:
            if prices[u] + w < nxt[v]:
                nxt[v] = prices[u] + w
        prices = nxt
    return -1 if prices[dst] == float("inf") else int(prices[dst])

flights = [[0, 1, 100], [1, 2, 100], [2, 0, 100], [1, 3, 600], [2, 3, 200]]
assert find_cheapest_price(4, flights, 0, 3, 1) == 700     # 0 -> 1 -> 3; 0-1-2-3 costs 400 but needs 2 stops
assert find_cheapest_price(4, flights, 0, 3, 2) == 400
```

## Minimum spanning tree: Prim

Min Cost to Connect All Points: every pair of points is an edge, costed by Manhattan distance. Grow a tree from point 0: always add the cheapest edge from the tree to a point outside it. On a dense graph like this one, the simple O(n^2) version (no heap) is the fastest.

```python
def min_cost_connect_points(points: list[list[int]]) -> int:
    n = len(points)
    in_tree = [False] * n
    cost_to_tree = [float("inf")] * n
    cost_to_tree[0] = 0
    total = 0
    for _ in range(n):
        u = min((i for i in range(n) if not in_tree[i]), key=lambda i: cost_to_tree[i])
        in_tree[u] = True
        total += cost_to_tree[u]
        for v in range(n):
            if not in_tree[v]:
                d = abs(points[u][0] - points[v][0]) + abs(points[u][1] - points[v][1])
                cost_to_tree[v] = min(cost_to_tree[v], d)
    return int(total)

assert min_cost_connect_points([[0, 0], [2, 2], [3, 10], [5, 2], [7, 0]]) == 20
```

Kruskal is the alternative: sort all edges by cost and add each one that joins two different groups (union-find). It reads well when the edges are given as a list.

## Complexity to say out loud

- Dijkstra with a binary heap: O((V + E) log V).
- Bellman-Ford with k + 1 rounds: O(k * E).
- Prim, dense O(n^2) version: O(n^2). With a heap on a sparse graph: O(E log V). Kruskal: O(E log E).

## Bugs that cost people the round

- Dijkstra with negative edges: the answer is silently wrong. Say "non-negative weights" before you start.
- No stale-entry check, so nodes are expanded many times (still correct, much slower).
- Bellman-Ford rounds without copying the array, which lets one round use several flights.
- Returning infinity instead of -1 for unreachable targets.

## Order to solve this week

Network Delay Time, Path With Minimum Effort, Cheapest Flights Within K Stops, Min Cost to Connect All Points. Stretch: Swim in Rising Water (Dijkstra on max height, like minimum effort).
