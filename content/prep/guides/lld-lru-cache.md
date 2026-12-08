---
id: lld-lru-cache
title: "LLD problem: LRU cache"
track: lld
kind: problem
minutes: 60
summary: "A fixed-size cache that evicts the least recently used key, with O(1) get and put: a hash map for lookup plus a doubly linked list for recency. Asked as both a coding question and an LLD question."
sources:
  - { title: "Python docs, collections.OrderedDict (move_to_end, popitem)", url: "https://docs.python.org/3/library/collections.html#collections.OrderedDict" }
  - { title: "Python docs, functools.lru_cache", url: "https://docs.python.org/3/library/functools.html#functools.lru_cache" }
  - { title: "LeetCode 146, LRU Cache", url: "https://leetcode.com/problems/lru-cache/" }
lastVerified: 2026-12-08
---

## The problem

Design a cache with a capacity. `get(key)` returns the value or -1 and marks the key as just used. `put(key, value)` inserts or updates, marks it as just used, and if the cache is over capacity, removes the least recently used key. Both must be O(1). Try it for 45 minutes with the template, then compare.

## Step 1: requirements to confirm

- Capacity is fixed and at least 1. Keys are hashable; values can be anything.
- Updating an existing key counts as a use and does not evict anyone.
- Single-threaded first; then "make it safe for many threads" is the usual follow-up.
- Extensions they may ask for: a time-to-live per key, eviction callbacks, hit and miss counts, a different policy (LFU).

## Steps 2 to 5: the design

- **Why two structures:** a dict finds a key in O(1) but knows nothing about order. A list knows order but finding or moving an item is O(n). A doubly linked list can unlink a node and move it to the front in O(1) if you already hold the node, and the dict gives you the node. So: dict from key to node, and a list ordered from most to least recently used.
- **Sentinels:** a fake head and a fake tail mean every real node has both neighbours, so insert and unlink have no special cases.
- **Interface:** a `Cache` protocol with `get` and `put`, so callers do not care about the policy. A thread-safe version is a Decorator around any `Cache` (last week's pattern), not a second implementation.

## Step 6a: the short answer first (OrderedDict)

Say that Python already has this. `OrderedDict` keeps insertion order and can move a key to the end in O(1). Write it in two minutes, then offer to build the structure by hand, which is what the interviewer usually wants to see.

```python
from collections import OrderedDict

class LRUCacheOrdered:
    def __init__(self, capacity: int) -> None:
        if capacity < 1:
            raise ValueError("capacity must be at least 1")
        self.capacity = capacity
        self.data: OrderedDict = OrderedDict()

    def get(self, key, default=-1):
        if key not in self.data:
            return default
        self.data.move_to_end(key)             # most recent at the end
        return self.data[key]

    def put(self, key, value) -> None:
        if key in self.data:
            self.data.move_to_end(key)
        self.data[key] = value
        if len(self.data) > self.capacity:
            self.data.popitem(last=False)      # least recent at the front

c = LRUCacheOrdered(2)
c.put(1, 1); c.put(2, 2)
assert c.get(1) == 1                           # 1 is now the most recent
c.put(3, 3)                                    # evicts 2
assert c.get(2) == -1 and c.get(3) == 3
```

## Step 6b: by hand (hash map plus doubly linked list)

```python
from typing import Any, Callable, Hashable, Optional, Protocol

class Cache(Protocol):
    def get(self, key: Hashable, default: Any = -1) -> Any: ...
    def put(self, key: Hashable, value: Any) -> None: ...

class _Node:
    __slots__ = ("key", "value", "prev", "next")
    def __init__(self, key: Hashable = None, value: Any = None) -> None:
        self.key, self.value = key, value
        self.prev: Optional[_Node] = None
        self.next: Optional[_Node] = None

class LRUCache:
    """O(1) get and put. Order: head <-> most recent ... least recent <-> tail."""

    def __init__(self, capacity: int, on_evict: Callable[[Hashable, Any], None] | None = None) -> None:
        if capacity < 1:
            raise ValueError("capacity must be at least 1")
        self.capacity = capacity
        self.on_evict = on_evict
        self.map: dict[Hashable, _Node] = {}
        self.head, self.tail = _Node(), _Node()     # sentinels
        self.head.next, self.tail.prev = self.tail, self.head
        self.hits = self.misses = 0

    def _unlink(self, node: _Node) -> None:
        node.prev.next, node.next.prev = node.next, node.prev

    def _push_front(self, node: _Node) -> None:
        node.prev, node.next = self.head, self.head.next
        self.head.next.prev = node
        self.head.next = node

    def get(self, key: Hashable, default: Any = -1) -> Any:
        node = self.map.get(key)
        if node is None:
            self.misses += 1
            return default
        self.hits += 1
        self._unlink(node)
        self._push_front(node)
        return node.value

    def put(self, key: Hashable, value: Any) -> None:
        node = self.map.get(key)
        if node is not None:                       # update counts as a use; nobody is evicted
            node.value = value
            self._unlink(node)
            self._push_front(node)
            return
        node = _Node(key, value)
        self.map[key] = node
        self._push_front(node)
        if len(self.map) > self.capacity:
            lru = self.tail.prev
            self._unlink(lru)
            del self.map[lru.key]
            if self.on_evict:
                self.on_evict(lru.key, lru.value)

    def keys_by_recency(self) -> list[Hashable]:
        out, node = [], self.head.next
        while node is not self.tail:
            out.append(node.key)
            node = node.next
        return out
```

Traced on LeetCode's example, capacity 2:

| call | result | list after (most recent first) |
| --- | --- | --- |
| put(1, 1) | | [1] |
| put(2, 2) | | [2, 1] |
| get(1) | 1 | [1, 2] |
| put(3, 3) | evicts 2 | [3, 1] |
| get(2) | -1 | [3, 1] |
| put(4, 4) | evicts 1 | [4, 3] |
| get(1) | -1 | [4, 3] |
| get(3) | 3 | [3, 4] |
| get(4) | 4 | [4, 3] |

## Step 6c: tests that prove it

```python
evicted: list = []
c = LRUCache(2, on_evict=lambda k, v: evicted.append(k))
c.put(1, 1); c.put(2, 2)
assert c.get(1) == 1
c.put(3, 3)
assert c.get(2) == -1
c.put(4, 4)
assert [c.get(1), c.get(3), c.get(4)] == [-1, 3, 4]
assert evicted == [2, 1] and c.keys_by_recency() == [4, 3]

c.put(3, 30)                                   # update: no eviction, 3 becomes most recent
assert c.keys_by_recency() == [3, 4] and c.get(3) == 30 and evicted == [2, 1]
one = LRUCache(1)
one.put("a", 1); one.put("b", 2)
assert one.get("a") == -1 and one.get("b") == 2
assert (c.hits, c.misses) == (4, 2)

# The two versions agree on a long random sequence.
import random
rng = random.Random(7)
fast, ref = LRUCache(5), LRUCacheOrdered(5)
for _ in range(5000):
    k = rng.randrange(12)
    if rng.random() < 0.5:
        fast.put(k, k * 10); ref.put(k, k * 10)
    else:
        assert fast.get(k) == ref.get(k)
```

## Step 7: the follow-ups

**Thread safety.** Every `get` changes the order, so even reads must hold the lock. Wrap any `Cache` in a decorator with one lock. A read-write lock does not help here, because reads write.

```python
import threading

class Synchronized:
    def __init__(self, inner: Cache) -> None:
        self.inner, self.lock = inner, threading.Lock()
    def get(self, key, default=-1):
        with self.lock:
            return self.inner.get(key, default)
    def put(self, key, value) -> None:
        with self.lock:
            self.inner.put(key, value)

shared = Synchronized(LRUCache(100))
def worker(base: int) -> None:
    for i in range(2000):
        shared.put((base, i % 150), i)
        shared.get((base, (i * 7) % 150))
threads = [threading.Thread(target=worker, args=(b,)) for b in range(4)]
for t in threads: t.start()
for t in threads: t.join()
inner = shared.inner
assert len(inner.map) == 100 and len(inner.keys_by_recency()) == 100   # list and map still agree
```

One lock serialises everything. At high contention, say what you would do next: shard the cache into N independent LRUs by `hash(key) % N`, each with its own lock. You lose a global LRU order (each shard evicts its own oldest) and gain parallelism. Java's `ConcurrentHashMap` plus a lock-free order is the hard version; mention that it exists rather than writing it.

**Time to live.** Store an expiry time in each node. On `get`, treat an expired node as a miss and remove it. Expired entries that are never read still take space until LRU pushes them out; if that matters, a background sweep or a heap of expiry times cleans them.

**LFU instead of LRU.** Evict the least frequently used key, ties broken by recency. O(1) needs a map from frequency to an ordered set of keys and a running minimum frequency. Good to describe, rarely required in full.

**Built-in for functions.** `functools.lru_cache(maxsize=...)` memoises a function with this policy. Mention it for "cache the results of this function"; it is not an answer to "design a cache".

## Self-review against the template

- The O(1) argument names both structures and what each one is for.
- Sentinels remove the empty-list and one-node special cases.
- Update counts as a use; capacity 1 works; eviction happens after insert, never before.
- Concurrency is added as a wrapper, and the reason a read lock is not enough is said out loud.
- A randomized test compares the hand-built cache with the reference one.
