Write a class `RecentCache(size, on_evict=None)` with these methods:

- `get(key)` returns the value, or -1. This counts as a use.
- `put(key, value)` adds or changes an entry. This counts as a use, too.
- `peek(key)` returns the value or -1, and does **not** count as a use.
- `forget(key)` removes an entry. If it isn't there, nothing happens.

If there are more than `size` entries after a `put`, the least recently used one goes. If there is an `on_evict`, call `on_evict(key, value)` for it. A `forget` is no eviction.

`get` and `put` have to be O(1). Nothing is given this time, so you also write the nodes yourself.
