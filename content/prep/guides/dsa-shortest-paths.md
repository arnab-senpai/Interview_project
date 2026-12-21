---
id: dsa-shortest-paths
title: "Shortest paths and spanning trees, on Thali's Mumbai roads"
track: dsa
kind: primer
format: lesson
patternId: shortest-paths
minutes: 55
summary: "Weighted edges need more than BFS: Dijkstra with a heap for non-negative weights, Bellman-Ford rounds when the number of edges is capped, and Prim's or Kruskal's algorithm for the cheapest way to connect everything. Learned on travel times between Thali's Mumbai hubs, parcels with a hand-off limit and a fibre network."
sources:
  - { title: "Cormen, Leiserson, Rivest, Stein, Introduction to Algorithms, 4th ed., chapters 21 and 22: minimum spanning trees, single-source shortest paths" }
  - { title: "Python docs, heapq", url: "https://docs.python.org/3/library/heapq.html" }
  - { title: "LeetCode 743, Network Delay Time", url: "https://leetcode.com/problems/network-delay-time/" }
  - { title: "LeetCode 787, Cheapest Flights Within K Stops", url: "https://leetcode.com/problems/cheapest-flights-within-k-stops/" }
  - { title: "Thali, its hubs and its travel times are a made-up app used as a running example" }
lastVerified: 2026-12-21
---

## Before you start

You need the heap lesson (week 5), BFS from the graphs lesson and union-find (week 7). About 55 minutes with the exercises.

## The situation: the fastest way across Mumbai

Thali moves bulk orders between its Mumbai hubs in vans. The roads between hubs have very different travel times at dinner: the sea link is fast, Western Express Highway is jammed. Ops wants the **fastest** time from the Andheri kitchen to every other hub.

| road | minutes |
| --- | --- |
| Andheri to Bandra (highway) | 40 |
| Andheri to Juhu | 10 |
| Juhu to Bandra (link road) | 15 |
| Bandra to Worli (sea link) | 10 |
| Andheri to Worli (long way) | 70 |

:::think
Before reading on: BFS from the graphs lesson finds the fewest **roads**. What does it say for Andheri to Worli, and is that the fastest? What is the fastest time, and which roads does it use?
:::

## The obvious fix, and why it hurts

BFS counts hops, so it picks the single road Andheri to Worli: 70 minutes. Andheri, Juhu, Bandra, Worli is three roads but 10 + 15 + 10 = 35 minutes.

```python
from collections import deque

ROADS = [("Andheri", "Bandra", 40), ("Andheri", "Juhu", 10), ("Juhu", "Bandra", 15),
         ("Bandra", "Worli", 10), ("Andheri", "Worli", 70)]

def graph_of(roads: list[tuple[str, str, int]]) -> dict[str, list[tuple[str, int]]]:
    g: dict[str, list[tuple[str, int]]] = {}
    for a, b, w in roads:
        g.setdefault(a, []).append((b, w))
        g.setdefault(b, []).append((a, w))       # two-way roads
    return g

def bfs_minutes(roads, start: str, goal: str) -> int:
    g = graph_of(roads)
    q, seen = deque([(start, 0)]), {start}
    while q:
        node, minutes = q.popleft()
        if node == goal:
            return minutes
        for nxt, w in g[node]:
            if nxt not in seen:
                seen.add(nxt); q.append((nxt, minutes + w))
    return -1

assert bfs_minutes(ROADS, "Andheri", "Worli") == 70     # fewest roads, not fewest minutes
```

You could instead try every path and keep the fastest, but that is the exponential search from the graphs lesson again.

## The idea: always settle the closest unsettled hub

**Dijkstra's algorithm** grows outward by **time** instead of by hops. Keep a heap of (minutes so far, hub). Pop the hub with the smallest time. If every road time is zero or more, no later route can reach it faster, because any other route goes through a hub that is already at least as far. So that hub is **settled**: its time is final. Then **relax** its roads: for each neighbour, if going through this hub is faster than what you knew, record it and push it.

An analogy: water poured at Andheri flows down every road at that road's speed. The order in which hubs get wet is the order Dijkstra settles them.

```python
import heapq

def fastest(roads, start: str) -> dict[str, int]:
    g = graph_of(roads)
    best = {start: 0}
    heap = [(0, start)]
    while heap:
        t, hub = heapq.heappop(heap)
        if t > best[hub]:
            continue                             # stale: we already found this hub faster
        for nxt, w in g[hub]:
            if t + w < best.get(nxt, float("inf")):
                best[nxt] = t + w                # relax
                heapq.heappush(heap, (t + w, nxt))
    return best

assert fastest(ROADS, "Andheri") == {"Andheri": 0, "Juhu": 10, "Bandra": 25, "Worli": 35}
```

| popped | time | what changes |
| --- | --- | --- |
| Andheri | 0 | Bandra 40, Juhu 10, Worli 70 |
| Juhu | 10 | Bandra 25 (better than 40) |
| Bandra | 25 | Worli 35 (better than 70) |
| Bandra | 40 | stale, skipped |
| Worli | 35 | settled |
| Worli | 70 | stale, skipped |

Hub entries can sit in the heap more than once, because `heapq` can't lower an entry in place. The `t > best[hub]` check throws away the out-of-date copies. Cost: O((V + E) log V).

### Negative weights break it

Say a road paid you back 30 minutes (a "negative" weight, like a cashback leg in a cost graph). Settling the closest hub is no longer safe: a longer route through the payback road could end up shorter. Dijkstra gives a silently wrong answer. Say "all weights are non-negative" before you start; for negative weights, Bellman-Ford (next) is the tool.

## The change request: at most two hand-offs

Parcels between cities pass through partner depots, and each hand-off risks a loss, so a parcel may make **at most k stops** between source and destination. The cheapest route with too many stops doesn't count.

Dijkstra's "first time settled is final" breaks here: the cheapest way to reach a depot might use too many stops, while a pricier way with fewer stops is the one you need. Use **Bellman-Ford** rounds instead. Round i finds the cheapest price using at most i legs. Each round relaxes every route **from a copy of last round's prices**, so one round adds exactly one more leg.

```python
def cheapest_with_stops(n: int, legs: list[tuple[int, int, int]], src: int, dst: int, k: int) -> int:
    price = [float("inf")] * n
    price[src] = 0
    for _ in range(k + 1):                       # k stops = k + 1 legs
        nxt = price.copy()
        for a, b, cost in legs:
            if price[a] + cost < nxt[b]:         # read last round, write this round
                nxt[b] = price[a] + cost
        price = nxt
    return -1 if price[dst] == float("inf") else int(price[dst])

# 0 Mumbai, 1 Pune, 2 Nashik, 3 Hyderabad
legs = [(0, 1, 100), (1, 2, 100), (2, 3, 100), (1, 3, 600), (0, 2, 500)]
assert cheapest_with_stops(4, legs, 0, 3, 2) == 300     # Mumbai, Pune, Nashik, Hyderabad
assert cheapest_with_stops(4, legs, 0, 3, 1) == 600     # one stop: via Nashik direct (500 + 100)
assert cheapest_with_stops(4, legs, 0, 3, 0) == -1      # no direct leg
```

Without the copy, a single round could chain Mumbai to Pune to Nashik in one go and break the limit. Cost: O(k · E).

## A second change request: connect every hub with fibre

Thali wants a private fibre network so every Mumbai hub can reach every other, possibly through other hubs, at the **lowest total cable cost**. That is not a shortest path from one place. It is a **minimum spanning tree**: a set of links that connects all hubs, has no loops (a loop wastes a cable), and costs the least in total.

**Kruskal's algorithm** reuses last week's union-find: sort the possible links by cost and take each one that joins two hubs not yet connected. A link between already-connected hubs would close a loop, so skip it.

```python
def cheapest_network(n: int, links: list[tuple[int, int, int]]) -> int:
    parent = list(range(n))

    def find(x: int) -> int:
        while parent[x] != x:
            parent[x] = parent[parent[x]]        # path halving, a short form of compression
            x = parent[x]
        return x

    total = used = 0
    for cost, a, b in sorted((c, a, b) for a, b, c in links):
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[ra] = rb
            total += cost
            used += 1
    return total if used == n - 1 else -1        # -1: some hub can't be connected

fibre = [(0, 1, 4), (0, 2, 1), (1, 2, 2), (1, 3, 5), (2, 3, 8)]
assert cheapest_network(4, fibre) == 8           # 1 + 2 + 5
```

Why taking the cheapest safe link is right: for any split of the hubs into two sides, the cheapest link across the split belongs in some minimum tree (an exchange argument, as in the greedy lesson). **Prim's algorithm** is the other standard answer: grow one tree from a hub, always adding the cheapest link from the tree to a new hub, with a heap. The Interview notes show Prim on a dense graph.

:::qa
? When is BFS still enough?
When every edge costs the same. If edges cost only 0 or 1, use a deque and put 0-cost neighbours at the front ("0-1 BFS").
? Why not put every hub in the heap at the start and lower its key?
`heapq` has no decrease-key. Pushing a new entry and skipping stale ones gives the same O((V + E) log V) and is shorter.
? Do I need the stale check?
The answer is still right without it, but a hub can be expanded many times. Interviewers notice; keep it.
? Minimum spanning tree versus shortest paths?
A shortest-path tree is the cheapest way from **one** start to each hub. A minimum spanning tree is the cheapest way to connect **all** hubs together. They usually pick different roads.
:::

## When not to use it

- All edges cost the same: BFS is simpler and O(V + E).
- Negative weights: Bellman-Ford (V - 1 rounds), not Dijkstra.
- Shortest paths between every pair of a small graph (a few hundred nodes): Floyd-Warshall, three nested loops, O(V³).

## Try it

:::exercise Which algorithm?
For each, name the algorithm: (a) the fastest time from a restaurant to every customer area over roads with known minutes; (b) the cheapest flight from Delhi to Kochi with at most one layover; (c) the cheapest set of pipes so every building on a campus gets water; (d) the fewest metro stations from Ghatkopar to Andheri, ignoring travel times.
--- answer
(a) Dijkstra: non-negative weights from one start. (b) Bellman-Ford with k + 1 = 2 rounds, from a copy each round. (c) A minimum spanning tree: Kruskal (sort pipes, union-find) or Prim. (d) BFS: every hop costs the same.
:::

:::exercise The fastest route, with the roads
Finish `fastest_route(roads, start, goal)`: `roads` is a list of two-way `(hub, hub, minutes)` roads with minutes ≥ 0. Return `(minutes, path)`, where `path` is the list of hubs from `start` to `goal` on a fastest route. If `goal` can't be reached, return `(-1, [])`. If `start == goal`, return `(0, [start])`. (The tests only use maps with one fastest route.)
--- starter python
```python
def fastest_route(roads: list[tuple[str, str, int]], start: str, goal: str) -> tuple[int, list[str]]:
    ...   # your code
```
--- examples
```python
def test_through_the_sea_link():
    """Andheri to Worli: three roads beat one"""
    roads = [("Andheri", "Bandra", 40), ("Andheri", "Juhu", 10), ("Juhu", "Bandra", 15),
             ("Bandra", "Worli", 10), ("Andheri", "Worli", 70)]
    assert fastest_route(roads, "Andheri", "Worli") == (35, ["Andheri", "Juhu", "Bandra", "Worli"])
```
--- tests
```python
def test_unreachable():
    """No road to the goal"""
    assert fastest_route([("A", "B", 5), ("C", "D", 1)], "A", "D") == (-1, [])

def test_same_hub():
    """Already there"""
    assert fastest_route([("A", "B", 5)], "A", "A") == (0, ["A"])

def test_goal_not_on_any_road():
    """A goal the map has never heard of"""
    assert fastest_route([("A", "B", 5)], "A", "Z") == (-1, [])

def test_cheap_detour_found_late():
    """The direct road is popped first but loses to a later detour"""
    roads = [("S", "G", 10), ("S", "X", 1), ("X", "Y", 1), ("Y", "G", 1)]
    assert fastest_route(roads, "S", "G") == (3, ["S", "X", "Y", "G"])

def test_zero_minute_road():
    """A free connector between two hubs"""
    assert fastest_route([("A", "B", 0), ("B", "C", 4), ("A", "C", 5)], "A", "C") == (4, ["A", "B", "C"])

def test_big_grid():
    """A 120 × 120 grid of hubs where right is 1 minute and down is 2"""
    roads = []
    for r in range(120):
        for c in range(120):
            if c + 1 < 120:
                roads.append((f"{r},{c}", f"{r},{c + 1}", 1))
            if r + 1 < 120:
                roads.append((f"{r},{c}", f"{r + 1},{c}", 2 if c == 0 else 3))
    minutes, path = fastest_route(roads, "0,0", "119,119")
    assert minutes == 119 * 2 + 119 and path[1] == "1,0" and path[-1] == "119,119" and len(path) == 239
```
--- hint
Run Dijkstra from `start`, and when you relax a road, also record `came_from[neighbour] = hub`.
--- hint
When `goal` is settled, walk `came_from` back from `goal` to `start` and reverse the list.
--- answer
```python
import heapq

def fastest_route(roads: list[tuple[str, str, int]], start: str, goal: str) -> tuple[int, list[str]]:
    g: dict[str, list[tuple[str, int]]] = {}
    for a, b, w in roads:
        g.setdefault(a, []).append((b, w))
        g.setdefault(b, []).append((a, w))
    best = {start: 0}
    came_from: dict[str, str] = {}
    heap = [(0, start)]
    while heap:
        t, hub = heapq.heappop(heap)
        if t > best[hub]:
            continue
        if hub == goal:
            path = [goal]
            while path[-1] != start:
                path.append(came_from[path[-1]])
            return t, path[::-1]
        for nxt, w in g.get(hub, []):
            if t + w < best.get(nxt, float("inf")):
                best[nxt] = t + w
                came_from[nxt] = hub
                heapq.heappush(heap, (t + w, nxt))
    return -1, []
```
:::

## Your toolbox

Added in this lesson:

- Weighted, non-negative, one start: Dijkstra, heap of (distance, node), skip stale entries.
- Keep `came_from` while relaxing to rebuild the route.
- At most k edges, or negative weights: Bellman-Ford rounds, relaxing from a copy.
- Connect everything for the least total: minimum spanning tree, Kruskal (sort and union-find) or Prim (heap).
- Equal weights: plain BFS; weights 0 or 1: a deque with 0-edges at the front.

## Interview notes

### What to say out loud

1. "The edges have different costs, so BFS is out. Are any costs negative?" If not: "Dijkstra with a heap."
2. "I pop the cheapest known node; with non-negative weights its distance is final. I skip stale heap entries where `d > dist[node]`."
3. If the number of edges is capped: "Bellman-Ford for k + 1 rounds, relaxing from a copy of last round's prices so one round adds one edge."
4. If the question is to connect everything as cheaply as possible: "That's a minimum spanning tree: Kruskal with union-find, or Prim with a heap."
5. "Dijkstra is O((V + E) log V); Bellman-Ford with k rounds is O(k · E); Kruskal is O(E log E)."

### When to reach for it

- Edges have costs (times, prices, effort) and you want the cheapest route: **Dijkstra**, as long as no cost is negative.
- "At most k stops" or "at most k edges": **Bellman-Ford** limited to k + 1 rounds. Dijkstra's "first time popped is final" breaks when a cheaper path may use too many stops.
- "Connect every point as cheaply as possible": a **minimum spanning tree**, with Prim (heap) or Kruskal (sort edges plus last week's union-find).
- All weights equal: plain BFS from last week. Weights 0 or 1: a deque, pushing 0-edges to the front.

### Dijkstra: always expand the cheapest known node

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

### Traced example: Path With Minimum Effort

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

### Bellman-Ford with a stop limit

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

### Minimum spanning tree: Prim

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

### Complexity to say out loud

- Dijkstra with a binary heap: O((V + E) log V).
- Bellman-Ford with k + 1 rounds: O(k * E).
- Prim, dense O(n^2) version: O(n^2). With a heap on a sparse graph: O(E log V). Kruskal: O(E log E).

### Bugs that cost people the round

- Dijkstra with negative edges: the answer is silently wrong. Say "non-negative weights" before you start.
- No stale-entry check, so nodes are expanded many times (still correct, much slower).
- Bellman-Ford rounds without copying the array, which lets one round use several flights.
- Returning infinity instead of -1 for unreachable targets.

### Order to solve this week

Network Delay Time, Path With Minimum Effort, Cheapest Flights Within K Stops, Min Cost to Connect All Points. Stretch: Swim in Rising Water (Dijkstra on max height, like minimum effort).
