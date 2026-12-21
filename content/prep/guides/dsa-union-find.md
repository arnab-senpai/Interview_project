---
id: dsa-union-find
title: "Union-find, on Thali's duplicate-account check"
track: dsa
kind: primer
format: lesson
patternId: union-find
minutes: 40
summary: "Which items end up connected as links arrive: each group has one representative, find walks up to it, union joins two groups. With path compression and union by size, each operation is close to O(1). Learned on Thali's first-order offer abuse check and its hub network."
sources:
  - { title: "Cormen, Leiserson, Rivest, Stein, Introduction to Algorithms, 4th ed., chapter 19: Data structures for disjoint sets" }
  - { title: "Robert Sedgewick and Kevin Wayne, Algorithms, 4th ed., section 1.5: Union-find", url: "https://algs4.cs.princeton.edu/15uf/" }
  - { title: "LeetCode 684, Redundant Connection", url: "https://leetcode.com/problems/redundant-connection/" }
  - { title: "Thali, its accounts and its numbers are a made-up app used as a running example" }
lastVerified: 2026-12-21
---

## Before you start

You need lists, dicts and a small class. The graphs lesson from earlier this week helps: union-find answers "are these connected?" without searching. About 40 minutes with the exercises.

## The situation: one person, many accounts

Thali's first order comes with ₹100 off. Some people make a new account for every order. The risk team gets a stream of **links** during the day: "account 4 and account 9 paid with the same UPI ID", "account 9 and account 12 used the same phone". Two accounts linked directly or through a chain belong to the same person.

After every link, the team asks two things: are accounts 4 and 12 the same person now? And how many distinct people are behind the 1 million accounts?

:::think
Before reading on: with the links stored as a graph, how would you answer "are 4 and 12 the same person?" using the graphs lesson? What does that cost per question, and what happens when 50,000 questions come in during one evening?
:::

## The obvious fix, and why it hurts

Keep the links as an adjacency list and run a BFS for each question:

```python
from collections import deque

def same_person_slow(links: dict[int, list[int]], a: int, b: int) -> bool:
    seen, q = {a}, deque([a])
    while q:
        x = q.popleft()
        if x == b:
            return True
        for y in links.get(x, []):
            if y not in seen:
                seen.add(y); q.append(y)
    return False

links = {4: [9], 9: [4, 12], 12: [9]}
assert same_person_slow(links, 4, 12) and not same_person_slow(links, 4, 7)
```

Each question is O(V + E): it may walk a whole group, and a big fraud ring can be thousands of accounts. Counting the people means a full scan of the graph every time. The searches throw their work away; the next question starts from nothing.

## The idea: every group has a captain

Give every group one **representative**, its captain. Two accounts are the same person exactly when they have the same captain. Store it as a forest: each account points to a **parent**, and a captain points to itself.

- `find(x)`: follow parents up to the captain.
- `union(a, b)`: find both captains; if they differ, make one the parent of the other. Two groups are now one.

An analogy: in a big office, you don't know every team member, but you can ask "who's your manager?" and keep asking until you reach a department head. Two people are in the same department when they reach the same head.

```python
class Groups:
    def __init__(self, n: int) -> None:
        self.parent = list(range(n))           # everyone is their own captain at first
        self.count = n

    def find(self, x: int) -> int:
        while self.parent[x] != x:
            x = self.parent[x]
        return x

    def union(self, a: int, b: int) -> bool:
        ra, rb = self.find(a), self.find(b)
        if ra == rb:
            return False                       # already the same person
        self.parent[rb] = ra
        self.count -= 1
        return True

g = Groups(13)
g.union(4, 9); g.union(9, 12)
assert g.find(4) == g.find(12) and g.find(4) != g.find(7)
assert g.count == 11                           # 13 accounts, 2 links: 11 people
```

Note `union` joins the two **captains**, not `a` and `b` themselves. Setting `parent[b] = a` would cut `b` away from the rest of its group.

### Why this version can still be slow

If the links arrive in an unlucky order, the forest becomes one long chain, and `find` walks all of it:

```python
chain = Groups(2_000)
for i in range(1, 2_000):
    chain.union(i, i - 1)                     # each union hangs the old chain under the new account

def depth(g: Groups, x: int) -> int:
    d = 0
    while g.parent[x] != x:
        x, d = g.parent[x], d + 1
    return d

assert depth(chain, 0) == 1_999                # find(0) walks 1,999 steps
```

Two small changes fix it.

1. **Union by size**: always hang the smaller group under the bigger one. A node only gets deeper when its group at least doubles in size, so no tree is more than about log₂ n deep.
2. **Path compression**: after `find` reaches the captain, point every account it passed straight at the captain. The next `find` on any of them takes one step.

With both, each operation costs O(α(n)), where α is the inverse Ackermann function. It is at most 4 for any n you will ever see, so say "effectively constant".

```python
class DSU:
    def __init__(self, n: int) -> None:
        self.parent = list(range(n))
        self.size = [1] * n
        self.count = n

    def find(self, x: int) -> int:
        root = x
        while self.parent[root] != root:
            root = self.parent[root]
        while self.parent[x] != root:          # path compression, without recursion
            self.parent[x], x = root, self.parent[x]
        return root

    def union(self, a: int, b: int) -> bool:
        ra, rb = self.find(a), self.find(b)
        if ra == rb:
            return False
        if self.size[ra] < self.size[rb]:
            ra, rb = rb, ra                    # small under big
        self.parent[rb] = ra
        self.size[ra] += self.size[rb]
        self.count -= 1
        return True

fast = DSU(2_000)
for i in range(1, 2_000):
    fast.union(i, i - 1)
assert max(depth(fast, x) for x in range(2_000)) == 1   # every account is one step from its captain
assert fast.count == 1 and fast.size[fast.find(0)] == 2_000
```

Here union by size alone keeps every account one step from the captain, because each new account joins the big group. Path compression covers the orders that union by size can't flatten on its own.

## The change request: the link that closes a loop

Thali connects its city hubs with private network links. The network team wants every hub reachable with no loops, and asks: in a list of links, which is the first one that connects two hubs that were already connected?

That is exactly the moment `union` returns `False`: both ends already have the same captain, so the new link closes a cycle.

```python
def first_loop(links: list[tuple[str, str]]) -> tuple[str, str] | None:
    ids: dict[str, int] = {}
    for a, b in links:
        ids.setdefault(a, len(ids)); ids.setdefault(b, len(ids))
    d = DSU(len(ids))
    for a, b in links:
        if not d.union(ids[a], ids[b]):
            return (a, b)
    return None

hubs = [("Andheri", "Bandra"), ("Bandra", "Dadar"), ("Powai", "Andheri"), ("Dadar", "Andheri")]
assert first_loop(hubs) == ("Dadar", "Andheri")
assert first_loop(hubs[:3]) is None
```

Names become numbers through a dict, which is the usual first step when the problem gives strings. This is Redundant Connection.

:::qa
? Union-find or BFS for counting groups?
If you have all the links up front and ask once, either; BFS or DFS is just as fast. If links keep arriving and you ask after each one, union-find, because it never redoes work.
? Can it split a group when a link is removed?
No. Union-find only merges. If a problem removes links, one trick is to process everything backwards, so removals become additions.
? Do I need both tricks in an interview?
Write both; they are four extra lines. If you are short on time, path compression alone is usually fast enough, but say that union by size is what bounds the depth.
? Why not recursive `find`?
The recursive version (`self.parent[x] = self.find(self.parent[x])`, then return it) is shorter, but before compression kicks in, a long chain can hit Python's recursion limit. The two loops avoid that.
:::

## When not to use it

- You need the actual path between two accounts, or the fewest hops: BFS.
- Links are directed ("A follows B"): union-find treats every link as two-way.
- Links get removed often: union-find can't undo a merge.

## Try it

:::exercise Union-find or not?
For each, say whether union-find fits, and why: (a) after each new road opens, can a rider get from hub X to hub Y?; (b) the fewest roads from hub X to hub Y; (c) how many separate friend circles a list of "A knows B" pairs makes; (d) which restaurant depends on which supplier, in order.
--- answer
(a) Yes: links arrive and you ask "connected yet?" after each. (b) No: union-find knows whether two hubs connect, not how far apart they are; use BFS. (c) Yes (or one DFS if you ask only once): union each pair, the answer is the group count. (d) No: the edges are directed and you need an order; that is a topological sort.
:::

:::exercise People behind the accounts
Finish `people(accounts)`: `accounts[i]` is the list of identifiers seen on account `i` (phone numbers, UPI IDs, device IDs, as strings). Two accounts belong to the same person if they share an identifier, directly or through a chain of accounts. Return the size of each person's group of accounts, largest first.
--- starter python
```python
def people(accounts: list[list[str]]) -> list[int]:
    ...   # your code
```
--- examples
```python
def test_a_chain_and_a_loner():
    """Accounts 0 and 1 share a phone, 1 and 2 share a UPI ID; 3 is alone"""
    accounts = [["98300"], ["98300", "anna@upi"], ["anna@upi", "dev-7"], ["91111"]]
    assert people(accounts) == [3, 1]
```
--- tests
```python
def test_no_identifiers():
    """An account with nothing on it is still one person"""
    assert people([[], ["x"], ["x"]]) == [2, 1]

def test_everyone_separate():
    """No shared identifiers"""
    assert people([["a"], ["b"], ["c"]]) == [1, 1, 1]

def test_late_link_joins_two_groups():
    """The last account joins two groups that were apart"""
    assert people([["a"], ["a"], ["b"], ["b"], ["a", "b"]]) == [5]

def test_same_identifier_twice_on_one_account():
    """Repeats on one account change nothing"""
    assert people([["p", "p"], ["q"]]) == [1, 1]

def test_many_accounts():
    """30,000 accounts in a single long chain, plus 10,000 loners"""
    chain = [[f"id{i}", f"id{i + 1}"] for i in range(30_000)]
    loners = [[f"solo{i}"] for i in range(10_000)]
    out = people(chain + loners)
    assert out[0] == 30_000 and len(out) == 10_001 and out[-1] == 1
```
--- hint
Give each identifier the first account that had it, in a dict. When a later account has the same identifier, union the two accounts.
--- hint
At the end, count accounts per captain with `collections.Counter(find(i) for i in range(n))`, and sort the counts in reverse. Use union by size and path compression, or the 30,000-long chain will be slow.
--- answer
```python
from collections import Counter

def people(accounts: list[list[str]]) -> list[int]:
    n = len(accounts)
    parent, size = list(range(n)), [1] * n

    def find(x: int) -> int:
        root = x
        while parent[root] != root:
            root = parent[root]
        while parent[x] != root:
            parent[x], x = root, parent[x]
        return root

    def union(a: int, b: int) -> None:
        ra, rb = find(a), find(b)
        if ra == rb:
            return
        if size[ra] < size[rb]:
            ra, rb = rb, ra
        parent[rb] = ra
        size[ra] += size[rb]

    first: dict[str, int] = {}
    for i, ids in enumerate(accounts):
        for ident in ids:
            if ident in first:
                union(i, first[ident])
            else:
                first[ident] = i
    return sorted(Counter(find(i) for i in range(n)).values(), reverse=True)
```
:::

## Your toolbox

Added in this lesson:

- Links arrive, ask "connected yet?" or "how many groups?": union-find.
- `find` walks to the captain; `union` joins captains, never the items themselves.
- Union by size plus path compression: effectively O(1) per operation.
- `union` returning `False` means the link closes a cycle.
- Strings as items: map each to a number with a dict first.
- Grouping by shared keys: remember the first item that had each key and union with it.

## Interview notes

### What to say out loud

1. "Links arrive one at a time and I need 'connected yet?' or 'how many groups?' after each, so union-find."
2. "Each group has a root; `find` walks up to it, `union` points one root at the other."
3. "Path compression plus union by size makes each operation effectively constant, O(α(n))."
4. "If union finds both ends already share a root, this link closes a cycle." That is Redundant Connection.
5. "It can't delete links; if the problem removes edges, I'd process the removals in reverse as additions, or use a search instead."

### When to reach for it

- Edges arrive one at a time and you ask "are these two connected yet?" or "how many groups now?".
- "Which edge creates a cycle" in an undirected graph (Redundant Connection).
- Grouping by a shared key: accounts with a common email, stones in a common row or column.

BFS or DFS also counts groups, but they need the whole graph first and redo the work if an edge is added. Union-find answers as edges arrive. It does not handle deleting edges; say so if asked.

### The structure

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

### Traced example: Redundant Connection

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

### Grouping by a shared key: Accounts Merge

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

### Complexity to say out loud

- Find and union: O(alpha(n)), effectively constant, with both tricks. With neither, a chain makes find O(n).
- Space: O(n) for parent and size.

### Bugs that cost people the round

- Comparing `parent[a] == parent[b]` instead of `find(a) == find(b)`.
- Joining `a` and `b` themselves (`parent[a] = b`) instead of their roots, which splits groups.
- Off-by-one node numbering: many problems number nodes from 1.

### Order to solve this week

Number of Provinces, Redundant Connection, Accounts Merge. Stretch: Most Stones Removed with Same Row or Column (union each stone's row with its column).
