---
id: lld-lru-cache
title: "LLD problem: LRU cache"
track: lld
kind: problem
format: lesson
minutes: 60
summary: "A fixed-size cache that evicts the least recently used key, with O(1) get and put: a hash map for lookup plus a doubly linked list for recency. Built from the slow, obvious version up, starting from CityPark's plate reader whose cache grows forever. Asked as both a coding question and an LLD question."
sources:
  - { title: "Python docs, collections.OrderedDict (move_to_end, popitem)", url: "https://docs.python.org/3/library/collections.html#collections.OrderedDict" }
  - { title: "Python docs, functools.lru_cache", url: "https://docs.python.org/3/library/functools.html#functools.lru_cache" }
  - { title: "LeetCode 146, LRU Cache", url: "https://leetcode.com/problems/lru-cache/" }
lastVerified: 2026-12-10
---

## The ask, and try it first

> "Design a cache with a fixed capacity. `get(key)` returns the value, or -1 if it is missing. `put(key, value)` inserts or updates. When the cache is full, it removes the least recently used key. Both operations must be O(1)."

You have a reason to want this. This week's plate-reader proxy remembered every photo it had ever read, in a dictionary that grows all day. A cache that keeps only the 1,000 most recent answers fixes that.

Give it 45 minutes on your own with the seven-step template first. If you get stuck on O(1), write the slow version and move on; then read this walkthrough and compare.

## Step 1: requirements, as a conversation

- **You:** What do "used" and "recently used" mean? Does `get` count, or only `put`?
- **Interviewer:** Both count. Reading a key makes it the most recent.
- **You:** If I `put` a key that is already there, is that a use? Does anything get evicted?
- **Interviewer:** It's a use, and the value is replaced. Nobody is evicted, since the size doesn't change.
- **You:** What is the smallest capacity?
- **Interviewer:** One.
- **You:** Single-threaded?
- **Interviewer:** Start there. I may ask about threads later.
- **You:** Anything that needs to know when a key is evicted?
- **Interviewer:** Good question. Make it possible; we may want to log evictions.

Agreed, written at the top of the file:

- Fixed capacity, at least 1. Keys are hashable; values can be anything.
- `get` returns the value or -1 and makes the key the most recent. `put` inserts or updates and makes the key the most recent.
- When an insert takes the cache over capacity, remove the least recently used key. Updating an existing key never evicts.
- Optional eviction callback. Single-threaded first; thread safety is a follow-up.
- Both operations O(1).

## Steps 2 to 4: nouns to classes

| Noun | Becomes | Why |
| --- | --- | --- |
| cache | class `LRUCache` with `get` and `put` | the thing callers use |
| entry (key, value) | class `_Node` | it has to live in the recency order |
| recency order | a doubly linked list of nodes | O(1) move and remove, explained below |
| lookup by key | a dict from key to node | O(1) find |
| eviction callback | a function passed in, `on_evict(key, value)` | the caller decides what to do |
| "any cache" | interface `Cache` (`get`, `put`) | lets a thread-safe wrapper fit any cache |

## Version 1: a dict and a list

Start with something that works. A dict holds the values, and a Python list holds the keys in order of use, oldest first:

```python
from collections import OrderedDict
from typing import Any, Callable, Hashable, Optional, Protocol

class LRUListCache:
    def __init__(self, capacity: int) -> None:
        self.capacity = capacity
        self.data: dict = {}
        self.order: list = []                      # oldest first, newest last

    def get(self, key, default=-1):
        if key not in self.data:
            return default
        self.order.remove(key)                     # O(n): scans the list to find it
        self.order.append(key)
        return self.data[key]

    def put(self, key, value) -> None:
        if key in self.data:
            self.order.remove(key)                 # O(n) again
        self.data[key] = value
        self.order.append(key)
        if len(self.data) > self.capacity:
            oldest = self.order.pop(0)             # O(n): every other key shifts left
            del self.data[oldest]

v1 = LRUListCache(2)
v1.put(1, 1); v1.put(2, 2)
assert v1.get(1) == 1                             # 1 is now the newest
v1.put(3, 3)                                      # evicts 2, the oldest
assert v1.get(2) == -1 and v1.get(3) == 3
```

It is correct, and for ten keys it is fine. Say that out loud in an interview: a correct slow version first is a good sign, not a weak one.

## The change request: it must be O(1)

> "The exit gate reads 50 photos a second, and the cache holds 1,000 plates. Your `list.remove` scans up to 1,000 keys on every read."

:::think
Three operations are slow: finding a key in the order, removing it from the middle, and removing the oldest. Which structure can remove an item from the middle in O(1), if you already hold the item? And how could you already hold it?
:::

## The idea: a dict that points into a linked list

A doubly linked list can unlink a node in O(1): the node knows its neighbours, so you point them at each other. It can also add a node at the front in O(1). What it can't do is **find** a node quickly. A dict can.

So use both. The dict maps each key to **its node in the list**, and the list keeps the nodes in order of use, most recent at the front:

- `get(key)`: the dict hands you the node in O(1). Unlink it, put it at the front. Return its value.
- `put(key, value)` for a new key: make a node, put it at the front, add it to the dict. If over capacity, the node just before the tail is the least recent: unlink it and delete its key from the dict.

A real-world picture: a pile of files on a desk. Whatever you touch goes on top. When the desk is full, the file at the bottom goes back to the cabinet. The dict is a sticky index telling you exactly where each file sits in the pile, so you can pull one out from the middle without digging.

Two small tricks make the code short:

- **Sentinels:** a fake `head` and a fake `tail` node that are always there. Every real node then has both neighbours, so "insert into an empty list" and "remove the only node" are not special cases.
- **Each node stores its key.** When the tail node is evicted, you need its key to delete it from the dict.

Step through a few calls with capacity 2:

```scene
lru-evict
```

## Step 6a: the short answer first (OrderedDict)

Say that Python already has this. `OrderedDict` keeps insertion order and can move a key to the end in O(1). Write it in two minutes, then offer to build the structure by hand, which is what the interviewer usually wants to see.

```python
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

## Step 6b: reference code, by hand

```python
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
            del self.map[lru.key]                  # this is why the node stores its key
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

## Step 6c: tests that prove the rules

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

# The fast cache, the OrderedDict one and version 1 agree on a long random sequence.
import random
rng = random.Random(7)
fast, ref, slow = LRUCache(5), LRUCacheOrdered(5), LRUListCache(5)
for _ in range(5000):
    k = rng.randrange(12)
    if rng.random() < 0.5:
        fast.put(k, k * 10); ref.put(k, k * 10); slow.put(k, k * 10)
    else:
        assert fast.get(k) == ref.get(k) == slow.get(k)
```

The last test is worth copying into every data-structure problem: keep the slow, obviously correct version and check the fast one against it on thousands of random calls.

## Step 7: the follow-ups

**Thread safety.** Every `get` changes the order, so even reads must hold the lock. Wrap any `Cache` in a decorator with one lock (this week's Decorator: same interface, one extra job). A read-write lock does not help here, because reads write.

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

One lock serialises everything. At high contention, say what you would do next: shard the cache into N independent LRUs by `hash(key) % N`, each with its own lock. You lose a global LRU order (each shard evicts its own oldest) and gain parallelism.

**Time to live.** Store an expiry time in each node. On `get`, treat an expired node as a miss and remove it. Expired entries that are never read still take space until LRU pushes them out; if that matters, a background sweep or a heap of expiry times cleans them.

**LFU instead of LRU.** Evict the least frequently used key, ties broken by recency. O(1) needs a map from frequency to an ordered set of keys and a running minimum frequency. Good to describe, rarely required in full.

**Built-in for functions.** `functools.lru_cache(maxsize=...)` memoises a function with this policy. Mention it for "cache the results of this function"; it is not an answer to "design a cache".

## Mistakes reviewers see

- **Calling `list.remove` or `list.index` and claiming O(1).** Both scan. Say which operation is O(n) in version 1, and how the dict-to-node map removes it.
- **`get` that doesn't move the key.** Then reads don't count as use, and hot keys get evicted.
- **Evicting before inserting,** or evicting on an update. Insert first, then check the size; an update never changes the size.
- **A node that doesn't store its key.** Eviction then can't delete the dict entry, and the dict and the list disagree.
- **A singly linked list.** Unlinking needs the previous node; finding it is O(n).
- **No sentinels,** and five `if self.head is None` branches with a bug in one of them.
- **A read-write lock for thread safety.** Reads change the order, so they need the write lock anyway.

:::qa
? Why does the list need to be doubly linked?
To unlink a node you must point its previous node at its next node. With only `next` pointers, finding the previous node means walking from the head, which is O(n).
? Isn't using OrderedDict cheating?
No: it is the right answer in production Python. Write it first, say it is O(1), then offer the hand-built version. Most interviewers want to see the hand-built one, because it shows you know why it is O(1).
? Why put the most recent at the front and evict at the back? Could it be the other way round?
Either way works, as long as you pick one and are consistent. `OrderedDict` happens to keep the newest at the end. Say your convention in a comment at the top of the class.
? How much memory does each entry cost?
A key, a value, two pointers and a dict entry. That overhead is why real caches (Redis, Memcached) use approximate LRU: they sample a few keys and evict the oldest of the sample, instead of keeping a perfect order.
? Where does this show up in system design?
Every cache in front of a database, CDN edge caches, the OS page cache, and the browser cache use LRU or a close relative. Week 4's HLD caching chapter is the same idea one layer up.
:::

:::exercise Peek without touching
Add `peek(key, default=-1)` to `LRUCache`: it returns the value like `get`, but does not change the order and does not count as a hit or a miss.
--- starter python
```python
class PeekableLRU(LRUCache):
    def peek(self, key, default=-1):
        ...   # your code
```
--- examples
```python
def test_peek_returns_the_value():
    """peek returns the value like get"""
    p = PeekableLRU(2)
    p.put("a", 1)
    assert p.peek("a") == 1
```
--- tests
```python
def test_peek_does_not_change_the_order():
    """Peeking at the oldest key does not save it from eviction"""
    p = PeekableLRU(2)
    p.put("a", 1)
    p.put("b", 2)
    p.peek("a")
    assert p.keys_by_recency() == ["b", "a"]
    p.put("c", 3)
    assert p.peek("a") == -1

def test_peek_is_not_a_hit_or_a_miss():
    """peek leaves the hit and miss counts alone"""
    p = PeekableLRU(2)
    p.put("a", 1)
    p.peek("a")
    p.peek("zzz")
    assert (p.hits, p.misses) == (0, 0)

def test_peek_default():
    """A missing key gives the default you pass"""
    assert PeekableLRU(1).peek("nope", default=None) is None
```
--- checks
implements PeekableLRU LRUCache
unchanged LRUCache
max-method-lines PeekableLRU 6
--- hint
You only need the dict. Don't call `_unlink` or `_push_front`.
--- answer
```python
class PeekableLRU(LRUCache):
    def peek(self, key, default=-1):
        node = self.map.get(key)
        return default if node is None else node.value

p = PeekableLRU(2)
p.put("a", 1); p.put("b", 2)
assert p.peek("a") == 1 and p.keys_by_recency() == ["b", "a"]   # a was not moved
p.put("c", 3)                                                   # so a is still the one evicted
assert p.peek("a") == -1 and (p.hits, p.misses) == (0, 0)
```
:::

:::exercise Time to live
Write `TTLCache`: an `LRUCache` whose entries also expire `ttl` seconds after they were last written. Take the current time as an argument (`now`) so tests don't depend on the clock. An expired entry acts as missing and is removed when read.
--- starter python
```python
class TTLCache:
    def __init__(self, capacity: int, ttl: float) -> None:
        ...   # your code
    def get(self, key, now: float, default=-1):
        ...
    def put(self, key, value, now: float) -> None:
        ...
```
--- examples
```python
def test_fresh_entry_is_returned():
    """An entry read before it expires is returned"""
    t = TTLCache(capacity=10, ttl=60)
    t.put("KA01-0042", "ticket 17", now=0)
    assert t.get("KA01-0042", now=59) == "ticket 17"
```
--- tests
```python
def test_expires_at_ttl():
    """At exactly ttl seconds the entry has expired"""
    t = TTLCache(capacity=10, ttl=60)
    t.put("k", "v", now=0)
    assert t.get("k", now=60) == -1

def test_a_rewrite_restarts_the_clock():
    """Writing a key again restarts its time to live"""
    t = TTLCache(capacity=10, ttl=60)
    t.put("k", "v1", now=0)
    t.put("k", "v2", now=50)
    assert t.get("k", now=100) == "v2"

def test_still_least_recently_used():
    """Over capacity, the least recently used entry still goes"""
    t = TTLCache(capacity=2, ttl=1000)
    t.put("a", 1, now=0)
    t.put("b", 2, now=1)
    t.get("a", now=2)
    t.put("c", 3, now=3)
    assert t.get("b", now=4) == -1 and t.get("a", now=4) == 1

def test_expired_stays_gone():
    """An expired entry stays missing, with your own default"""
    t = TTLCache(capacity=10, ttl=5)
    t.put("k", "v", now=0)
    assert t.get("k", now=9, default=None) is None
    assert t.get("k", now=1, default="gone") == "gone"
```
--- checks
class TTLCache
unchanged LRUCache
--- hint
Reuse `LRUCache` inside (composition), storing `(value, expires_at)` as the value. On `get`, if it has expired, remove the node and the dict entry and return the default.
--- answer
```python
class TTLCache:
    def __init__(self, capacity: int, ttl: float) -> None:
        self.ttl, self.lru = ttl, LRUCache(capacity)

    def get(self, key, now: float, default=-1):
        found = self.lru.get(key, None)
        if found is None:
            return default
        value, expires_at = found
        if now >= expires_at:                       # expired: drop it, report a miss
            node = self.lru.map.pop(key)
            self.lru._unlink(node)
            return default
        return value

    def put(self, key, value, now: float) -> None:
        self.lru.put(key, (value, now + self.ttl))

t = TTLCache(capacity=10, ttl=60)
t.put("KA01-0042", "ticket 17", now=0)
assert t.get("KA01-0042", now=59) == "ticket 17"
assert t.get("KA01-0042", now=60) == -1 and "KA01-0042" not in t.lru.map
```

Reaching into `_unlink` from outside works here, but it is a sign the cache wants a public `remove(key)` method. Adding one is a fine thing to say in the interview.
:::

## Interview notes

**Requirements:** fixed capacity (at least 1); `get` returns value or -1 and counts as a use; `put` inserts or updates, counts as a use, and evicts the least recent only when an insert exceeds capacity; optional eviction callback; O(1) both; threads as a follow-up.

**Design:** dict from key to node, plus a doubly linked list ordered by recency with head and tail sentinels. `get`: find via dict, unlink, push front. `put` new: push front, add to dict, evict `tail.prev` if over capacity (node stores its key to delete it from the dict). `Cache` protocol so a `Synchronized` decorator fits any cache.

**Say out loud:** OrderedDict is the two-minute answer (`move_to_end`, `popitem(last=False)`); the hand-built one shows why it is O(1). Update never evicts. A read-write lock doesn't help because reads write; shard by `hash(key) % N` for contention. TTL with an expiry per node; LFU with frequency buckets and a running minimum; real caches use sampled, approximate LRU.

**Test:** compare the fast cache with a slow, obviously correct one on thousands of random calls.
