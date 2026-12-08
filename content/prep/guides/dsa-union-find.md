---
id: dsa-union-find
title: "Union-find (disjoint set union)"
track: dsa
kind: primer
patternId: union-find
minutes: 25
summary: "Which items end up connected as edges arrive: each group has one representative, find walks up to it, union joins two groups. With path compression and union by rank, each operation is close to O(1)."
sources:
  - { title: "Cormen, Leiserson, Rivest, Stein, Introduction to Algorithms, 4th ed., chapter 19: Data structures for disjoint sets" }
  - { title: "Robert Sedgewick and Kevin Wayne, Algorithms, 4th ed., section 1.5: Union-find", url: "https://algs4.cs.princeton.edu/15uf/" }
  - { title: "LeetCode 684, Redundant Connection", url: "https://leetcode.com/problems/redundant-connection/" }
lastVerified: 2026-12-08
---

## When to reach for it

- Edges arrive one at a time and you ask "are these two connected yet?" or "how many groups now?".
- "Which edge creates a cycle" in an undirected graph (Redundant Connection).
- Grouping by a shared key: accounts with a common email, stones in a common row or column.

BFS or DFS also counts groups, but they need the whole graph first and redo the work if an edge is added. Union-find answers as edges arrive. It does not handle deleting edges; say so if asked.

## The structure

Every item points to a parent; a root points to itself and stands for its group. `find` follows parents to the root. `union` points one root at the other.

Two tricks make it fast. **Path compression**: while finding, point each node on the path straight at the root, so the next find is one step. **Union by rank (or size)**: hang the smaller tree under the bigger one, so trees stay shallow. Together, operations cost O(alpha(n)), the inverse Ackermann function, which is at most 4 for any input that fits in the universe. Say "effectively constant".

```python
class DSU:
    def __init__(self, n: int) -> None:
        self.parent = list(range(n))
        self.size = [1] * n
        self.groups = n

    def find(self, x: int) -> int:
        root = x
        while self.parent[root] != root:
            root = self.parent[root]
        while self.parent[x] != root:              # path compression, without recursion
            self.parent[x], x = root, self.parent[x]
        return root

    def union(self, a: int, b: int) -> bool:
        """Join the groups of a and b. False if they were already one group."""
        ra, rb = self.find(a), self.find(b)
        if ra == rb:
            return False
        if self.size[ra] < self.size[rb]:
            ra, rb = rb, ra                        # union by size: small under big
        self.parent[rb] = ra
        self.size[ra] += self.size[rb]
        self.groups -= 1
        return True

d = DSU(5)
assert d.union(0, 1) and d.union(3, 4) and d.groups == 3
assert not d.union(1, 0)                           # already together
assert d.find(0) == d.find(1) and d.find(0) != d.find(3)
```

## Traced example: Redundant Connection

Edges [[1, 2], [1, 3], [2, 3]] on nodes 1 to 3. Union(1, 2): different groups, join. Union(1, 3): different, join; now {1, 2, 3}. Union(2, 3): find(2) and find(3) are the same root, so this edge closes a cycle. Return [2, 3]. Each edge is one union, so the whole thing is O(E * alpha(n)).

```python
def find_redundant_connection(edges: list[list[int]]) -> list[int]:
    d = DSU(len(edges) + 1)                        # nodes are 1..n
    for a, b in edges:
        if not d.union(a, b):
            return [a, b]
    return []

assert find_redundant_connection([[1, 2], [1, 3], [2, 3]]) == [2, 3]
assert find_redundant_connection([[1, 2], [2, 3], [3, 4], [1, 4], [1, 5]]) == [1, 4]

def find_circle_num(is_connected: list[list[int]]) -> int:
    n = len(is_connected)
    d = DSU(n)
    for i in range(n):
        for j in range(i + 1, n):
            if is_connected[i][j]:
                d.union(i, j)
    return d.groups

assert find_circle_num([[1, 1, 0], [1, 1, 0], [0, 0, 1]]) == 2
```

## Grouping by a shared key: Accounts Merge

Each account is a name and some emails. Two accounts are the same person if they share any email. Union each account with the first account that owned each email; then collect emails by root.

```python
def accounts_merge(accounts: list[list[str]]) -> list[list[str]]:
    d = DSU(len(accounts))
    owner: dict[str, int] = {}
    for i, (_, *emails) in enumerate(accounts):
        for e in emails:
            if e in owner:
                d.union(i, owner[e])
            else:
                owner[e] = i
    by_root: dict[int, set[str]] = {}
    for e, i in owner.items():
        by_root.setdefault(d.find(i), set()).add(e)
    return sorted([accounts[root][0], *sorted(emails)] for root, emails in by_root.items())

merged = accounts_merge([
    ["John", "johnsmith@mail.com", "john_newyork@mail.com"],
    ["John", "johnsmith@mail.com", "john00@mail.com"],
    ["Mary", "mary@mail.com"],
    ["John", "johnnybravo@mail.com"],
])
assert merged == [
    ["John", "john00@mail.com", "john_newyork@mail.com", "johnsmith@mail.com"],
    ["John", "johnnybravo@mail.com"],
    ["Mary", "mary@mail.com"],
]
```

## Complexity to say out loud

- Find and union: O(alpha(n)), effectively constant, with both tricks. With neither, a chain makes find O(n).
- Space: O(n) for parent and size.

## Bugs that cost people the round

- Comparing `parent[a] == parent[b]` instead of `find(a) == find(b)`.
- Joining `a` and `b` themselves (`parent[a] = b`) instead of their roots, which splits groups.
- Off-by-one node numbering: many problems number nodes from 1.

## Order to solve this week

Number of Provinces, Redundant Connection, Accounts Merge. Stretch: Most Stones Removed with Same Row or Column (union each stone's row with its column).
