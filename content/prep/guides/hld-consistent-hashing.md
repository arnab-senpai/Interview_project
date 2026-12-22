---
id: hld-consistent-hashing
title: "Consistent hashing, on Thali's menu cache and the node added at Diwali"
track: hld
kind: chapter
format: lesson
minutes: 45
summary: "Layer 5, placing keys on machines that come and go. Why hash modulo N moves almost every key when N changes, the hash ring and how a key finds its node, how many keys move when a node joins or leaves, virtual nodes for even load, replicas placed along the ring, and rendezvous hashing as the simpler alternative. Learned when adding one cache node at Diwali emptied Thali's menu cache and the database took the hit."
sources:
  - { title: "David Karger and others, Consistent hashing and random trees (STOC 1997)", url: "https://dl.acm.org/doi/10.1145/258533.258660" }
  - { title: "Giuseppe DeCandia and others, Dynamo: Amazon's highly available key-value store (SOSP 2007), sections 4.2-4.3", url: "https://www.allthingsdistributed.com/files/amazon-dynamo-sosp2007.pdf" }
  - { title: "Apache Cassandra documentation, Dynamo architecture (tokens and virtual nodes)", url: "https://cassandra.apache.org/doc/latest/cassandra/architecture/dynamo.html" }
  - { title: "David Thaler and Chinya Ravishankar, Using name-based mappings to increase hit rates (rendezvous hashing, IEEE/ACM ToN 1998)", url: "https://ieeexplore.ieee.org/document/663936" }
  - { title: "Martin Kleppmann, Designing Data-Intensive Applications (O'Reilly, 2017), chapter 6, Partitioning" }
  - { title: "Thali cache sizes and hit rates are planning assumptions for a made-up app, not measurements" }
lastVerified: 2026-12-22
---

## Before you start

This is an optional chapter. The sharding lesson showed that `hash % N` moves about 80% of keys when N goes from 4 to 5, and gave one fix: many logical shards and a map. This lesson is the other fix, which you will meet in caches, in Cassandra, in Amazon's 2007 Dynamo paper, and in next week's key-value store design. You also need the caching chapter (chapter 9): the stampede it describes is what happens below.

## The situation: Diwali, 7:55 pm

Thali caches restaurant menus in a cluster of **4 cache servers** (memcached), in front of the menus database. Each API server picks the cache server for a key with `hash(key) % 4`. On a normal night 97% of menu reads hit the cache, and the menus database sees a few hundred queries a second.

For Diwali, the platform team adds a **5th** cache server at 7:55 pm, just before the peak, to make room. The API servers switch to `hash(key) % 5`. Within a minute, the menu cache hit rate falls from 97% to about 20%, the menus database gets about **27 times** its usual load, menus take 6 seconds to load, and the team removes the new server again, which empties the cache a second time.

:::think
Before reading on: the 5th server started empty, so you would expect some misses. Why did the hit rate fall to about 20% and not to about 80%? Which keys stayed on the same server after the change?
:::

## The obvious fix, and why it hurts

"Never add cache servers at peak." Good advice, and it hides the problem until a cache server **dies** at peak, which changes N just the same.

"Warm the new server first." Copying keys over helps only for the new server's share; `hash % 5` also moves most keys **between the old four**, which nobody warmed.

"Use logical shards and a map, like the database." That works, but a cache cluster is often managed by client libraries with no central map service, and servers join and leave often. You want a placement rule where each client can compute the owner on its own, and where a change of one server moves as few keys as possible.

## The idea: the hash ring

Picture the hash range (say every number from 0 to 2^64) bent into a **circle**. Each server is placed on the circle at the hash of its name. Each key is placed at the hash of the key, and belongs to the **first server clockwise** from it.

The picture: a circular food court with stalls placed around it. Each customer walks clockwise from where they enter and orders from the first stall they reach. A new stall opening between two others takes only the customers who used to walk past its spot to the next stall; everyone else keeps their stall. A stall closing sends its customers on to the next stall, and nobody else moves.

That is the whole property: when a server joins or leaves, only the keys in **its arc** change owner, about **1/N** of them, instead of almost all.

```python
import bisect
import hashlib

def h(key: str) -> int:
    return int.from_bytes(hashlib.md5(key.encode()).digest()[:8], "big")

class Ring:
    def __init__(self, nodes: list[str], vnodes: int = 1):
        self.vnodes = vnodes
        self.points: list[int] = []          # sorted positions on the ring
        self.owner: dict[int, str] = {}      # position -> server
        for n in nodes:
            self.add(n)

    def add(self, node: str) -> None:
        for i in range(self.vnodes):         # each server gets vnodes positions
            p = h(f"{node}#{i}")
            bisect.insort(self.points, p)
            self.owner[p] = node

    def remove(self, node: str) -> None:
        for i in range(self.vnodes):
            p = h(f"{node}#{i}")
            self.points.remove(p)
            del self.owner[p]

    def node_for(self, key: str) -> str:
        i = bisect.bisect(self.points, h(key)) % len(self.points)   # first point clockwise, wrapping
        return self.owner[self.points[i]]
```

Replay Diwali with the ring:

```python
keys = [f"menu:{i}" for i in range(50_000)]
four = [f"cache{i}" for i in range(4)]

ring = Ring(four, vnodes=100)
before = {k: ring.node_for(k) for k in keys}
ring.add("cache4")
after = {k: ring.node_for(k) for k in keys}
moved = sum(before[k] != after[k] for k in keys) / len(keys)
assert 0.15 < moved < 0.25                                                 # about 1/5, not 4/5
assert all(after[k] == "cache4" for k in keys if before[k] != after[k])    # only to the new server
```

About 20% of menus miss once (they now belong to the new, empty server) and every other key stays where it was warm. The hit rate dips from 97% to about 78% and recovers within minutes, instead of collapsing to about 20%: the 20% of keys that `hash % 5` happened to leave in place.

Step through a server joining and leaving the ring:

```scene
ring-add
```

## Virtual nodes: even load

With one position per server, four random points cut the circle into very uneven arcs: one server may own 40% of the keys and another 10%. The fix is **virtual nodes**: give each server many positions (100 to 256 is common), so each server owns many small arcs whose total is close to its fair share. That `vnodes` argument above is exactly this:

```python
def load_spread(vnodes: int) -> float:
    """Busiest server's keys divided by the fair share: 1.0 is perfectly even."""
    r = Ring(four, vnodes)
    counts = {n: 0 for n in four}
    for k in keys:
        counts[r.node_for(k)] += 1
    return max(counts.values()) / (len(keys) / len(four))

assert load_spread(1) > 1.4        # one point each: the busiest server has over 1.4x its share
assert load_spread(200) < 1.15     # 200 points each: close to even
```

Virtual nodes bring two more benefits. When a server leaves, its many small arcs go to **many** different neighbours, so no single neighbour inherits all its load. And a bigger server can simply get more virtual nodes, so capacity can differ by machine.

## Replicas along the ring

Stores such as Cassandra and Dynamo use the ring for replication too. A key's **n** replicas are the first n **distinct** servers clockwise from the key (skipping further positions of a server already chosen). When a server fails, reads and writes for its keys go to the next servers on the ring, which already hold replicas. With last week's quorums (n = 3, w = 2, r = 2), the ring decides **which** three servers; the quorum decides **how many** must answer.

```python
def replicas_for(ring: Ring, key: str, n: int) -> list[str]:
    out: list[str] = []
    i = bisect.bisect(ring.points, h(key))
    while len(out) < n:
        node = ring.owner[ring.points[i % len(ring.points)]]
        if node not in out:              # skip another position of a server already chosen
            out.append(node)
        i += 1
    return out

r = Ring(four, 100)
reps = replicas_for(r, "menu:7", 3)
assert len(set(reps)) == 3 and reps[0] == r.node_for("menu:7")
```

Real systems also make sure the replicas sit in different racks or zones, not only on different servers.

## The change request: "keep hot menus on two servers"

At Diwali, the celebrity chef's menu (last lesson's hot key) gets 20% of all menu reads, so its one cache server runs hot. The ask: store the hottest menus on two cache servers and spread reads across both.

:::think
Using the ring, how would each API server find the second server for a hot key, without any central list? What must happen when the menu changes?
:::

Use the ring's replica walk: the first two distinct servers clockwise from the key. Every API server computes the same two, so no coordination is needed; each read picks one of the two at random. On a menu change, the writer must delete or update the key on **both** servers, or one of them serves the old menu until it expires. Many teams keep this simpler still: a small in-process cache on each API server (a few seconds' TTL) for the handful of hottest keys, which removes most of their traffic before it reaches any cache server.

:::qa
? Is consistent hashing used for databases or only caches?
Both. Caches (memcached clients, Envoy's ring hash load balancing), stores built like Amazon's 2007 Dynamo paper (Cassandra, Riak) and some load balancers use it. Many SQL sharding systems prefer a logical-shard map instead, because it gives exact control over what lives where.
? Does consistent hashing balance hot keys?
No. It balances how many keys each server owns, not how popular they are. A hot key still lands on one server; you need the hot-key fixes from the sharding lesson.
? What is rendezvous hashing?
Each key scores every server with hash(server, key) and picks the highest score. Adding a server moves only the keys that now score highest on it; removing one moves only its keys. No ring and no virtual nodes, at the cost of scoring every server per lookup, which is fine for tens of servers. You will write it in the exercises.
? What is jump consistent hash?
A tiny algorithm from Google that maps a key to one of N buckets with very even spread and minimal movement, using no memory. It only works when buckets are numbered 0 to N-1 and you only add or remove at the end, so it suits shards more than servers that fail at random.
? Where does the ring itself live?
Each client builds it from the list of servers. That list must be the same on every client, so it comes from service discovery or configuration; while clients disagree on the list, they briefly disagree on owners, which a cache tolerates and a database must guard against.
:::

## When not to use them

Do not build a ring when the number of servers never changes, or when a central map is easy (most SQL sharding). Do not expect it to fix hot keys or skewed traffic. And for a handful of servers, rendezvous hashing is simpler to write and to explain.

:::exercise How much moves?
A ring has 10 cache servers with 200 virtual nodes each and 1M keys. (a) One server dies. About how many keys change owner, and to where? (b) Two servers are added at once. About how many keys move? (c) With `hash % N`, how many would move in case (b)?
--- answer
(a) About 1M / 10 = 100,000 keys, the dead server's own; thanks to virtual nodes they spread over all 9 remaining servers, about 11,000 each.
(b) The two new servers end up owning about 2/12 of the ring, so about 1M × 2/12 ≈ 167,000 keys move, all to the new servers.
(c) A key stays only if `h % 10 == h % 12`. The pattern repeats every 60 hash values (the least common multiple of 10 and 12), and it holds for 10 of every 60 (0 to 9), so only a sixth stay: about 833,000 keys move, five times as many.
:::

:::exercise Write rendezvous hashing
Finish `pick(key, nodes)`: score each node with `h(node + ":" + key)` (the `h` above) and return the node with the highest score. If two nodes tie, return the one whose name sorts first. Raise `ValueError` if there are no nodes.
--- starter python
```python
def pick(key: str, nodes: list[str]) -> str:
    ...   # your code
```
--- examples
```python
def test_same_answer_every_time():
    """The choice depends only on the key and the set of nodes"""
    assert pick("menu:7", ["c0", "c1", "c2"]) == pick("menu:7", ["c2", "c0", "c1"])
```
--- tests
```python
def test_adding_a_node_only_moves_keys_to_it():
    """Keys that change owner when a node joins all go to the new node"""
    keys = [f"k{i}" for i in range(2_000)]
    old, new = ["c0", "c1", "c2", "c3"], ["c0", "c1", "c2", "c3", "c4"]
    moved = [k for k in keys if pick(k, old) != pick(k, new)]
    assert moved and all(pick(k, new) == "c4" for k in moved)
    assert 0.15 < len(moved) / len(keys) < 0.25

def test_removing_a_node_only_moves_its_keys():
    """Only keys that the removed node owned change owner"""
    keys = [f"k{i}" for i in range(2_000)]
    full, without = ["c0", "c1", "c2", "c3"], ["c0", "c1", "c3"]
    assert all(pick(k, full) == "c2" for k in keys if pick(k, full) != pick(k, without))

def test_no_nodes_raises():
    """An empty list is an error"""
    try:
        pick("k", [])
    except ValueError:
        return
    raise AssertionError("expected ValueError")
```
--- answer
```python
def pick(key: str, nodes: list[str]) -> str:
    if not nodes:
        raise ValueError("no nodes")
    return max(sorted(nodes), key=lambda n: h(f"{n}:{key}"))   # max keeps the first of equals

assert pick("menu:7", ["c0", "c1", "c2"]) == pick("menu:7", ["c2", "c0", "c1"])
```

`max` returns the first of several equal scores, and `sorted` puts names in order first, so ties go to the name that sorts first. Each lookup scores every node, which is fine for tens of nodes; with thousands, use a ring.
:::

## Your design toolbox

Added in this lesson:

- `hash % N` moves almost every key when N changes; a hash ring moves only about 1/N.
- A key belongs to the first server clockwise; virtual nodes even out the load and spread a failed server's keys.
- Replicas are the next distinct servers clockwise (in different zones).
- Consistent hashing balances keys, not traffic: hot keys still need their own fixes.
- Rendezvous hashing gives the same minimal movement with simpler code for small clusters.

## Interview notes

### What to say in two minutes

"To place keys on a set of servers that changes, I use consistent hashing: servers and keys are hashed onto a ring, and a key belongs to the first server clockwise. Adding or removing a server moves only about 1/N of the keys, so a cache cluster can grow or lose a node without a cold-cache stampede. Each server gets a couple of hundred virtual nodes so load is even and a failed server's keys spread across all the others. In a Dynamo-style store, a key's replicas are the next n distinct servers on the ring, in different zones, combined with quorum reads and writes. It doesn't fix hot keys, which get local caching or replication of the hot key."

### Trade-offs to name

| Choice | Buys | Costs |
|---|---|---|
| hash % N | Simplest, perfectly even | Almost every key moves when N changes |
| Ring, one point per server | Minimal movement | Very uneven load |
| Ring with virtual nodes | Even load; failures spread out | More memory and a sorted search per lookup |
| Rendezvous hashing | Minimal movement, no ring | Scores every node per lookup |
| Logical shards + map | Exact control, easy moves | A central, consistent map to run |

### Follow-ups interviewers ask

- **"What happens when a node fails?"** Its arcs go to the next nodes clockwise; with virtual nodes that is many nodes, each taking a little.
- **"How many virtual nodes?"** Enough for even load, typically 100-256 per server; more costs memory and slows membership changes.
- **"How do you handle different machine sizes?"** Give bigger machines proportionally more virtual nodes.
- **"Does it give you replication?"** It gives placement: walk clockwise for n distinct servers, ideally in distinct zones.

### The staff-level edge

- Membership agreement matters more than the hash: clients with different server lists route differently; use one source of truth and version it.
- Bounded-load consistent hashing (used in some load balancers) caps any server at, say, 1.25 times the average by spilling keys to the next server.
- Moving keys is not free even when few move: rebalance with throttling, and warm caches before shifting traffic.
